"""Numerical equivalence of ``areas_ha.json`` across platforms (standard library only).

Why this exists
---------------
Several archived solutions (C, D, E, G) write polygon areas as full-precision floats computed with
``math.sin/cos/sqrt``. The C standard library behind ``math`` (libm) is not bit-for-bit identical on every
operating system, so the last digits of those floats can differ between, say, macOS and Linux even though the
algorithm and the inputs are identical. The scores are unaffected, but the SHA-256 of ``areas_ha.json`` changes.

Two verification levels
-----------------------
1. **Exact**: SHA-256 of every output file equals the published digest (guaranteed on the same platform and
   Python as the original runs).
2. **Numerical, areas only**: all files except ``areas_ha.json`` must still match by SHA-256; ``areas_ha.json`` must
   have exactly the same keys and every value must agree with the archived reference values within the tolerance below.

Tolerance (deliberately strict and unrelated to the rubric's 0.5 %)
-------------------------------------------------------------------
``REL_TOL = 1e-9``. Rationale:
  * IEEE-754 double precision has a relative resolution of about 1.1e-16. Differences between ``libm`` implementations in
    a chain of trigonometric calls and a sum of tens of terms amplify to a few thousand ULPs. **Measured** between the
    original platform (macOS) and the GitHub Actions Linux runner: maximum relative difference 5.1e-13 over the 94 areas of
    runs C, D, E and G. ``1e-9`` leaves a margin of more than three orders of magnitude over that observation.
  * It is **six orders of magnitude tighter** than the rubric tolerance (5e-3). Real defects are far above it: using the
    mean Earth radius 6371000 m instead of 6371008.7714 m changes every area by 2.7e-6 (relative), a different projection
    centre or a planar approximation changes areas by 1e-4 or more, and a single wrong polygon is off by far more.
  * Where a solution *rounds* areas to 6 decimals (A, B, F), two platforms can legitimately differ by one unit of the last
    kept digit if a value lies on a rounding boundary; ``QUANTUM = 1e-6`` ha is therefore also accepted, but **only** when both
    numbers are exactly representable with at most 6 decimals.

``compare_areas`` never relaxes anything else: keys, types and finiteness are checked exactly.
"""
import math

REL_TOL = 1e-9
QUANTUM = 1e-6
QUANTUM_SLACK = 1e-12  # absorbs binary representation of decimal fractions
RUBRIC_REL_TOL = 5e-3  # block C of the rubric; shown only to document the margin


def _is_six_decimal(value):
    return abs(value * 1e6 - round(value * 1e6)) <= 1e-6


def compare_areas(reference, candidate):
    """Compare two ``{polygon_id: area_ha}`` mappings. Returns a dict with ``ok`` and diagnostics."""
    problems = []
    if not isinstance(reference, dict) or not isinstance(candidate, dict):
        return {"ok": False, "problems": ["both inputs must be JSON objects"], "n": 0, "max_rel": None, "max_abs": None}
    missing = sorted(set(reference) - set(candidate))
    extra = sorted(set(candidate) - set(reference))
    if missing:
        problems.append(f"missing ids: {missing[:5]}")
    if extra:
        problems.append(f"unexpected ids: {extra[:5]}")
    max_rel = max_abs = 0.0
    n = 0
    for key in sorted(set(reference) & set(candidate)):
        a, b = reference[key], candidate[key]
        if isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
            problems.append(f"{key}: non-numeric value")
            continue
        if not (math.isfinite(a) and math.isfinite(b)):
            problems.append(f"{key}: non-finite value")
            continue
        n += 1
        diff = abs(a - b)
        scale = max(abs(a), abs(b))
        rel = diff / scale if scale > 0 else 0.0
        max_rel, max_abs = max(max_rel, rel), max(max_abs, diff)
        within = rel <= REL_TOL or (_is_six_decimal(a) and _is_six_decimal(b) and diff <= QUANTUM + QUANTUM_SLACK)
        if not within:
            problems.append(f"{key}: reference={a!r} candidate={b!r} rel={rel:.3e}")
    return {"ok": not problems, "problems": problems, "n": n, "max_rel": max_rel, "max_abs": max_abs}
