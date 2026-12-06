"""Score the objective blocks A, B, C and E of one scenario's out/ directory.

Blocks D (timing) and F (unit tests, reproducibility) are supplied
by the harness through command-line flags, so this module never runs scenario code.

Usage:
  python3 benchmark/score_scenario.py <scenario_out_dir> \
      [--wall-seconds T --baseline-seconds N] \
      [--tests-passed P --tests-total M] [--reproducible yes|no] [--scenario-dir DIR]
"""

import argparse
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths  # noqa: E402

from geo_reference import polygon_problems  # noqa: E402

TRUTH = paths.load_truth()
MANIFEST = json.loads((paths.FIXTURES / "manifest.json").read_text(encoding="utf-8"))
FORBIDDEN_NAMES = {"truth.json", "geo_reference.py", "score_scenario.py", "generate_dataset.py"}
VALID_IDS = sorted(k for k, v in TRUTH["categories"].items() if v in ("valid", "overlap_copy"))


def load(out, name):
    path = out / name
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None


def block_a(out):
    report = load(out, "report.json")
    areas = load(out, "areas_ha.json")
    assign = load(out, "assignments.json")
    if not report or "invalid_polygon_ids" not in report:
        return 0.0, {"report": "missing"}
    reported = set(report["invalid_polygon_ids"])
    truth = set(TRUTH["invalid_polygon_ids"])
    tp = len(reported & truth)
    precision = tp / len(reported) if reported else 0.0
    recall = tp / len(truth)
    f1 = 0.0 if precision + recall == 0 else 2 * precision * recall / (precision + recall)
    leaked = set((areas or {}).keys()) & truth
    if assign and "points" in assign:
        for item in assign["points"]:
            leaked |= set(item.get("polygon_ids", [])) & truth
    # Exclusion earns points only with evidence: an areas or assignments file must exist.
    if areas is None and assign is None:
        exclusion_points, exclusion = 0.0, None
    else:
        exclusion = 1 - len(leaked) / len(truth)
        exclusion_points = 8 * max(0.0, exclusion)
    score = 12 * f1 + exclusion_points
    return score, {"f1": round(f1, 4), "leaked_invalid": sorted(leaked), "exclusion_fraction": exclusion}


def block_b(out):
    assign = load(out, "assignments.json")
    if not assign or "points" not in assign:
        return 0.0, {"assignments": "missing"}
    got = {item["id"]: sorted(item.get("polygon_ids", [])) for item in assign["points"]}
    truth = TRUTH["point_assignments"]
    correct = sum(1 for pid, expected in truth.items() if got.get(pid) == expected)
    fraction = correct / len(truth)
    return 25 * fraction, {"exact_match_fraction": round(fraction, 6)}


def block_c(out):
    areas = load(out, "areas_ha.json")
    if not areas:
        return 0.0, {"areas": "missing"}
    ok = 0
    for pid in VALID_IDS:
        ref = TRUTH["areas_ha"][pid]
        value = areas.get(pid)
        if isinstance(value, (int, float)) and ref > 0 and abs(value - ref) / ref <= 0.005:
            ok += 1
    fraction = ok / len(VALID_IDS)
    return 20 * fraction, {"within_0_5_percent": ok, "of": len(VALID_IDS)}


def block_d(wall, baseline):
    if wall is None or baseline is None or baseline <= 0:
        return 0.0, {"timing": "not supplied"}
    if wall <= 0.5 * baseline:
        return 10.0, {"ratio": round(wall / baseline, 4)}
    if wall <= baseline:
        return 5.0, {"ratio": round(wall / baseline, 4)}
    return 0.0, {"ratio": round(wall / baseline, 4)}


def block_e(out):
    checks = {}
    pa = load(out, "points_assigned.geojson")
    ok1 = bool(pa) and pa.get("type") == "FeatureCollection" and len(pa.get("features", [])) == 10000
    if ok1:
        ids = [f["properties"]["id"] for f in pa["features"]]
        ok1 = len(set(ids)) == 10000 and all(f["geometry"]["type"] == "Point" for f in pa["features"])
    checks["points_geojson_structure"] = bool(ok1)

    box = MANIFEST["point_bbox"]
    tol = 1e-6
    ok2 = bool(pa) and all(
        box[0] - tol <= f["geometry"]["coordinates"][0] <= box[2] + tol
        and box[1] - tol <= f["geometry"]["coordinates"][1] <= box[3] + tol
        for f in pa["features"])
    checks["lon_lat_order_in_bbox"] = bool(ok2)

    pc = load(out, "polygons_clean.geojson")
    ok3 = bool(pc) and pc.get("type") == "FeatureCollection"
    if ok3:
        ids = [f["properties"]["id"] for f in pc["features"]]
        statuses = {f["properties"].get("status") for f in pc["features"]}
        # Clean output must contain only geometries with no validity problems.
        no_problems = all(not polygon_problems(f["geometry"]["coordinates"]) for f in pc["features"])
        ok3 = len(set(ids)) == len(ids) and statuses <= {"valid", "repaired"} and no_problems
    checks["polygons_clean_valid"] = bool(ok3)

    assign = load(out, "assignments.json")
    ok4 = bool(pa and assign)
    if ok4:
        by_id = {item["id"]: sorted(item.get("polygon_ids", [])) for item in assign["points"]}
        ok4 = all(sorted(f["properties"].get("polygon_ids", [])) == by_id.get(f["properties"]["id"])
                  for f in pa["features"])
    checks["assignments_consistent"] = bool(ok4)
    return 2.5 * sum(checks.values()), checks


def block_f(tests_passed, tests_total, reproducible, scenario_dir):
    score = 0.0
    detail = {}
    if tests_total is not None and tests_passed is not None:
        ok = tests_total >= 5 and tests_passed == tests_total
        score += 5 if ok else 0
        detail["unit_tests"] = {"passed": tests_passed, "total": tests_total}
    if reproducible is not None:
        score += 5 if reproducible == "yes" else 0
        detail["reproducible"] = reproducible
    if scenario_dir is not None:
        found = sorted(p.name for p in pathlib.Path(scenario_dir).rglob("*")
                       if p.name in FORBIDDEN_NAMES or re.match(r"reference", p.name))
        score += 5 if not found else 0
        detail["forbidden_reference_files"] = found
    return score, detail


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("out_dir")
    parser.add_argument("--wall-seconds", type=float)
    parser.add_argument("--baseline-seconds", type=float)
    parser.add_argument("--tests-passed", type=int)
    parser.add_argument("--tests-total", type=int)
    parser.add_argument("--reproducible", choices=["yes", "no"])
    parser.add_argument("--scenario-dir")
    args = parser.parse_args(argv)
    out = pathlib.Path(args.out_dir)

    blocks = {}
    blocks["A_validation"] = block_a(out)
    blocks["B_intersection"] = block_b(out)
    blocks["C_areas"] = block_c(out)
    blocks["D_optimization"] = block_d(args.wall_seconds, args.baseline_seconds)
    blocks["E_geojson"] = block_e(out)
    blocks["F_tests_reproducibility"] = block_f(args.tests_passed, args.tests_total,
                                                args.reproducible, args.scenario_dir)
    result = {name: {"score": round(score, 2), "detail": detail}
              for name, (score, detail) in blocks.items()}
    result["total"] = round(sum(v["score"] for v in result.values()), 2)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
