# The Token Games: A Geospatial AI Agent Benchmark

> *Repository: `geospatial-agent-benchmark`* · [Español](README.es.md) · Code: MIT · Data, results, spec, docs: CC BY 4.0

An **exploratory benchmark** that compares AI coding-agent configurations — single agents and coordinator → developer pairs — on one
controlled geospatial engineering task: validate polygons, assign 10,000 points to polygons with **exact boundary semantics**, compute equal-area
surfaces, export GeoJSON, write tests, and be byte-reproducible. Two kinds of reproducibility must be distinguished:
- **Reproducible here — the evaluation of the archived solutions:** the data, the ground truth, the scorer and the harness are in this repository (Python standard library only); anyone can regenerate them and re-score solutions A–G to the published scores (`make verify`). Output files are byte-identical on the original platform; on other platforms only `areas_ha.json` may differ in its last digits and is checked with a strict numerical tolerance ([details](docs/reproducing.md)).
- **Not reproducible — the original agent sessions:** the development runs depend on proprietary, non-deterministic services and model versions that change; the sessions, their durations and their token counts cannot be re-created or independently verified from this repository.

![Total scores](figures/scores.svg)

**Headline observations (one run per configuration — not rankings):** three of seven configurations reached 100.00 / 100 (Claude Sonnet and Opus single agents, and an Opus-coordinated
pair); the others lost points to specific pitfalls — repaired-polygon semantics, missed boundary points, too few tests. In the coordinated runs (D, E, G) the coordinator and forwarding steps measured 25–39 s and 4.2–4.4 k output tokens; because those runs also differ from the single-agent runs in model, effort and instructions, **no effect is attributed to coordination.** With one run each and a saturated rubric, **no difference here is statistically interpretable.**
Read [docs/results.md](docs/results.md) and [docs/limitations.md](docs/limitations.md) before quoting any number.

## Quick start
```sh
python3 --version          # official runs: Python 3.14.3 (GAB_REQUIRED_PYTHON="Python 3.14" relaxes the check)
make data                  # truth is regenerated; fixtures must match byte-for-byte
make test                  # 40+ unit tests
make verify                # re-run archived solutions A-G; must reproduce the published scores exactly
```

## What is in the box
| Path | Contents |
|---|---|
| `spec/` | `SPEC.md` — the only instruction each agent received (Spanish, byte-exact); `CONDITIONS.json` — registered configurations |
| `data/fixtures/` | Synthetic dataset: 100 polygons (6 invalid, 10 overlap copies), 10,000 points (800 on boundaries); seed `20261205` |
| `benchmark/` | Generator, exact reference geometry, scorer, harness, import guard, naive baseline, sensitivity analysis |
| `solutions/agents/A–G` | The code each configuration produced, archived unmodified |
| `results/original/` | Published original record: scores, logs, comparisons, incidents, corrections (anonymized; Spanish) |
| `results/sensitivity/` | Complementary L1-alt analysis (does not alter official scores) |
| `results/summary.csv`, `results/tokens.csv` | Tidy tables |
| `docs/` | Methodology, rubric, limitations, results, [token metrics](docs/token-metrics.md), reproduction, new experiments (EN; ES in `docs/es/`) |
| `tools/` | Report builder, published-results verifier, privacy audit |

The ground truth (`build/truth.json`) is **not committed**: it is regenerated deterministically from the seed. See [docs/methodology.md](docs/methodology.md).

## Configurations evaluated
| | Setup |
|---|---|
| A | Claude Haiku 5.5, low effort |
| B | Claude Sonnet 5.5, medium |
| C | Codex gpt-6-sol, low |
| D | Claude Haiku/low coordinator → Codex gpt-6-sol/low developer |
| E | Claude Haiku/low coordinator → Codex gpt-6.2-sol/medium developer |
| F | Claude Opus 5.5, medium |
| G | Claude Opus/medium coordinator → Codex gpt-6.2-sol/medium developer |

In D, E and G an *unplanned* forwarding subagent (Claude Sonnet/medium) was involved; this protocol deviation is documented, not hidden.

## Important differences between configurations
The coordinator agents in D, E and G received **additional delegation and supervision instructions** beyond the common specification; single agents did not. Together with the differences in model and effort and the unplanned forwarding subagent, the configurations are not matched, so differences between single and coordinated runs are descriptive only.

## Run your own experiment
See [docs/new-experiments.md](docs/new-experiments.md) (private seeds, isolated workspaces, harness evaluation) and [CONTRIBUTING.md](CONTRIBUTING.md).

## Honest scope
One task, synthetic data, one run per configuration, exploratory protocol with partial isolation, evaluator = benchmark author, tokens ≠ cost. Token counts
are historical observations from a private local tool whose raw logs are not published, so their independent verification is limited ([docs/token-metrics.md](docs/token-metrics.md)). The benchmark and its tooling were themselves built with AI assistance
(ChatGPT, Claude, Codex) — see [PROVENANCE.md](PROVENANCE.md).

## Non-affiliation
This is an independent, personal project. It is **not affiliated with, endorsed by, sponsored by or otherwise connected to OpenAI or Anthropic**. ChatGPT, Codex and OpenAI are trademarks of OpenAI; Claude, Claude Code and Anthropic are trademarks of Anthropic.
Product and model names appear only to identify the tools that were used or evaluated, as recorded at the time of the runs.

## Cite
See [CITATION.cff](CITATION.cff). Planned repository: https://github.com/MiryamLeal/geospatial-agent-benchmark (initial version v0.1.0). Licenses: [LICENSE](LICENSE) (MIT: code, tests, tooling, solutions) and [LICENSE-DATA.md](LICENSE-DATA.md) (CC BY 4.0: data, results, figures, spec and documentation; it assigns every top-level path to one license).
