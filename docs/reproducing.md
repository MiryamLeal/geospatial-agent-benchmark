# Reproducing the evaluation

**Requirements:** Python **3.14.3** (official runs; set `GAB_REQUIRED_PYTHON="Python 3.14"` to accept other 3.14.x), `bash`, no third-party packages, no network, no credentials.

```sh
git clone https://github.com/MiryamLeal/geospatial-agent-benchmark.git && cd geospatial-agent-benchmark
make data      # regenerates the reference truth; fails unless fixtures are byte-identical to data/fixtures
make test      # unit tests: reference geometry, scorer, harness, sensitivity, privacy audit
make verify    # re-runs archived solutions A-G and compares with the published results
make report    # rebuilds tables and figures
```

## Two verification levels (cross-platform)
`make verify` reports every output file as **exact** (SHA-256 equal to the published digest) or, for `areas_ha.json` only, **numeric**:

| Level | What must hold | When you get it |
|---|---|---|
| 1 — exact | every output file is byte-identical to the original | same platform and Python as the original runs (macOS, Python 3.14.3) |
| 2 — numerical, areas only | all files **except** `areas_ha.json` are byte-identical (assignments, reports, GeoJSON, scores…); `areas_ha.json` has exactly the same polygon ids and every area agrees with the archived reference (`results/golden/areas/`) within a relative tolerance of **1e-9** | other operating systems |

Why: solutions C, D, E and G write full-precision floats computed with `math.sin/cos/sqrt`; the C math library differs in the last digits between operating systems (observed: macOS vs Linux CI), so the hash of `areas_ha.json` changes while every score stays identical. Solutions A, B and F round areas to 6 decimals and are exact on both.

Tolerance (`benchmark/area_equivalence.py`): relative `1e-9`, i.e. more than three orders of magnitude above the platform noise actually measured (macOS vs the GitHub Actions Linux runner: maximum relative difference **5.1e-13** over the 94 areas of C, D, E and G) and **six orders of magnitude below the rubric's 0.5 % tolerance**, so it can only absorb platform noise. For example, using Earth radius 6371000 m instead of 6371008.7714 m changes areas by 2.7e-6 and is rejected, as are a 4e-3 error (which the rubric would accept), swapped, missing or extra polygons, and non-finite values. Where a solution rounds to 6 decimals, one unit of the last digit is also accepted, but only when both numbers have at most 6 decimals. Use `--require-exact` on the original platform to demand level 1.

## What `make verify` checks
For each run in `results/original/runs/`: output SHA-256 digests identical to `out_sha256`; same reproducibility, test counts and
dependency label; identical scores in every block except D (timing; tolerance of one step because the baseline is re-measured on your machine).
Per file and per check, the output names what differs. The published totals (94.90, 100.00, 94.77, 95.00, 99.74, 100.00, 100.00) must be reproduced exactly. Add `--only A,B` to restrict.

## What is and is not reproducible
- **Reproducible:** dataset, truth, scorer, harness behaviour, scores of the archived solutions, tables, figures, the L1-alt analysis.
- **Not reproducible:** the agent development sessions themselves (non-deterministic, proprietary services, versions change), development times, and token counts (private session logs).

## Configuration
All paths derive from the repository root; override with `GAB_ROOT`, `GAB_FIXTURES`, `GAB_TRUTH`, `GAB_RESULTS`, `GAB_SPEC` (see `benchmark/paths.py`). New runs are written to
`results/local/` (git-ignored). The truth is written to `build/truth.json` (git-ignored). Nothing depends on a user name or home directory.

## Running a single solution by hand
```sh
python3 benchmark/harness.py baseline
python3 benchmark/harness.py evaluate --scenario B --run-id my-check \
        --meta results/original/runs/B-sonnet-medium-01/meta.json
```
`evaluate` runs participant code (`run.sh`). The harness scrubs the environment but is **not a sandbox**; see [`SECURITY.md`](../SECURITY.md).
