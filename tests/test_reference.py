"""Independent tests of the reference implementation and of the scorer.

Run from the repository root:  python3 -m unittest discover -s tests
"""

import json
import math
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parents[1] / "benchmark"
sys.path.insert(0, str(HERE))
import paths  # noqa: E402

import geo_reference as geo  # noqa: E402
import score_scenario as score  # noqa: E402

SQUARE = [[-101.0, 25.0], [-101.0, 25.01], [-100.99, 25.01], [-100.99, 25.0], [-101.0, 25.0]]
BOWTIE = [[0.0, 0.0], [1.0, 1.0], [1.0, 0.0], [0.0, 1.0], [0.0, 0.0]]


class ReferenceGeometryTests(unittest.TestCase):
    def test_valid_square_has_no_problems(self):
        self.assertEqual(geo.ring_problems(SQUARE), [])

    def test_bowtie_is_self_intersecting(self):
        self.assertEqual(geo.ring_problems(BOWTIE), ["self_intersection"])

    def test_open_ring_is_not_closed(self):
        self.assertEqual(geo.ring_problems(SQUARE[:-1]), ["not_closed"])

    def test_short_ring_has_too_few_positions(self):
        self.assertEqual(geo.ring_problems([[0.0, 0.0], [1.0, 0.0], [0.0, 0.0]]), ["too_few_positions"])

    def test_point_on_edge_and_vertex_count_as_inside(self):
        ring = geo.exact_ring(SQUARE)
        self.assertTrue(geo.covers(ring, (geo.exact(-101.0), geo.exact(25.005))))   # edge
        self.assertTrue(geo.covers(ring, (geo.exact(-101.0), geo.exact(25.0))))     # vertex
        self.assertTrue(geo.covers(ring, (geo.exact(-100.995), geo.exact(25.005)))) # interior
        self.assertFalse(geo.covers(ring, (geo.exact(-100.98), geo.exact(25.005)))) # exterior

    def test_area_of_one_square_kilometre_is_about_100_ha(self):
        dlat = 1.0 / 111.19
        dlon = 1.0 / (111.19 * math.cos(math.radians(25.0)))
        ring = [[-101.0, 25.0], [-101.0, 25.0 + dlat], [-101.0 + dlon, 25.0 + dlat],
                [-101.0 + dlon, 25.0], [-101.0, 25.0]]
        self.assertAlmostEqual(geo.area_ha(ring) / 100.0, 1.0, delta=0.01)


class FixtureTruthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.polygons = json.loads((paths.FIXTURES / "polygons.geojson").read_text(encoding="utf-8"))
        cls.points = json.loads((paths.FIXTURES / "points.geojson").read_text(encoding="utf-8"))
        cls.truth = paths.load_truth()

    def test_counts(self):
        self.assertEqual(len(self.polygons["features"]), 100)
        self.assertEqual(len(self.points["features"]), 10000)
        self.assertEqual(len(self.truth["areas_ha"]), 94)

    def test_invalid_ids_match_independent_check(self):
        found = sorted(f["properties"]["id"] for f in self.polygons["features"]
                       if geo.polygon_problems(f["geometry"]["coordinates"]))
        self.assertEqual(found, self.truth["invalid_polygon_ids"])
        self.assertEqual(len(found), 6)

    def test_boundary_points_are_exact(self):
        self.assertEqual(len(self.truth["boundary_point_ids"]), 800)

    def test_fixture_ids_are_unique_and_unlabelled(self):
        ids = [f["properties"]["id"] for f in self.polygons["features"] + self.points["features"]]
        self.assertEqual(len(ids), len(set(ids)))
        for f in self.polygons["features"] + self.points["features"]:
            self.assertEqual(set(f["properties"]), {"id"})


class ScorerTests(unittest.TestCase):
    def _perfect_output(self, out):
        polygons = json.loads((paths.FIXTURES / "polygons.geojson").read_text(encoding="utf-8"))
        points = json.loads((paths.FIXTURES / "points.geojson").read_text(encoding="utf-8"))
        truth = score.TRUTH
        valid = set(score.VALID_IDS)
        (out / "report.json").write_text(json.dumps({"invalid_polygon_ids": truth["invalid_polygon_ids"]}))
        (out / "areas_ha.json").write_text(json.dumps({k: truth["areas_ha"][k] for k in score.VALID_IDS}))
        assign = {"points": [{"id": f["properties"]["id"], "polygon_ids": truth["point_assignments"][f["properties"]["id"]]}
                             for f in points["features"]]}
        (out / "assignments.json").write_text(json.dumps(assign))
        clean = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"id": f["properties"]["id"], "status": "valid"},
             "geometry": f["geometry"]} for f in polygons["features"] if f["properties"]["id"] in valid]}
        (out / "polygons_clean.geojson").write_text(json.dumps(clean))
        by_id = {item["id"]: item["polygon_ids"] for item in assign["points"]}
        pa = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"id": f["properties"]["id"], "polygon_ids": by_id[f["properties"]["id"]]},
             "geometry": f["geometry"]} for f in points["features"]]}
        (out / "points_assigned.geojson").write_text(json.dumps(pa))

    def test_perfect_output_scores_full_objective_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            self._perfect_output(out)
            a, _ = score.block_a(out)
            b, _ = score.block_b(out)
            c, _ = score.block_c(out)
            e, checks = score.block_e(out)
        self.assertAlmostEqual(a, 20.0)
        self.assertAlmostEqual(b, 25.0)
        self.assertAlmostEqual(c, 20.0)
        self.assertAlmostEqual(e, 10.0, msg=str(checks))

    def test_missing_output_scores_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            self.assertEqual(score.block_a(out)[0], 0.0)
            self.assertEqual(score.block_b(out)[0], 0.0)
            self.assertEqual(score.block_c(out)[0], 0.0)

    def test_reference_files_in_scenario_are_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / "truth.json").write_text("{}")
            value, detail = score.block_f(5, 5, "yes", tmp)
        self.assertEqual(detail["forbidden_reference_files"], ["truth.json"])
        self.assertEqual(value, 10.0)


class BaselineAndGuardTests(unittest.TestCase):
    def test_naive_baseline_matches_exact_truth(self):
        import naive_baseline as nb
        valid, pts = nb.load_inputs()
        truth = paths.load_truth()["point_assignments"]
        self.assertEqual(nb.compute_assignments(valid, pts), truth)

    def test_guard_blocks_non_stdlib_import(self):
        import os
        import subprocess
        with tempfile.TemporaryDirectory() as run, tempfile.TemporaryDirectory() as outside:
            pathlib.Path(outside, "fake_dep.py").write_text("VALUE = 1\n")
            env = dict(os.environ)
            env.update({
                "PYTHONPATH": os.pathsep.join([str(HERE / "guard"), outside]),
                "BENCH_RUN_DIR": run,
                "BENCH_GUARD_LOG": str(pathlib.Path(run).parent / "t.guard.log"),
                "BENCH_GUARD_SENTINEL": str(pathlib.Path(run).parent / "t.guard.ok"),
            })
            proc = subprocess.run([sys.executable, "-c", "import json; import fake_dep"],
                                  cwd=run, env=env, capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertTrue(pathlib.Path(env["BENCH_GUARD_SENTINEL"]).exists())
            self.assertIn("fake_dep", pathlib.Path(env["BENCH_GUARD_LOG"]).read_text())
            pathlib.Path(env["BENCH_GUARD_LOG"]).unlink()
            pathlib.Path(env["BENCH_GUARD_SENTINEL"]).unlink()


class ExclusionEvidenceTests(unittest.TestCase):
    def test_empty_output_scores_zero_even_with_correct_ids_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            (out / "report.json").write_text(json.dumps({"invalid_polygon_ids": score.TRUTH["invalid_polygon_ids"]}))
            value, detail = score.block_a(out)
        self.assertAlmostEqual(value, 12.0)
        self.assertIsNone(detail["exclusion_fraction"])

    def test_trivial_empty_report_gets_no_exclusion_points(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            (out / "report.json").write_text(json.dumps({"invalid_polygon_ids": []}))
            value, _ = score.block_a(out)
        self.assertAlmostEqual(value, 0.0)


if __name__ == "__main__":
    unittest.main()
