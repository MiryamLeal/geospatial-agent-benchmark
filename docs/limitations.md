# Limitations and threats to validity

Read together with `results/original/LIMITATIONS.md` (original, Spanish, L1–L3), which is preserved unchanged.

## A. Statistical design
1. **One run per configuration.** No variance estimate. Differences of tenths of a point or a few seconds are not interpretable;
   B, F and G (all 100.00) cannot be ranked.
2. **Rubric ceiling.** Six of seven runs earn 20/20 in block A and three of seven reach 100.00 (four of seven under L1-alt). The rubric cannot discriminate
   between good configurations.
3. **Not randomized, not blind.** Configurations were run sequentially by the author, who also wrote the protocol, rubric and harness.
   The protocol evolved during the study (e.g. the criterion v1→v2 fix).
4. **Single task, synthetic data, Python standard library only, Spanish-language instructions.** No claim extends beyond this task family.

## B. Instrument
5. **L1 — repaired polygons (spec ambiguity).** The spec does not say whether a repaired polygon stops being invalid; the official rubric
   penalizes it. Run A lost 5.07 (A) + 0.03 (B) points. Official scores were not changed; see [sensitivity-l1.md](sensitivity-l1.md).
6. **L2 — dependency verification.** Runs using `python3 -I` (B, E, F, G) have only static import evidence (`static_only`), which cannot
   detect dynamic loading (`importlib`, `exec`, native extensions).
7. **L3 — test-count threshold.** The 5 test points require ≥ 5 passing tests; runs C and D (4 tests) lose 5 points irrespective of quality.
8. **Post-hoc harness fix (v1→v2)** affected run B (see methodology).
9. **Public generator and reference.** Anyone can derive the answers; the canary string `BENCH-CANARY-7f3a9c2e` is public and only detects
   accidental copies of reference material in a scenario. For new experiments use a private seed ([new-experiments.md](new-experiments.md)).
10. **Contamination of future models** by this public repository is possible and cannot be measured here.

## C. Measurement
10b. **Cross-platform byte identity of areas.** Byte-identical outputs are guaranteed only on the platform of the original runs. On other operating systems `areas_ha.json` of runs C, D, E and G can differ in the last digits (math-library differences) while scores are unchanged; verification therefore has an exact and a strictly bounded numerical level (see [reproducing.md](reproducing.md)). The byte-identity criterion of block F is evaluated by the harness on a single machine and is unaffected.

11. **Tokens are API usage, not subscription quota or cost.** Codex does not report cache writes (`unavailable`), so totals are not
    comparable across Claude and Codex; Claude does not report reasoning separately.
12. **Token and timing provenance is private** (see [token-metrics.md](token-metrics.md)) (local session logs). Delegation links for D, E and G were established manually by thread id and exact token
    totals; the Codex job of G could not be recovered.
13. **Timings** (`run.sh` ≈ 0.1–0.3 s) come from one machine and are dominated by interpreter start-up; the ratio to the naive baseline is more meaningful than absolute values.

## D. Protocol deviations (kept visible)
14. **Unmatched instructions and unplanned forwarding subagent.** Coordinators in D, E and G received additional delegation and supervision instructions that single agents did not. In addition, in D, E and G the `codex:codex-rescue` forwarding subagent ran Claude Sonnet/medium although it was not part of the registered protocol. Consequently the coordinated configurations differ from the single-agent ones in more than "coordination" (model, effort, instructions, extra subagent), and no time or token difference can be attributed to coordination.
15. **Writes/reads outside the scenario** by coordinator/agent sessions: F-W1, F-R1 (run F) and G-W1 (run G), without effect on `out/`.
16. **Incident I1.** An accidental Codex task was started while consulting plugin help; it is excluded from all metrics.
17. **Partial isolation** was accepted for the study (`spec/CONDITIONS.json`).
18. **Original claim corrected** (C-D1): the forwarding subagent of D *is* present in the usage records; the earlier statement was wrong. The corrected record prevails; the original is retained.

## E. Conflicts and bias
19. **AI tools built and are evaluated by the benchmark.** The benchmark's code, documentation and analysis were drafted with the assistance of ChatGPT, Claude and
    Codex (see [`PROVENANCE.md`](../PROVENANCE.md)), and two of those product families are among the evaluated agents. Independent review of the harness and rubric is invited.
20. **Models and tool versions** are named as recorded; they may be unavailable or behave differently later, so agent runs cannot be repeated exactly.

## What can and cannot be concluded
See [results.md](results.md): measured observations are separated from interpretations and from generalizations that this design does **not** support.
