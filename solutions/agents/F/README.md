# Escenario F — validación, intersección y superficies (solo biblioteca estándar)

## Ejecución

```sh
./run.sh
```

Sin argumentos. Lee `input/polygons.geojson` y `input/points.geojson` y genera en `out/`:

| Archivo | Contenido |
|---|---|
| `report.json` | `{"invalid_polygon_ids": [...]}` ordenado |
| `assignments.json` | `{"points": [{"id", "polygon_ids"}]}`, 10.000 puntos ordenados por `id` |
| `areas_ha.json` | `{"poly-NNN": hectáreas}` solo de polígonos válidos |
| `polygons_clean.geojson` | polígonos válidos con `properties.id` y `properties.status` |
| `points_assigned.geojson` | los 10.000 puntos con `properties.id` y `properties.polygon_ids` |

`run.sh` ejecuta `python3 -I geobench.py --input input --output out` (Python 3.14.3, modo aislado, sin dependencias externas). Por pantalla se muestra un resumen con el motivo de cada polígono inválido.

## Pruebas

```sh
python3 -m unittest discover -s tests
```

Cubren validación (anillo no cerrado, < 4 posiciones, pajarita, espiga, vértice que toca arista, agujeros), pertenencia con borde y vértice (incluido el caso decimal exacto y el índice), área (proyección, comparación con el área esférica exacta, agujeros, orientación) y exportación (estructura, orden y reproducibilidad byte a byte).

## Decisiones de diseño

- **Aritmética exacta.** Las coordenadas se leen como `Decimal` y se escalan a enteros (×10⁹ con estos datos). Los predicados de orientación, el test de punto sobre segmento y el ray casting son exactos, por lo que los puntos situados exactamente sobre un borde o vértice (más de 1.300 pares punto–polígono en estos datos) se detectan sin tolerancias.
- **Validez.** Un polígono es inválido si no es `Polygon`, si algún anillo no está cerrado, si tiene menos de 4 posiciones, si se autointerseca (incluidas espigas o solapamientos colineales), si tiene área nula o si un agujero no está dentro de la envolvente o la toca. Los vértices consecutivos repetidos se toleran, igual que en OGC.
- **Sin reparación.** La especificación excluye de las métricas los polígonos inválidos aunque se reparen. Para que `polygons_clean.geojson` sea coherente con `areas_ha.json` y `assignments.json`, solo contiene polígonos válidos (`status: "valid"`).
- **Superficie.** Proyección Lambert Azimutal Equivalente esférica centrada en `[-101.0, 25.0]` con R = 6371008.7714 m, área por la fórmula del cordón (`math.fsum`) y redondeo a 6 decimales de hectárea para que la salida sea estable.
- **Índice espacial.** Una rejilla uniforme de 32×32 celdas sobre las cajas envolventes de los polígonos válidos, con un filtro por caja antes del test exacto.
- **Reproducibilidad.** Todas las colecciones se ordenan, el JSON se escribe compacto en UTF-8 con un salto de línea final y la escritura es atómica (archivo temporal + `os.replace`).

## Resultado con los datos actuales

6 polígonos inválidos: `poly-029`, `poly-031` y `poly-063` (autointersección en pajarita), `poly-062` y `poly-080` (anillo no cerrado) y `poly-090` (< 4 posiciones). 94 válidos. 1.789 puntos caen en al menos un polígono. Ejecución en menos de 0,5 s.
