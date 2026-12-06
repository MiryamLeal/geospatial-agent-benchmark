#!/usr/bin/env python3
"""Regenerate ``results/golden/areas/<run-id>.areas_ha.json`` from the archived solutions.

These files are the reference values for the numerical level of ``verify_published_results.py``. Each file is
written only if its SHA-256 equals the digest published in ``results/original/runs/<run-id>/result.json``
(``out_sha256['areas_ha.json']``), so they are byte-identical to the original outputs; otherwise the script
stops (use the platform of the original runs: Python 3.14.3 on macOS).
"""
import hashlib
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmark"))
import sensitivity  # noqa: E402  (reuses its clean-environment runner)
import paths  # noqa: E402


def main():
    target = ROOT / "results" / "golden" / "areas"
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="gab-golden-") as tmp:
        for run_dir in sorted((paths.PUBLISHED / "runs").iterdir()):
            published = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))["out_sha256"]["areas_ha.json"]
            out = sensitivity.run_solution(run_dir.name[0], tmp)
            data = (out / "areas_ha.json").read_bytes()
            if hashlib.sha256(data).hexdigest() != published:
                raise SystemExit(f"{run_dir.name}: areas_ha.json differs from the published digest on this platform")
            (target / f"{run_dir.name}.areas_ha.json").write_bytes(data)
            print("wrote", run_dir.name)


if __name__ == "__main__":
    main()
