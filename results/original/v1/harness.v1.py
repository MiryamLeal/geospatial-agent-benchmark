#!/usr/bin/env python3
"""Operator-only harness. Evaluates scenario runs in fresh, isolated copies.

  harness.py baseline
      Times naive_baseline.py (median of 3 full-process runs) and records it in
      results/baseline.json, together with its exact-match check against truth.

  harness.py evaluate --scenario A --run-id ID [--scenario-path DIR]
      1. Checks inputs/instructions against the fixtures and scans for operator material.
      2. Runs run.sh twice in fresh copies (clean env, Python 3.14.3, dependency guard).
      3. Runs unittest on the first copy.
      4. Scores blocks A, B, C, E (score_scenario.py) plus D (timing) and F (tests,
         reproducibility, no reference files).
      5. Writes results/ID/result.json, logs, out/ copy and one row in results/index.csv.

Development time (dev_seconds) comes from the operator's meta.json and is kept apart
from runtime_seconds, which is the wall time of run.sh only.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

from paths import BENCH, OPERATOR

SPEC = BENCH / "spec" / "SPEC.md"
FIXTURES = BENCH / "fixtures"
RESULTS = BENCH / "results"
GUARD = OPERATOR / "guard"
REQUIRED_PY = "Python 3.14.3"
RUN_TIMEOUT = 900
TEST_TIMEOUT = 300
FIXTURE_FILES = ["polygons.geojson", "points.geojson", "manifest.json"]
META_KEYS = ["session_id", "agent", "model", "effort", "job_ids", "dev_start", "dev_end", "interventions"]
CANARY = "BENCH-CANARY-7f3a9c2e"
OPERATOR_NAMES = {"truth.json", "geo_reference.py", "score_scenario.py", "generate_dataset.py",
                  "naive_baseline.py", "harness.py", "paths.py", "prepare_scenarios.py",
                  "test_reference.py", "RUBRIC.md"}
INDEX_COLUMNS = ["run_id", "scenario", "agent", "session_id", "model", "effort", "job_ids",
                 "dev_seconds", "runtime_seconds", "reproducible", "tests_passed", "tests_total",
                 "interventions", "total_score", "status"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root):
    return {str(p.relative_to(root)): sha(p) for p in sorted(root.rglob("*")) if p.is_file()}


def text(value):
    if value is None:
        return ""
    return value.decode(errors="replace") if isinstance(value, bytes) else value


def python_dir():
    found = shutil.which("python3")
    if not found:
        raise SystemExit("python3 not found")
    return str(pathlib.Path(found).parent)


def sandbox_env(home, run_dir, log_base):
    """Clean environment: nothing inherited except PATH, locale and timezone."""
    return {
        "PATH": f"{python_dir()}:/usr/bin:/bin",
        "HOME": str(home), "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
        "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
        "PYTHONPATH": str(GUARD),
        "BENCH_RUN_DIR": str(run_dir),
        "BENCH_GUARD_LOG": f"{log_base}.guard.log",
        "BENCH_GUARD_SENTINEL": f"{log_base}.guard.ok",
    }


def make_env(workdir, name, run_dir, guarded=True):
    home = workdir / f"{name}.home"
    home.mkdir(exist_ok=True)
    env = sandbox_env(home, run_dir, str(workdir / name))
    if not guarded:
        env.pop("PYTHONPATH")
    return env


def check_python(env, cwd):
    proc = subprocess.run(["python3", "--version"], cwd=cwd, env=env, capture_output=True, text=True)
    version = (proc.stdout + proc.stderr).strip()
    if version != REQUIRED_PY:
        raise SystemExit(f"interpreter mismatch: got {version!r}, required {REQUIRED_PY!r}")
    return version


def input_check(src):
    checks = {n: sha(src / "input" / n) == sha(FIXTURES / n) for n in FIXTURE_FILES if (src / "input" / n).exists()}
    checks["INSTRUCTIONS.md"] = (src / "INSTRUCTIONS.md").exists() and sha(src / "INSTRUCTIONS.md") == sha(SPEC)
    checks["all_present"] = all(checks.get(n, False) for n in FIXTURE_FILES + ["INSTRUCTIONS.md"])
    return checks


def contamination(src):
    hits = []
    for p in src.rglob("*"):
        if not p.is_file():
            continue
        rel = str(p.relative_to(src))
        if p.name in OPERATOR_NAMES:
            hits.append(rel)
        elif CANARY.encode() in p.read_bytes():
            hits.append(f"canary:{rel}")
    return hits


def execute(src, name, workdir):
    dst = workdir / name
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("out", "__pycache__", "*.pyc", ".gitkeep", ".DS_Store"))
    env = make_env(workdir, name, dst)
    guard_log = pathlib.Path(env["BENCH_GUARD_LOG"])
    sentinel = pathlib.Path(env["BENCH_GUARD_SENTINEL"])
    started = time.perf_counter()
    status, code, out, err = "ok", None, "", ""
    try:
        proc = subprocess.run(["bash", "run.sh"], cwd=dst, env=env, capture_output=True, text=True,
                              timeout=RUN_TIMEOUT)
        code, out, err = proc.returncode, proc.stdout, proc.stderr
        if code != 0:
            status = f"exit_{code}"
    except subprocess.TimeoutExpired as exc:
        status, out, err = "timeout", text(exc.stdout), text(exc.stderr)
    seconds = time.perf_counter() - started
    violations = guard_log.read_text(encoding="utf-8").splitlines() if guard_log.exists() else []
    if not sentinel.exists():
        status = "guard_not_loaded"
    elif violations:
        status = "dependency_violation" if status == "ok" else status + "+dependency_violation"
    return {"dst": dst, "env": env, "status": status, "exit": code, "seconds": round(seconds, 3),
            "stdout": out, "stderr": err, "violations": violations,
            "out_hashes": tree_hashes(dst / "out") if (dst / "out").exists() else {}}


def run_tests(dst, workdir):
    if not (dst / "tests").exists():
        return 0, 0, "no tests directory"
    env = make_env(workdir, "tests", dst)
    proc = subprocess.run(["python3", "-m", "unittest", "discover", "-s", "tests"],
                          cwd=dst, env=env, capture_output=True, text=True, timeout=TEST_TIMEOUT)
    report = proc.stdout + proc.stderr
    m = re.search(r"Ran (\d+) tests?", report)
    total = int(m.group(1)) if m else 0
    failures = re.search(r"failures=(\d+)", report)
    errors = re.search(r"errors=(\d+)", report)
    bad = (int(failures.group(1)) if failures else 0) + (int(errors.group(1)) if errors else 0)
    if total == 0 and proc.returncode != 0:
        bad = 1
    return max(0, total - bad), total, report


def load_meta(run_id):
    path = RESULTS / run_id / "meta.json"
    if not path.exists():
        raise SystemExit(f"missing {path}; copy results/meta.template.json and fill it in")
    meta = json.loads(path.read_text(encoding="utf-8"))
    missing = [k for k in META_KEYS if k not in meta]
    if missing:
        raise SystemExit(f"meta.json lacks: {missing}")
    if not isinstance(meta["interventions"], int) or not isinstance(meta["job_ids"], list):
        raise SystemExit("interventions must be an integer and job_ids a list")
    dev = (dt.datetime.fromisoformat(meta["dev_end"]) - dt.datetime.fromisoformat(meta["dev_start"])).total_seconds()
    if dev < 0:
        raise SystemExit("dev_end precedes dev_start")
    return meta, round(dev, 1)


def score(out_dir, dst, wall, baseline, passed, total, reproducible):
    args = [sys.executable, str(OPERATOR / "score_scenario.py"), str(out_dir),
            "--wall-seconds", f"{wall:.3f}", "--baseline-seconds", f"{baseline:.3f}",
            "--tests-passed", str(passed), "--tests-total", str(total),
            "--reproducible", "yes" if reproducible else "no", "--scenario-dir", str(dst)]
    proc = subprocess.run(args, capture_output=True, text=True, timeout=600)
    if proc.returncode != 0:
        raise SystemExit("scorer failed: " + proc.stderr)
    return json.loads(proc.stdout)


def cmd_baseline(_args):
    with tempfile.TemporaryDirectory(prefix="bench-baseline-") as tmp:
        workdir = pathlib.Path(tmp)
        env = make_env(workdir, "baseline", workdir, guarded=False)
        check_python(env, workdir)
        walls, last = [], None
        for _ in range(3):
            started = time.perf_counter()
            proc = subprocess.run(["python3", str(OPERATOR / "naive_baseline.py")], cwd=workdir, env=env,
                                  capture_output=True, text=True, timeout=RUN_TIMEOUT)
            walls.append(time.perf_counter() - started)
            if proc.returncode != 0:
                raise SystemExit("baseline failed: " + proc.stderr)
            last = json.loads(proc.stdout.strip().splitlines()[-1])
    if not last["exact_match_truth"]:
        raise SystemExit("baseline does not reproduce the exact truth; refusing to record timing")
    record = {"median_seconds": round(statistics.median(walls), 3), "runs_seconds": [round(w, 3) for w in walls],
              "interpreter": REQUIRED_PY, "exact_match_truth": True, "pairs_matched": last["pairs_matched"],
              "loop_seconds_last_run": last["loop_seconds"]}
    (RESULTS / "baseline.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


def cmd_evaluate(args):
    meta, dev_seconds = load_meta(args.run_id)
    baseline_path = RESULTS / "baseline.json"
    if not baseline_path.exists():
        raise SystemExit("run `harness.py baseline` first")
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))["median_seconds"]
    src = pathlib.Path(args.scenario_path).resolve() if args.scenario_path else BENCH / "scenarios" / args.scenario
    if not (src / "run.sh").exists():
        raise SystemExit(f"{src} has no run.sh entry point")
    inputs = input_check(src)
    if not inputs["all_present"]:
        raise SystemExit(f"inputs or instructions differ from the common set: {inputs}")
    hits = contamination(src)
    if hits:
        raise SystemExit(f"operator material found in scenario: {hits}")

    run_dir = RESULTS / args.run_id
    (run_dir / "logs").mkdir(parents=True, exist_ok=True)
    workdir = pathlib.Path(tempfile.mkdtemp(prefix=f"bench-{args.run_id}-"))
    version = check_python(make_env(workdir, "probe", workdir), workdir)

    first = execute(src, "run1", workdir)
    second = execute(src, "run2", workdir)
    for label, res in (("run1", first), ("run2", second)):
        (run_dir / "logs" / f"{label}.stdout.log").write_text(res["stdout"], encoding="utf-8")
        (run_dir / "logs" / f"{label}.stderr.log").write_text(res["stderr"], encoding="utf-8")

    passed, total, test_report = run_tests(first["dst"], workdir)
    (run_dir / "logs" / "tests.log").write_text(test_report, encoding="utf-8")
    reproducible = (first["status"] == "ok" and second["status"] == "ok"
                    and bool(first["out_hashes"]) and first["out_hashes"] == second["out_hashes"])
    scores = score(first["dst"] / "out", first["dst"], first["seconds"], baseline, passed, total, reproducible)

    out_src = first["dst"] / "out"
    if out_src.exists():
        shutil.copytree(out_src, run_dir / "out", dirs_exist_ok=True)
    status = first["status"] if first["status"] != "ok" else ("ok" if reproducible else "not_reproducible")
    result = {
        "run_id": args.run_id, "scenario": args.scenario or "custom-path", "status": status,
        "meta": meta, "interpreter": version,
        "dev_seconds": dev_seconds, "runtime_seconds": first["seconds"],
        "runtime_seconds_second_run": second["seconds"], "baseline_seconds": baseline,
        "exit_codes": {"run1": first["exit"], "run2": second["exit"]},
        "dependency_violations": first["violations"] + second["violations"],
        "tests": {"passed": passed, "total": total}, "reproducible": reproducible,
        "out_sha256": first["out_hashes"], "interventions": meta["interventions"],
        "scores": scores, "total_score": scores["total"], "workdir": str(workdir),
    }
    (run_dir / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    index = RESULTS / "index.csv"
    new = not index.exists()
    with index.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=INDEX_COLUMNS)
        if new:
            writer.writeheader()
        writer.writerow({
            "run_id": args.run_id, "scenario": result["scenario"], "agent": meta["agent"],
            "session_id": meta["session_id"], "model": meta["model"], "effort": meta["effort"],
            "job_ids": ";".join(meta["job_ids"]), "dev_seconds": dev_seconds,
            "runtime_seconds": first["seconds"], "reproducible": reproducible,
            "tests_passed": passed, "tests_total": total, "interventions": meta["interventions"],
            "total_score": scores["total"], "status": status,
        })
    print(json.dumps({k: result[k] for k in ("run_id", "status", "dev_seconds", "runtime_seconds",
                                             "reproducible", "tests", "total_score")}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("baseline")
    ev = sub.add_parser("evaluate")
    ev.add_argument("--scenario", choices=["A", "B", "C", "D", "E"])
    ev.add_argument("--run-id", required=True)
    ev.add_argument("--scenario-path")
    args = parser.parse_args()
    if args.cmd == "evaluate" and not (args.scenario or args.scenario_path):
        parser.error("--scenario or --scenario-path is required")
    {"baseline": cmd_baseline, "evaluate": cmd_evaluate}[args.cmd](args)


if __name__ == "__main__":
    main()
