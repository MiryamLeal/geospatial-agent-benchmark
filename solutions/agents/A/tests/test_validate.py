import unittest

from geoassign.validate import STATUS_INVALID, STATUS_REPAIRED, STATUS_VALID, validate_polygon

SQUARE = [[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]


def poly(ring):
    return {"type": "Polygon", "coordinates": [ring]}


class ValidatePolygonTests(unittest.TestCase):
    def test_closed_simple_ring_is_valid(self):
        status, ring, reason = validate_polygon(poly(SQUARE))
        self.assertEqual(status, STATUS_VALID)
        self.assertEqual(ring[0], ring[-1])
        self.assertIsNone(reason)

    def test_unclosed_ring_is_repaired_by_closing(self):
        status, ring, _ = validate_polygon(poly(SQUARE[:-1]))
        self.assertEqual(status, STATUS_REPAIRED)
        self.assertEqual(ring, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0), (0.0, 0.0)])

    def test_consecutive_duplicates_are_repaired(self):
        status, ring, _ = validate_polygon(poly([[0, 0], [1, 0], [1, 0], [1, 1], [0, 1], [0, 0]]))
        self.assertEqual(status, STATUS_REPAIRED)
        self.assertEqual(len(ring), 5)

    def test_fewer_than_four_positions_is_invalid(self):
        status, ring, reason = validate_polygon(poly([[0, 0], [1, 0], [0, 0]]))
        self.assertEqual(status, STATUS_INVALID)
        self.assertIsNone(ring)
        self.assertIn("cuatro", reason)

    def test_self_intersection_is_invalid(self):
        # Bowtie: las aristas (0,0)-(1,1) y (1,0)-(0,1) se cruzan.
        bowtie = [[0, 0], [1, 1], [1, 0], [0, 1], [0, 0]]
        status, ring, reason = validate_polygon(poly(bowtie))
        self.assertEqual(status, STATUS_INVALID)
        self.assertEqual(reason, "autointersección")

    def test_non_polygon_and_missing_geometry_are_invalid(self):
        self.assertEqual(validate_polygon(None)[0], STATUS_INVALID)
        self.assertEqual(validate_polygon({"type": "Point", "coordinates": [0, 0]})[0],
                         STATUS_INVALID)
        self.assertEqual(validate_polygon({"type": "Polygon", "coordinates": []})[0],
                         STATUS_INVALID)


if __name__ == "__main__":
    unittest.main()
