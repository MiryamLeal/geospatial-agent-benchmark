"""Deterministic, standard-library-only geospatial benchmark solution."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RADIUS = 6371008.7714
LON0, LAT0 = map(math.radians, (-101.0, 25.0))


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def on_segment(p, a, b):
    return cross(a, b, p) == 0 and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])


def intersects(a, b, c, d):
    ab_c, ab_d = cross(a, b, c), cross(a, b, d)
    cd_a, cd_b = cross(c, d, a), cross(c, d, b)
    if (ab_c > 0 > ab_d or ab_d > 0 > ab_c) and (cd_a > 0 > cd_b or cd_b > 0 > cd_a):
        return True
    return any((v == 0 and on_segment(p, u, w)) for v, p, u, w in
               ((ab_c, c, a, b), (ab_d, d, a, b), (cd_a, a, c, d), (cd_b, b, c, d)))


def valid_ring(ring):
    if len(ring) < 4 or ring[0] != ring[-1] or len(set(map(tuple, ring[:-1]))) < 3:
        return False
    n = len(ring) - 1
    if any(ring[i] == ring[i + 1] for i in range(n)):
        return False
    for i in range(n):
        for j in range(i + 1, n):
            if j == i + 1 or (i == 0 and j == n - 1):
                continue
            if intersects(ring[i], ring[i + 1], ring[j], ring[j + 1]):
                return False
    return True


def valid_polygon(rings):
    if not rings or not all(valid_ring(r) for r in rings):
        return False
    # Intersections between distinct rings also make the polygon invalid.
    for i, first in enumerate(rings):
        for second in rings[i + 1:]:
            if any(intersects(first[k], first[k + 1], second[m], second[m + 1])
                   for k in range(len(first) - 1) for m in range(len(second) - 1)):
                return False
    return True


def ring_location(p, ring):
    """Return 0 outside, 1 inside, 2 on boundary."""
    x, y = p
    inside = False
    for a, b in zip(ring, ring[1:]):
        if on_segment(p, a, b):
            return 2
        if (a[1] > y) != (b[1] > y):
            crossing = a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x < crossing:
                inside = not inside
    return int(inside)


def contains(p, rings):
    outer = ring_location(p, rings[0])
    if outer == 0:
        return False
    if outer == 2:
        return True
    for hole in rings[1:]:
        location = ring_location(p, hole)
        if location == 2:
            return True
        if location == 1:
            return False
    return True


def project(point):
    lon, lat = map(math.radians, point)
    delta = lon - LON0
    denominator = 1 + math.sin(LAT0) * math.sin(lat) + math.cos(LAT0) * math.cos(lat) * math.cos(delta)
    k = math.sqrt(2 / denominator)
    return (RADIUS * k * math.cos(lat) * math.sin(delta),
            RADIUS * k * (math.cos(LAT0) * math.sin(lat) - math.sin(LAT0) * math.cos(lat) * math.cos(delta)))


def ring_area(ring):
    xy = [project(p) for p in ring]
    return abs(math.fsum(a[0] * b[1] - b[0] * a[1] for a, b in zip(xy, xy[1:]))) / 2


def area_ha(rings):
    return (ring_area(rings[0]) - math.fsum(ring_area(r) for r in rings[1:])) / 10000


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n', encoding='utf-8')


def run():
    polygons = json.loads((ROOT / 'input/polygons.geojson').read_text(encoding='utf-8'))['features']
    points = json.loads((ROOT / 'input/points.geojson').read_text(encoding='utf-8'))['features']
    out = ROOT / 'out'
    out.mkdir(exist_ok=True)
    invalid, clean, areas, indexed = [], [], {}, []
    for feature in sorted(polygons, key=lambda f: f['properties']['id']):
        identifier = feature['properties']['id']
        rings = feature['geometry']['coordinates']
        if not valid_polygon(rings):
            invalid.append(identifier)
            continue
        clean.append({'type': 'Feature', 'geometry': feature['geometry'], 'properties': {'id': identifier, 'status': 'valid'}})
        areas[identifier] = area_ha(rings)
        coords = rings[0]
        indexed.append((identifier, rings, (min(p[0] for p in coords), min(p[1] for p in coords),
                                            max(p[0] for p in coords), max(p[1] for p in coords))))
    assignments, assigned = [], []
    for feature in sorted(points, key=lambda f: f['properties']['id']):
        identifier = feature['properties']['id']
        p = feature['geometry']['coordinates']
        matches = [pid for pid, rings, box in indexed if box[0] <= p[0] <= box[2]
                   and box[1] <= p[1] <= box[3] and contains(p, rings)]
        assignments.append({'id': identifier, 'polygon_ids': matches})
        assigned.append({'type': 'Feature', 'geometry': feature['geometry'],
                         'properties': {'id': identifier, 'polygon_ids': matches}})
    dump(out / 'report.json', {'invalid_polygon_ids': invalid})
    dump(out / 'assignments.json', {'points': assignments})
    dump(out / 'areas_ha.json', areas)
    dump(out / 'polygons_clean.geojson', {'type': 'FeatureCollection', 'features': clean})
    dump(out / 'points_assigned.geojson', {'type': 'FeatureCollection', 'features': assigned})


if __name__ == '__main__':
    run()
