#!/usr/bin/env python3
"""Geospatial benchmark pipeline (standard library only).

Steps:
  1. Validate polygons (closed rings, >= 4 positions, no self-intersections,
     non-zero area, holes inside the shell and not crossing it).
  2. Point-in-polygon with boundary inclusion, using exact integer arithmetic
     on coordinates scaled from their decimal representation.
  3. Polygon areas in hectares on a spherical Lambert Azimuthal Equal Area
     projection centred on [-101.0, 25.0] (R = 6371008.7714 m).
  4. Uniform-grid spatial index + bounding-box filter for candidate search.
  5. Deterministic JSON / GeoJSON export.

Usage: python3 geobench.py [--input DIR] [--output DIR]
"""

import argparse
import json
import math
import os
import sys
from decimal import Decimal

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

LAEA_LON0 = -101.0
LAEA_LAT0 = 25.0
EARTH_RADIUS_M = 6371008.7714
AREA_DECIMALS = 6  # hectares, rounded for stable byte-identical output


# --------------------------------------------------------------------------
# Loading and exact coordinate scaling
# --------------------------------------------------------------------------

def load_json(path):
    """Load JSON keeping every number with a fractional part as Decimal."""
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh, parse_float=Decimal, parse_int=Decimal)


def _iter_numbers(obj):
    if isinstance(obj, Decimal):
        yield obj
    elif isinstance(obj, list):
        for item in obj:
            yield from _iter_numbers(item)


def decimal_scale(*coordinate_trees):
    """Smallest power-of-ten exponent making every coordinate an integer."""
    exp = 0
    for tree in coordinate_trees:
        for num in _iter_numbers(tree):
            if not num.is_finite():
                continue
            e = -num.normalize().as_tuple().exponent
            if e > exp:
                exp = e
    return exp


def to_int(num, exp):
    """Exact conversion of a Decimal to an integer scaled by 10**exp."""
    scaled = num.scaleb(exp)
    if scaled != scaled.to_integral_value():
        raise ValueError("coordinate not representable at scale 10^%d" % exp)
    return int(scaled)


# --------------------------------------------------------------------------
# Exact geometric predicates (integer coordinates)
# --------------------------------------------------------------------------

def orient(a, b, c):
    """Sign of the cross product (b - a) x (c - a): 1, -1 or 0."""
    v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return (v > 0) - (v < 0)


def on_segment(p, a, b):
    """True if p lies on the closed segment [a, b]."""
    if orient(a, b, p) != 0:
        return False
    return (min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
            and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))


def segments_intersect(p1, p2, q1, q2):
    """True if closed segments [p1, p2] and [q1, q2] share any point."""
    d1 = orient(q1, q2, p1)
    d2 = orient(q1, q2, p2)
    d3 = orient(p1, p2, q1)
    d4 = orient(p1, p2, q2)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return True
    if d1 == 0 and on_segment(p1, q1, q2):
        return True
    if d2 == 0 and on_segment(p2, q1, q2):
        return True
    if d3 == 0 and on_segment(q1, p1, p2):
        return True
    if d4 == 0 and on_segment(q2, p1, p2):
        return True
    return False


def twice_signed_area(ring):
    """Twice the signed shoelace area of a closed ring (exact integers)."""
    s = 0
    for i in range(len(ring) - 1):
        s += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1]
    return s


def point_in_ring(p, ring):
    """Return 'boundary', 'inside' or 'outside' for a closed ring."""
    x, y = p
    inside = False
    for i in range(len(ring) - 1):
        a = ring[i]
        b = ring[i + 1]
        if on_segment(p, a, b):
            return "boundary"
        if (a[1] > y) != (b[1] > y):
            # x-coordinate of the crossing compared with x, exactly.
            o = orient(a, b, p)
            if (o > 0) == (b[1] > a[1]):
                inside = not inside
    return "inside" if inside else "outside"


def point_in_polygon(p, rings):
    """Boundary-inclusive membership test for a polygon (shell + holes)."""
    state = point_in_ring(p, rings[0])
    if state == "outside":
        return False
    if state == "boundary":
        return True
    for hole in rings[1:]:
        h = point_in_ring(p, hole)
        if h == "inside":
            return False
        # On a hole's boundary still belongs to the polygon's boundary.
    return True


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------

def _dedupe_consecutive(ring):
    out = [ring[0]]
    for pt in ring[1:]:
        if pt != out[-1]:
            out.append(pt)
    return out


def ring_self_intersects(ring):
    """Ring is closed, consecutive duplicates removed, >= 4 positions."""
    n = len(ring) - 1  # number of segments
    for i in range(n):
        a1, a2 = ring[i], ring[i + 1]
        for j in range(i + 1, n):
            b1, b2 = ring[j], ring[j + 1]
            adjacent = (j == i + 1) or (i == 0 and j == n - 1)
            if adjacent:
                # Shared vertex is allowed; collinear overlap (spike) is not.
                if j == i + 1:
                    shared, other_a, other_b = a2, a1, b2
                else:
                    shared, other_a, other_b = a1, a2, b1
                if orient(other_a, shared, other_b) == 0:
                    # Collinear: overlap iff the two segments go the same way
                    # from the shared vertex.
                    va = (other_a[0] - shared[0], other_a[1] - shared[1])
                    vb = (other_b[0] - shared[0], other_b[1] - shared[1])
                    if va[0] * vb[0] + va[1] * vb[1] > 0:
                        return True
                continue
            if segments_intersect(a1, a2, b1, b2):
                return True
    return False


def _rings_touch(r1, r2):
    for i in range(len(r1) - 1):
        for j in range(len(r2) - 1):
            if segments_intersect(r1[i], r1[i + 1], r2[j], r2[j + 1]):
                return True
    return False


def validate_raw_ring(raw):
    """Structural checks on a raw GeoJSON ring. Returns a reason or None."""
    if not isinstance(raw, list):
        return "ring is not an array"
    for pos in raw:
        if (not isinstance(pos, list) or len(pos) < 2
                or not all(isinstance(c, Decimal) and c.is_finite()
                           for c in pos[:2])):
            return "invalid position"
    if len(raw) < 4:
        return "ring has fewer than 4 positions"
    if raw[0][:2] != raw[-1][:2]:
        return "ring not closed"
    return None


def validate_polygon(geometry, exp):
    """Validate a GeoJSON geometry.

    Returns (reason_or_None, int_rings_or_None).  int_rings are closed rings
    of exact integer coordinates with consecutive duplicates removed.
    """
    if not isinstance(geometry, dict) or geometry.get("type") != "Polygon":
        return "geometry is not a Polygon", None
    coords = geometry.get("coordinates")
    if not isinstance(coords, list) or not coords:
        return "polygon has no rings", None
    rings = []
    for raw in coords:
        reason = validate_raw_ring(raw)
        if reason:
            return reason, None
        ring = [(to_int(p[0], exp), to_int(p[1], exp)) for p in raw]
        ring = _dedupe_consecutive(ring)
        if len(ring) < 4:
            return "ring has fewer than 3 distinct vertices", None
        if ring_self_intersects(ring):
            return "ring self-intersects", None
        if twice_signed_area(ring) == 0:
            return "ring has zero area", None
        rings.append(ring)
    shell = rings[0]
    for k, hole in enumerate(rings[1:], start=1):
        if _rings_touch(shell, hole):
            return "hole intersects shell", None
        if point_in_ring(hole[0], shell) != "inside":
            return "hole outside shell", None
        for other in rings[k + 1:]:
            if _rings_touch(hole, other):
                return "holes intersect", None
            if (point_in_ring(hole[0], other) != "outside"
                    or point_in_ring(other[0], hole) != "outside"):
                return "nested holes", None
    return None, rings


# --------------------------------------------------------------------------
# Area (spherical Lambert Azimuthal Equal Area)
# --------------------------------------------------------------------------

def laea_forward(lon, lat, lon0=LAEA_LON0, lat0=LAEA_LAT0, r=EARTH_RADIUS_M):
    phi = math.radians(lat)
    lam = math.radians(lon - lon0)
    phi0 = math.radians(lat0)
    cos_c = (math.sin(phi0) * math.sin(phi)
             + math.cos(phi0) * math.cos(phi) * math.cos(lam))
    k = math.sqrt(2.0 / (1.0 + cos_c))
    x = r * k * math.cos(phi) * math.sin(lam)
    y = r * k * (math.cos(phi0) * math.sin(phi)
                 - math.sin(phi0) * math.cos(phi) * math.cos(lam))
    return x, y


def planar_ring_area(xy):
    """Absolute shoelace area of a closed ring of planar coordinates."""
    terms = []
    for i in range(len(xy) - 1):
        x1, y1 = xy[i]
        x2, y2 = xy[i + 1]
        terms.append(x1 * y2 - x2 * y1)
    return abs(math.fsum(terms)) / 2.0


def polygon_area_m2(coords):
    """Area in m^2 of GeoJSON polygon coordinates [[lon, lat], ...]."""
    total = []
    for idx, ring in enumerate(coords):
        xy = [laea_forward(float(p[0]), float(p[1])) for p in ring]
        a = planar_ring_area(xy)
        total.append(a if idx == 0 else -a)
    return math.fsum(total)


def polygon_area_ha(coords):
    return round(polygon_area_m2(coords) / 10000.0, AREA_DECIMALS)


# --------------------------------------------------------------------------
# Spatial index
# --------------------------------------------------------------------------

def bbox_of(ring):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


class GridIndex:
    """Uniform grid over polygon bounding boxes (exact integer coords)."""

    def __init__(self, items, cells_per_side=32):
        # items: list of (key, bbox)
        self.items = items
        if not items:
            self.cells = {}
            return
        self.minx = min(b[0] for _, b in items)
        self.miny = min(b[1] for _, b in items)
        maxx = max(b[2] for _, b in items)
        maxy = max(b[3] for _, b in items)
        self.cw = max(1, -(-(maxx - self.minx + 1) // cells_per_side))
        self.ch = max(1, -(-(maxy - self.miny + 1) // cells_per_side))
        self.cells = {}
        for idx, (_, b) in enumerate(items):
            for cx in range(self._cx(b[0]), self._cx(b[2]) + 1):
                for cy in range(self._cy(b[1]), self._cy(b[3]) + 1):
                    self.cells.setdefault((cx, cy), []).append(idx)

    def _cx(self, x):
        return (x - self.minx) // self.cw

    def _cy(self, y):
        return (y - self.miny) // self.ch

    def query(self, p):
        """Keys whose bbox contains p (boundary inclusive)."""
        if not self.items:
            return []
        cand = self.cells.get((self._cx(p[0]), self._cy(p[1])), ())
        out = []
        for idx in cand:
            key, b = self.items[idx]
            if b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]:
                out.append(key)
        return out


# --------------------------------------------------------------------------
# Pipeline
# --------------------------------------------------------------------------

def process(polygons_fc, points_fc):
    """Run all computations. Returns a dict with every output structure."""
    poly_feats = polygons_fc.get("features", [])
    pt_feats = points_fc.get("features", [])

    exp = decimal_scale(
        [f.get("geometry", {}).get("coordinates", []) for f in poly_feats],
        [f.get("geometry", {}).get("coordinates", []) for f in pt_feats],
    )

    invalid = []
    invalid_reasons = {}
    valid = {}  # id -> (int_rings, original_geometry)
    for f in poly_feats:
        pid = f["properties"]["id"]
        reason, rings = validate_polygon(f.get("geometry"), exp)
        if reason:
            invalid.append(pid)
            invalid_reasons[pid] = reason
        else:
            valid[pid] = (rings, f["geometry"])
    invalid.sort()

    index = GridIndex([(pid, bbox_of(valid[pid][0][0]))
                       for pid in sorted(valid)])

    assignments = []
    for f in pt_feats:
        c = f["geometry"]["coordinates"]
        p = (to_int(c[0], exp), to_int(c[1], exp))
        hits = [pid for pid in index.query(p)
                if point_in_polygon(p, valid[pid][0])]
        hits.sort()
        assignments.append((f["properties"]["id"], hits, c))
    assignments.sort(key=lambda t: t[0])

    areas = {pid: polygon_area_ha(valid[pid][1]["coordinates"])
             for pid in sorted(valid)}

    return {
        "invalid": invalid,
        "invalid_reasons": invalid_reasons,
        "valid": valid,
        "assignments": assignments,
        "areas": areas,
    }


def _plain(obj):
    """Convert Decimals to floats recursively for JSON serialisation."""
    if isinstance(obj, Decimal):
        if obj == obj.to_integral_value() and obj.as_tuple().exponent >= 0:
            return int(obj)
        return float(obj)
    if isinstance(obj, list):
        return [_plain(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _plain(v) for k, v in obj.items()}
    return obj


def build_outputs(result):
    """Return {filename: python_object} for every required output file."""
    report = {"invalid_polygon_ids": result["invalid"]}
    assignments = {"points": [{"id": pid, "polygon_ids": hits}
                              for pid, hits, _ in result["assignments"]]}
    areas = dict(result["areas"])
    clean = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"id": pid, "status": "valid"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": _plain(result["valid"][pid][1]["coordinates"]),
                },
            }
            for pid in sorted(result["valid"])
        ],
    }
    points = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"id": pid, "polygon_ids": hits},
                "geometry": {"type": "Point", "coordinates": _plain(c)},
            }
            for pid, hits, c in result["assignments"]
        ],
    }
    return {
        "report.json": report,
        "assignments.json": assignments,
        "areas_ha.json": areas,
        "polygons_clean.geojson": clean,
        "points_assigned.geojson": points,
    }


def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False) + "\n"


def write_outputs(outputs, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(outputs):
        path = os.path.join(out_dir, name)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(dumps(outputs[name]))
        os.replace(tmp, path)


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", default=os.path.join(here, "input"))
    ap.add_argument("--output", default=os.path.join(here, "out"))
    args = ap.parse_args(argv)

    polygons = load_json(os.path.join(args.input, "polygons.geojson"))
    points = load_json(os.path.join(args.input, "points.geojson"))
    result = process(polygons, points)
    write_outputs(build_outputs(result), args.output)

    n_assigned = sum(1 for _, h, _ in result["assignments"] if h)
    print("polygons: %d valid, %d invalid"
          % (len(result["valid"]), len(result["invalid"])))
    for pid in result["invalid"]:
        print("  invalid %s: %s" % (pid, result["invalid_reasons"][pid]))
    print("points: %d total, %d inside at least one polygon"
          % (len(result["assignments"]), n_assigned))
    print("outputs written to %s" % args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
