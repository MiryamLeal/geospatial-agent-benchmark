import json
import math
import os
import shutil
import sys
import tempfile
import unittest
from decimal import Decimal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import geobench as gb  # noqa: E402


def D(*vals):
    return [Decimal(str(v)) for v in vals]


def geom(ring_coords, holes=()):
    rings = [[D(x, y) for x, y in ring_coords]]
    for h in holes:
        rings.append([D(x, y) for x, y in h])
    return {"type": "Polygon", "coordinates": rings}


SQUARE = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]


def fc(features):
    return {"type": "FeatureCollection", "features": features}


def poly_feature(pid, ring, holes=()):
    return {"type": "Feature", "properties": {"id": pid},
            "geometry": geom(ring, holes)}


def point_feature(pid, x, y):
    return {"type": "Feature", "properties": {"id": pid},
            "geometry": {"type": "Point", "coordinates": D(x, y)}}


class ValidationTests(unittest.TestCase):
    def check(self, g, exp=0):
        return gb.validate_polygon(g, exp)[0]

    def test_valid_square(self):
        self.assertIsNone(self.check(geom(SQUARE)))

    def test_unclosed_ring(self):
        self.assertEqual(self.check(geom(SQUARE[:-1])), "ring not closed")

    def test_too_few_positions(self):
        self.assertEqual(self.check(geom([(0, 0), (1, 0), (0, 0)])),
                         "ring has fewer than 4 positions")

    def test_bowtie_self_intersection(self):
        bowtie = [(0, 0), (1, 1), (1, 0), (0, 1), (0, 0)]
        self.assertEqual(self.check(geom(bowtie)), "ring self-intersects")

    def test_asymmetric_bowtie(self):
        bowtie = [(0, 0), (2, 1), (2, 0), (0, 3), (0, 0)]
        self.assertEqual(self.check(geom(bowtie)), "ring self-intersects")

    def test_spike_is_invalid(self):
        spike = [(0, 0), (2, 0), (3, 0), (1, 0), (1, 1), (0, 0)]
        self.assertIsNotNone(self.check(geom(spike)))

    def test_vertex_touching_edge_is_invalid(self):
        ring = [(0, 0), (4, 0), (4, 4), (2, 0), (0, 4), (0, 0)]
        self.assertEqual(self.check(geom(ring)), "ring self-intersects")

    def test_collinear_degenerate(self):
        self.assertIsNotNone(self.check(geom([(0, 0), (1, 0), (2, 0), (0, 0)])))

    def test_repeated_vertex_tolerated(self):
        ring = [(0, 0), (1, 0), (1, 0), (1, 1), (0, 1), (0, 0)]
        self.assertIsNone(self.check(geom(ring)))

    def test_not_a_polygon(self):
        self.assertIsNotNone(self.check({"type": "Point",
                                         "coordinates": D(0, 0)}))

    def test_hole_inside_ok_and_crossing_invalid(self):
        big = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
        hole = [(2, 2), (4, 2), (4, 4), (2, 4), (2, 2)]
        self.assertIsNone(self.check(geom(big, [hole])))
        crossing = [(8, 2), (12, 2), (12, 4), (8, 4), (8, 2)]
        self.assertIsNotNone(self.check(geom(big, [crossing])))
        outside = [(20, 2), (24, 2), (24, 4), (20, 4), (20, 2)]
        self.assertIsNotNone(self.check(geom(big, [outside])))


class MembershipTests(unittest.TestCase):
    def setUp(self):
        self.ring = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]

    def test_inside_outside(self):
        self.assertTrue(gb.point_in_polygon((5, 5), [self.ring]))
        self.assertFalse(gb.point_in_polygon((11, 5), [self.ring]))
        self.assertFalse(gb.point_in_polygon((-1, -1), [self.ring]))

    def test_edge_and_vertex_count_as_inside(self):
        for p in [(0, 5), (10, 5), (5, 0), (5, 10), (0, 0), (10, 10)]:
            self.assertTrue(gb.point_in_polygon(p, [self.ring]), p)

    def test_on_line_extension_is_outside(self):
        self.assertFalse(gb.point_in_polygon((15, 0), [self.ring]))
        self.assertFalse(gb.point_in_polygon((0, 12), [self.ring]))

    def test_diagonal_edge_exact(self):
        tri = [(0, 0), (10, 0), (0, 10), (0, 0)]
        self.assertTrue(gb.point_in_polygon((5, 5), [tri]))
        self.assertFalse(gb.point_in_polygon((6, 5), [tri]))

    def test_concave_ray_through_vertex(self):
        ring = [(0, 0), (10, 0), (10, 10), (5, 5), (0, 10), (0, 0)]
        self.assertTrue(gb.point_in_polygon((2, 5), [ring]))
        self.assertFalse(gb.point_in_polygon((5, 8), [ring]))
        self.assertTrue(gb.point_in_polygon((5, 5), [ring]))

    def test_hole(self):
        hole = [(4, 4), (6, 4), (6, 6), (4, 6), (4, 4)]
        self.assertFalse(gb.point_in_polygon((5, 5), [self.ring, hole]))
        self.assertTrue(gb.point_in_polygon((4, 5), [self.ring, hole]))
        self.assertTrue(gb.point_in_polygon((2, 2), [self.ring, hole]))

    def test_decimal_boundary_point_exact(self):
        # 0.1 + 0.2 style coordinates: boundary must be detected exactly.
        polys = fc([poly_feature("poly-001", [(0.1, 0.1), (0.3, 0.1),
                                              (0.3, 0.3), (0.1, 0.3),
                                              (0.1, 0.1)])])
        pts = fc([point_feature("pt-000001", 0.2, 0.1),
                  point_feature("pt-000002", 0.3, 0.3),
                  point_feature("pt-000003", 0.300000001, 0.2)])
        res = gb.process(polys, pts)
        got = {pid: hits for pid, hits, _ in res["assignments"]}
        self.assertEqual(got["pt-000001"], ["poly-001"])
        self.assertEqual(got["pt-000002"], ["poly-001"])
        self.assertEqual(got["pt-000003"], [])

    def test_grid_index_matches_bruteforce(self):
        items = [("a", (0, 0, 5, 5)), ("b", (3, 3, 9, 9)), ("c", (20, 20, 30, 30))]
        idx = gb.GridIndex(items, cells_per_side=4)
        for x in range(-2, 33):
            for y in range(-2, 33):
                brute = [k for k, b in items
                         if b[0] <= x <= b[2] and b[1] <= y <= b[3]]
                self.assertEqual(sorted(idx.query((x, y))), brute, (x, y))


class AreaTests(unittest.TestCase):
    def test_projection_centre_is_origin(self):
        x, y = gb.laea_forward(gb.LAEA_LON0, gb.LAEA_LAT0)
        self.assertAlmostEqual(x, 0.0, places=6)
        self.assertAlmostEqual(y, 0.0, places=6)

    def test_spherical_cap_area(self):
        # Cell of 0.01 x 0.01 degrees near the centre vs exact spherical area.
        lon0, lat0, d = -101.005, 24.995, 0.01
        ring = [[lon0, lat0], [lon0 + d, lat0], [lon0 + d, lat0 + d],
                [lon0, lat0 + d], [lon0, lat0]]
        r = gb.EARTH_RADIUS_M
        exact = (r * r * math.radians(d)
                 * (math.sin(math.radians(lat0 + d))
                    - math.sin(math.radians(lat0))))
        got = gb.polygon_area_m2([ring])
        self.assertLess(abs(got - exact) / exact, 1e-6)

    def test_hectares_and_hole(self):
        lon, lat, d = -101.0, 25.0, 0.01
        shell = [[lon, lat], [lon + d, lat], [lon + d, lat + d],
                 [lon, lat + d], [lon, lat]]
        hole = [[lon + 0.0025, lat + 0.0025], [lon + 0.0025, lat + 0.0075],
                [lon + 0.0075, lat + 0.0075], [lon + 0.0075, lat + 0.0025],
                [lon + 0.0025, lat + 0.0025]]
        full = gb.polygon_area_ha([shell])
        holed = gb.polygon_area_ha([shell, hole])
        self.assertAlmostEqual(full, gb.polygon_area_m2([shell]) / 1e4, 5)
        self.assertAlmostEqual(holed / full, 0.75, 3)
        # ~1.0 km x 1.1 km cell -> roughly 112 ha
        self.assertTrue(100 < full < 125, full)

    def test_orientation_independent(self):
        ring = [[-101.0, 25.0], [-100.99, 25.0], [-100.99, 25.01], [-101.0, 25.0]]
        self.assertEqual(gb.polygon_area_ha([ring]),
                         gb.polygon_area_ha([list(reversed(ring))]))


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(dir=ROOT, prefix=".tmp_test_")
        self.inp = os.path.join(self.tmp, "input")
        os.makedirs(self.inp)
        polys = fc([
            poly_feature("poly-002", [(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)]),
            poly_feature("poly-001", [(1, 1), (3, 1), (3, 3), (1, 3), (1, 1)]),
            poly_feature("poly-003", [(0, 0), (1, 1), (1, 0), (0, 1), (0, 0)]),
            poly_feature("poly-004", [(5, 5), (6, 5), (6, 6), (5, 6)]),
        ])
        pts = fc([
            point_feature("pt-000003", 1.5, 1.5),
            point_feature("pt-000001", 0.5, 0.5),
            point_feature("pt-000002", 10, 10),
            point_feature("pt-000004", 3, 2),
        ])
        for name, obj in [("polygons.geojson", polys), ("points.geojson", pts)]:
            with open(os.path.join(self.inp, name), "w", encoding="utf-8") as fh:
                fh.write(json.dumps(gb._plain(obj)))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_once(self, out_name):
        out = os.path.join(self.tmp, out_name)
        with open(os.devnull, "w") as devnull:
            old = sys.stdout
            sys.stdout = devnull
            try:
                gb.main(["--input", self.inp, "--output", out])
            finally:
                sys.stdout = old
        return out

    def load(self, out, name):
        with open(os.path.join(out, name), encoding="utf-8") as fh:
            return json.load(fh)

    def test_outputs(self):
        out = self.run_once("out")
        self.assertEqual(self.load(out, "report.json"),
                         {"invalid_polygon_ids": ["poly-003", "poly-004"]})
        assign = self.load(out, "assignments.json")["points"]
        self.assertEqual([a["id"] for a in assign],
                         ["pt-000001", "pt-000002", "pt-000003", "pt-000004"])
        self.assertEqual(assign[0]["polygon_ids"], ["poly-002"])
        self.assertEqual(assign[1]["polygon_ids"], [])
        self.assertEqual(assign[2]["polygon_ids"], ["poly-001", "poly-002"])
        self.assertEqual(assign[3]["polygon_ids"], ["poly-001"])

        areas = self.load(out, "areas_ha.json")
        self.assertEqual(sorted(areas), ["poly-001", "poly-002"])
        self.assertTrue(all(v > 0 for v in areas.values()))

        clean = self.load(out, "polygons_clean.geojson")
        self.assertEqual(clean["type"], "FeatureCollection")
        self.assertEqual([f["properties"]["id"] for f in clean["features"]],
                         ["poly-001", "poly-002"])
        for f in clean["features"]:
            self.assertIn(f["properties"]["status"], ("valid", "repaired"))
            self.assertEqual(f["geometry"]["type"], "Polygon")

        pts = self.load(out, "points_assigned.geojson")
        self.assertEqual(pts["type"], "FeatureCollection")
        self.assertEqual(len(pts["features"]), 4)
        by_id = {a["id"]: a["polygon_ids"] for a in assign}
        for f in pts["features"]:
            self.assertEqual(f["geometry"]["type"], "Point")
            self.assertEqual(f["properties"]["polygon_ids"],
                             by_id[f["properties"]["id"]])

    def test_byte_identical_reruns(self):
        a = self.run_once("out_a")
        b = self.run_once("out_b")
        names = sorted(os.listdir(a))
        self.assertEqual(names, sorted(os.listdir(b)))
        self.assertEqual(len(names), 5)
        for name in names:
            with open(os.path.join(a, name), "rb") as fa, \
                    open(os.path.join(b, name), "rb") as fb:
                self.assertEqual(fa.read(), fb.read(), name)


if __name__ == "__main__":
    unittest.main()
