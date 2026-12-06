import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import geobench as g

def poly(ring): return {"type": "Polygon", "coordinates": [ring]}
SQ = [[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]

class Validation(unittest.TestCase):
    def test_valid(self): self.assertIsNotNone(g.validate_polygon(poly(SQ)))
    def test_unclosed(self): self.assertIsNone(g.validate_polygon(poly(SQ[:-1] + [[0, 0.5]])))
    def test_too_short(self): self.assertIsNone(g.validate_polygon(poly([[0, 0], [1, 0], [0, 0]])))
    def test_bowtie(self): self.assertIsNone(g.validate_polygon(poly([[0, 0], [1, 1], [1, 0], [0, 1], [0, 0]])))
    def test_not_polygon(self): self.assertIsNone(g.validate_polygon(None))

class Membership(unittest.TestCase):
    def setUp(self): self.r = g.validate_polygon(poly(SQ))
    def t(self, x, y): return g.point_in_polygon((g.to_int(x), g.to_int(y)), self.r)
    def test_inside(self): self.assertTrue(self.t(0.5, 0.5))
    def test_outside(self): self.assertFalse(self.t(1.5, 0.5))
    def test_edge(self): self.assertTrue(self.t(0.5, 0))
    def test_vertex(self): self.assertTrue(self.t(1, 1))
    def test_overlap_sorted(self):
        fc = {"features": [{"properties": {"id": i}, "geometry": poly(SQ)} for i in ("poly-002", "poly-001")]}
        pf = {"features": [{"properties": {"id": "pt-000001"}, "geometry": {"type": "Point", "coordinates": [0.5, 0.5]}},
                           {"properties": {"id": "pt-000002"}, "geometry": {"type": "Point", "coordinates": [5, 5]}}]}
        _, _, pts, _ = g.process(fc, pf)
        self.assertEqual(pts[0][2], ["poly-001", "poly-002"])
        self.assertEqual(pts[1][2], [])

class Area(unittest.TestCase):
    def test_area(self):
        # ~0.01° x 0.01° cerca de 25°N ≈ 1.0e6 m² * cos(25°)*1.11e5^2/1e4 ≈ 100 ha
        a = g.area_ha([[[-101, 25], [-100.99, 25], [-100.99, 25.01], [-101, 25.01], [-101, 25]]])
        self.assertAlmostEqual(a, 111.0 * 111.0 * 0.9063 * 0.01 * 0.01 * 100, delta=1.5)

class Export(unittest.TestCase):
    def test_export_deterministic(self):
        fc = {"features": [{"properties": {"id": "poly-001"}, "geometry": poly(SQ)}]}
        pf = {"features": [{"properties": {"id": "pt-000001"}, "geometry": {"type": "Point", "coordinates": [0.5, 0.5]}}]}
        res = []
        for _ in range(2):
            with tempfile.TemporaryDirectory() as d:
                g.write_outputs(d, *g.process(fc, pf))
                res.append({n: open(os.path.join(d, n), "rb").read() for n in sorted(os.listdir(d))})
        self.assertEqual(res[0], res[1])
        self.assertEqual(set(res[0]), {"report.json", "assignments.json", "areas_ha.json",
                                       "polygons_clean.geojson", "points_assigned.geojson"})
        self.assertEqual(json.loads(res[0]["assignments.json"]), {"points": [{"id": "pt-000001", "polygon_ids": ["poly-001"]}]})
        self.assertEqual(json.loads(res[0]["polygons_clean.geojson"])["features"][0]["properties"]["status"], "valid")

if __name__ == "__main__": unittest.main()
