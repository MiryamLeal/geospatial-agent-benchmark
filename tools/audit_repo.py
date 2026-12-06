#!/usr/bin/env python3
"""Privacy and secret audit of the whole working tree. Standard library only.

Scans every file (text and binary) and reports ``path:line  category`` -- never the matched value, so the
report itself is safe to paste into an issue. Exit status 1 if anything is found.

Categories: absolute-user-path, local-account-name, email, uuid, long-hex-id, secret-pattern, private-key,
agent-local-state-path, sensitive-filename, bytecode-or-os-junk, oversized-file, fixture-schema.

The current account name and home directory are read at run time, so no personal value is stored here.
Usage: python3 tools/audit_repo.py [--root DIR] [--strict]
"""
import argparse
import getpass
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SELF = pathlib.Path(__file__).resolve()
SKIP_DIRS = {".git", "build"}
MAX_BYTES = 3_000_000
# Generic CI/service account names are ordinary English words ("runner") and would only cause false positives.
GENERIC_ACCOUNTS = {"runner", "runneradmin", "user", "ubuntu", "admin", "builder", "vsts", "github", "circleci", "jenkins", "build", "ci"}
PUBLIC_HANDLES = ("miryamleal",)  # intended public repository owner (see CITATION.cff)
HEX64_OK_DIRS = ("results", "data")      # SHA-256 digests are legitimate content here
HEX64_OK_FILES = {"docs/results-tables.md"}

_p = lambda *parts: "".join(parts)
PATTERNS = {
    "absolute-user-path": re.compile(_p(r"/Us", r"ers/[A-Za-z0-9._-]+|/ho", r"me/[A-Za-z0-9._-]+|[A-Z]:\\\\Us", r"ers\\\\|/priv", r"ate/var/folders|/var/fol", r"ders/")),
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"),
    "uuid": re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"),
    "long-hex-id": re.compile(r"\b(?=[0-9]*[a-f])(?=[a-f]*[0-9])[0-9a-f]{12,63}\b|\b(?=[0-9]*[a-f])(?=[a-f]*[0-9])[0-9a-f]{65,}\b"),
    "secret-pattern": re.compile(_p(r"sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|",
                                   r"AIza[0-9A-Za-z_-]{30,}|(?i:bearer)\s+[A-Za-z0-9._-]{20,}|(?i:api[_-]?key|secret|passwd|password|token)\s*[:=]\s*['\"][^'\"\s]{8,}")),
    "private-key": re.compile(_p("-----BEGIN ", r"[A-Z ]*PRIVATE KEY")),
    "agent-local-state-path": re.compile(_p(r"\.cod", r"ex/|\.clau", r"de(?:-[a-z]+)?/|rollou", r"t-20|sessions/20")),
}
SENSITIVE_NAMES = re.compile(r"(^|/)(\.env(\..*)?|.*\.(pem|key|p12|pfx|sqlite3?|db|jsonl)|auth\.json|credentials\.json|id_rsa.*)$", re.I)
JUNK = re.compile(r"(^|/)(__pycache__|\.DS_Store|.*\.py[co])(/|$)")


STRICT = False  # --strict: also report bytecode caches and OS junk (use on a clean tree before publishing)


def files(root):
    skip = SKIP_DIRS if STRICT else SKIP_DIRS | {"__pycache__"}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in skip]
        for name in filenames:
            if not STRICT and (name == ".DS_Store" or name.endswith((".pyc", ".pyo"))):
                continue
            yield pathlib.Path(dirpath) / name


def fixture_schema_problems(root):
    """Fixtures may contain only ids and geometries: nothing free-form can hide in them."""
    problems = []
    for name in ("polygons.geojson", "points.geojson"):
        path = root / "data" / "fixtures" / name
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if set(data) != {"type", "features"}:
            problems.append(f"{path.relative_to(root)}: unexpected top-level keys")
        for f in data["features"]:
            if set(f) != {"type", "properties", "geometry"} or set(f["properties"]) != {"id"} \
                    or not re.fullmatch(r"(poly-\d{3}|pt-\d{6})", f["properties"]["id"]) \
                    or set(f["geometry"]) != {"type", "coordinates"}:
                problems.append(f"{path.relative_to(root)}: feature outside the id+geometry schema")
                break
    manifest = root / "data" / "fixtures" / "manifest.json"
    if manifest.exists():
        extra = set(json.loads(manifest.read_text(encoding="utf-8"))) - {
            "benchmark", "crs", "dataset_version", "identifier_format", "point_bbox", "point_count",
            "polygon_count", "seed", "sha256"}
        if extra:
            problems.append("data/fixtures/manifest.json: unexpected keys")
    return problems


def scan(root):
    findings = []
    account = {getpass.getuser(), pathlib.Path.home().name} - {"", "root"}
    for path in files(root):
        rel = path.relative_to(root).as_posix()
        if path.resolve() == SELF:
            continue
        if SENSITIVE_NAMES.search(rel):
            findings.append((rel, 0, "sensitive-filename"))
        if JUNK.search(rel):
            findings.append((rel, 0, "bytecode-or-os-junk"))
        if path.stat().st_size > MAX_BYTES:
            findings.append((rel, 0, "oversized-file"))
        raw = path.read_bytes()
        text = raw.decode("utf-8", errors="ignore")
        scrubbed = raw.lower()
        for handle in PUBLIC_HANDLES:  # the author's intended public GitHub handle may contain the account name
            scrubbed = scrubbed.replace(handle.encode(), b"")
        for name in account:
            if len(name) >= 3 and name.lower() not in GENERIC_ACCOUNTS and re.search(
                    rb"\b" + re.escape(name.lower().encode()) + rb"\b", scrubbed):
                findings.append((rel, 0, "local-account-name"))
        hex_ok = rel.startswith(HEX64_OK_DIRS) or rel in HEX64_OK_FILES
        for lineno, line in enumerate(text.splitlines(), 1):
            for category, rx in PATTERNS.items():
                if category == "long-hex-id" and hex_ok:
                    continue
                if category == "agent-local-state-path" and rel == ".gitignore":
                    continue  # the ignore list names these folders precisely to keep them out
                if category == "long-hex-id" and rel.startswith(".github/workflows/") and "uses:" in line:
                    continue  # pinned action commit SHAs
                if rx.search(line):
                    findings.append((rel, lineno, category))
    for problem in fixture_schema_problems(root):
        findings.append((problem, 0, "fixture-schema"))
    return sorted(set(findings))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--strict", action="store_true", help="also flag bytecode caches and .DS_Store")
    args = parser.parse_args(argv)
    global STRICT
    STRICT = args.strict
    findings = scan(pathlib.Path(args.root).resolve())
    for rel, line, category in findings:
        print(f"{rel}:{line}  {category}")
    print(f"audit: {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
