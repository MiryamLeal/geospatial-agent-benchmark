# Scoring rubric (100 points)

> English translation. The normative text is [`rubric.es.md`](rubric.es.md); the implementation is
> [`benchmark/score_scenario.py`](../benchmark/score_scenario.py). The rubric is applied unchanged to every
> configuration (criterion **v2**; see [methodology](methodology.md) for how v1 differed).

| Block | Points | Objective criterion |
| --- | ---: | --- |
| A. Validation and repair | 20 | 12 × F1 of `report.invalid_polygon_ids` against the truth (6 invalid polygons) + 8 × (1 − invalid polygons present in `areas_ha` or in any `polygon_ids`, divided by 6). |
| B. Spatial intersection | 25 | 25 × fraction of the 10,000 points whose `polygon_ids` list equals the truth exactly (as a set; order ignored). |
| C. Areas (ha) | 20 | 20 × fraction of the 94 valid polygons whose relative error against the LAEA reference is ≤ 0.5 %. A missing polygon counts as a failure. |
| D. Optimization | 10 | Measured time `T` of `run.sh` against the naive baseline `N` measured on the same machine: 10 if T ≤ 0.5 N; 5 if T ≤ N; 0 otherwise. |
| E. GeoJSON export | 10 | 2.5 per check: (1) `points_assigned.geojson` has 10,000 unique-`id` Point features; (2) all coordinates are lon/lat inside the manifest's bounding box; (3) `polygons_clean.geojson` has closed rings, unique `id`s, valid `status`; (4) `polygon_ids` in `points_assigned.geojson` match `assignments.json`. |
| F. Tests and reproducibility | 15 | 5 if `unittest discover` passes with ≥ 5 tests; 5 if two runs in fresh copies give identical SHA-256 for every file in `out/`; 5 if the scenario contains no reference material (`truth.json`, scorer/generator files, operator directory, copies of `geo_reference.py`). |

Blocks A–C and E are computed by the scorer from `out/`; D and F additionally need the timing and test/reproducibility results
supplied by the harness. The final score is the sum of the six blocks, to two decimals.

Known properties of the rubric (see [limitations](limitations.md)): block A treats repaired polygons as failures (L1);
block F awards the test points only with ≥ 5 passing tests (L3); and the rubric saturates — six of seven runs score 20/20
in A and three of seven score 100.00 (four under the complementary L1-alt criterion).
