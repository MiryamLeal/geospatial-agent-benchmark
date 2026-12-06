"""Pipeline completo: validar polígonos, asignar puntos, calcular áreas y exportar.

Uso: python3 -B -m geoassign   (desde la raíz del escenario, o vía run.sh)
"""

import json
import os
import sys

from .geometry import bbox_contains, bbox_of, point_in_polygon_inclusive, ring_area_ha
from .validate import STATUS_INVALID, validate_polygon

AREA_DECIMALS = 6


def _scenario_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_geojson(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def process_polygons(features):
    """Devuelve (invalid_ids, valid) con valid = lista ordenada por id de dicts."""
    invalid_ids = []
    valid = []
    for feat in features:
        pid = feat["properties"]["id"]
        status, ring, _reason = validate_polygon(feat.get("geometry"))
        if status == STATUS_INVALID:
            invalid_ids.append(pid)
            continue
        valid.append({"id": pid, "status": status, "ring": ring, "bbox": bbox_of(ring)})
    valid.sort(key=lambda p: p["id"])
    invalid_ids.sort()
    return invalid_ids, valid


def assign_points(points, polygons):
    """Para cada punto, lista ordenada de ids de polígonos válidos que lo contienen (con borde)."""
    result = []
    for feat in points:
        pt = feat["geometry"]["coordinates"]
        pt = (float(pt[0]), float(pt[1]))
        hits = []
        for poly in polygons:  # ya ordenados por id
            if not bbox_contains(poly["bbox"], pt):
                continue
            if point_in_polygon_inclusive(pt, poly["ring"]):
                hits.append(poly["id"])
        result.append({"id": feat["properties"]["id"], "polygon_ids": hits, "feature": feat})
    result.sort(key=lambda r: r["id"])
    return result


def run(input_dir, out_dir):
    polygons_fc = load_geojson(os.path.join(input_dir, "polygons.geojson"))
    points_fc = load_geojson(os.path.join(input_dir, "points.geojson"))

    invalid_ids, valid = process_polygons(polygons_fc["features"])
    assigned = assign_points(points_fc["features"], valid)

    areas = {p["id"]: round(ring_area_ha(p["ring"]), AREA_DECIMALS) for p in valid}

    os.makedirs(out_dir, exist_ok=True)

    write_text(os.path.join(out_dir, "report.json"),
               dumps({"invalid_polygon_ids": invalid_ids}))

    write_text(os.path.join(out_dir, "assignments.json"),
               dumps({"points": [{"id": r["id"], "polygon_ids": r["polygon_ids"]}
                                 for r in assigned]}))

    write_text(os.path.join(out_dir, "areas_ha.json"), dumps(areas))

    clean_fc = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"id": p["id"], "status": p["status"]},
                "geometry": {"type": "Polygon", "coordinates": [[list(c) for c in p["ring"]]]},
            }
            for p in valid
        ],
    }
    write_text(os.path.join(out_dir, "polygons_clean.geojson"), dumps(clean_fc))

    points_out = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"id": r["id"], "polygon_ids": r["polygon_ids"]},
                "geometry": r["feature"]["geometry"],
            }
            for r in assigned
        ],
    }
    write_text(os.path.join(out_dir, "points_assigned.geojson"), dumps(points_out))

    return {
        "invalid_polygon_ids": invalid_ids,
        "valid_polygons": len(valid),
        "points": len(assigned),
    }


def main():
    root = _scenario_root()
    summary = run(os.path.join(root, "input"), os.path.join(root, "out"))
    sys.stdout.write(
        "invalid=%d valid=%d points=%d\n"
        % (len(summary["invalid_polygon_ids"]), summary["valid_polygons"], summary["points"])
    )
    return 0
