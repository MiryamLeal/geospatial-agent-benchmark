"""Validación, pertenencia, áreas y exportación GeoJSON (solo biblioteca estándar)."""
import json
import math
import os
from decimal import Decimal
from fractions import Fraction

SCALE = 10 ** 12
R = 6371008.7714
LON0, LAT0 = math.radians(-101.0), math.radians(25.0)


def to_int(v):
    """Coordenada decimal -> entero exacto (escala 1e12)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError("coordenada no numérica")
    if isinstance(v, float) and not math.isfinite(v):
        raise ValueError("coordenada no finita")
    f = Fraction(Decimal(repr(v))) * SCALE
    return round(f) if f.denominator != 1 else int(f)


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _sign(x):
    return (x > 0) - (x < 0)


def _on_seg(p, a, b):
    return (_cross(a, b, p) == 0 and min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
            and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))


def segments_intersect(a, b, c, d):
    d1, d2 = _sign(_cross(a, b, c)), _sign(_cross(a, b, d))
    d3, d4 = _sign(_cross(c, d, a)), _sign(_cross(c, d, b))
    if d1 * d2 < 0 and d3 * d4 < 0:
        return True
    return (_on_seg(c, a, b) or _on_seg(d, a, b)
            or _on_seg(a, c, d) or _on_seg(b, c, d))


def ring_valid(ring):
    """Anillo (lista de [x, y] float) -> (ok, enteros)."""
    try:
        if not isinstance(ring, list) or len(ring) < 4:
            return False, None
        pts = [(to_int(p[0]), to_int(p[1])) for p in ring]
    except (ValueError, TypeError, IndexError, ArithmeticError):
        return False, None
    if pts[0] != pts[-1]:
        return False, None
    n = len(pts) - 1  # segmentos
    if len(set(pts[:-1])) < 3:
        return False, None
    if len(set(pts[:-1])) != n:  # vértice repetido => autointersección
        return False, None
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        for j in range(i + 1, n):
            c, d = pts[j], pts[j + 1]
            if j == i + 1:  # adyacentes: solo comparten b==c; solapamiento colineal es inválido
                if _cross(a, b, d) == 0 and _on_seg(d, a, b):
                    return False, None
                if _cross(a, b, d) == 0 and _on_seg(a, c, d):
                    return False, None
                continue
            if i == 0 and j == n - 1:  # cierre del anillo
                if _cross(c, d, b) == 0 and (_on_seg(b, c, d) or _on_seg(c, a, b)):
                    return False, None
                continue
            if segments_intersect(a, b, c, d):
                return False, None
    if _ring_area2(pts) == 0:
        return False, None
    return True, pts


def _ring_area2(pts):
    return sum(pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1]
               for i in range(len(pts) - 1))


def validate_polygon(geom):
    """Devuelve lista de anillos enteros si es válido, o None."""
    if not isinstance(geom, dict) or geom.get("type") != "Polygon":
        return None
    coords = geom.get("coordinates")
    if not isinstance(coords, list) or not coords:
        return None
    rings = []
    for r in coords:
        ok, pts = ring_valid(r)
        if not ok:
            return None
        rings.append(pts)
    # Los anillos interiores no deben cruzar otros anillos
    for i in range(len(rings)):
        for j in range(i + 1, len(rings)):
            for a in range(len(rings[i]) - 1):
                for b in range(len(rings[j]) - 1):
                    if segments_intersect(rings[i][a], rings[i][a + 1],
                                          rings[j][b], rings[j][b + 1]):
                        return None
    return rings


def point_in_ring(p, ring):
    """1 dentro, 0 borde, -1 fuera (aritmética entera exacta)."""
    x, y = p
    inside = False
    for i in range(len(ring) - 1):
        a, b = ring[i], ring[i + 1]
        if _on_seg(p, a, b):
            return 0
        if (a[1] > y) != (b[1] > y):
            # x de cruce > x  <=>  signo según orientación
            c = _cross(a, b, p)
            if (c > 0) == (b[1] > a[1]):
                inside = not inside
    return 1 if inside else -1


def point_in_polygon(p, rings):
    r = point_in_ring(p, rings[0])
    if r <= 0:
        return r == 0
    for hole in rings[1:]:
        h = point_in_ring(p, hole)
        if h == 0:
            return True
        if h == 1:
            return False
    return True


def area_ha(coords):
    """Superficie (ha) con Lambert Azimuthal Equal Area esférica."""
    def proj(lon, lat):
        lam, phi = math.radians(lon), math.radians(lat)
        dl = lam - LON0
        k = math.sqrt(2 / (1 + math.sin(LAT0) * math.sin(phi)
                           + math.cos(LAT0) * math.cos(phi) * math.cos(dl)))
        return (R * k * math.cos(phi) * math.sin(dl),
                R * k * (math.cos(LAT0) * math.sin(phi)
                         - math.sin(LAT0) * math.cos(phi) * math.cos(dl)))
    total = 0.0
    for idx, ring in enumerate(coords):
        q = [proj(p[0], p[1]) for p in ring]
        s = 0.0
        for i in range(len(q) - 1):
            s += q[i][0] * q[i + 1][1] - q[i + 1][0] * q[i][1]
        a = abs(s) / 2
        total += a if idx == 0 else -a
    return round(total / 10000.0, 6)


def bbox(rings):
    xs = [p[0] for p in rings[0]]
    ys = [p[1] for p in rings[0]]
    return min(xs), min(ys), max(xs), max(ys)


class GridIndex:
    """Índice de rejilla uniforme sobre cajas envolventes."""

    def __init__(self, boxes, n=32):
        self.boxes = boxes
        if not boxes:
            self.cells, self.n = {}, n
            return
        self.minx = min(b[0] for b in boxes.values())
        self.miny = min(b[1] for b in boxes.values())
        maxx = max(b[2] for b in boxes.values())
        maxy = max(b[3] for b in boxes.values())
        self.n = n
        self.w = max((maxx - self.minx) // n + 1, 1)
        self.h = max((maxy - self.miny) // n + 1, 1)
        self.cells = {}
        for k, b in boxes.items():
            for cx in range(self._cx(b[0]), self._cx(b[2]) + 1):
                for cy in range(self._cy(b[1]), self._cy(b[3]) + 1):
                    self.cells.setdefault((cx, cy), []).append(k)

    def _cx(self, x):
        return min(max((x - self.minx) // self.w, 0), self.n - 1)

    def _cy(self, y):
        return min(max((y - self.miny) // self.h, 0), self.n - 1)

    def candidates(self, p):
        if not self.boxes or not (self.minx <= p[0] and self.miny <= p[1]):
            pass
        out = []
        for k in self.cells.get((self._cx(p[0]), self._cy(p[1])), ()):
            b = self.boxes[k]
            if b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]:
                out.append(k)
        return out


def process(polys_fc, points_fc):
    invalid, valid = [], {}  # id -> (feature, rings)
    for f in polys_fc["features"]:
        pid = f["properties"]["id"]
        rings = validate_polygon(f.get("geometry"))
        if rings is None:
            invalid.append(pid)
        else:
            valid[pid] = (f, rings)
    invalid.sort()
    index = GridIndex({k: bbox(v[1]) for k, v in valid.items()})
    pts = []
    for f in points_fc["features"]:
        c = f["geometry"]["coordinates"]
        p = (to_int(c[0]), to_int(c[1]))
        ids = sorted(k for k in index.candidates(p) if point_in_polygon(p, valid[k][1]))
        pts.append((f["properties"]["id"], c, ids))
    pts.sort(key=lambda t: t[0])
    areas = {k: area_ha(valid[k][0]["geometry"]["coordinates"]) for k in sorted(valid)}
    return invalid, valid, pts, areas


def dumps(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"


def write_outputs(out_dir, invalid, valid, pts, areas):
    os.makedirs(out_dir, exist_ok=True)

    def w(name, obj):
        with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(dumps(obj))
    w("report.json", {"invalid_polygon_ids": invalid})
    w("assignments.json", {"points": [{"id": i, "polygon_ids": ids} for i, _, ids in pts]})
    w("areas_ha.json", areas)
    w("polygons_clean.geojson", {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"id": k, "status": "valid"},
         "geometry": valid[k][0]["geometry"]} for k in sorted(valid)]})
    w("points_assigned.geojson", {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"id": i, "polygon_ids": ids},
         "geometry": {"type": "Point", "coordinates": c}} for i, c, ids in pts]})


def main(base):
    with open(os.path.join(base, "input", "polygons.geojson"), encoding="utf-8") as fh:
        polys = json.load(fh)
    with open(os.path.join(base, "input", "points.geojson"), encoding="utf-8") as fh:
        points = json.load(fh)
    write_outputs(os.path.join(base, "out"), *process(polys, points))
