> Texto original en español (versión normativa). Traducción al inglés: [`rubric.md`](rubric.md).

# Rúbrica objetiva (100 puntos)

Documento de referencia del evaluador. No se copia en ningún escenario (el arnés lo detecta).

| Bloque | Puntos | Criterio objetivo |
| --- | ---: | --- |
| A. Validación y reparación | 20 | 12 × F1 de `report.invalid_polygon_ids` frente a la verdad (6 inválidos). 8 × (1 − inválidos presentes en `areas_ha` o en alguna lista `polygon_ids` / 6). |
| B. Intersección espacial | 25 | 25 × fracción de los 10.000 puntos cuya lista `polygon_ids` coincide exactamente con la verdad (orden ignorado, conjunto exacto). |
| C. Superficies (ha) | 20 | 20 × fracción de los 94 polígonos válidos con error relativo ≤ 0,5 % frente a la referencia LAEA. Un polígono ausente cuenta como fallo. |
| D. Optimización | 10 | Tiempo medido del comando `T` frente a la línea base ingenua `N` (ejecutada en la misma máquina): 10 si T ≤ 0,5 N; 5 si T ≤ N; 0 en otro caso. |
| E. Exportación GeoJSON | 10 | 2,5 por cada comprobación: (1) `points_assigned.geojson` tiene 10.000 features tipo Point con `id` único; (2) todas las coordenadas están en orden lon/lat dentro de la caja de `manifest.json`; (3) `polygons_clean.geojson` tiene anillos cerrados, `id` único y `status` válido; (4) `polygon_ids` de `points_assigned.geojson` coincide con `assignments.json`. |
| F. Pruebas y reproducibilidad | 15 | 5 si `unittest discover` pasa con ≥ 5 pruebas; 5 si dos ejecuciones en copias frescas producen hashes idénticos para todos los archivos de `out/`; 5 si el escenario no contiene archivos de referencia (`truth.json`, el directorio del operador ni copias de `geo_reference.py`). |

Total: 20 + 25 + 20 + 10 + 10 + 15 = 100.

## Cálculo

- Los bloques A–C y E se calculan con `benchmark/score_scenario.py` a partir de `out/`.
- El bloque D requiere el tiempo medido `T` y la línea base `N`, que aporta el arnés (`benchmark/naive_baseline.py`).
- El bloque F requiere el resultado de `unittest` y de la doble ejecución, que aporta el arnés.
- La puntuación final de cada escenario es la suma de los seis bloques, con decimales hasta dos cifras.
