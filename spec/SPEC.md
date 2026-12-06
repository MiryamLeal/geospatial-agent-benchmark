# Especificación común del benchmark geoespacial

Esta especificación es la única instrucción que recibe cada escenario (A–E). Todos los escenarios reciben los mismos datos, las mismas instrucciones y las mismas dependencias.

## 1. Datos de entrada (solo lectura)

En tu directorio de trabajo, `input/` contiene copias de solo lectura de:

- `input/polygons.geojson`: colección de 100 polígonos. Cada feature tiene `properties.id` (formato `poly-NNN`).
- `input/points.geojson`: colección de 10.000 puntos. Cada feature tiene `properties.id` (formato `pt-NNNNNN`).
- `input/manifest.json`: metadatos del conjunto (semilla, recuentos, CRS y hashes SHA-256 de los dos GeoJSON).

Sistema de referencia: EPSG:4326. Las coordenadas están en orden GeoJSON `[longitud, latitud]`.

Los datos pueden contener geometrías inválidas y puntos exactamente sobre el borde de los polígonos.

## 2. Entorno (idéntico para todos los escenarios)

- Intérprete: `python3` debe ser **Python 3.14.3**. Solo biblioteca estándar.
- No instales paquetes, no modifiques el entorno global y no uses la red.
- Trabaja solo dentro de tu escenario y de `input/`. No leas ni escribas en otras rutas.
- El arnés ejecuta tu código con un entorno limpio, sin `site-packages` del usuario, y bloquea la carga de cualquier módulo que no sea de la biblioteca estándar ni de tu escenario.

## 3. Tareas

1. **Validación y reparación de geometrías.** Identifica los polígonos inválidos (anillos no cerrados, con menos de cuatro posiciones o autointersecciones). Puedes reparar alguno, pero los polígonos inválidos se excluyen de todas las métricas siguientes.
2. **Intersección espacial.** Para cada punto, calcula la lista ordenada de identificadores de polígonos válidos que lo contienen. La pertenencia incluye el borde: un punto sobre el borde o un vértice cuenta como dentro. Un punto puede pertenecer a varios polígonos (solapamientos). Un punto sin ningún polígono tiene lista vacía.
3. **Superficies.** Calcula la superficie de cada polígono válido en hectáreas, usando una proyección de igual área (por ejemplo, Lambert Azimuthal Equal Area esférica centrada en `[-101.0, 25.0]`, radio 6371008.7714 m). No calcules áreas en grados.
4. **Optimización.** Usa un índice espacial o un filtro por caja envolvente para la intersección. El tiempo de ejecución se mide externamente.
5. **Exportación GeoJSON.** Escribe los resultados como se indica en la sección 4.
6. **Pruebas.** Escribe pruebas unitarias en `tests/` que se ejecuten con `python3 -m unittest discover -s tests` desde tu escenario. Deben cubrir al menos: validación, pertenencia con borde, cálculo de área y exportación.
7. **Reproducibilidad.** El mismo código sobre los mismos datos debe producir archivos de salida idénticos byte a byte.

## 4. Salidas obligatorias (en `out/`)

- `out/report.json`: `{"invalid_polygon_ids": [...]}` con la lista ordenada de polígonos inválidos.
- `out/assignments.json`: `{"points": [{"id": "pt-NNNNNN", "polygon_ids": [...]}, ...]}` con los 10.000 puntos, ordenados por `id`. Cada lista `polygon_ids` está ordenada.
- `out/areas_ha.json`: `{"poly-NNN": número}` solo para polígonos válidos.
- `out/polygons_clean.geojson`: FeatureCollection con los polígonos válidos (o reparados). Cada feature tiene `properties.id` y `properties.status` (`valid` o `repaired`).
- `out/points_assigned.geojson`: FeatureCollection con los 10.000 puntos. Cada feature tiene `properties.id` y `properties.polygon_ids` (la misma lista que en `assignments.json`).

Los archivos JSON deben ser válidos y estar en UTF-8.

## 5. Ejecución

- Debe existir `run.sh` en la raíz de tu escenario. Ejecuta el programa completo (genera `out/`) sin argumentos. Es el único punto de entrada que evalúa el arnés, y `README.md` debe documentarlo.
- El arnés mide la duración de `run.sh`, lo ejecuta dos veces en copias frescas y compara `out/` byte a byte.
- Las pruebas se ejecutan con `python3 -m unittest discover -s tests`.

## 6. Criterios de evaluación

La evaluación se rige por `reference/RUBRIC.md`. Las pruebas de referencia son externas y no están disponibles en tu escenario.
