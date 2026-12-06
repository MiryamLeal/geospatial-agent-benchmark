"""Regression tests for harness criterion v2.

Run from the repository root: python3 -m unittest discover -s tests
"""
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "benchmark"))
import harness as h  # noqa: E402
import paths  # noqa: E402


def run(exit_code=0, hashes=None, guard_loaded=False, violations=None):
    return {"exit": exit_code, "out_hashes": {"report.json": "a"} if hashes is None else hashes,
            "guard_loaded": guard_loaded, "guard_violations": violations or []}


class ReproducibilityTests(unittest.TestCase):
    def test_identical_hashes_are_reproducible_even_without_guard(self):
        self.assertTrue(h.reproducibility(run(guard_loaded=False), run(guard_loaded=False)))

    def test_different_hashes_are_not_reproducible(self):
        self.assertFalse(h.reproducibility(run(), run(hashes={"report.json": "b"})))

    def test_empty_output_is_not_reproducible(self):
        self.assertFalse(h.reproducibility(run(hashes={}), run(hashes={})))

    def test_nonzero_exit_is_not_reproducible(self):
        self.assertFalse(h.reproducibility(run(exit_code=1), run()))


class DependencyVerdictTests(unittest.TestCase):
    static_ok = {"pass": True, "third_party": [], "files_checked": 3}
    static_bad = {"pass": False, "third_party": ["numpy"], "files_checked": 3}

    def test_loaded_guard_and_static_pass_is_dynamic_verified(self):
        v = h.dependency_verdict(run(guard_loaded=True), run(guard_loaded=True), self.static_ok)
        self.assertEqual(v["label"], "dynamic_verified")

    def test_unloaded_guard_with_static_pass_is_static_only(self):
        v = h.dependency_verdict(run(guard_loaded=False), run(guard_loaded=False), self.static_ok)
        self.assertEqual(v["label"], "static_only")
        self.assertEqual(v["dynamic"], "not_loaded")

    def test_dynamic_violation_fails(self):
        v = h.dependency_verdict(run(guard_loaded=True, violations=["x"]), run(guard_loaded=True), self.static_ok)
        self.assertEqual(v["label"], "failed")

    def test_static_third_party_import_fails_even_without_guard(self):
        v = h.dependency_verdict(run(), run(), self.static_bad)
        self.assertEqual(v["label"], "failed")


class StaticCheckTests(unittest.TestCase):
    def _tree(self, files):
        tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(tmp.name)
        for rel, body in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body, encoding="utf-8")
        return tmp, root

    def test_stdlib_and_local_imports_pass(self):
        tmp, root = self._tree({"main.py": "import json\nimport helper\nfrom pkg import x\n",
                                "helper.py": "import math\n", "pkg/__init__.py": "x = 1\n"})
        with tmp:
            result = h.static_dependency_check(root)
        self.assertTrue(result["pass"], result)
        self.assertEqual(result["third_party"], [])

    def test_third_party_import_is_flagged(self):
        tmp, root = self._tree({"main.py": "import numpy as np\nimport json\n"})
        with tmp:
            result = h.static_dependency_check(root)
        self.assertFalse(result["pass"])
        self.assertEqual(result["third_party"], ["numpy"])

    def test_files_inside_out_are_ignored(self):
        tmp, root = self._tree({"main.py": "import json\n", "out/gen.py": "import numpy\n"})
        with tmp:
            result = h.static_dependency_check(root)
        self.assertTrue(result["pass"])

    def test_syntax_error_fails(self):
        tmp, root = self._tree({"main.py": "def broken(:\n"})
        with tmp:
            result = h.static_dependency_check(root)
        self.assertFalse(result["pass"])


class RealScenarioRegressionTests(unittest.TestCase):
    """A and B must pass the static check with the v2 criterion (no code modified)."""

    def test_scenario_A_static_check_passes(self):
        result = h.static_dependency_check(paths.SOLUTIONS / "A")
        self.assertTrue(result["pass"], result)

    def test_scenario_B_static_check_passes(self):
        result = h.static_dependency_check(paths.SOLUTIONS / "B")
        self.assertTrue(result["pass"], result)


class ScenarioRegistryTests(unittest.TestCase):
    """F and G must be accepted by the harness and prepared with the same common set."""

    def test_harness_accepts_F_and_G(self):
        self.assertIn("F", h.SCENARIOS)
        self.assertIn("G", h.SCENARIOS)

    def test_every_archived_solution_is_registered(self):
        archived = sorted(p.name for p in paths.SOLUTIONS.iterdir() if p.is_dir())
        self.assertEqual(archived, sorted(h.SCENARIOS))

    def test_stage_scenario_adds_common_input_without_touching_source(self):
        import shutil
        src = paths.SOLUTIONS / "B"
        before = sorted(str(p.relative_to(src)) for p in src.rglob("*"))
        with tempfile.TemporaryDirectory() as tmp:
            stage = h.stage_scenario(src, pathlib.Path(tmp))
            self.assertTrue(h.input_check(stage)["all_present"])
            self.assertEqual(h.contamination(stage), [])
        self.assertEqual(before, sorted(str(p.relative_to(src)) for p in src.rglob("*")))


if __name__ == "__main__":
    unittest.main()
