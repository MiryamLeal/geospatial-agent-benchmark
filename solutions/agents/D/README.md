# Procesamiento geoespacial

Desde este directorio, ejecuta:

```sh
./run.sh
```

El programa usa únicamente la biblioteca estándar de Python 3.14.3 y escribe los cinco archivos solicitados en `out/`. Para ejecutar las pruebas:

```sh
python3 -m unittest discover -s tests
```

Los polígonos inválidos se excluyen. La pertenencia incluye los bordes y las superficies se calculan con Lambert Azimuthal Equal Area esférica centrada en (-101°, 25°).
