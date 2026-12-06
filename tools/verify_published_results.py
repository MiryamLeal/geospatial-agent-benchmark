#!/usr/bin/env python3
"""Re-run the archived solutions A-G and compare with the published original results.

For every run in ``results/original/runs`` the solution is re-executed with the current harness (fresh copies,
sandboxed environment) and the comparison is reported **per file and per check**:

  Level 1 - exact:      SHA-256 of an output file equals the published ``out_sha256`` entry.
  Level 2 - numerical:  allowed ONLY for ``areas_ha.json`` (cross-platform floating-point differences in ``libm``);
                        keys must be identical and every area must agree with the archived reference
                        (``results/golden/areas``) within ``benchmark/area_equivalence.py`` tolerance (1e-9 relative).
                        Every other file must still be exact.

Also required, unchanged: reproducibility, unit-test counts, dependency label, and every score block except D
(timing; one step of tolerance because the baseline is re-measured on your machine) must equal the published ones.

Exit status 0 if everything is equivalent. ``--require-exact`` additionally fails if any file needed level 2
(use it on the platform of the original runs: Python 3.14.3 on macOS). Usage:

    python3 tools/verify_published_results.py [--only A,B] [--json report.json] [--require-exact]
"""
import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmark"))
import area_equivalence  # noqa: E402

PUBLISHED = ROOT / "results" / "original" / "runs"
GOLDEN = ROOT / "results" / "golden" / "areas"
AREAS = "areas_ha.json"


def run(cmd, env):
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=ROOT)
    if proc.returncode != 0:
        raise SystemExit(f"command failed: {' '.join(cmd)}\n{proc.stderr}")
    return proc.stdout


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def classify_outputs(run_id, published_hashes, new_hashes, new_out_dir, golden_dir=GOLDEN):
    """Per-file status: 'exact', 'numeric' (areas only, within tolerance) or a failure description."""
    files, details = {}, {}
    golden = golden_dir / f"{run_id}.areas_ha.json"
    for name in sorted(set(published_hashes) | set(new_hashes)):
        if name not in new_hashes:
            files[name] = "missing in re-run"
        elif name not in published_hashes:
            files[name] = "not in published record"
        elif new_hashes[name] == published_hashes[name]:
            files[name] = "exact"
        elif name == AREAS:
            if not golden.exists() or sha256(golden) != published_hashes[AREAS]:
                files[name] = "DIFFERENT (reference areas missing or not matching the published digest)"
                continue
            result = area_equivalence.compare_areas(json.loads(golden.read_text(encoding="utf-8")),
                                                    json.loads((pathlib.Path(new_out_dir) / AREAS).read_text(encoding="utf-8")))
            details[name] = {k: result[k] for k in ("n", "max_rel", "max_abs")} | {"problems": result["problems"][:5]}
            files[name] = "numeric" if result["ok"] else "DIFFERENT (areas outside tolerance)"
        else:
            files[name] = "DIFFERENT (sha256 differs; only areas_ha.json may differ numerically)"
    return files, details


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", help="comma-separated scenario letters")
    parser.add_argument("--json", help="write the comparison report here")
    parser.add_argument("--require-exact", action="store_true", help="fail unless every file is exact (same platform)")
    args = parser.parse_args(argv)
    only = set(args.only.split(",")) if args.only else None

    with tempfile.TemporaryDirectory(prefix="gab-verify-") as tmp:
        env = dict(os.environ, GAB_RESULTS=tmp)
        harness = [sys.executable, str(ROOT / "benchmark" / "harness.py")]
        run([sys.executable, str(ROOT / "benchmark" / "generate_dataset.py"), "--check"], env)
        run(harness + ["baseline"], env)
        report, ok, needed_numeric = [], True, False
        for run_dir in sorted(PUBLISHED.iterdir()):
            letter = run_dir.name[0]
            if only and letter not in only:
                continue
            old = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
            run(harness + ["evaluate", "--scenario", letter, "--run-id", run_dir.name,
                           "--meta", str(run_dir / "meta.json")], env)
            new_dir = pathlib.Path(tmp) / run_dir.name
            new = json.loads((new_dir / "result.json").read_text(encoding="utf-8"))
            files, details = classify_outputs(run_dir.name, old["out_sha256"], new["out_sha256"], new_dir / "out")
            checks = {
                "outputs": all(v in ("exact", "numeric") for v in files.values()),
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
            level = "numeric" if "numeric" in files.values() else "exact"
            run_ok = all(checks.values()) and (level == "exact" or not args.require_exact)
            ok &= run_ok
            needed_numeric |= level == "numeric"
            report.append({"run_id": run_dir.name, "level": level, "files": files, "details": details, "checks": checks,
                           "blocks": blocks, "published_total": old["total_score"], "rerun_total": new["total_score"]})
            status = "OK" if run_ok else "MISMATCH"
            print(f"{run_dir.name}: {status} [{level}] (total published {old['total_score']}, re-run {new['total_score']})")
            for name, state in files.items():
                if state != "exact":
                    extra = details.get(name)
                    note = f" max_rel={extra['max_rel']:.3e} max_abs={extra['max_abs']:.3e} n={extra['n']}" if extra else ""
                    print(f"    {name}: {state}{note}")
            for name, passed in checks.items():
                if not passed:
                    print(f"    check failed: {name}")
            for name, b in blocks.items():
                if not b["match"]:
                    print(f"    score block {name}: published {b['published']} vs re-run {b['rerun']}")
    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if not ok:
        print("NOT EQUIVALENT")
    elif needed_numeric:
        print("EQUIVALENT (numerical level for areas_ha.json; all other files byte-identical)")
    else:
        print("EQUIVALENT (exact: every output file byte-identical)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
