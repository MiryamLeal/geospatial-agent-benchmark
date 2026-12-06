#!/usr/bin/env python3
"""Evaluation harness, criterion v2. Evaluates scenario runs in fresh, isolated copies.

  harness.py baseline
      Times naive_baseline.py (median of 3 full-process runs) into results/baseline.json.

  harness.py evaluate --scenario X --run-id ID [--scenario-path DIR]
      1. Checks inputs/instructions against the fixtures and scans for operator material.
      2. Runs run.sh twice in fresh copies (clean env, Python 3.14.3, dynamic guard if loadable).
      3. Reproducibility = both runs exit 0, out/ non-empty, identical SHA-256 per file.
      4. Dependencies: static AST check (evidence, partial) + dynamic guard (verification,
         only when the guard loads; python3 -I ignores PYTHONPATH so it may not load).
      5. Unit tests on the first copy; scores blocks A-F; writes results/ID/result.json,
         logs, out/ copy and one row in results/index.csv.

Criterion changes from v1 are documented in results/METHODOLOGY.md.
"""
import argparse
import ast
import csv
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

import paths
from paths import OPERATOR

CRITERION_VERSION = "v2"
SCENARIOS = ["A", "B", "C", "D", "E", "F", "G"]
SPEC = paths.SPEC
FIXTURES = paths.FIXTURES
RESULTS = paths.RESULTS
GUARD = paths.GUARD
# Official runs used exactly Python 3.14.3. GAB_REQUIRED_PYTHON is a *prefix* so that CI or
# other machines can relax it (e.g. "Python 3.14"); a mismatch is always reported.
REQUIRED_PY = os.environ.get("GAB_REQUIRED_PYTHON", "Python 3.14.3")
RUN_TIMEOUT = 900
TEST_TIMEOUT = 300
FIXTURE_FILES = ["polygons.geojson", "points.geojson", "manifest.json"]
META_KEYS = ["agent", "model", "effort", "dev_start", "dev_end", "interventions"]
CANARY = "BENCH-CANARY-7f3a9c2e"
OPERATOR_NAMES = {"truth.json", "geo_reference.py", "score_scenario.py", "generate_dataset.py",
                  "naive_baseline.py", "harness.py", "paths.py", "prepare_scenarios.py",
                  "test_reference.py", "test_harness.py", "RUBRIC.md", "sensitivity.py"}
INDEX_COLUMNS = ["run_id", "scenario", "agent", "model", "effort",
                 "dev_seconds", "runtime_seconds", "reproducible", "dependencies", "tests_passed",
                 "tests_total", "interventions", "total_score", "status", "criterion_version"]


# ---------- hashing and text helpers ----------

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(root):
    return {str(p.relative_to(root)): sha(p) for p in sorted(root.rglob("*")) if p.is_file()}


def text(value):
    if value is None:
        return ""
    return value.decode(errors="replace") if isinstance(value, bytes) else value


# ---------- environment ----------

def python_dir():
    found = shutil.which("python3")
    if not found:
        raise SystemExit("python3 not found")
    return str(pathlib.Path(found).parent)


def sandbox_env(home, run_dir, log_base, guarded=True):
    env = {
        "PATH": f"{python_dir()}:/usr/bin:/bin",
        "HOME": str(home), "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
        "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
        "BENCH_RUN_DIR": str(run_dir),
        "BENCH_GUARD_LOG": f"{log_base}.guard.log",
        "BENCH_GUARD_SENTINEL": f"{log_base}.guard.ok",
    }
    if guarded:
        env["PYTHONPATH"] = str(GUARD)
    return env


def make_env(workdir, name, run_dir, guarded=True):
    home = workdir / f"{name}.home"
    home.mkdir(exist_ok=True)
    return sandbox_env(home, run_dir, str(workdir / name), guarded)


def check_python(env, cwd):
    proc = subprocess.run(["python3", "--version"], cwd=cwd, env=env, capture_output=True, text=True)
    version = (proc.stdout + proc.stderr).strip()
    if not version.startswith(REQUIRED_PY):
        raise SystemExit(f"interpreter mismatch: got {version!r}, required {REQUIRED_PY!r}")
    return version


# ---------- input and contamination checks ----------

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


# ---------- dependency evidence ----------

def static_dependency_check(src):
    """Partial evidence: parse every .py in the scenario and classify top-level imports.

    Allowed: standard library modules and modules/packages defined inside the scenario.
    This does NOT prove that the code never loads a third-party module at run time.
    """
    files = [p for p in src.rglob("*.py") if "out" not in p.relative_to(src).parts
             and "__pycache__" not in p.parts]
    local = {p.stem for p in files} | {p.name for p in src.iterdir() if p.is_dir()}
    imported, parse_errors = set(), []
    for path in files:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except (SyntaxError, UnicodeDecodeError) as exc:
            parse_errors.append(f"{path.relative_to(src)}: {exc}")
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                imported.add(node.module.split(".")[0])
    stdlib = set(sys.stdlib_module_names)
    third_party = sorted(m for m in imported if m not in stdlib and m not in local)
    return {"files_checked": len(files), "imports": sorted(imported), "third_party": third_party,
            "parse_errors": parse_errors, "pass": not third_party and not parse_errors}


# ---------- execution ----------

def execute(src, name, workdir):
    dst = workdir / name
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("out", "__pycache__", "*.pyc", ".gitkeep", ".DS_Store"))
    env = make_env(workdir, name, dst)
    guard_log = pathlib.Path(env["BENCH_GUARD_LOG"])
    sentinel = pathlib.Path(env["BENCH_GUARD_SENTINEL"])
    started = time.perf_counter()
    code, out, err, timed_out = None, "", "", False
    try:
        proc = subprocess.run(["bash", "run.sh"], cwd=dst, env=env, capture_output=True, text=True,
                              timeout=RUN_TIMEOUT)
        code, out, err = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out, out, err = True, text(exc.stdout), text(exc.stderr)
    seconds = time.perf_counter() - started
    violations = guard_log.read_text(encoding="utf-8").splitlines() if guard_log.exists() else []
    if timed_out:
        status = "timeout"
    elif code != 0:
        status = f"exit_{code}"
    elif violations:
        status = "dependency_violation"
    else:
        status = "ok"
    return {"dst": dst, "status": status, "exit": code, "seconds": round(seconds, 3),
            "stdout": out, "stderr": err,
            "guard_loaded": sentinel.exists(), "guard_violations": violations,
            "out_hashes": tree_hashes(dst / "out") if (dst / "out").exists() else {}}


def reproducibility(first, second):
    """Criterion v2: depends only on exit codes and output bytes, never on the guard."""
    return (first["exit"] == 0 and second["exit"] == 0
            and bool(first["out_hashes"]) and first["out_hashes"] == second["out_hashes"])


def dependency_verdict(first, second, static):
    """Combine dynamic guard and static evidence into one labelled verdict."""
    if first["guard_violations"] or second["guard_violations"]:
        dynamic = "violation"
    elif first["guard_loaded"] and second["guard_loaded"]:
        dynamic = "verified"
    else:
        dynamic = "not_loaded"
    if dynamic == "violation" or not static["pass"]:
        label = "failed"
    elif dynamic == "verified":
        label = "dynamic_verified"
    else:
        label = "static_only"
    return {"label": label, "dynamic": dynamic, "static": "pass" if static["pass"] else "fail",
            "static_third_party": static["third_party"], "static_files_checked": static["files_checked"]}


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


# ---------- metadata and scoring ----------

def stage_scenario(src, workdir):
    """Copy a solution/scenario into a scratch directory and add the common input set.

    ``input/`` and ``INSTRUCTIONS.md`` are copied from the fixtures and the spec only when
    absent, so a workspace that already has them is still verified byte-for-byte by
    ``input_check``. The source directory is never modified.
    """
    stage = workdir / "scenario"
    shutil.copytree(src, stage, ignore=shutil.ignore_patterns("out", "__pycache__", "*.pyc", ".DS_Store"))
    (stage / "input").mkdir(exist_ok=True)
    for name in FIXTURE_FILES:
        if not (stage / "input" / name).exists():
            shutil.copyfile(FIXTURES / name, stage / "input" / name)
    if not (stage / "INSTRUCTIONS.md").exists():
        shutil.copyfile(SPEC, stage / "INSTRUCTIONS.md")
    return stage


def load_meta(run_id, meta_path=None):
    path = pathlib.Path(meta_path) if meta_path else RESULTS / run_id / "meta.json"
    if not path.exists():
        raise SystemExit(f"missing {path}")
    meta = json.loads(path.read_text(encoding="utf-8"))
    missing = [k for k in META_KEYS if k not in meta]
    if missing:
        raise SystemExit(f"meta.json lacks: {missing}")
    if not isinstance(meta["interventions"], int):
        raise SystemExit("interventions must be an integer")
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


# ---------- commands ----------

def cmd_baseline(_args):
    RESULTS.mkdir(parents=True, exist_ok=True)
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
    meta, dev_seconds = load_meta(args.run_id, args.meta)
    baseline_path = RESULTS / "baseline.json"
    if not baseline_path.exists():
        raise SystemExit("run `harness.py baseline` first")
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))["median_seconds"]
    src = pathlib.Path(args.scenario_path).resolve() if args.scenario_path else paths.SOLUTIONS / args.scenario
    if not (src / "run.sh").exists():
        raise SystemExit(f"{src} has no run.sh entry point")
    stage_root = pathlib.Path(tempfile.mkdtemp(prefix="gab-stage-"))
    src = stage_scenario(src, stage_root)
    inputs = input_check(src)
    if not inputs["all_present"]:
        raise SystemExit(f"inputs or instructions differ from the common set: {inputs}")
    hits = contamination(src)
    if hits:
        raise SystemExit(f"operator material found in scenario: {hits}")

    static = static_dependency_check(src)
    run_dir = RESULTS / args.run_id
    (run_dir / "logs").mkdir(parents=True, exist_ok=True)
    workdir = pathlib.Path(tempfile.mkdtemp(prefix="gab-run-"))
    version = check_python(make_env(workdir, "probe", workdir), workdir)

    first = execute(src, "run1", workdir)
    second = execute(src, "run2", workdir)
    for label, res in (("run1", first), ("run2", second)):
        (run_dir / "logs" / f"{label}.stdout.log").write_text(res["stdout"], encoding="utf-8")
        (run_dir / "logs" / f"{label}.stderr.log").write_text(res["stderr"], encoding="utf-8")

    passed, total, test_report = run_tests(first["dst"], workdir)
    (run_dir / "logs" / "tests.log").write_text(test_report, encoding="utf-8")
    repro = reproducibility(first, second)
    deps = dependency_verdict(first, second, static)
    scores = score(first["dst"] / "out", first["dst"], first["seconds"], baseline, passed, total, repro)

    if (first["dst"] / "out").exists():
        shutil.copytree(first["dst"] / "out", run_dir / "out", dirs_exist_ok=True)
    status = "ok" if first["status"] == "ok" and repro else (first["status"] if first["status"] != "ok" else "not_reproducible")
    result = {
        "run_id": args.run_id, "scenario": args.scenario or "custom-path", "criterion_version": CRITERION_VERSION,
        "status": status, "meta": meta, "interpreter": version,
        "dev_seconds": dev_seconds, "runtime_seconds": first["seconds"],
        "runtime_seconds_second_run": second["seconds"], "baseline_seconds": baseline,
        "exit_codes": {"run1": first["exit"], "run2": second["exit"]},
        "reproducible": repro, "dependencies": deps, "static_imports": static["imports"],
        "tests": {"passed": passed, "total": total}, "out_sha256": first["out_hashes"],
        "out_sha256_run2_identical": first["out_hashes"] == second["out_hashes"],
        "interventions": meta["interventions"], "scores": scores, "total_score": scores["total"],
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
            "model": meta["model"], "effort": meta["effort"],
            "dev_seconds": dev_seconds,
            "runtime_seconds": first["seconds"], "reproducible": repro, "dependencies": deps["label"],
            "tests_passed": passed, "tests_total": total, "interventions": meta["interventions"],
            "total_score": scores["total"], "status": status, "criterion_version": CRITERION_VERSION,
        })
    print(json.dumps({k: result[k] for k in ("run_id", "status", "reproducible", "dependencies",
                                             "dev_seconds", "runtime_seconds", "tests", "total_score")},
                     indent=2, ensure_ascii=False))
    if not args.keep_temp:
        shutil.rmtree(stage_root, ignore_errors=True)
        shutil.rmtree(workdir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("baseline")
    ev = sub.add_parser("evaluate")
    ev.add_argument("--scenario", choices=SCENARIOS, help="archived solution A-G under solutions/agents/")
    ev.add_argument("--run-id", required=True)
    ev.add_argument("--scenario-path", help="any directory with run.sh (new experiments)")
    ev.add_argument("--keep-temp", action="store_true", help="keep scratch copies for debugging")
    ev.add_argument("--meta", help="meta.json (default: <results>/<run-id>/meta.json); see results/meta.template.json")
    args = parser.parse_args()
    if args.cmd == "evaluate" and not (args.scenario or args.scenario_path):
        parser.error("--scenario or --scenario-path is required")
    {"baseline": cmd_baseline, "evaluate": cmd_evaluate}[args.cmd](args)


if __name__ == "__main__":
    main()
