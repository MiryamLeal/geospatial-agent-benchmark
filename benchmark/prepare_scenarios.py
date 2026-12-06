"""Create a fresh working directory for a new agent run.

The directory contains exactly what an agent is allowed to see: ``input/`` (copies of the
fixtures) and ``INSTRUCTIONS.md`` (a copy of ``spec/SPEC.md``). No reference material is ever
copied. Idempotent; refuses to touch an existing non-empty directory unless it already holds
only the common set.

Usage:
  python3 benchmark/prepare_scenarios.py workspace/H
"""
import argparse
import hashlib
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paths  # noqa: E402

FILES = ["polygons.geojson", "points.geojson", "manifest.json"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def prepare(dest, fixtures=None, spec=None):
    dest = pathlib.Path(dest)
    fixtures = pathlib.Path(fixtures or paths.FIXTURES)
    spec = pathlib.Path(spec or paths.SPEC)
    allowed = set(FILES) | {"input", "INSTRUCTIONS.md"}
    if dest.exists() and any(p.name not in allowed for p in dest.iterdir()):
        raise SystemExit(f"{dest} is not empty; choose a new directory")
    (dest / "input").mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copyfile(fixtures / name, dest / "input" / name)
        assert sha(dest / "input" / name) == sha(fixtures / name), name
    shutil.copyfile(spec, dest / "INSTRUCTIONS.md")
    assert sha(dest / "INSTRUCTIONS.md") == sha(spec)
    return dest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dest")
    parser.add_argument("--fixtures", help="alternative fixtures directory (e.g. from a private seed)")
    parser.add_argument("--spec", help="alternative instruction file (this is a new experimental condition)")
    args = parser.parse_args(argv)
    print("prepared and verified:", prepare(args.dest, args.fixtures, args.spec))


if __name__ == "__main__":
    main()
