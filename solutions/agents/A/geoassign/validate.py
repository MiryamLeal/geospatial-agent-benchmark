"""Validación y reparación de polígonos.

Reglas:
- Inválido sin reparación: geometría ausente o no Polygon, sin anillo exterior,
  menos de cuatro posiciones en bruto, menos de cuatro posiciones tras reparar,
  o autointersección.
- Reparable (status `repaired`): anillo no cerrado (se cierra añadiendo la primera
  posición) y/o posiciones consecutivas duplicadas (se eliminan).
- Válido (status `valid`): cumple todas las reglas sin cambios.
"""

from .geometry import ring_has_self_intersection

STATUS_VALID = "valid"
STATUS_REPAIRED = "repaired"
STATUS_INVALID = "invalid"


def _clean_ring(raw):
    """Devuelve (anillo_cerrado, reparado: bool, motivo_error o None)."""
    ring = [(float(p[0]), float(p[1])) for p in raw]
    if len(ring) < 4:
        return None, False, "menos de cuatro posiciones"

    repaired = False
    deduped = [ring[0]]
    for p in ring[1:]:
        if p == deduped[-1]:
            repaired = True
            continue
        deduped.append(p)

    if deduped[0] != deduped[-1]:
        deduped.append(deduped[0])
        repaired = True

    if len(deduped) < 4:
        return None, False, "menos de cuatro posiciones tras reparar"
    if ring_has_self_intersection(deduped):
        return None, False, "autointersección"
    return deduped, repaired, None


def validate_polygon(geometry):
    """Valida una geometría GeoJSON.

    Devuelve (status, ring, motivo). `ring` es None si el polígono es inválido.
    """
    if not geometry or geometry.get("type") != "Polygon":
        return STATUS_INVALID, None, "geometría no Polygon"
    rings = geometry.get("coordinates") or []
    if not rings:
        return STATUS_INVALID, None, "sin anillo exterior"

    ring, repaired, reason = _clean_ring(rings[0])
    if ring is None:
        return STATUS_INVALID, None, reason
    return (STATUS_REPAIRED if repaired else STATUS_VALID), ring, None
