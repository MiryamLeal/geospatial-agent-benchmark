import json
import tempfile
import unittest
from pathlib import Path

from process import area_ha, polygon_covers, ring_edges, run, valid_ring, write_json


SQUARE = ((0, 0), (2, 0), (2, 2), (0, 2), (0, 0))


def input_feature(identifier, kind, coordinates):
    return {
        "type": "Feature",
        "geometry": {"type": kind, "coordinates": coordinates},
        "properties": {"id": identifier},
    }


class GeometryTests(unittest.TestCase):
    def test_validates_rings(self):
        self.assertTrue(valid_ring(SQUARE))
        for ring in (
            SQUARE[:-1],
            ((0, 0), (1, 1), (0, 0)),
            ((0, 0), (2, 2), (0, 2), (2, 0), (0, 0)),
            ((0, 0), (2, 0), (1, 0), (2, 2), (0, 0)),
        ):
            with self.subTest(ring=ring):
                self.assertFalse(valid_ring(ring))

    def test_boundary_vertices_and_holes(self):
        hole = ((0.5, 0.5), (1.5, 0.5), (1.5, 1.5), (0.5, 1.5), (0.5, 0.5))
        rings = tuple(map(ring_edges, (SQUARE, hole)))
        for point in ((0, 0), (1, 0), (0, 1), (1, 0.5), (0.25, 0.25)):
            with self.subTest(point=point):
                self.assertTrue(polygon_covers(rings, point))
        for point in ((1, 1), (2.01, 1), (-1, 0)):
            with self.subTest(point=point):
                self.assertFalse(polygon_covers(rings, point))

    def test_decimal_point_on_sloped_edge(self):
        ring = ((-101.03, 25.01), (-101.01, 25.03), (-101.01, 25.01), (-101.03, 25.01))
        self.assertTrue(polygon_covers((ring_edges(ring),), (-101.02, 25.02)))
        self.assertFalse(polygon_covers((ring_edges(ring),), (-101.02, 25.020000001)))

    def test_area_in_hectares(self):
        # Small rectangle around the projection center, about 101 by 111 m.
        ring = ((-101, 25), (-100.999, 25), (-100.999, 25.001),
                (-101, 25.001), (-101, 25))
        self.assertAlmostEqual(area_ha([ring]), 1.12057, places=4)
        self.assertEqual(area_ha([ring]), area_ha([ring[::-1]]))


class ExportTests(unittest.TestCase):
    def test_all_exports_and_reproducibility(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
            root = Path(temp)
            inputs = root / "input"
            inputs.mkdir()
            polygons = [
                input_feature("poly-003", "Polygon", [SQUARE[:-1]]),
                input_feature("poly-002", "Polygon", [SQUARE]),
                input_feature("poly-001", "Polygon", [SQUARE]),
            ]
            points = [
                input_feature("pt-000002", "Point", (3, 3)),
                input_feature("pt-000001", "Point", (0, 1)),
            ]
            for filename, features in (("polygons.geojson", polygons), ("points.geojson", points)):
                write_json(inputs / filename, {"type": "FeatureCollection", "features": features})

            output = root / "out"
            run(inputs, output)
            expected_names = {"report.json", "assignments.json", "areas_ha.json",
                              "polygons_clean.geojson", "points_assigned.geojson"}
            first = {path.name: path.read_bytes() for path in output.iterdir()}
            self.assertEqual(set(first), expected_names)
            self.assertEqual(json.loads(first["report.json"]), {"invalid_polygon_ids": ["poly-003"]})
            expected_points = [
                {"id": "pt-000001", "polygon_ids": ["poly-001", "poly-002"]},
                {"id": "pt-000002", "polygon_ids": []},
            ]
            self.assertEqual(json.loads(first["assignments.json"]), {"points": expected_points})
            areas = json.loads(first["areas_ha.json"])
            self.assertEqual(list(areas), ["poly-001", "poly-002"])
            self.assertTrue(all(area > 0 for area in areas.values()))
            for filename, expected, originals in (
                ("polygons_clean.geojson", [
                    {"id": "poly-001", "status": "valid"},
                    {"id": "poly-002", "status": "valid"},
                ], polygons[:0:-1]),
                ("points_assigned.geojson", expected_points, points[::-1]),
            ):
                exported = json.loads(first[filename])
                self.assertEqual(exported["type"], "FeatureCollection")
                self.assertEqual([item["properties"] for item in exported["features"]], expected)
                self.assertEqual([item["geometry"] for item in exported["features"]],
                                 [json.loads(json.dumps(item["geometry"])) for item in originals])

            second_output = root / "second"
            run(inputs, second_output)
            self.assertEqual(first, {path.name: path.read_bytes() for path in second_output.iterdir()})
