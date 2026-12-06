# Procesamiento geoespacial

Desde la raíz del escenario, ejecuta lo siguiente con Python 3.14.3 disponible como `python3`.

```sh
./run.sh
```

El programa lee los dos GeoJSON de `input/` y genera cinco archivos en `out/`. Solo usa la biblioteca estándar.

| Archivo | Contenido |
| --- | --- |
| `report.json` | Identificadores ordenados de los polígonos inválidos |
| `assignments.json` | Los puntos y los identificadores ordenados de sus polígonos |
| `areas_ha.json` | Superficie en hectáreas de cada polígono válido |
| `polygons_clean.geojson` | Polígonos válidos con estado `valid` |
| `points_assigned.geojson` | Puntos con sus geometrías y asignaciones |

Los polígonos inválidos se excluyen. El filtro por caja envolvente incluye el borde y la prueba de pertenencia incluye los segmentos y vértices. Las superficies se calculan tras proyectar los vértices con Lambert azimutal de igual área esférica, centrada en longitud −101° y latitud 25°, con radio de 6.371.008,7714 metros.

Para ejecutar las pruebas desde la raíz del escenario, usa el siguiente comando.

```sh
python3 -m unittest discover -s tests
```
