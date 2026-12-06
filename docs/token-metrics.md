# Token metrics: historical observations with limited independent verification

Token figures in this repository (`results/tokens.csv`, `docs/results-tables.md`, `figures/output_tokens.svg`, the token sections of `results/original/`) are **historical observations**
recorded during the original runs. They are reported as recorded and **cannot currently be re-derived by a third party**.

## How they were obtained
- A private local tool (`usage-recorder` in the historical documents; not released) read the usage records that the agent clients write to local session logs and aggregated them per run and per role
  (coordinator, forwarding subagent, developer). Claude usage is deduplicated per message id; Codex usage uses the last cumulative snapshot per thread.
- For several runs the author cross-checked the aggregate against the corresponding session log by an independent deduplication (documented in `results/original/COMPARISON_ABCDEFG.md`, §6 and "Limitaciones"; e.g. F and G).
- Delegation links between a coordinator and its Codex developer (D, E, G) were established manually by thread identifier and exact token totals; the Codex job record of G could not be recovered.

## Why verification is limited
1. The raw session logs contain prompts, code and local identifiers and **are not published** (privacy); only aggregated counts are.
2. The identifiers needed to match a count to a session were removed in the anonymization.
3. Agent sessions are non-deterministic and the services are proprietary: re-running does not reproduce the counts.

## What the numbers mean — and do not
- They are **API-level usage** (uncached input, cache read, cache write, output, reasoning-within-output). They are **not** cost, price or subscription-quota consumption.
- Codex does not report cache writes (`unavailable`), and Claude does not report reasoning separately, so totals across the two families are **not exactly comparable**.
- Output tokens are the least ambiguous quantity and are the one used in the comparisons; cache-read figures depend on client behaviour as much as on the model.
- Treat them as descriptive context for a single run per configuration, not as efficiency rankings.

## What you can do
Run your own experiments with your own usage logging and publish the aggregates together with your method; the harness deliberately does not collect tokens, so scores never depend on them.
