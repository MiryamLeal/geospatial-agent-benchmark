# Common specification (English translation, non-normative)

> The normative instrument is [`spec/SPEC.md`](../spec/SPEC.md), written in **Spanish**; that exact file (byte-for-byte) was the
> only instruction every agent received, and the harness verifies it by SHA-256. This translation is provided for readers.
> Using this English text with a new agent is a **different experimental condition** and must be reported as such.

Every scenario receives the same data, the same instructions and the same dependencies.

## 1. Input data (read-only)

`input/` in the working directory contains read-only copies of `polygons.geojson` (100 polygons, `properties.id` = `poly-NNN`),
`points.geojson` (10,000 points, `properties.id` = `pt-NNNNNN`) and `manifest.json` (seed, counts, CRS, SHA-256 of both files).
CRS: EPSG:4326, GeoJSON order `[longitude, latitude]`. The data may contain invalid geometries and points exactly on polygon boundaries.

## 2. Environment (identical for all scenarios)

- `python3` must be **Python 3.14.3**, standard library only. Do not install packages, modify the global environment or use the network.
- Work only inside your scenario and `input/`. The harness runs your code in a clean environment without user `site-packages` and
  blocks loading any module that is neither standard library nor part of your scenario.

## 3. Tasks

1. **Geometry validation and repair.** Identify invalid polygons (unclosed rings, fewer than four positions, self-intersections). You may
   repair some, but invalid polygons are excluded from all later metrics.
2. **Spatial intersection.** For every point, the sorted list of valid polygon ids containing it. Membership **includes the boundary**
   (edge or vertex counts as inside). Overlaps are possible; a point in no polygon has an empty list.
3. **Areas.** Area of each valid polygon in hectares with an equal-area projection (e.g. spherical Lambert Azimuthal Equal Area centred on
   `[-101.0, 25.0]`, radius 6371008.7714 m). Never compute areas in degrees.
4. **Optimization.** Use a spatial index or bounding-box filter. Run time is measured externally.
5. **GeoJSON export** as specified in section 4.
6. **Tests.** Unit tests in `tests/`, runnable with `python3 -m unittest discover -s tests`, covering at least validation, boundary
   membership, area computation and export.
7. **Reproducibility.** The same code on the same data must produce byte-identical outputs.

## 4. Required outputs (in `out/`)

- `report.json`: `{"invalid_polygon_ids": [...]}` (sorted).
- `assignments.json`: `{"points": [{"id": "pt-NNNNNN", "polygon_ids": [...]}, ...]}` for all 10,000 points, sorted by `id`; each list sorted.
- `areas_ha.json`: `{"poly-NNN": number}` for valid polygons only.
- `polygons_clean.geojson`: FeatureCollection of valid (or repaired) polygons with `properties.id` and `properties.status` (`valid` | `repaired`).
- `points_assigned.geojson`: FeatureCollection of the 10,000 points with `properties.id` and `properties.polygon_ids`.

UTF-8, valid JSON.

## 5. Execution

`run.sh` at the scenario root runs the whole program without arguments and generates `out/`; it is the only entry point evaluated and
`README.md` must document it. The harness times `run.sh`, runs it twice in fresh copies and compares `out/` byte for byte. Tests run with
`python3 -m unittest discover -s tests`.

## 6. Evaluation

Governed by the rubric (see [`rubric.md`](rubric.md)). Reference tests are external and not available in the scenario.
