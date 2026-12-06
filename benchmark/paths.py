"""Single source of truth for filesystem locations.

Nothing here depends on a particular user, machine or home directory. Every
location is derived from the repository root (the parent of ``benchmark/``)
and can be overridden with an environment variable:

    GAB_ROOT       repository root (default: parent of this directory)
    GAB_FIXTURES   directory with polygons.geojson, points.geojson, manifest.json
    GAB_TRUTH      reference truth file (generated, never committed)
    GAB_RESULTS    directory where ``harness.py evaluate`` writes new runs
    GAB_SPEC       instruction file given to every agent

The harness replaces ``HOME`` for sandboxed runs, so none of these paths may be
derived from ``$HOME`` or from the account database.
"""
import os
import pathlib

OPERATOR = pathlib.Path(__file__).resolve().parent  # kept name for the harness code


def _env_path(name, default):
    value = os.environ.get(name)
    return pathlib.Path(value).expanduser().resolve() if value else default


ROOT = _env_path("GAB_ROOT", OPERATOR.parent)
FIXTURES = _env_path("GAB_FIXTURES", ROOT / "data" / "fixtures")
SPEC = _env_path("GAB_SPEC", ROOT / "spec" / "SPEC.md")
TRUTH = _env_path("GAB_TRUTH", ROOT / "build" / "truth.json")
RESULTS = _env_path("GAB_RESULTS", ROOT / "results" / "local")
SOLUTIONS = ROOT / "solutions" / "agents"
GUARD = OPERATOR / "guard"
PUBLISHED = ROOT / "results" / "original"

# Back-compat alias used by older code paths.
BENCH = ROOT


def load_truth():
    """Return the reference truth, regenerating it deterministically if absent."""
    import json
    if not TRUTH.exists():
        import generate_dataset
        generate_dataset.write_truth_only(TRUTH)
    return json.loads(TRUTH.read_text(encoding="utf-8"))
