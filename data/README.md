# data/

`fixtures/` is the official synthetic dataset (seed `20261205`, generator version 1.0): `polygons.geojson`, `points.geojson`, `manifest.json` (SHA-256 of both files).
It contains only ids and geometries, no real-world data. Regenerate and check: `python3 benchmark/generate_dataset.py --check`.
The manifest's `benchmark` field keeps its original value (`agent-benchmark`) so the fixture bytes are identical to those given to the agents.
License: CC BY 4.0.
