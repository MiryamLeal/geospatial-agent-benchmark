"""Validate polygons, assign points and export areas and GeoJSON."""

import json
import math
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


EARTH_RADIUS_M = 6371008.7714
CENTER_LON, CENTER_LAT = map(math.radians, (-101.0, 25.0))
CENTER_SIN = math.sin(CENTER_LAT)
CENTER_COS = math.cos(CENTER_LAT)

OUTSIDE, BOUNDARY, INSIDE = range(3)


def orientation(a, b, point):
    return (b[0] - a[0]) * (point[1] - a[1]) - (b[1] - a[1]) * (point[0] - a[0])


def within_segment_bounds(a, b, point):
    return all(min(start, end) <= value <= max(start, end)
               for start, end, value in zip(a, b, point))


def segments_intersect(a, b, c, d):
    ab_c, ab_d = orientation(a, b, c), orientation(a, b, d)
    cd_a, cd_b = orientation(c, d, a), orientation(c, d, b)
    if ab_c == 0 and within_segment_bounds(a, b, c):
        return True
    if ab_d == 0 and within_segment_bounds(a, b, d):
        return True
    if cd_a == 0 and within_segment_bounds(c, d, a):
        return True
    if cd_b == 0 and within_segment_bounds(c, d, b):
        return True
    return ab_c * ab_d < 0 and cd_a * cd_b < 0


def valid_ring(ring):
    if len(ring) < 4 or ring[0] != ring[-1]:
        return False

    vertices = ring[:-1]
    if len(set(vertices)) != len(vertices):
        return False

    # Adjacent edges may share their vertex but must not double back.
    for index, vertex in enumerate(vertices):
        previous, following = vertices[index - 1], ring[index + 1]
        if orientation(previous, vertex, following) == 0 and (
            within_segment_bounds(previous, vertex, following)
            or within_segment_bounds(vertex, following, previous)
        ):
            return False

    edges = list(zip(ring, ring[1:]))
    for index, (a, b) in enumerate(edges):
        stop = len(edges) - 1 if index == 0 else len(edges)
        for other in range(index + 2, stop):
            if segments_intersect(a, b, *edges[other]):
                return False
    return True


def ring_location(point, ring):
    inside = False
    for a, b in zip(ring, ring[1:]):
        turn = orientation(a, b, point)
        if turn == 0 and within_segment_bounds(a, b, point):
            return BOUNDARY
        # Count a ray crossing once at a vertex using a half-open y interval.
        if (a[1] > point[1]) != (b[1] > point[1]):
            if (turn > 0) == (b[1] > a[1]):
                inside = not inside
    return INSIDE if inside else OUTSIDE


def contains(point, rings):
    shell, *holes = rings
    return (ring_location(point, shell) != OUTSIDE
            and all(ring_location(point, hole) != INSIDE for hole in holes))


def project(point):
    lon, lat = map(math.radians, point)
    delta_lon = lon - CENTER_LON
    sin_lat, cos_lat = math.sin(lat), math.cos(lat)
    cos_delta = math.cos(delta_lon)
    scale = EARTH_RADIUS_M * math.sqrt(
        2 / (1 + CENTER_SIN * sin_lat + CENTER_COS * cos_lat * cos_delta)
    )
    return (scale * cos_lat * math.sin(delta_lon),
            scale * (CENTER_COS * sin_lat - CENTER_SIN * cos_lat * cos_delta))


def projected_ring_area(ring):
    projected = [project(point) for point in ring]
    origin_x, origin_y = projected[0]
    vertices = [(x - origin_x, y - origin_y) for x, y in projected]
    twice_area = math.fsum(x1 * y2 - x2 * y1
                           for (x1, y1), (x2, y2) in zip(vertices, vertices[1:]))
    return abs(twice_area) / 2


def area_ha(rings):
    shell, *holes = rings
    return (projected_ring_area(shell) - math.fsum(map(projected_ring_area, holes))) / 10_000


@dataclass(frozen=True)
class Candidate:
    identifier: str
    rings: tuple
    min_x: Decimal
    min_y: Decimal
    max_x: Decimal
    max_y: Decimal

    @classmethod
    def from_rings(cls, identifier, rings):
        xs, ys = zip(*rings[0])
        return cls(identifier, rings, min(xs), min(ys), max(xs), max(ys))

    def covers(self, point):
        x, y = point
        return (self.min_x <= x <= self.max_x and self.min_y <= y <= self.max_y
                and contains(point, self.rings))


def read_features(path):
    with path.open(encoding="utf-8") as source:
        features = json.load(source, parse_float=Decimal)["features"]
    return sorted(features, key=lambda feature: feature["properties"]["id"])


def write_json(path, data):
    with path.open("w", encoding="utf-8", newline="\n") as output:
        json.dump(data, output, default=float, ensure_ascii=False,
                  allow_nan=False, separators=(",", ":"))
        output.write("\n")


def feature(geometry, **properties):
    return {"type": "Feature", "geometry": geometry, "properties": properties}


def collection(features):
    return {"type": "FeatureCollection", "features": features}


def run(input_dir, out_dir):
    invalid_ids, candidates, polygons_clean = [], [], []
    areas = {}
    for polygon in read_features(input_dir / "polygons.geojson"):
        identifier = polygon["properties"]["id"]
        geometry = polygon["geometry"]
        rings = tuple(tuple(tuple(position) for position in ring)
                      for ring in geometry["coordinates"])
        if not rings or not all(map(valid_ring, rings)):
            invalid_ids.append(identifier)
            continue
        candidates.append(Candidate.from_rings(identifier, rings))
        areas[identifier] = area_ha(rings)
        polygons_clean.append(feature(geometry, id=identifier, status="valid"))

    assignments, points_assigned = [], []
    for point in read_features(input_dir / "points.geojson"):
        identifier = point["properties"]["id"]
        geometry = point["geometry"]
        position = geometry["coordinates"]
        polygon_ids = [candidate.identifier for candidate in candidates
                       if candidate.covers(position)]
        assignments.append({"id": identifier, "polygon_ids": polygon_ids})
        points_assigned.append(feature(geometry, id=identifier, polygon_ids=polygon_ids))

    out_dir.mkdir(exist_ok=True)
    write_json(out_dir / "report.json", {"invalid_polygon_ids": invalid_ids})
    write_json(out_dir / "assignments.json", {"points": assignments})
    write_json(out_dir / "areas_ha.json", areas)
    write_json(out_dir / "polygons_clean.geojson", collection(polygons_clean))
    write_json(out_dir / "points_assigned.geojson", collection(points_assigned))


if __name__ == "__main__":
    run(Path("input"), Path("out"))
