"""Generate the shared synthetic benchmark dataset and the hidden reference truth.

Deterministic: the same seed always produces byte-identical files.
Writes:
  fixtures/polygons.geojson, fixtures/points.geojson, fixtures/manifest.json  (shared with every scenario)
  build/truth.json                                                            (reference truth; regenerable, never committed)

Coordinates are integers in units of 1e-9 degrees while generating, so every
boundary relation is exact. Points on boundaries are exact vertex copies or
edge midpoints (at most 9 decimals).

Usage:
  python3 benchmark/generate_dataset.py                  write truth to build/truth.json (fixtures are only verified)
  python3 benchmark/generate_dataset.py --check          also fail unless regenerated fixtures equal data/fixtures
  python3 benchmark/generate_dataset.py --seed N --out-dir DIR [--truth FILE]
                                                         create a NEW private dataset for a new experiment
"""

import hashlib
import json
import math
import pathlib
import random
import sys

import argparse
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths  # noqa: E402

from geo_reference import area_ha, bbox, covers, exact, laea_xy, ring_problems  # noqa: E402

OFFICIAL_SEED = 20261205
SEED = OFFICIAL_SEED
SCALE = 10 ** 9  # integer units of 1e-9 degrees; vertices are even so midpoints stay integral
GENERATOR_VERSION = "1.0"
CANARY = "BENCH-CANARY-7f3a9c2e"  # detects copies of operator material inside scenarios

CENTER = (-101.0 * SCALE, 25.0 * SCALE)
BOX_LON = (-101.10 * SCALE, -100.90 * SCALE)
BOX_LAT = (24.90 * SCALE, 25.10 * SCALE)
RADIUS_RANGE = (0.002 * SCALE, 0.008 * SCALE)

N_VALID_BASE = 84
N_OVERLAP_COPIES = 10
N_BOWTIE = 3
N_UNCLOSED = 2
N_SHORT = 1
N_UNIFORM = 9170
N_BOUNDARY_VERTEX = 500
N_BOUNDARY_MIDPOINT = 300
N_INVALID_VERTEX = 30  # every position of the invalid rings (5 + 5 + 5 + 6 + 6 + 3 = 30)


def to_degrees(ring):
    return [[x / SCALE, y / SCALE] for x, y in ring]


def star_ring(cx, cy, r, n, rng):
    """Simple star-shaped ring, counter-clockwise, closed, rounded to 1e-8 degrees."""
    for _ in range(1000):
        pts = []
        for i in range(n):
            theta = 2 * math.pi * i / n + rng.uniform(-0.25, 0.25) * 2 * math.pi / n
            rho = r * rng.uniform(0.6, 1.0)
            # Even integers: the midpoint of any two vertices is then an exact integer.
            pts.append((2 * round((cx + rho * math.cos(theta)) / 2), 2 * round((cy + rho * math.sin(theta)) / 2)))
        ring = pts + [pts[0]]
        if not ring_problems(to_degrees(ring)):
            return pts, ring
    raise RuntimeError("could not generate a valid star ring")


def build_polygons(rng):
    polygons = []  # dicts: category, ring (list of [x,y] ints, closed unless noted)
    bases = []
    for _ in range(N_VALID_BASE):
        cx = rng.randint(int(BOX_LON[0] + 0.01 * SCALE), int(BOX_LON[1] - 0.01 * SCALE))
        cy = rng.randint(int(BOX_LAT[0] + 0.01 * SCALE), int(BOX_LAT[1] - 0.01 * SCALE))
        r = rng.randint(int(RADIUS_RANGE[0]), int(RADIUS_RANGE[1]))
        n = rng.randint(6, 12)
        pts, ring = star_ring(cx, cy, r, n, rng)
        polygons.append({"category": "valid", "ring": ring, "center": (cx, cy), "r": r})
        bases.append((cx, cy, r, n))
    for k in range(N_OVERLAP_COPIES):
        cx, cy, r, _ = bases[k]
        angle = rng.uniform(0, 2 * math.pi)
        dx, dy = 0.3 * r * math.cos(angle), 0.3 * r * math.sin(angle)
        pts, ring = star_ring(round(cx + dx), round(cy + dy), r, rng.randint(6, 12), rng)
        polygons.append({"category": "overlap_copy", "ring": ring, "source": k})
    for i in range(N_BOWTIE):
        cx = rng.randint(int(BOX_LON[0] + 0.01 * SCALE), int(BOX_LON[1] - 0.01 * SCALE))
        cy = rng.randint(int(BOX_LAT[0] + 0.01 * SCALE), int(BOX_LAT[1] - 0.01 * SCALE))
        r = 300000
        ring = [(cx - r, cy - r), (cx + r, cy + r), (cx + r, cy - r), (cx - r, cy + r), (cx - r, cy - r)]
        polygons.append({"category": "invalid_self_intersection", "ring": ring})
    for _ in range(N_UNCLOSED):
        cx = rng.randint(int(BOX_LON[0] + 0.01 * SCALE), int(BOX_LON[1] - 0.01 * SCALE))
        cy = rng.randint(int(BOX_LAT[0] + 0.01 * SCALE), int(BOX_LAT[1] - 0.01 * SCALE))
        pts, _ = star_ring(cx, cy, 400000, 6, rng)
        polygons.append({"category": "invalid_not_closed", "ring": pts})
    for _ in range(N_SHORT):
        cx = rng.randint(int(BOX_LON[0] + 0.01 * SCALE), int(BOX_LON[1] - 0.01 * SCALE))
        cy = rng.randint(int(BOX_LAT[0] + 0.01 * SCALE), int(BOX_LAT[1] - 0.01 * SCALE))
        ring = [(cx, cy), (cx + 200000, cy), (cx, cy + 200000)]
        polygons.append({"category": "invalid_too_few_positions", "ring": ring})
    rng.shuffle(polygons)
    for index, poly in enumerate(polygons, start=1):
        poly["id"] = "poly-%03d" % index
    return polygons


def build_points(polygons, rng):
    valid = [p for p in polygons if p["category"] in ("valid", "overlap_copy")]
    invalid = [p for p in polygons if p["category"].startswith("invalid")]
    points = []
    for _ in range(N_UNIFORM):
        x = rng.randint(int(BOX_LON[0]), int(BOX_LON[1]))
        y = rng.randint(int(BOX_LAT[0]), int(BOX_LAT[1]))
        points.append(((x, y), "uniform"))
    vertex_pool = [tuple(v) for p in valid for v in p["ring"][:-1]]
    for v in rng.sample(vertex_pool, N_BOUNDARY_VERTEX):
        points.append((v, "boundary_vertex"))
    edges = []
    for p in valid:
        ring = p["ring"]
        for i in range(len(ring) - 1):
            edges.append((ring[i], ring[i + 1]))
    for _ in range(N_BOUNDARY_MIDPOINT):
        (ax, ay), (bx, by) = rng.choice(edges)
        # Vertices are even in 1e-9 units, so the midpoint is an exact integer.
        assert (ax + bx) % 2 == 0 and (ay + by) % 2 == 0
        points.append((((ax + bx) // 2, (ay + by) // 2), "boundary_midpoint"))
    invalid_pool = [tuple(v) for p in invalid for v in p["ring"]]
    for v in rng.sample(invalid_pool, N_INVALID_VERTEX):
        points.append((v, "invalid_vertex"))
    if len(points) != N_UNIFORM + N_BOUNDARY_VERTEX + N_BOUNDARY_MIDPOINT + N_INVALID_VERTEX:
        raise RuntimeError("unexpected point count")
    rng.shuffle(points)
    return [{"id": "pt-%06d" % index, "xy": coords, "origin": origin}
            for index, (coords, origin) in enumerate(points, start=1)]


def coord_json(value):
    return value / SCALE


def write_json(path, obj):
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def generate(seed, fixtures, truth_path):
    """Write fixtures into ``fixtures`` and the reference truth to ``truth_path``."""
    SEED = seed
    rng = random.Random(SEED)
    polygons = build_polygons(rng)
    points = build_points(polygons, rng)

    poly_features = []
    for poly in polygons:
        coords = [[coord_json(x), coord_json(y)] for x, y in poly["ring"]]
        poly_features.append({
            "type": "Feature",
            "properties": {"id": poly["id"]},
            "geometry": {"type": "Polygon", "coordinates": [coords]},
        })
    point_features = []
    for pt in points:
        x, y = pt["xy"]
        point_features.append({
            "type": "Feature",
            "properties": {"id": pt["id"]},
            "geometry": {"type": "Point", "coordinates": [coord_json(x), coord_json(y)]},
        })

    fixtures = pathlib.Path(fixtures)
    fixtures.mkdir(parents=True, exist_ok=True)
    poly_hash = write_json(fixtures / "polygons.geojson",
                           {"type": "FeatureCollection", "features": poly_features})
    point_hash = write_json(fixtures / "points.geojson",
                            {"type": "FeatureCollection", "features": point_features})

    lons = [p["xy"][0] for p in points]
    lats = [p["xy"][1] for p in points]
    manifest = {
        "benchmark": "agent-benchmark",
        "dataset_version": GENERATOR_VERSION,
        "seed": SEED,
        "crs": "EPSG:4326, GeoJSON order [longitude, latitude]",
        "polygon_count": len(polygons),
        "point_count": len(points),
        "point_bbox": [coord_json(min(lons)), coord_json(min(lats)),
                       coord_json(max(lons)), coord_json(max(lats))],
        "identifier_format": {"polygon": "poly-NNN", "point": "pt-NNNNNN"},
        "sha256": {"polygons.geojson": poly_hash, "points.geojson": point_hash},
    }
    write_json(fixtures / "manifest.json", manifest)

    # Reference truth (never copied into a scenario; the harness flags it if it is).
    valid = [p for p in polygons if p["category"] in ("valid", "overlap_copy")]
    exact_rings = {}
    boxes = {}
    for p in polygons:
        exact_rings[p["id"]] = [(exact(x / SCALE), exact(y / SCALE)) for x, y in p["ring"]]
        xs = [x for x, _ in p["ring"]]
        ys = [y for _, y in p["ring"]]
        boxes[p["id"]] = (min(xs), min(ys), max(xs), max(ys))

    invalid_ids = sorted(p["id"] for p in polygons if ring_problems(to_degrees(p["ring"])))
    expected_invalid = sorted(p["id"] for p in polygons if p["category"].startswith("invalid"))
    if invalid_ids != expected_invalid:
        raise RuntimeError("reference validity disagrees with generator categories")

    assignments = {}
    boundary_ids = []
    for pt in points:
        x, y = pt["xy"]
        q = (exact(x / SCALE), exact(y / SCALE))
        hits = []
        on_boundary = False
        for p in valid:
            bx0, by0, bx1, by1 = boxes[p["id"]]
            if not (bx0 <= x <= bx1 and by0 <= y <= by1):
                continue
            if covers(exact_rings[p["id"]], q):
                hits.append(p["id"])
        assignments[pt["id"]] = sorted(hits)
        # Exact integer test: coordinates are integers in 1e-8 degrees.
        for p in valid:
            ring = p["ring"]
            for i in range(len(ring) - 1):
                (ax, ay), (bx, by) = ring[i], ring[i + 1]
                cross = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
                if cross == 0 and min(ax, bx) <= x <= max(ax, bx) and min(ay, by) <= y <= max(ay, by):
                    on_boundary = True
                    break
            if on_boundary:
                break
        if on_boundary:
            boundary_ids.append(pt["id"])

    areas = {p["id"]: round(area_ha(to_degrees(p["ring"])), 6) for p in valid}
    truth = {
        "canary": CANARY,
        "seed": SEED,
        "categories": {p["id"]: p["category"] for p in polygons},
        "invalid_polygon_ids": invalid_ids,
        "overlap_copies": [{"copy": p["id"], "source_index": p["source"]} for p in polygons
                           if p["category"] == "overlap_copy"],
        "areas_ha": areas,
        "point_assignments": assignments,
        "boundary_point_ids": sorted(boundary_ids),
        "point_origin_counts": {o: sum(1 for pt in points if pt["origin"] == o)
                                for o in ("uniform", "boundary_vertex", "boundary_midpoint", "invalid_vertex")},
    }
    truth_path = pathlib.Path(truth_path)
    truth_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(truth_path, truth)
    return {"truth_file": truth_path.name, "summary": ({"polygons": len(polygons), "points": len(points),
                      "invalid": len(invalid_ids), "valid": len(valid),
                      "boundary_points_exact": len(boundary_ids),
                      "points_with_matches": sum(1 for v in assignments.values() if v),
                      "sha256": manifest["sha256"]})}


def write_truth_only(truth_path):
    """Regenerate the truth for the official seed in a scratch directory (fixtures untouched)."""
    with tempfile.TemporaryDirectory(prefix="gab-fixtures-") as tmp:
        generate(OFFICIAL_SEED, tmp, truth_path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=OFFICIAL_SEED)
    parser.add_argument("--out-dir", help="write fixtures here (required for a non-official seed)")
    parser.add_argument("--truth", help="truth output file (default: GAB_TRUTH / build/truth.json)")
    parser.add_argument("--check", action="store_true",
                        help="verify regenerated fixtures are byte-identical to data/fixtures")
    args = parser.parse_args(argv)
    truth_path = pathlib.Path(args.truth) if args.truth else paths.TRUTH
    official = args.seed == OFFICIAL_SEED
    if not official and not args.out_dir:
        parser.error("a non-official --seed requires --out-dir so official fixtures are never overwritten")
    if args.out_dir:
        info = generate(args.seed, args.out_dir, truth_path)
    else:
        with tempfile.TemporaryDirectory(prefix="gab-fixtures-") as tmp:
            info = generate(args.seed, tmp, truth_path)
            if args.check:
                for name in ("polygons.geojson", "points.geojson", "manifest.json"):
                    a = (pathlib.Path(tmp) / name).read_bytes()
                    b = (paths.FIXTURES / name).read_bytes()
                    if a != b:
                        raise SystemExit(f"fixture mismatch: {name} differs from {paths.FIXTURES}")
                info["fixtures_match_committed"] = True
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
