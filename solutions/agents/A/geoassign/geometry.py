"""Primitivas geométricas en EPSG:4326 (lon, lat) y proyección de igual área.

Todo es aritmética de coma flotante determinista: no se usan generadores
aleatorios, conjuntos sin ordenar ni dependencias externas.
"""

import math

EARTH_RADIUS_M = 6371008.7714
LAEA_LON0 = -101.0
LAEA_LAT0 = 25.0

# Tolerancia (en grados, ~1e-7 m) para considerar que un punto está sobre un borde.
BOUNDARY_EPS = 1e-12


def project_laea(lon, lat):
    """Lambert Azimuthal Equal Area esférica centrada en (LAEA_LON0, LAEA_LAT0)."""
    lam = math.radians(lon)
    phi = math.radians(lat)
    lam0 = math.radians(LAEA_LON0)
    phi0 = math.radians(LAEA_LAT0)
    dlam = lam - lam0
    cos_c = math.sin(phi0) * math.sin(phi) + math.cos(phi0) * math.cos(phi) * math.cos(dlam)
    k = math.sqrt(2.0 / (1.0 + cos_c))
    x = EARTH_RADIUS_M * k * math.cos(phi) * math.sin(dlam)
    y = EARTH_RADIUS_M * k * (
        math.cos(phi0) * math.sin(phi) - math.sin(phi0) * math.cos(phi) * math.cos(dlam)
    )
    return x, y


def ring_area_m2(ring):
    """Área en m² de un anillo cerrado (primera posición == última) proyectado a LAEA."""
    pts = [project_laea(x, y) for x, y in ring]
    total = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        total += x1 * y2 - x2 * y1
    return abs(total) / 2.0


def ring_area_ha(ring):
    return ring_area_m2(ring) / 10000.0


def _orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _within_box(a, b, p):
    return (min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
            and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))


def segments_intersect(p1, p2, p3, p4):
    """True si los segmentos se cruzan o se tocan (incluye contacto en extremos)."""
    d1 = _orient(p3, p4, p1)
    d2 = _orient(p3, p4, p2)
    d3 = _orient(p1, p2, p3)
    d4 = _orient(p1, p2, p4)
    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and \
       ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
        return True
    if d1 == 0 and _within_box(p3, p4, p1):
        return True
    if d2 == 0 and _within_box(p3, p4, p2):
        return True
    if d3 == 0 and _within_box(p1, p2, p3):
        return True
    if d4 == 0 and _within_box(p1, p2, p4):
        return True
    return False


def ring_has_self_intersection(ring):
    """Comprueba autointersección entre aristas no adyacentes de un anillo cerrado."""
    edges = list(zip(ring, ring[1:]))
    n = len(edges)
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:  # aristas adyacentes por el cierre
                continue
            if segments_intersect(edges[i][0], edges[i][1], edges[j][0], edges[j][1]):
                return True
    return False


def _dist_point_segment(p, a, b):
    ax, ay = a
    bx, by = b
    dx = bx - ax
    dy = by - ay
    length_sq = dx * dx + dy * dy
    if length_sq == 0.0:
        t = 0.0
    else:
        t = ((p[0] - ax) * dx + (p[1] - ay) * dy) / length_sq
        t = max(0.0, min(1.0, t))
    cx = ax + t * dx
    cy = ay + t * dy
    return math.hypot(p[0] - cx, p[1] - cy)


def point_on_ring(p, ring, eps=BOUNDARY_EPS):
    """True si p está sobre alguna arista del anillo (incluye vértices)."""
    for a, b in zip(ring, ring[1:]):
        if _dist_point_segment(p, a, b) <= eps:
            return True
    return False


def point_in_ring_crossing(p, ring):
    """Regla de cruce (ray casting) para interior estricto; no trata el borde."""
    px, py = p
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > py) != (y2 > py):
            x_int = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
            if px < x_int:
                inside = not inside
    return inside


def point_in_polygon_inclusive(p, ring):
    """Pertenencia con borde: punto sobre el borde o en el interior."""
    return point_on_ring(p, ring) or point_in_ring_crossing(p, ring)


def bbox_of(ring):
    xs = [x for x, _ in ring]
    ys = [y for _, y in ring]
    return min(xs), min(ys), max(xs), max(ys)


def bbox_contains(bbox, p, eps=BOUNDARY_EPS):
    minx, miny, maxx, maxy = bbox
    return (minx - eps <= p[0] <= maxx + eps) and (miny - eps <= p[1] <= maxy + eps)
