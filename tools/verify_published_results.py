#!/usr/bin/env python3
"""Re-run the archived solutions A-G and compare with the published original results.

For every run in ``results/original/runs`` this re-executes the solution with the current
harness (fresh copies, sandboxed environment) and checks:

  * SHA-256 of every output file equals the published ``out_sha256`` (byte-for-byte equivalence);
  * reproducibility, unit-test counts and the dependency label are unchanged;
  * every scoring block except D (timing) is identical, and block D is identical or within one
    step (timing depends on the machine; the baseline is re-measured locally).

Exit status 0 only if everything matches. Usage:

    python3 tools/verify_published_results.py [--only A,B] [--json report.json]
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
PUBLISHED = ROOT / "results" / "original" / "runs"


def run(cmd, env):
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=ROOT)
    if proc.returncode != 0:
        raise SystemExit(f"command failed: {' '.join(cmd)}\n{proc.stderr}")
    return proc.stdout


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", help="comma-separated scenario letters")
    parser.add_argument("--json", help="write the comparison report here")
    args = parser.parse_args(argv)
    only = set(args.only.split(",")) if args.only else None

    with tempfile.TemporaryDirectory(prefix="gab-verify-") as tmp:
        env = dict(os.environ, GAB_RESULTS=tmp)
        harness = [sys.executable, str(ROOT / "benchmark" / "harness.py")]
        run([sys.executable, str(ROOT / "benchmark" / "generate_dataset.py"), "--check"], env)
        run(harness + ["baseline"], env)
        report, ok = [], True
        for run_dir in sorted(PUBLISHED.iterdir()):
            letter = run_dir.name[0]
            if only and letter not in only:
                continue
            old = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
            run(harness + ["evaluate", "--scenario", letter, "--run-id", run_dir.name,
                           "--meta", str(run_dir / "meta.json")], env)
            new = json.loads((pathlib.Path(tmp) / run_dir.name / "result.json").read_text(encoding="utf-8"))
            checks = {
                "out_sha256_identical": new["out_sha256"] == old["out_sha256"],
                "reproducible": new["reproducible"] == old["reproducible"],
                "tests": new["tests"] == old["tests"],
                "dependencies_label": new["dependencies"]["label"] == old["dependencies"]["label"],
            }
            blocks = {}
            for name, value in old["scores"].items():
                if name == "total":
                    continue
                a, b = value["score"], new["scores"][name]["score"]
                tolerance = 5.0 if name.startswith("D_") else 0.0
                blocks[name] = {"published": a, "rerun": b, "match": abs(a - b) <= tolerance + 1e-9}
            checks["score_blocks"] = all(v["match"] for v in blocks.values())
            entry = {"run_id": run_dir.name, "checks": checks, "blocks": blocks,
                     "published_total": old["total_score"], "rerun_total": new["total_score"]}
            report.append(entry)
            ok &= all(checks.values())
            print(f"{run_dir.name}: {'OK' if all(checks.values()) else 'MISMATCH'} "
                  f"(total published {old['total_score']}, re-run {new['total_score']})")
    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("EQUIVALENT" if ok else "NOT EQUIVALENT")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
