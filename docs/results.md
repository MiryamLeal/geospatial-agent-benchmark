# Results

Seven configurations, **one run each**, scored with criterion v2 (see [methodology](methodology.md)). Full tables:
[`results-tables.md`](results-tables.md) (generated) · [`results/summary.csv`](../results/summary.csv) · raw records in
[`results/original/`](../results/original/). Complementary L1-alt analysis: [sensitivity-l1.md](sensitivity-l1.md).

Colour in the figures encodes the configuration *class* (single Claude, single Codex, coordinated); the letter on each row identifies the configuration.

![Total scores](../figures/scores.svg)

## 1. Observations (measured; scope: this task, this dataset, one run each)

| Configuration | Official total | Wrong points / 10,000 | Dev time (s) | Tests |
|---|---:|---:|---:|---:|
| A — Claude Haiku 5.5 / low | 94.90 | 12 | 112.8 | 22 |
| B — Claude Sonnet 5.5 / medium | **100.00** | 0 | **51.7** | 12 |
| C — Codex gpt-6-sol / low | 94.77 | 92 | 69.4 | 4 |
| D — Haiku/low → gpt-6-sol/low | 95.00 | 0 | 92.4 | 4 |
| E — Haiku/low → gpt-6.2-sol/medium | 99.74 | 105 | 131.3 | 5 |
| F — Claude Opus 5.5 / medium | **100.00** | 0 | 263.3 | 25 |
| G — Opus/medium → gpt-6.2-sol/medium | **100.00** | 0 | 156.9 | 5 |

- All seven runs are reproducible (byte-identical outputs in two fresh runs), pass their own tests, compute all 94 valid-polygon areas within 0.5 % of the reference, and run in 0.066–0.188 × the naive baseline's time.
- **Accuracy errors have two distinct causes.** A's 12 wrong points come only from two *repaired* polygons it used (spec ambiguity L1). C's 92 and E's 105 wrong points are all boundary points where a polygon containing the point on its edge/vertex was missed.
- **Coordinator and forwarder portion (measured, not a causal estimate):** 25.2 s (D), 26.0 s (E) and 39.4 s (G) of the total development time; coordinator + forwarder output tokens were 4,207 (D), 4,371 (E) and 4,449 (G), against 3,385, 4,844 and 5,307 developer output tokens. Single-agent runs have no such split, and the configurations differ in model, effort and instructions, so these figures are descriptive only.
- **Output tokens** (historical API-usage observations; see [token-metrics.md](token-metrics.md)): A 24,621 · B 8,539 · C 3,511 · D 7,592 · E 9,215 · F 23,389 · G 9,756.
- Under the complementary L1-alt criterion only A changes (94.90 → 100.00).

![Development time](../figures/dev_time.svg)
![Output tokens](../figures/output_tokens.svg)
![Assignment errors](../figures/assignment_errors.svg)

## Token metrics
Token counts are **historical observations** from a private local usage recorder whose raw logs are not published. They are API usage, not cost or subscription quota, and their independent verification is limited;
Codex and Claude totals are not exactly comparable. Details: [token-metrics.md](token-metrics.md). Scores do not depend on tokens.

## Instructions given to coordinators
The developer agent (Codex) received the common specification. The **coordinator agents in D, E and G were given additional instructions on delegation and supervision** that single agents did not receive. Single and coordinated configurations are therefore not matched in instructions, and this is an uncontrolled difference in addition to model, effort and the unplanned forwarding subagent.

## 2. Interpretations (hypotheses suggested by the observations, not tested)
- On this exact-boundary task, the two Claude single-agent runs at medium effort (B, F) and one coordinated run (G) met the full rubric; the runs that lost points did so on
  *specific, identifiable* pitfalls (repair semantics, closed-boundary membership, few tests) rather than on general inability.
- In this task the coordinated runs scored 95.00 (D), 99.74 (E) and 100.00 (G), alongside single-agent scores of 94.77–100.00. The design cannot say whether coordination helps or hurts: coordinated configurations differ from single-agent ones in more than coordination (see "Instructions" below), and no repetitions exist.
- The forwarding subagent's unplanned Sonnet model and the extra coordinator instructions make D, E and G a bundle of factors; no time or token difference is attributed to coordination.

## 3. Conclusions this study does **not** support
- Any ranking among B, F and G, or between A, C, D (differences of ≤ 0.3 points, single runs).
- Statements about model quality in general, other geospatial tasks, other languages/libraries, larger data, or real-world cost (tokens ≠ price ≠ subscription quota).
- Causal claims about "effort", "coordination" or "model family": factors are confounded and unreplicated.
- Any claim that this benchmark has not been contaminated for models trained after publication.

See [limitations](limitations.md) for the full list, and the historical comparison documents (Spanish) in [`results/original/`](../results/original/).
