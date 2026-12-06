"""The numerical tolerance must absorb platform noise and nothing else."""
import hashlib
import importlib.util
import json
import pathlib
import random
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmark"))
import area_equivalence as ae  # noqa: E402
import paths  # noqa: E402

spec = importlib.util.spec_from_file_location("verify_published_results", ROOT / "tools" / "verify_published_results.py")
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


def truth_areas():
    return paths.load_truth()["areas_ha"]  # 94 real areas of the official dataset (6-decimal values)


def full_precision(areas):
    rng = random.Random(1)
    return {k: v * (1 + rng.uniform(-1e-3, 1e-3)) for k, v in areas.items()}  # not 6-decimal numbers


class ToleranceDesignTests(unittest.TestCase):
    def test_tolerance_is_independent_of_and_far_below_the_rubric(self):
        self.assertLess(ae.REL_TOL, ae.RUBRIC_REL_TOL / 1e6)

    def test_tolerance_is_above_floating_point_noise(self):
        self.assertGreater(ae.REL_TOL, 1e6 * 2.2e-16)


class NoiseIsAccepted(unittest.TestCase):
    def test_identical(self):
        a = full_precision(truth_areas())
        self.assertTrue(ae.compare_areas(a, dict(a))["ok"])

    def test_few_ulp_noise_is_accepted(self):
        a = full_precision(truth_areas())
        b = {k: v * (1 + 8 * 2.2e-16) for k, v in a.items()}
        r = ae.compare_areas(a, b)
        self.assertTrue(r["ok"], r["problems"])
        self.assertLess(r["max_rel"], 1e-14)

    def test_noise_up_to_1e_12_is_accepted(self):
        a = full_precision(truth_areas())
        b = {k: v * (1 + 1e-12) for k, v in a.items()}
        self.assertTrue(ae.compare_areas(a, b)["ok"])

    def test_one_unit_in_last_rounded_digit_is_accepted_for_six_decimal_values(self):
        a = dict(truth_areas())
        key = sorted(a)[0]
        b = dict(a)
        b[key] = round(a[key] + 1e-6, 6)
        self.assertTrue(ae.compare_areas(a, b)["ok"])


class RealErrorsAreRejected(unittest.TestCase):
    def setUp(self):
        self.a = full_precision(truth_areas())

    def reject(self, b):
        self.assertFalse(ae.compare_areas(self.a, b)["ok"])

    def test_noise_above_tolerance(self):
        self.reject({k: v * (1 + 1e-8) for k, v in self.a.items()})

    def test_single_polygon_off_by_1e_7(self):
        b = dict(self.a)
        key = sorted(b)[10]
        b[key] *= 1 + 1e-7
        self.reject(b)

    def test_wrong_earth_radius_6371000(self):
        factor = (6371000.0 / 6371008.7714) ** 2  # areas scale with R^2
        self.assertGreater(abs(1 - factor), 1e3 * ae.REL_TOL)
        self.reject({k: v * factor for k, v in self.a.items()})

    def test_error_inside_the_rubric_tolerance_is_still_rejected(self):
        self.reject({k: v * (1 + 4e-3) for k, v in self.a.items()})  # would pass the 0.5 % rubric check

    def test_swapped_values(self):
        b = dict(self.a)
        k1, k2 = sorted(b)[:2]
        b[k1], b[k2] = b[k2], b[k1]
        self.reject(b)

    def test_missing_and_extra_ids(self):
        b = dict(self.a)
        del b[sorted(b)[0]]
        self.reject(b)
        c = dict(self.a)
        c["poly-999"] = 1.0
        self.reject(c)

    def test_non_numeric_non_finite_and_boolean(self):
        for bad in ("1.0", None, float("nan"), float("inf"), True):
            b = dict(self.a)
            b[sorted(b)[0]] = bad
            self.reject(b)

    def test_rounded_values_two_units_apart_are_rejected(self):
        a = dict(truth_areas())
        key = sorted(a)[0]
        b = dict(a)
        b[key] = round(a[key] + 2e-6, 6)
        self.assertFalse(ae.compare_areas(a, b)["ok"])

    def test_quantum_does_not_excuse_unrounded_values(self):
        a = {"poly-001": 12.3456789012345}
        b = {"poly-001": 12.3456789012345 + 1e-6}
        self.assertFalse(ae.compare_areas(a, b)["ok"])


class VerifierClassification(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.areas = full_precision(truth_areas())
        self.golden_dir = self.root / "golden"
        self.golden_dir.mkdir()
        blob = json.dumps(self.areas).encode()
        (self.golden_dir / "R.areas_ha.json").write_bytes(blob)
        self.published = {"areas_ha.json": hashlib.sha256(blob).hexdigest(), "assignments.json": "a" * 64}
        self.out = self.root / "out"
        self.out.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def classify(self, areas, new_hashes):
        (self.out / "areas_ha.json").write_text(json.dumps(areas), encoding="utf-8")
        return verify.classify_outputs("R", self.published, new_hashes, self.out, self.golden_dir)[0]

    def test_exact(self):
        files = self.classify(self.areas, dict(self.published))
        self.assertEqual(set(files.values()), {"exact"})

    def test_platform_noise_only_in_areas_is_numeric(self):
        noisy = {k: v * (1 + 1e-14) for k, v in self.areas.items()}
        files = self.classify(noisy, {"areas_ha.json": "b" * 64, "assignments.json": "a" * 64})
        self.assertEqual(files, {"areas_ha.json": "numeric", "assignments.json": "exact"})

    def test_a_real_area_error_is_not_hidden(self):
        wrong = {k: v * 1.001 for k, v in self.areas.items()}
        files = self.classify(wrong, {"areas_ha.json": "b" * 64, "assignments.json": "a" * 64})
        self.assertTrue(files["areas_ha.json"].startswith("DIFFERENT"))

    def test_assignment_differences_are_never_tolerated(self):
        files = self.classify(self.areas, {"areas_ha.json": self.published["areas_ha.json"], "assignments.json": "c" * 64})
        self.assertTrue(files["assignments.json"].startswith("DIFFERENT"))

    def test_missing_output_file_is_reported(self):
        files = self.classify(self.areas, {"areas_ha.json": self.published["areas_ha.json"]})
        self.assertEqual(files["assignments.json"], "missing in re-run")


class GoldenReferenceIntegrity(unittest.TestCase):
    def test_golden_areas_match_published_digests(self):
        for run_dir in sorted((ROOT / "results" / "original" / "runs").iterdir()):
            published = json.loads((run_dir / "result.json").read_text())["out_sha256"]["areas_ha.json"]
            golden = ROOT / "results" / "golden" / "areas" / f"{run_dir.name}.areas_ha.json"
            self.assertEqual(hashlib.sha256(golden.read_bytes()).hexdigest(), published, run_dir.name)

    def test_golden_areas_are_within_rubric_tolerance_of_truth(self):
        # sanity: archived areas are the ones the official scores were computed from
        truth = truth_areas()
        for golden in (ROOT / "results" / "golden" / "areas").glob("*.json"):
            data = json.loads(golden.read_text())
            if golden.name.startswith(("A-", "B-", "F-", "C-", "D-", "E-", "G-")):
                common = set(truth) & set(data)
                self.assertGreaterEqual(len(common), 92)
                for k in common:
                    self.assertLessEqual(abs(data[k] - truth[k]) / truth[k], 5e-3)


if __name__ == "__main__":
    unittest.main()
