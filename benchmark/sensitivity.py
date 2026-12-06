"""Complementary evaluation L1-alt: sensitivity of the scores to the treatment of repaired polygons.

Background (results/original/LIMITATIONS.md, L1). SPEC section 3.1 says invalid polygons "se excluyen de
todas las métricas siguientes" but does not say whether a *repaired* polygon stops being invalid.
The official rubric treats every polygon that is invalid in the generator's ground truth as a failure if it
appears in ``areas_ha.json`` or in any ``polygon_ids``, repaired or not. Official scores are NOT changed.

This module applies ONE alternative criterion, identically to every solution, and reports it next to the
official score, never instead of it:

  * "Repairable" polygons are those whose only defect is an unclosed ring (poly-062 and poly-080 in the
    official dataset). The canonical minimal repair is appending the first position. The repaired ring is
    checked with the exact reference validity test, and its reference area and point memberships (boundary
    included) are computed exactly like those of the valid polygons.
  * A solution may EXCLUDE a repairable polygon (official behaviour) or INCLUDE it repaired. Both are accepted.
    A polygon counts as included if its id appears in ``areas_ha.json`` or in any ``polygon_ids``.
  * Block A: F1 and the exclusion check are computed against the polygons that are not repairable
    (self-intersecting or too few positions); a repairable id in ``invalid_polygon_ids`` is tolerated.
  * Block B: a point is correct when its list equals the official reference plus every included repairable
    polygon that covers it.
  * Block C: the area test also covers included repairable polygons, against the area of the repaired ring.
  * Blocks D, E and F are copied from the official result.

Usage:
  python3 benchmark/sensitivity.py                  # archived solutions A-G, print table
  python3 benchmark/sensitivity.py --write DIR      # also write DIR/repaired_polygons.{json,csv}
"""
import argparse
import csv
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths  # noqa: E402
import geo_reference as geo  # noqa: E402

TRUTH = paths.load_truth()
REPAIRABLE = sorted(k for k, v in TRUTH["categories"].items() if v == "invalid_not_closed")
NOT_REPAIRABLE = sorted(set(TRUTH["invalid_polygon_ids"]) - set(REPAIRABLE))
VALID_IDS = sorted(k for k, v in TRUTH["categories"].items() if v in ("valid", "overlap_copy"))


def _load(out, name):
    path = pathlib.Path(out) / name
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    except (ValueError, UnicodeDecodeError):
        return None


def repaired_reference():
    """Exact reference for the repaired (closed) rings: areas and point memberships."""
    polygons = json.loads((paths.FIXTURES / "polygons.geojson").read_text(encoding="utf-8"))
    points = json.loads((paths.FIXTURES / "points.geojson").read_text(encoding="utf-8"))
    rings = {f["properties"]["id"]: f["geometry"]["coordinates"][0] for f in polygons["features"]}
    ref = {}
    for pid in REPAIRABLE:
        closed = rings[pid] + [rings[pid][0]]
        if geo.ring_problems(closed):
            raise RuntimeError(f"{pid}: closing the ring does not give a valid polygon")
        exact_ring = geo.exact_ring(closed)
        xs = [p[0] for p in closed]
        ys = [p[1] for p in closed]
        members = []
        for f in points["features"]:
            x, y = f["geometry"]["coordinates"]
            if min(xs) <= x <= max(xs) and min(ys) <= y <= max(ys) and geo.covers(
                    exact_ring, (geo.exact(x), geo.exact(y))):
                members.append(f["properties"]["id"])
        ref[pid] = {"area_ha": round(geo.area_ha(closed), 6), "points": sorted(members)}
    return ref


def alt_blocks(out, ref):
    """Return alternative scores for blocks A, B, C plus diagnostic details."""
    report, areas, assign = (_load(out, n) for n in ("report.json", "areas_ha.json", "assignments.json"))
    in_areas = set((areas or {}).keys())
    in_assign = set()
    got = {}
    if assign and "points" in assign:
        for item in assign["points"]:
            ids = sorted(item.get("polygon_ids", []))
            got[item["id"]] = ids
            in_assign |= set(ids)
    included = sorted(set(REPAIRABLE) & (in_areas | in_assign))

    # Block A
    truth_inv = set(NOT_REPAIRABLE)
    reported = set((report or {}).get("invalid_polygon_ids", [])) - set(REPAIRABLE)
    tp = len(reported & truth_inv)
    p = tp / len(reported) if reported else 0.0
    r = tp / len(truth_inv)
    f1 = 0.0 if p + r == 0 else 2 * p * r / (p + r)
    leaked = (in_areas | in_assign) & truth_inv
    excl = 0.0 if (areas is None and assign is None) else 8 * max(0.0, 1 - len(leaked) / len(truth_inv))
    block_a = 12 * f1 + excl

    # Block B
    extra = {}
    for pid in included:
        for pt in ref[pid]["points"]:
            extra.setdefault(pt, set()).add(pid)
    correct = 0
    for pid, expected in TRUTH["point_assignments"].items():
        want = sorted(set(expected) | extra.get(pid, set()))
        if got.get(pid) == want:
            correct += 1
    block_b = 25 * correct / len(TRUTH["point_assignments"])

    # Block C
    ok = 0
    for pid in VALID_IDS + included:
        reference = TRUTH["areas_ha"][pid] if pid in TRUTH["areas_ha"] else ref[pid]["area_ha"]
        value = (areas or {}).get(pid)
        if isinstance(value, (int, float)) and reference > 0 and abs(value - reference) / reference <= 0.005:
            ok += 1
    block_c = 20 * ok / (len(VALID_IDS) + len(included))
    return {"A": round(block_a, 2), "B": round(block_b, 2), "C": round(block_c, 2)}, {
        "included_repaired": included, "wrong_points": len(TRUTH["point_assignments"]) - correct}


def run_solution(letter, tmp):
    """Execute an archived solution once in a clean copy and return its out/ directory."""
    dst = pathlib.Path(tmp) / letter
    shutil.copytree(paths.SOLUTIONS / letter, dst, ignore=shutil.ignore_patterns("__pycache__", "out"))
    shutil.copytree(paths.FIXTURES, dst / "input")
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(tmp), "LANG": "C.UTF-8",
           "TZ": "UTC", "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run(["bash", "run.sh"], cwd=dst, env=env, check=True, capture_output=True)
    return dst / "out"


def official(run_dir):
    result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    s = result["scores"]
    return {"A": s["A_validation"]["score"], "B": s["B_intersection"]["score"], "C": s["C_areas"]["score"],
            "total": result["total_score"], "run_id": result["run_id"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", help="directory for repaired_polygons.json / .csv")
    args = parser.parse_args(argv)
    ref = repaired_reference()
    rows = []
    with tempfile.TemporaryDirectory(prefix="gab-sens-") as tmp:
        for run_dir in sorted((paths.PUBLISHED / "runs").iterdir()):
            letter = run_dir.name[0]
            off = official(run_dir)
            alt, diag = alt_blocks(run_solution(letter, tmp), ref)
            total_alt = round(off["total"] - off["A"] - off["B"] - off["C"] + alt["A"] + alt["B"] + alt["C"], 2)
            rows.append({"run_id": off["run_id"], "scenario": letter,
                         "official_A": off["A"], "alt_A": alt["A"], "official_B": off["B"], "alt_B": alt["B"],
                         "official_C": off["C"], "alt_C": alt["C"],
                         "official_total": off["total"], "alt_total": total_alt,
                         "delta_total": round(total_alt - off["total"], 2),
                         "included_repaired": ";".join(diag["included_repaired"]),
                         "wrong_points_alt": diag["wrong_points"]})
    header = f"{'run':34} {'off A':>6} {'alt A':>6} {'off B':>6} {'alt B':>6} {'off C':>6} {'alt C':>6} {'off tot':>8} {'alt tot':>8}"
    print(header)
    for r in rows:
        print(f"{r['run_id']:34} {r['official_A']:6} {r['alt_A']:6} {r['official_B']:6} {r['alt_B']:6} "
              f"{r['official_C']:6} {r['alt_C']:6} {r['official_total']:8} {r['alt_total']:8}")
    if args.write:
        out = pathlib.Path(args.write)
        out.mkdir(parents=True, exist_ok=True)
        meta = {"criterion": "L1-alt", "repairable_polygons": REPAIRABLE, "not_repairable_invalid": NOT_REPAIRABLE,
                "repair": "append first position to close the ring",
                "reference_for_repaired": {k: {"area_ha": v["area_ha"], "points_inside_or_on_boundary": len(v["points"])}
                                           for k, v in ref.items()},
                "official_scores_modified": False, "runs": rows}
        (out / "repaired_polygons.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        with (out / "repaired_polygons.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
