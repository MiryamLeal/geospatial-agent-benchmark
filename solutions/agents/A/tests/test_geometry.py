import math
import unittest

from geoassign.geometry import (
    EARTH_RADIUS_M,
    bbox_contains,
    bbox_of,
    point_in_polygon_inclusive,
    project_laea,
    ring_area_ha,
)

UNIT_SQUARE = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0), (0.0, 0.0)]


class BoundaryInclusionTests(unittest.TestCase):
    def test_interior_point_is_inside(self):
        self.assertTrue(point_in_polygon_inclusive((0.5, 0.5), UNIT_SQUARE))

    def test_exterior_point_is_outside(self):
        self.assertFalse(point_in_polygon_inclusive((1.5, 0.5), UNIT_SQUARE))

    def test_point_on_edge_counts_as_inside(self):
        self.assertTrue(point_in_polygon_inclusive((0.5, 0.0), UNIT_SQUARE))
        self.assertTrue(point_in_polygon_inclusive((1.0, 0.25), UNIT_SQUARE))

    def test_point_on_vertex_counts_as_inside(self):
        self.assertTrue(point_in_polygon_inclusive((0.0, 0.0), UNIT_SQUARE))
        self.assertTrue(point_in_polygon_inclusive((1.0, 1.0), UNIT_SQUARE))

    def test_point_just_outside_edge_is_outside(self):
        self.assertFalse(point_in_polygon_inclusive((0.5, -1e-6), UNIT_SQUARE))

    def test_bbox_prefilter_includes_border(self):
        box = bbox_of(UNIT_SQUARE)
        self.assertEqual(box, (0.0, 0.0, 1.0, 1.0))
        self.assertTrue(bbox_contains(box, (1.0, 0.5)))
        self.assertFalse(bbox_contains(box, (1.1, 0.5)))


class AreaTests(unittest.TestCase):
    def test_projection_center_maps_to_origin(self):
        x, y = project_laea(-101.0, 25.0)
        self.assertAlmostEqual(x, 0.0, places=6)
        self.assertAlmostEqual(y, 0.0, places=6)

    def test_small_square_area_matches_equal_area_expectation(self):
        # Cuadrado de 0.01° x 0.01° cerca del centro: ~ (R * 0.01 * pi/180)^2 * cos(lat)
        # con la proyección LAEA la superficie es muy cercana a la de la esfera.
        ring = [(-101.0, 25.0), (-100.99, 25.0), (-100.99, 25.01), (-101.0, 25.01), (-101.0, 25.0)]
        ha = ring_area_ha(ring)
        expected_m2 = (EARTH_RADIUS_M * math.radians(0.01)) ** 2 * math.cos(math.radians(25.005))
        self.assertAlmostEqual(ha, expected_m2 / 10000.0, delta=expected_m2 / 10000.0 * 1e-3)

    def test_area_is_in_hectares_not_degrees(self):
        ha = ring_area_ha(UNIT_SQUARE)
        # Un grado² cerca de 25°N ronda los 1.2e4 km² → cifra enorme en hectáreas, no ~1.
        self.assertGreater(ha, 1e6)

    def test_area_independent_of_orientation(self):
        ccw = ring_area_ha(UNIT_SQUARE)
        cw = ring_area_ha(list(reversed(UNIT_SQUARE)))
        self.assertAlmostEqual(ccw, cw, places=9)


if __name__ == "__main__":
    unittest.main()
