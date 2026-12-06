#!/usr/bin/env python3
"""Build summary tables (CSV + Markdown) and SVG figures from the published results.

Inputs : results/original/runs/*/result.json, results/original/runs/*/meta.json,
         results/tokens.csv, results/sensitivity/repaired_polygons.json
Outputs: results/summary.csv, docs/results-tables.md, figures/*.svg
Standard library only. Re-running is idempotent.
"""
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
RUNS = ROOT / "results" / "original" / "runs"
CLASS = {"A": "single Claude", "B": "single Claude", "F": "single Claude", "C": "single Codex",
         "D": "coordinated", "E": "coordinated", "G": "coordinated"}
# Project palette (own choice; not taken from any design system). Every fill and text colour must reach
# >= 3:1 WCAG contrast against the white background -- enforced by tests/test_audit_and_published.py.
COLOR = {"single Claude": "#3a56a8", "single Codex": "#b8560f", "coordinated": "#00836a"}
NEUTRAL = "#66707a"   # coordinator / forwarder segments
INK, MUTED, GRID, BG = "#1b1f23", "#586069", "#e1e4e8", "#ffffff"
FONT = "font-family=\"Helvetica, Arial, sans-serif\""


def load():
    rows = []
    for d in sorted(RUNS.iterdir()):
        r = json.loads((d / "result.json").read_text(encoding="utf-8"))
        m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        s = r["scores"]
        frac = s["B_intersection"]["detail"]["exact_match_fraction"]
        rows.append({
            "scenario": r["scenario"], "run_id": r["run_id"], "agent": r["meta"]["agent"],
            "model": r["meta"]["model"], "effort": r["meta"]["effort"],
            "total": r["total_score"], "A": s["A_validation"]["score"], "B": s["B_intersection"]["score"],
            "C": s["C_areas"]["score"], "D": s["D_optimization"]["score"], "E": s["E_geojson"]["score"],
            "F": s["F_tests_reproducibility"]["score"],
            "wrong_points": round((1 - frac) * 10000),
            "dev_seconds": r["dev_seconds"], "coordination_seconds": m.get("coordination_seconds"),
            "runtime_seconds": r["runtime_seconds"], "tests": f'{r["tests"]["passed"]}/{r["tests"]["total"]}',
            "reproducible": r["reproducible"], "dependencies": r["dependencies"]["label"],
            "deviations": len(m.get("protocol_deviations", [])),
        })
    return rows


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;")


class Svg:
    def __init__(self, w, h, title, desc):
        self.w, self.h, self.parts = w, h, []
        self.head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
                     f'role="img" aria-labelledby="t d"><title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc>'
                     f'<rect width="{w}" height="{h}" fill="{BG}"/>')

    def text(self, x, y, s, size=12, fill=INK, anchor="start", weight="normal"):
        self.parts.append(f'<text x="{x}" y="{y}" {FONT} font-size="{size}" fill="{fill}" '
                          f'text-anchor="{anchor}" font-weight="{weight}">{esc(s)}</text>')

    def line(self, x1, y1, x2, y2, stroke=GRID, width=1):
        self.parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{width}"/>')

    def rect(self, x, y, w, h, fill):
        self.parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{h:.1f}" fill="{fill}" rx="2"/>')

    def circle(self, x, y, r, fill, stroke=BG, sw=2):
        self.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def save(self, path):
        pathlib.Path(path).write_text(self.head + "".join(self.parts) + "</svg>\n", encoding="utf-8")


def legend(svg, x, y):
    for i, (k, c) in enumerate(COLOR.items()):
        svg.rect(x + i * 150, y - 9, 10, 10, c)
        svg.text(x + i * 150 + 15, y, k, 11, MUTED)


def fig_scores(rows, sens, path):
    svg = Svg(720, 360, "Total score per configuration",
              "Dot plot of the official total score (0-100) of configurations A-G; hollow ring marks the "
              "complementary L1-alt score for A.")
    svg.text(20, 26, "Official total score, configurations A–G (one run each)", 15, INK, weight="bold")
    svg.text(20, 44, "Axis starts at 90: all runs are within 5.3 points; differences are not statistically interpretable.", 11, MUTED)
    x0, x1, lo, hi = 90, 640, 90.0, 100.0
    sx = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0 - 70)
    for t in range(90, 101, 2):
        svg.line(sx(t) + 70, 70, sx(t) + 70, 300)
        svg.text(sx(t) + 70, 318, str(t), 11, MUTED, "middle")
    alt = {r["scenario"]: r["alt_total"] for r in sens["runs"]}
    for i, r in enumerate(rows):
        y = 90 + i * 30
        svg.text(60, y + 4, r["scenario"], 12, INK, "end", "bold")
        svg.circle(sx(r["total"]) + 70, y, 6, COLOR[CLASS[r["scenario"]]])
        svg.text(sx(r["total"]) + 82, y + 4, f'{r["total"]:.2f}', 11, INK)
        if abs(alt[r["scenario"]] - r["total"]) > 1e-9:
            svg.parts.append(f'<circle cx="{sx(alt[r["scenario"]]) + 70:.1f}" cy="{y}" r="7" fill="none" '
                             f'stroke="{COLOR[CLASS[r["scenario"]]]}" stroke-width="2"/>')
            svg.text(sx(alt[r["scenario"]]) + 70, y - 12, f'L1-alt {alt[r["scenario"]]:.2f}', 10, MUTED, "end")
    legend(svg, 90, 345)
    svg.save(path)


def stacked(rows_spec, path, title, desc, subtitle, unit, fmt):
    h = 70 + len(rows_spec) * 30 + 70
    svg = Svg(720, h, title, desc)
    svg.text(20, 26, title, 15, INK, weight="bold")
    svg.text(20, 44, subtitle, 11, MUTED)
    mx = max(sum(v for _, v, _ in segs) for _, segs in rows_spec)
    left, width = 60, 540
    for i, (label, segs) in enumerate(rows_spec):
        y = 70 + i * 30
        svg.text(left - 8, y + 14, label, 12, INK, "end", "bold")
        x = left
        for name, val, color in segs:
            w = val / mx * width
            if w > 0:
                svg.rect(x, y, max(w - 2, 1), 20, color)
            x += w
        svg.text(x + 6, y + 14, fmt(sum(v for _, v, _ in segs)), 11, INK)
    svg.line(left, 62, left, h - 72, "#999999")
    svg.text(left, h - 54, unit, 11, MUTED)
    svg.save(path)
    return svg


def fig_time(rows, path):
    spec = []
    for r in rows:
        c = COLOR[CLASS[r["scenario"]]]
        if r["coordination_seconds"]:
            coord = r["coordination_seconds"]
            spec.append((r["scenario"], [("coordination", coord, NEUTRAL), ("code agent", r["dev_seconds"] - coord, c)]))
        else:
            spec.append((r["scenario"], [("code agent", r["dev_seconds"], c)]))
    s = stacked(spec, path, "Development time per configuration",
                "Stacked horizontal bars: coordination time (grey) and code-agent time (class colour) in seconds.",
                "Grey = coordination; coloured = code agent. Wall-clock seconds, one run each.", "seconds", lambda v: f"{v:.1f} s")
    return s


def fig_tokens(rows, path):
    tok = list(csv.DictReader((ROOT / "results" / "tokens.csv").open(encoding="utf-8")))
    spec = []
    for r in rows:
        sc = r["scenario"]
        segs = []
        for t in tok:
            if t["scenario"] != sc:
                continue
            color = {"coordinator": NEUTRAL, "forwarder": NEUTRAL}.get(t["role"], COLOR[CLASS[sc]])
            segs.append((t["role"], int(t["output"]), color))
        spec.append((sc, segs))
    stacked(spec, path, "Output tokens per configuration",
            "Stacked horizontal bars of output tokens by role.",
            "Historical observation, output tokens only; not cost or quota; limited verification. Grey = coordinator/forwarder.",
            "output tokens", lambda v: f"{int(v):,}")


def fig_errors(rows, path):
    spec = [(r["scenario"], [("wrong points", r["wrong_points"], COLOR[CLASS[r["scenario"]]])]) for r in rows]
    stacked(spec, path, "Points assigned incorrectly (of 10,000)",
            "Horizontal bars of the number of incorrectly assigned points per configuration.",
            "Official criterion. A: repaired polygons counted as failures (L1); C and E: boundary points missed.",
            "points", lambda v: f"{int(v)}")


def tables(rows, sens):
    alt = {r["scenario"]: r for r in sens["runs"]}
    out = ["<!-- generated by tools/build_report.py; do not edit -->", "",
           "### Scores by block (official criterion v2)", "",
           "| Config | Agent / model / effort | A (20) | B (25) | C (20) | D (10) | E (10) | F (15) | **Total** | L1-alt total |",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        out.append(f'| {r["scenario"]} | {r["model"]} / {r["effort"]} | {r["A"]:.2f} | {r["B"]:.2f} | {r["C"]:.2f} | '
                   f'{r["D"]:.2f} | {r["E"]:.2f} | {r["F"]:.2f} | **{r["total"]:.2f}** | {alt[r["scenario"]]["alt_total"]:.2f} |')
    out += ["", "### Accuracy, tests, time and verification", "",
            "| Config | Wrong points /10,000 | Tests | Dev time (s) | `run.sh` (s) | Reproducible | Dependencies | Protocol deviations |",
            "|---|---:|---:|---:|---:|:---:|---|---:|"]
    for r in rows:
        out.append(f'| {r["scenario"]} | {r["wrong_points"]} | {r["tests"]} | {r["dev_seconds"]} | {r["runtime_seconds"]} | '
                   f'{"yes" if r["reproducible"] else "no"} | {r["dependencies"]} | {r["deviations"]} |')
    out += ["", "### Output tokens by role — historical observations (API usage recorded by a private local tool; not cost or quota; independent verification limited, see [token-metrics.md](token-metrics.md))", "",
            "| Config | Role | Model | Uncached in | Cache read | Cache write | Output | Reasoning (in output) |",
            "|---|---|---|---:|---:|---:|---:|---:|"]
    for t in csv.DictReader((ROOT / "results" / "tokens.csv").open(encoding="utf-8")):
        f = lambda v: "n/a" if v in ("", None) else (v if not v.isdigit() else f"{int(v):,}")
        out.append(f'| {t["scenario"]} | {t["role"]} | {t["model"]} | {f(t["uncached_input"])} | {f(t["cache_read"])} | '
                   f'{f(t["cache_write"])} | {f(t["output"])} | {f(t["reasoning_of_output"])} |')
    out.append("")
    return "\n".join(out)


def main():
    rows = load()
    sens = json.loads((ROOT / "results" / "sensitivity" / "repaired_polygons.json").read_text(encoding="utf-8"))
    fields = list(rows[0].keys())
    with (ROOT / "results" / "summary.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    fig = ROOT / "figures"
    fig.mkdir(exist_ok=True)
    fig_scores(rows, sens, fig / "scores.svg")
    fig_time(rows, fig / "dev_time.svg")
    fig_tokens(rows, fig / "output_tokens.svg")
    fig_errors(rows, fig / "assignment_errors.svg")
    (ROOT / "docs" / "results-tables.md").write_text(tables(rows, sens), encoding="utf-8")
    print("wrote results/summary.csv, docs/results-tables.md, figures/*.svg")


if __name__ == "__main__":
    main()
