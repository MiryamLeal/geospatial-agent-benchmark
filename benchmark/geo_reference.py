"""Independent reference geometry (standard library only).

Exact rational arithmetic is used for validity, containment and boundary tests,
so the expected answers do not depend on floating point tolerances. Area uses
a spherical Lambert Azimuthal Equal Area projection centred on the dataset.
This module is reference material: it must not be copied into any scenario directory (the harness flags it).
"""

import math
from fractions import Fraction

EARTH_RADIUS_M = 6371008.7714
CENTER_LON = -101.0
CENTER_LAT = 25.0


def exact(value):
    """Exact rational value of a JSON number written with a finite decimal repr."""
    return Fraction(repr(float(value)))


def exact_ring(ring):
    return [(exact(x), exact(y)) for x, y in ring]


def _orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(a, b, p):
    return (min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
            and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))


def _segments_intersect(p1, p2, q1, q2):
    d1, d2 = _orient(q1, q2, p1), _orient(q1, q2, p2)
    d3, d4 = _orient(p1, p2, q1), _orient(p1, p2, q2)
    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
        return True
    if d1 == 0 and _on_segment(q1, q2, p1):
        return True
    if d2 == 0 and _on_segment(q1, q2, p2):
        return True
    if d3 == 0 and _on_segment(p1, p2, q1):
        return True
    if d4 == 0 and _on_segment(p1, p2, q2):
        return True
    return False


def ring_problems(ring):
    """Return the list of validity problems of a single closed linear ring."""
    problems = []
    if len(ring) < 4:
        problems.append("too_few_positions")
        return problems
    if ring[0] != ring[-1]:
        problems.append("not_closed")
        return problems
    pts = exact_ring(ring)
    edges = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    m = len(edges)
    if any(a == b for a, b in edges):
        problems.append("repeated_consecutive_position")
    for i in range(m):
        for j in range(i + 1, m):
            if j == i + 1 or (i == 0 and j == m - 1):
                continue  # adjacent edges share a vertex by construction
            if _segments_intersect(*edges[i], *edges[j]):
                problems.append("self_intersection")
                return problems
    return problems


def polygon_problems(coordinates):
    if not coordinates:
        return ["no_rings"]
    return ring_problems(coordinates[0])


def covers(ring_exact, p):
    """Boundary-inclusive point-in-ring test with exact arithmetic."""
    m = len(ring_exact) - 1
    for i in range(m):
        a, b = ring_exact[i], ring_exact[i + 1]
        if _orient(a, b, p) == 0 and _on_segment(a, b, p):
            return True
    inside = False
    for i in range(m):
        a, b = ring_exact[i], ring_exact[i + 1]
        if (a[1] > p[1]) != (b[1] > p[1]):
            x_cross = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if p[0] < x_cross:
                inside = not inside
    return inside


def bbox(ring):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


def laea_xy(lon, lat):
    lam, phi = math.radians(float(lon)), math.radians(float(lat))
    lam0, phi0 = math.radians(CENTER_LON), math.radians(CENTER_LAT)
    cos_c = math.sin(phi0) * math.sin(phi) + math.cos(phi0) * math.cos(phi) * math.cos(lam - lam0)
    k = math.sqrt(2.0 / (1.0 + cos_c))
    x = EARTH_RADIUS_M * k * math.cos(phi) * math.sin(lam - lam0)
    y = EARTH_RADIUS_M * k * (math.cos(phi0) * math.sin(phi)
                              - math.sin(phi0) * math.cos(phi) * math.cos(lam - lam0))
    return x, y


def area_ha(ring):
    """Area in hectares of a simple ring, computed in the LAEA projection."""
    xy = [laea_xy(x, y) for x, y in ring]
    twice = 0.0
    for i in range(len(xy) - 1):
        twice += xy[i][0] * xy[i + 1][1] - xy[i + 1][0] * xy[i][1]
    return abs(twice) / 2.0 / 10000.0
