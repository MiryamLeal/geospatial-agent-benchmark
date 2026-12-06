import json
import math
import tempfile
import unittest
from pathlib import Path

from solution import area_ha, contains, dump, valid_ring


class GeometryTests(unittest.TestCase):
    def test_validation(self):
        square = [[-101, 25], [-100.99, 25], [-100.99, 25.01], [-101, 25.01], [-101, 25]]
        self.assertTrue(valid_ring(square))
        self.assertFalse(valid_ring(square[:-1]))
        self.assertFalse(valid_ring(square[:3]))
        self.assertFalse(valid_ring([[0, 0], [1, 1], [0, 1], [1, 0], [0, 0]]))

    def test_boundary_and_hole(self):
        outer = [[0, 0], [2, 0], [2, 2], [0, 2], [0, 0]]
        hole = [[0.5, 0.5], [1.5, 0.5], [1.5, 1.5], [0.5, 1.5], [0.5, 0.5]]
        self.assertTrue(contains([0, 1], [outer]))
        self.assertTrue(contains([0, 0], [outer]))
        self.assertTrue(contains([0.5, 1], [outer, hole]))
        self.assertFalse(contains([1, 1], [outer, hole]))

    def test_area(self):
        ring = [[-101, 25], [-100.99, 25], [-100.99, 25.01], [-101, 25.01], [-101, 25]]
        self.assertTrue(math.isclose(area_ha([ring]), 112.0, rel_tol=0.03))

    def test_export(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'output.json'
            data = {'points': [{'id': 'pt-000001', 'polygon_ids': []}]}
            dump(path, data)
            first = path.read_bytes()
            self.assertEqual(json.loads(first), data)
            dump(path, data)
            self.assertEqual(path.read_bytes(), first)


if __name__ == '__main__':
    unittest.main()
