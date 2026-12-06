"""Validate, measure and join the benchmark GeoJSON collections."""

import json
import math
from fractions import Fraction
from pathlib import Path


CENTER_LON, CENTER_LAT = map(math.radians, (-101.0, 25.0))
SIN_CENTER_LAT = math.sin(CENTER_LAT)
COS_CENTER_LAT = math.cos(CENTER_LAT)
EARTH_RADIUS_M = 6371008.7714


def orientation(a, b, c):
    """Return the sign of the turn, resolving near-zero values exactly."""
    left = (b[0] - a[0]) * (c[1] - a[1])
    right = (b[1] - a[1]) * (c[0] - a[0])
    cross = left - right
    if abs(cross) <= 1e-15 * (abs(left) + abs(right)):
        ax, ay, bx, by, cx, cy = (Fraction(str(value)) for value in (*a, *b, *c))
        cross = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    return (cross > 0) - (cross < 0)


def in_segment_box(a, b, point):
    x, y = point
    return (min(a[0], b[0]) <= x <= max(a[0], b[0])
            and min(a[1], b[1]) <= y <= max(a[1], b[1]))


def segments_intersect(a, b, c, d):
    abc = orientation(a, b, c)
    abd = orientation(a, b, d)
    cda = orientation(c, d, a)
    cdb = orientation(c, d, b)
    return (abc * abd < 0 and cda * cdb < 0
            or abc == 0 and in_segment_box(a, b, c)
            or abd == 0 and in_segment_box(a, b, d)
            or cda == 0 and in_segment_box(c, d, a)
            or cdb == 0 and in_segment_box(c, d, b))


def ring_edges(ring):
    return tuple(zip(ring, ring[1:]))


def valid_ring(ring):
    if len(ring) < 4 or ring[0] != ring[-1]:
        return False

    # Consecutive duplicates do not change the path of the ring.
    vertices = [ring[0]]
    for point in ring[1:]:
        if point != vertices[-1]:
            vertices.append(point)
    if len(vertices) < 4:
        return False

    edges = ring_edges(vertices)
    for i, (a, b) in enumerate(edges):
        c = edges[(i + 1) % len(edges)][1]
        if orientation(a, b, c) == 0 and (
            in_segment_box(a, b, c) or in_segment_box(b, c, a)
        ):
            return False
        for j in range(i + 2, len(edges)):
            if i == 0 and j == len(edges) - 1:
                continue
            if segments_intersect(a, b, *edges[j]):
                return False
    return True


def ring_location(edges, point):
    """Return -1 outside, 0 on the boundary, or 1 inside."""
    y = point[1]
    inside = False
    for a, b in edges:
        if not min(a[1], b[1]) <= y <= max(a[1], b[1]):
            continue
        turn = orientation(a, b, point)
        if turn == 0 and in_segment_box(a, b, point):
            return 0
        if (a[1] > y) != (b[1] > y) and (turn > 0) == (b[1] > a[1]):
            inside = not inside
    return 1 if inside else -1


def polygon_covers(rings, point):
    shell = ring_location(rings[0], point)
    if shell <= 0:
        return shell == 0
    return all(ring_location(hole, point) <= 0 for hole in rings[1:])


def project(point):
    lon, lat = map(math.radians, point)
    delta_lon = lon - CENTER_LON
    sin_lat, cos_lat = math.sin(lat), math.cos(lat)
    cos_delta = math.cos(delta_lon)
    scale = EARTH_RADIUS_M * math.sqrt(
        2 / (1 + SIN_CENTER_LAT * sin_lat + COS_CENTER_LAT * cos_lat * cos_delta)
    )
    return (scale * cos_lat * math.sin(delta_lon),
            scale * (COS_CENTER_LAT * sin_lat - SIN_CENTER_LAT * cos_lat * cos_delta))


def area_ha(rings):
    def ring_area(ring):
        origin_x, origin_y = project(ring[0])
        vertices = [(x - origin_x, y - origin_y) for x, y in map(project, ring)]
        return abs(math.fsum(ax * by - bx * ay
                             for (ax, ay), (bx, by) in ring_edges(vertices))) / 2

    return (ring_area(rings[0]) - math.fsum(map(ring_area, rings[1:]))) / 10_000


def feature(geometry, **properties):
    return {"type": "Feature", "geometry": geometry, "properties": properties}


def collection(features):
    return {"type": "FeatureCollection", "features": features}


def load_features(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    return sorted(data["features"], key=lambda item: item["properties"]["id"])


def write_json(path, data):
    with path.open("w", encoding="utf-8", newline="\n") as output:
        json.dump(data, output, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        output.write("\n")


def run(input_dir, output_dir):
    invalid_ids = []
    areas = {}
    clean_polygons = []
    bbox_index = []
    for item in load_features(input_dir / "polygons.geojson"):
        polygon_id = item["properties"]["id"]
        geometry = item["geometry"]
        rings = [tuple(tuple(position[:2]) for position in ring)
                 for ring in geometry["coordinates"]]
        if not rings or not all(map(valid_ring, rings)):
            invalid_ids.append(polygon_id)
            continue

        areas[polygon_id] = area_ha(rings)
        clean_polygons.append(feature(geometry, id=polygon_id, status="valid"))
        xs, ys = zip(*rings[0])
        bbox_index.append((min(xs), min(ys), max(xs), max(ys), polygon_id,
                           tuple(map(ring_edges, rings))))

    assignments = []
    assigned_points = []
    for item in load_features(input_dir / "points.geojson"):
        point_id = item["properties"]["id"]
        geometry = item["geometry"]
        x, y = geometry["coordinates"][:2]
        polygon_ids = [
            polygon_id
            for west, south, east, north, polygon_id, rings in bbox_index
            if west <= x <= east and south <= y <= north and polygon_covers(rings, (x, y))
        ]
        assignments.append({"id": point_id, "polygon_ids": polygon_ids})
        assigned_points.append(feature(geometry, id=point_id, polygon_ids=polygon_ids))

    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "report.json", {"invalid_polygon_ids": invalid_ids})
    write_json(output_dir / "assignments.json", {"points": assignments})
    write_json(output_dir / "areas_ha.json", areas)
    write_json(output_dir / "polygons_clean.geojson", collection(clean_polygons))
    write_json(output_dir / "points_assigned.geojson", collection(assigned_points))


if __name__ == "__main__":
    run(Path("input"), Path("out"))
