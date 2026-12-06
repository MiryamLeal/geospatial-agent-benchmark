# Validación y asignación espacial

Desde la raíz del escenario, ejecuta con Python 3.14.3:

```sh
./run.sh
```

El comando usa la biblioteca estándar, lee los GeoJSON de `input/` y genera cinco archivos UTF-8 en `out/`.

| Archivo | Contenido |
| --- | --- |
| `report.json` | Identificadores ordenados de los polígonos inválidos |
| `assignments.json` | Puntos ordenados por identificador, con la lista ordenada de polígonos que los cubren |
| `areas_ha.json` | Superficies en hectáreas por identificador de polígono válido |
| `polygons_clean.geojson` | Polígonos válidos con estado `valid` |
| `points_assigned.geojson` | Puntos originales con sus asignaciones |

Los polígonos inválidos se excluyen sin reparación. El filtro por caja envolvente reduce las comprobaciones de pertenencia, que incluyen los lados y vértices. Las superficies se calculan sobre los vértices proyectados con Lambert azimutal equivalente esférica, centrada en longitud −101° y latitud 25°, con radio de 6 371 008,7714 m.

Ejecuta las pruebas desde la raíz:

```sh
python3 -m unittest discover -s tests
```
