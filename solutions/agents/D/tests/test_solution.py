import json
import tempfile
import unittest
from pathlib import Path
from solution import valid_geometry, contains, area_ha, run


def polygon(ring):
    return {'type':'Polygon','coordinates':[ring]}


SQUARE = polygon([[0,0],[1,0],[1,1],[0,1],[0,0]])


class GeometryTests(unittest.TestCase):
    def test_validation(self):
        self.assertTrue(valid_geometry(SQUARE))
        self.assertFalse(valid_geometry(polygon([[0,0],[1,0],[1,1],[0,1]])))
        self.assertFalse(valid_geometry(polygon([[0,0],[1,0],[0,0]])))
        self.assertFalse(valid_geometry(polygon([[0,0],[1,1],[0,1],[1,0],[0,0]])))

    def test_boundary(self):
        for point in ((0,0),(0.5,0),(0.5,0.5)):
            self.assertTrue(contains(point,SQUARE))
        self.assertFalse(contains((2,2),SQUARE))

    def test_area(self):
        ring = [[-101,25],[-100.99,25],[-100.99,25.01],[-101,25.01],[-101,25]]
        area = area_ha(polygon(ring))
        self.assertGreater(area,100)
        self.assertLess(area,120)
        self.assertAlmostEqual(area,area_ha(polygon(list(reversed(ring)))))

    def test_export(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            (base/'input').mkdir()
            features = [{'type':'Feature','properties':{'id':'poly-001'},'geometry':SQUARE}]
            points = [{'type':'Feature','properties':{'id':'pt-000001'},'geometry':{'type':'Point','coordinates':[0,0]}}]
            (base/'input'/'polygons.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features}))
            (base/'input'/'points.geojson').write_text(json.dumps({'type':'FeatureCollection','features':points}))
            run(base)
            first = {p.name:p.read_bytes() for p in (base/'out').iterdir()}
            self.assertEqual(len(first),5)
            self.assertEqual(json.loads(first['assignments.json'])['points'][0]['polygon_ids'],['poly-001'])
            run(base)
            self.assertEqual(first,{p.name:p.read_bytes() for p in (base/'out').iterdir()})


if __name__ == '__main__':
    unittest.main()
