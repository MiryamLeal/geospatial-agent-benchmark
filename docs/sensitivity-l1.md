# Complementary evaluation L1-alt: treatment of repaired polygons

**Official scores are unchanged.** This analysis was announced in `results/original/LIMITATIONS.md` (L1) as a complementary, uniformly applied
evaluation, "reported alongside the official score, never in place of it".

## The ambiguity
`spec/SPEC.md` §3.1 lets participants repair invalid polygons "but invalid polygons are excluded from all following metrics", without saying whether a
repaired polygon stops being invalid. The rubric (and the scorer) counts every generator-invalid polygon that appears in `areas_ha.json` or in any
`polygon_ids` as a failure. Run A closed the rings of `poly-062` and `poly-080`, marked them `repaired` and used them; the official score loses 5.07 points in block A
and 0.03 in block B (12 of 10,000 points).

## The alternative criterion (applied identically to all runs A–G)
- *Repairable* polygons: the two whose only defect is an unclosed ring. Canonical repair: append the first position. The repaired ring passes the exact validity test;
  its reference area and point memberships (boundary inclusive) are computed exactly like those of valid polygons
  (`poly-062`: 0.251355 ha, 6 points; `poly-080`: 0.274842 ha, 6 points — see `results/sensitivity/repaired_polygons.json`).
- A run may **exclude** a repairable polygon (official behaviour) or **include** it repaired; both are accepted. "Included" = id appears in `areas_ha.json` or in any `polygon_ids`.
- Block A: F1 and the exclusion check against the 4 non-repairable invalid polygons; reporting a repairable id as invalid is tolerated.
- Block B: a point is correct if its list equals the official reference plus each included repairable polygon that covers it.
- Block C: also checks included repairable polygons against the repaired area (≤ 0.5 %).
- Blocks D, E, F: copied from the official result.

Implementation: [`benchmark/sensitivity.py`](../benchmark/sensitivity.py). Regenerate with `make sensitivity`.

## Result
| Run | Official total | L1-alt total | Change |
|---|---:|---:|---:|
| A | 94.90 | 100.00 | +5.10 |
| B, C, D, E, F, G | unchanged | unchanged | 0.00 |

Only run A changes: its block A rises from 14.93 to 20.00 and block B from 24.97 to 25.00. Run A's repairs are exactly the canonical ones, and its inclusion of the
two repaired polygons is fully correct under the alternative criterion. Under L1-alt, A, B, F and G tie at 100.00 — the ceiling effect noted in
[limitations](limitations.md) is stronger, not weaker.

## Interpretation (and its limits)
The 5.1-point gap between A and the 100.00 group is entirely explained by the spec ambiguity, **not** by a defect in A's geometry handling. The analysis does not
establish which criterion is "right"; it shows that conclusions about A depend on that choice. It was announced in the original notes (L1), but its exact definition was fixed after run A's result was known, so it is exploratory.
