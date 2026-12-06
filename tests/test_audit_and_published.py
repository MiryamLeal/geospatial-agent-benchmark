"""Privacy audit, sensitivity analysis and consistency of the published tables."""
import csv
import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmark"))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


audit = _load("audit_repo", ROOT / "tools" / "audit_repo.py")


class PrivacyAuditTests(unittest.TestCase):
    def test_repository_is_clean(self):
        self.assertEqual(audit.scan(ROOT), [])

    def test_audit_detects_planted_problems(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            user_path = "/Us" + "ers/someone/project"
            email = "a.b" + "@" + "example.org"
            uid = "-".join(["8a2ce188", "9982", "4817", "8178", "1b0481fa" + "2610"])
            (root / "a.md").write_text(f"see {user_path}\ncontact: {email}\nid {uid}\n"
                                       "to" + "ken = 'abcdefghijklmnop1234'\n")
            (root / "x.db").write_bytes(b"\0")
            found = {c for _, _, c in audit.scan(root)}
            for category in ("absolute-user-path", "email", "uuid", "secret-pattern", "sensitive-filename"):
                self.assertIn(category, found)

    def test_generic_ci_account_names_are_not_false_positives_but_real_names_are_detected(self):
        import getpass
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "a.md").write_text("the test runner starts here\n")
            with mock.patch.object(getpass, "getuser", return_value="runner"):
                self.assertEqual(audit.scan(root), [])
            (root / "a.md").write_text("owner " + "jane" + "doe wrote this\n")
            with mock.patch.object(getpass, "getuser", return_value="jane" + "doe"):
                self.assertIn("local-account-name", {c for _, _, c in audit.scan(root)})

    def test_fixtures_contain_only_ids_and_geometry(self):
        self.assertEqual(audit.fixture_schema_problems(ROOT), [])


class LicenseCoverageTests(unittest.TestCase):
    """Every top-level path must be assigned to MIT or CC BY 4.0 in LICENSE-DATA.md / README."""

    def test_every_top_level_entry_is_covered(self):
        scope = (ROOT / "LICENSE-DATA.md").read_text(encoding="utf-8").split("The full legal code follows")[0]
        ignored = {".git", "build", "workspace", "LICENSE", "LICENSE-DATA.md", ".DS_Store"}  # last three/four: git-ignored or the license texts themselves
        for entry in sorted(ROOT.iterdir()):
            if entry.name in ignored or entry.name == "__pycache__":
                continue
            self.assertTrue(entry.name in scope, f"{entry.name} is not assigned to a license")

    def test_metadata_declares_both_licenses(self):
        self.assertIn("CC-BY-4.0", (ROOT / "CITATION.cff").read_text(encoding="utf-8"))
        self.assertIn("CC-BY-4.0", (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertIn("MiryamLeal/geospatial-agent-benchmark", (ROOT / "CITATION.cff").read_text(encoding="utf-8"))


class FigurePaletteTests(unittest.TestCase):
    """Own palette: every colour used for marks or text must reach 3:1 contrast on the white background."""

    @staticmethod
    def luminance(hex_color):
        channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    def contrast(self, a, b="#ffffff"):
        la, lb = sorted((self.luminance(a), self.luminance(b)), reverse=True)
        return (la + 0.05) / (lb + 0.05)

    def test_palette_contrast_on_white(self):
        report = _load("build_report", ROOT / "tools" / "build_report.py")
        colours = {**report.COLOR, "neutral": report.NEUTRAL, "ink": report.INK, "muted": report.MUTED}
        for name, value in colours.items():
            self.assertGreaterEqual(self.contrast(value), 3.0, f"{name} {value}")
        self.assertGreaterEqual(self.contrast(report.INK), 4.5)
        self.assertGreaterEqual(self.contrast(report.MUTED), 4.5)

    def test_svgs_use_only_palette_colours(self):
        report = _load("build_report2", ROOT / "tools" / "build_report.py")
        allowed = {c.lower() for c in [*report.COLOR.values(), report.NEUTRAL, report.INK, report.MUTED, report.GRID, report.BG, "#999999"]}
        import re
        for svg in (ROOT / "figures").glob("*.svg"):
            used = {c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}", svg.read_text(encoding="utf-8"))}
            self.assertLessEqual(used, allowed, svg.name)


class GitignoreTests(unittest.TestCase):
    """.gitignore must exclude bytecode, temporaries, credentials, private data and regenerable results."""

    MUST_IGNORE = ["benchmark/__pycache__/x.cpython-314.pyc", "a.pyc", "build/truth.json", "results/local/run/result.json",
                   "workspace/H/out/report.json", ".DS_Store", "notes.swp", "x.tmp", ".env", ".env.local", "k.pem", "server.key",
                   "auth.json", "credentials.json", "my_secret.txt", "m.sqlite", "m.db", "backup.bak", "session.jsonl", ".co" + "dex/x", ".cla" + "ude/x", ".venv/bin/python"]
    MUST_KEEP = ["results/summary.csv", "results/original/runs/A-haiku-low-01/result.json", "figures/scores.svg",
                 "data/fixtures/points.geojson", "docs/results-tables.md", "results/meta.template.json", "tools/audit_repo.py"]

    def test_patterns(self):
        import shutil
        import subprocess
        if shutil.which("git") is None:
            self.skipTest("git not available")
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(ROOT / ".gitignore", tmp)
            subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)

            def ignored(path):
                return subprocess.run(["git", "check-ignore", "-q", "--no-index", path], cwd=tmp).returncode == 0
            for path in self.MUST_IGNORE:
                self.assertTrue(ignored(path), f"not ignored: {path}")
            for path in self.MUST_KEEP:
                self.assertFalse(ignored(path), f"wrongly ignored: {path}")


class SensitivityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sensitivity
        cls.s = sensitivity
        cls.data = json.loads((ROOT / "results" / "sensitivity" / "repaired_polygons.json").read_text())

    def test_repairable_polygons_are_exactly_the_unclosed_rings(self):
        self.assertEqual(self.s.REPAIRABLE, ["poly-062", "poly-080"])
        self.assertEqual(self.s.NOT_REPAIRABLE, ["poly-029", "poly-031", "poly-063", "poly-090"])

    def test_repaired_reference_is_exact_and_nonempty(self):
        ref = self.s.repaired_reference()
        self.assertEqual(sorted(ref), self.s.REPAIRABLE)
        for entry in ref.values():
            self.assertGreater(entry["area_ha"], 0)

    def test_official_scores_are_not_modified_by_the_analysis(self):
        self.assertFalse(self.data["official_scores_modified"])
        for row in self.data["runs"]:
            official = json.loads((ROOT / "results" / "original" / "runs" / row["run_id"] / "result.json").read_text())
            self.assertEqual(row["official_total"], official["total_score"])

    def test_solutions_that_excluded_repairable_polygons_are_unchanged(self):
        for row in self.data["runs"]:
            if not row["included_repaired"]:
                self.assertEqual(row["delta_total"], 0)

    def test_only_scenario_A_changes(self):
        changed = {r["scenario"] for r in self.data["runs"] if r["delta_total"] != 0}
        self.assertEqual(changed, {"A"})


class PublishedTablesTests(unittest.TestCase):
    def test_summary_matches_result_files(self):
        with (ROOT / "results" / "summary.csv").open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                result = json.loads((ROOT / "results" / "original" / "runs" / row["run_id"] / "result.json").read_text())
                self.assertAlmostEqual(float(row["total"]), result["total_score"], places=2)

    def test_published_results_carry_no_identifier_fields(self):
        forbidden = {"session_id", "thread_id", "job_id", "job_ids", "_sources", "workdir", "turn_id"}

        def walk(o):
            if isinstance(o, dict):
                self.assertFalse(forbidden & set(o), forbidden & set(o))
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        for path in (ROOT / "results" / "original").rglob("*.json"):
            walk(json.loads(path.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
