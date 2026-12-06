# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/). Scoring criterion versions are tracked separately from release versions.

## [0.1.0] — 2026-12-06 (https://github.com/MiryamLeal/geospatial-agent-benchmark/releases/tag/v0.1.0)

### Added
- Public release v0.1.0: provenance and rights declaration confirmed by the author (see `PROVENANCE.md`); repository made public.
- English documentation (README, methodology, rubric, limitations, results, reproduction, new-experiments, sensitivity analysis) and Spanish versions.
- `benchmark/sensitivity.py`: complementary **L1-alt** evaluation of repaired polygons (official scores unchanged).
- `tools/verify_published_results.py` (re-runs A–G and compares with the published record), `tools/build_report.py` (tables, CSV, SVG figures), `tools/audit_repo.py` (privacy/secret audit).
- `benchmark/prepare_scenarios.py` (fresh workspace for a new run), `--seed/--out-dir` in the generator for private datasets, `results/meta.template.json`.
- CITATION.cff, CONTRIBUTING.md, SECURITY.md, PROVENANCE.md, CI workflow (hardened: pinned action SHAs, read-only token), Makefile.
- Licenses: MIT (code), CC BY 4.0 (data, results, docs).

### Fixed — cross-platform reproducibility verification
- `tools/verify_published_results.py` now reports every output file and check (exact / numeric / different) and can fail with `--require-exact`.
- Two levels: exact SHA-256 equivalence, and numerical equivalence **only for `areas_ha.json`** (relative tolerance 1e-9, `benchmark/area_equivalence.py`), with all other files, assignments and scores still exact.
- Added `results/golden/areas/` (archived areas, digests equal to the published ones) and `tools/make_golden_areas.py`.
- Confirmed by GitHub Actions (Linux, Python 3.14.10): only `areas_ha.json` of C, D, E and G differs from the macOS digests, with maximum relative difference 5.1e-13; every other file, assignment and score is identical.
- Cause (CI on Linux vs macOS runs): libm differences in the last digits of areas written unrounded by C, D, E and G. Scores were unaffected. Historical results, hashes and the seven solutions are unchanged.

### Added (final adjustments)
- `docs/token-metrics.md` (+ES): token counts documented as historical observations with limited independent verification.
- English "Note for English readers" header and glossary on every historical Spanish document in `results/original/`.
- `.gitignore` hardened (bytecode, temporaries, credentials/keys, local databases and agent session data, regenerable results) and covered by a test; `make clean`, `make audit-strict`.
- ChatGPT's participation (experimental design, evaluation criteria, comparative analysis, methodological review, publication planning) recorded in `PROVENANCE.md`.

### Changed (final adjustments)
- Local tool and workspace names in historical records generalized (`agent-metrics` → `usage-recorder`, `Personal-*` → `PROFILE-*`) with a glossary; redaction placeholders use square brackets so they render in Markdown.
- Figure palette changed to contrast-compliant hues (orange `#e05a1a`, teal `#008a73`; all validator checks pass, including ≥ 3:1 contrast on white).

### Changed
- All paths are derived from the repository root and overridable through `GAB_*` environment variables (previously fixed to the author's home directory).
- Reference truth is **regenerated** (`build/truth.json`) instead of committed; regenerated truth and fixtures are byte-identical to the originals.
- `meta.json` no longer requires `session_id`/`job_ids`; result records no longer store the temporary work directory; `index.csv` has no session columns.
- The harness stages a copy of the solution and adds the common `input/` and `INSTRUCTIONS.md` itself; archived solutions no longer carry duplicated input or generated `out/`.
- Python version check is a prefix match on `GAB_REQUIRED_PYTHON` (default `Python 3.14.3`).

### Removed / anonymized
- Agent session, thread, job, task and subagent identifiers; local transcript paths; temporary-directory paths; usage-database ids (records otherwise unchanged).
- Bytecode caches, duplicated per-scenario inputs and generated outputs (digests retained).

### Preserved
- Original scores, logs, protocol deviations (including the unplanned forwarding subagent), incident I1, corrections C-D1/C-D2, limitations L1–L3, the v1 harness and v1 results.

### Verified
- `make verify`: all 7 runs reproduce published output digests, tests, reproducibility, dependency labels and totals.
