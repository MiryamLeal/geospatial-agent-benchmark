import json
import os
import tempfile
import unittest

from geoassign.pipeline import run

HERE = os.path.dirname(os.path.abspath(__file__))


def square(lon0, lat0, size, pid):
    ring = [[lon0, lat0], [lon0 + size, lat0], [lon0 + size, lat0 + size],
            [lon0, lat0 + size], [lon0, lat0]]
    return {"type": "Feature", "properties": {"id": pid},
            "geometry": {"type": "Polygon", "coordinates": [ring]}}


def point(lon, lat, pid):
    return {"type": "Feature", "properties": {"id": pid},
            "geometry": {"type": "Point", "coordinates": [lon, lat]}}


def fc(features):
    return {"type": "FeatureCollection", "features": features}


def read_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


class PipelineExportTests(unittest.TestCase):
    def setUp(self):
        # Directorio temporal dentro de tests/ para no escribir fuera del escenario.
        self._tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.base = self._tmp.name
        self.input = os.path.join(self.base, "input")
        self.out = os.path.join(self.base, "out")
        os.makedirs(self.input)

        polys = [
            square(0.0, 0.0, 1.0, "poly-001"),
            square(0.5, 0.5, 1.0, "poly-002"),        # solapa con poly-001
            square(10.0, 10.0, 1.0, "poly-003"),
            {"type": "Feature", "properties": {"id": "poly-004"},   # bowtie inválido
             "geometry": {"type": "Polygon",
                          "coordinates": [[[20, 20], [21, 21], [21, 20], [20, 21], [20, 20]]]}},
            square(30.0, 30.0, 1.0, "poly-005"),
        ]
        # poly-005 sin cerrar → reparado
        polys[4]["geometry"]["coordinates"][0] = polys[4]["geometry"]["coordinates"][0][:-1]
        pts = [
            point(0.25, 0.25, "pt-000002"),   # sólo poly-001
            point(0.75, 0.75, "pt-000001"),   # poly-001 y poly-002
            point(1.0, 0.5, "pt-000003"),     # borde derecho de poly-001; borde inferior de poly-002
            point(5.0, 5.0, "pt-000004"),     # ninguno
            point(10.0, 10.0, "pt-000005"),   # vértice de poly-003
            point(20.5, 20.5, "pt-000006"),   # dentro del bowtie inválido → no cuenta
            point(30.5, 30.5, "pt-000007"),   # poly-005 reparado
        ]
        with open(os.path.join(self.input, "polygons.geojson"), "w", encoding="utf-8") as fh:
            json.dump(fc(polys), fh)
        with open(os.path.join(self.input, "points.geojson"), "w", encoding="utf-8") as fh:
            json.dump(fc(pts), fh)

        run(self.input, self.out)

    def tearDown(self):
        self._tmp.cleanup()

    def test_report_lists_only_unrepairable_polygons(self):
        report = read_json(os.path.join(self.out, "report.json"))
        self.assertEqual(report, {"invalid_polygon_ids": ["poly-004"]})

    def test_assignments_include_border_and_overlaps_sorted(self):
        data = read_json(os.path.join(self.out, "assignments.json"))["points"]
        self.assertEqual([p["id"] for p in data], sorted(p["id"] for p in data))
        by_id = {p["id"]: p["polygon_ids"] for p in data}
        self.assertEqual(by_id["pt-000001"], ["poly-001", "poly-002"])
        self.assertEqual(by_id["pt-000002"], ["poly-001"])
        self.assertEqual(by_id["pt-000003"], ["poly-001", "poly-002"])  # bordes de ambos
        self.assertEqual(by_id["pt-000004"], [])
        self.assertEqual(by_id["pt-000005"], ["poly-003"])   # vértice cuenta como dentro
        self.assertEqual(by_id["pt-000006"], [])             # polígono inválido excluido
        self.assertEqual(by_id["pt-000007"], ["poly-005"])

    def test_areas_only_for_valid_polygons(self):
        areas = read_json(os.path.join(self.out, "areas_ha.json"))
        self.assertEqual(sorted(areas), ["poly-001", "poly-002", "poly-003", "poly-005"])
        self.assertTrue(all(v > 0 for v in areas.values()))

    def test_clean_polygons_have_status(self):
        clean = read_json(os.path.join(self.out, "polygons_clean.geojson"))
        status = {f["properties"]["id"]: f["properties"]["status"] for f in clean["features"]}
        self.assertEqual(status, {"poly-001": "valid", "poly-002": "valid",
                                  "poly-003": "valid", "poly-005": "repaired"})
        self.assertEqual(clean["type"], "FeatureCollection")

    def test_points_geojson_matches_assignments(self):
        assigned = read_json(os.path.join(self.out, "points_assigned.geojson"))
        self.assertEqual(len(assigned["features"]), 7)
        for feat in assigned["features"]:
            self.assertEqual(feat["geometry"]["type"], "Point")
            self.assertIsInstance(feat["properties"]["polygon_ids"], list)
        by_id = {f["properties"]["id"]: f["properties"]["polygon_ids"] for f in assigned["features"]}
        assignments = read_json(os.path.join(self.out, "assignments.json"))["points"]
        self.assertEqual(by_id, {p["id"]: p["polygon_ids"] for p in assignments})

    def test_output_is_deterministic(self):
        first = {}
        for name in sorted(os.listdir(self.out)):
            with open(os.path.join(self.out, name), "rb") as fh:
                first[name] = fh.read()
        run(self.input, self.out)
        for name, content in first.items():
            with open(os.path.join(self.out, name), "rb") as fh:
                self.assertEqual(fh.read(), content, name)


if __name__ == "__main__":
    unittest.main()
