# Solución geoespacial

Ejecutar desde este directorio:

```sh
./run.sh
```

El comando genera los cinco archivos requeridos en `out/`. Solo requiere Python 3.14.3 y su biblioteca estándar. Los polígonos inválidos se excluyen. Las áreas usan Lambert Azimuthal Equal Area esférica centrada en 101° O, 25° N.

Pruebas:

```sh
python3 -m unittest discover -s tests
```
