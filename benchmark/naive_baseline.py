"""Naive baseline for timing.

Algorithm: for every point and every valid polygon, test containment with the
crossing-number rule plus an explicit boundary check. No bounding box, no
spatial index, no caching. Coordinates are converted once to integers in units
of 1e-9 degrees (exact for the fixtures, which have at most 9 decimals), so the
output must equal the exact reference truth.

Prints one JSON line. The harness times the whole process.
"""
import json
import pathlib
import sys
import time

OPERATOR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OPERATOR))
import paths  # noqa: E402
from geo_reference import ring_problems  # noqa: E402

SCALE = 10 ** 9


def to_int(value):
    return round(value * SCALE)


def inside(ring, px, py):
    """ring: closed list of (x, y) integers. True if on boundary or inside."""
    crossing = False
    for i in range(len(ring) - 1):
        ax, ay = ring[i]
        bx, by = ring[i + 1]
        cross = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
        if cross == 0 and min(ax, bx) <= px <= max(ax, bx) and min(ay, by) <= py <= max(ay, by):
            return True
        if (ay > py) != (by > py):
            dy = by - ay
            lhs = (px - ax) * dy
            rhs = (py - ay) * (bx - ax)
            if (dy > 0 and lhs < rhs) or (dy < 0 and lhs > rhs):
                crossing = not crossing
    return crossing


def load_inputs():
    polygons = json.loads((paths.FIXTURES / "polygons.geojson").read_text(encoding="utf-8"))
    points = json.loads((paths.FIXTURES / "points.geojson").read_text(encoding="utf-8"))
    valid = []
    for feature in polygons["features"]:
        coords = feature["geometry"]["coordinates"][0]
        if ring_problems(coords):
            continue
        ring = [(to_int(x), to_int(y)) for x, y in coords]
        valid.append((feature["properties"]["id"], ring))
    valid.sort(key=lambda item: item[0])
    pts = []
    for feature in points["features"]:
        x, y = feature["geometry"]["coordinates"]
        pts.append((feature["properties"]["id"], to_int(x), to_int(y)))
    return valid, pts


def compute_assignments(valid, pts):
    result = {}
    for pid, x, y in pts:
        result[pid] = [vid for vid, ring in valid if inside(ring, x, y)]
    return result


def main():
    valid, pts = load_inputs()
    started = time.perf_counter()
    result = compute_assignments(valid, pts)
    loop_seconds = time.perf_counter() - started
    truth = paths.load_truth()["point_assignments"]
    print(json.dumps({
        "loop_seconds": round(loop_seconds, 4),
        "points": len(pts),
        "valid_polygons": len(valid),
        "pairs_matched": sum(len(v) for v in result.values()),
        "exact_match_truth": result == truth,
    }))


if __name__ == "__main__":
    main()
