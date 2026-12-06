import json
import math
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from pipeline import area_ha, collection, contains, feature, run, valid_ring


SQUARE = ((-101, 25), (-100, 25), (-100, 26), (-101, 26), (-101, 25))


class GeometryTests(unittest.TestCase):
    def test_validates_ring_structure_and_intersections(self):
        self.assertTrue(valid_ring(SQUARE))
        self.assertFalse(valid_ring(SQUARE[:-1]))
        self.assertFalse(valid_ring((SQUARE[0], SQUARE[1], SQUARE[0])))
        bow_tie = (SQUARE[0], SQUARE[2], SQUARE[1], SQUARE[3], SQUARE[0])
        self.assertFalse(valid_ring(bow_tie))
        backtrack = ((0, 0), (2, 0), (1, 0), (2, 2), (0, 0))
        self.assertFalse(valid_ring(backtrack))

    def test_contains_interior_edges_and_vertices(self):
        for point in ((-100.5, 25.5), (-101, 25.5), (-100.5, 25), SQUARE[0]):
            with self.subTest(point=point):
                self.assertTrue(contains(point, (SQUARE,)))
        self.assertFalse(contains((-101.1, 25), (SQUARE,)))

    def test_contains_exact_decimal_on_slanted_edge(self):
        triangle = tuple((Decimal(x), Decimal(y)) for x, y in
                         (("0.1", "0.2"), ("0.4", "0.5"), ("0.4", "0.2"),
                          ("0.1", "0.2")))
        self.assertTrue(contains((Decimal("0.2"), Decimal("0.3")), (triangle,)))
        self.assertFalse(contains((Decimal("0.2"), Decimal("0.300000001")), (triangle,)))

    def test_area_in_hectares_and_independent_of_winding(self):
        ring = ((-101, 25), (-100.99, 25), (-100.99, 25.01),
                (-101, 25.01), (-101, 25))
        # For this small rectangle, the spherical latitude-band area agrees
        # closely with the area enclosed by its straight projected edges.
        expected = (6371008.7714 ** 2 * math.radians(0.01)
                    * (math.sin(math.radians(25.01)) - math.sin(math.radians(25)))
                    / 10_000)
        self.assertAlmostEqual(area_ha((ring,)), expected, delta=0.00001)
        self.assertAlmostEqual(area_ha((ring[::-1],)), expected, delta=0.00001)


class ExportTests(unittest.TestCase):
    def test_exports_sorted_consistent_results(self):
        square = {"type": "Polygon", "coordinates": [SQUARE]}
        invalid = {"type": "Polygon", "coordinates": [SQUARE[:-1]]}
        vertex = {"type": "Point", "coordinates": SQUARE[0]}
        outside = {"type": "Point", "coordinates": [-102, 25]}

        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temporary:
            path = Path(temporary)
            source, output = path / "input", path / "out"
            source.mkdir()
            polygons = [feature(square, id="poly-003"), feature(invalid, id="poly-002"),
                        feature(square, id="poly-001")]
            points = [feature(outside, id="pt-000002"), feature(vertex, id="pt-000001")]
            for filename, features in (("polygons.geojson", polygons), ("points.geojson", points)):
                (source / filename).write_text(json.dumps(collection(features)), encoding="utf-8")
            run(source, output)
            files = {file.name: json.loads(file.read_text(encoding="utf-8"))
                     for file in output.iterdir()}

        self.assertEqual(files.keys(), {"report.json", "assignments.json", "areas_ha.json",
                                        "polygons_clean.geojson", "points_assigned.geojson"})
        self.assertEqual(files["report.json"], {"invalid_polygon_ids": ["poly-002"]})
        self.assertEqual(list(files["areas_ha.json"]), ["poly-001", "poly-003"])
        assignments = [{"id": "pt-000001", "polygon_ids": ["poly-001", "poly-003"]},
                       {"id": "pt-000002", "polygon_ids": []}]
        self.assertEqual(files["assignments.json"], {"points": assignments})
        self.assertEqual(files["points_assigned.geojson"], collection([
            feature({"type": "Point", "coordinates": list(vertex["coordinates"])}, **assignments[0]),
            feature(outside, **assignments[1]),
        ]))
        self.assertEqual(files["polygons_clean.geojson"], collection([
            feature({"type": "Polygon", "coordinates": [[list(p) for p in SQUARE]]},
                    id=identifier, status="valid")
            for identifier in ("poly-001", "poly-003")
        ]))
