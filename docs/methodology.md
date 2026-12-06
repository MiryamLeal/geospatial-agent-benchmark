# Methodology

## Design
- **Task.** One controlled geospatial task on a synthetic dataset (100 polygons, 10,000 points; seed `20261205`), defined by
  [`spec/SPEC.md`](../spec/SPEC.md). Six of the polygons are invalid (3 self-intersecting, 2 unclosed, 1 with too few positions),
  10 are overlapping copies, and 800 points lie exactly on polygon vertices or edge midpoints.
- **Conditions** ([`spec/CONDITIONS.json`](../spec/CONDITIONS.json)): seven configurations, **one run each** — single agents
  (A Claude Haiku/low, B Claude Sonnet/medium, C Codex gpt-6-sol/low, F Claude Opus/medium) and coordinated pairs where a
  Claude coordinator delegates coding to Codex (D, E, G). The study is explicitly **exploratory**; isolation was partial. The coordinator agents of D, E and G also received **additional delegation and supervision instructions** beyond the common specification (the developer agent received the specification); single agents did not, so conditions are not matched in instructions.
- **Ground truth.** Computed with exact rational arithmetic (`benchmark/geo_reference.py`), independent of any participant. Areas use a
  spherical Lambert Azimuthal Equal Area projection centred on the dataset. The truth is **regenerable** from the generator and
  is not committed; `generate_dataset.py --check` proves that the regenerated fixtures equal the committed ones byte for byte.
- **Scoring.** 100-point rubric, six blocks ([rubric](rubric.md)). Timing is relative to a naive baseline timed on the same machine.
- **Harness** (`benchmark/harness.py`). For each solution: verifies inputs/instructions against the fixtures and spec; scans for
  reference material; runs `run.sh` twice in fresh copies with a scrubbed environment (`HOME` replaced, `PYTHONNOUSERSITE`,
  `PYTHONHASHSEED=0`, `TZ=UTC`); checks that outputs are byte-identical; runs the participant's unit tests; checks dependencies;
  scores. Dependency checking has two layers: a dynamic import guard (`benchmark/guard/`, loaded via `PYTHONPATH`) and static AST
  analysis of imports (partial evidence only).

## Criterion versions
- **v1** (kept in `results/original/v1/`): reproducibility required the dependency guard to load. `python3 -I` ignores `PYTHONPATH`, so
  run B was wrongly marked non-reproducible (score 95.0 instead of 100.0).
- **v2** (all published scores): reproducibility depends only on exit codes and byte-identical outputs; dependency evidence is labelled
  `dynamic_verified`, `static_only` or `failed`. **This correction was made after seeing results.** It changes only block F of run B;
  participant code and outputs were not modified (hashes identical between v1 and v2).

## Measured quantities and their provenance
| Quantity | Source | Reproducible by a third party? |
| --- | --- | --- |
| Scores, correctness, tests, reproducibility, dependency label | harness on archived solutions | **Yes** (`make verify`; output bytes exact on the original platform, numerically equivalent for `areas_ha.json` elsewhere — see [reproducing.md](reproducing.md)) |
| `run.sh` time and ratio to baseline | harness on the evaluator's machine | Qualitatively; absolute values are machine-specific |
| Development time | timestamps of agent sessions | No (agent runs are non-deterministic and use proprietary models) |
| Token counts | historical observations: usage records read from local agent session logs by a private tool (not released) — see [token-metrics.md](token-metrics.md) | **Not currently** — raw logs are not published; values are reported as recorded and independent verification is limited |
| Protocol deviations / incidents | operator's notes, preserved verbatim in `results/original/` | Not independently verifiable |

## Complementary evaluation
The sensitivity analysis on repaired polygons (L1-alt) is reported next to — never instead of — the official scores. See
[sensitivity-l1.md](sensitivity-l1.md).

## Anonymization of the published record
Session, thread, job and transcript identifiers and local paths were removed from the original result files (see
[`PROVENANCE.md`](../PROVENANCE.md)). Scores, timings, token counts, deviations, incidents and corrections are unchanged. Full agent outputs
are not published; their SHA-256 digests are (`out_sha256` in each `result.json`) and the outputs regenerate by running the archived solutions.
