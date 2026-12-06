# Reproducing the evaluation

**Requirements:** Python **3.14.3** (official runs; set `GAB_REQUIRED_PYTHON="Python 3.14"` to accept other 3.14.x), `bash`, no third-party packages, no network, no credentials.

```sh
git clone https://github.com/MiryamLeal/geospatial-agent-benchmark.git && cd geospatial-agent-benchmark
make data      # regenerates the reference truth; fails unless fixtures are byte-identical to data/fixtures
make test      # unit tests: reference geometry, scorer, harness, sensitivity, privacy audit
make verify    # re-runs archived solutions A-G and compares with the published results
make report    # rebuilds tables and figures
```

## What `make verify` checks
For each run in `results/original/runs/`: output SHA-256 digests identical to `out_sha256`; same reproducibility, test counts and
dependency label; identical scores in every block except D (timing; tolerance of one step because the baseline is re-measured on your machine).
The published totals (94.90, 100.00, 94.77, 95.00, 99.74, 100.00, 100.00) must be reproduced exactly. Add `--only A,B` to restrict.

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
