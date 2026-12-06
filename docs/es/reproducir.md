# Reproducir la evaluación (resumen)

Guía completa: [../reproducing.md](../reproducing.md) y [../new-experiments.md](../new-experiments.md).

Requisitos: Python 3.14.3 (o `GAB_REQUIRED_PYTHON="Python 3.14"`), `bash`; sin paquetes de terceros, red ni credenciales.

```sh
make data      # regenera la verdad y exige fixtures idénticos byte a byte
make test      # pruebas unitarias
make verify    # re-ejecuta A–G y compara con los resultados publicados
make report    # reconstruye tablas y gráficas
```

## Dos niveles de verificación (entre plataformas)
`make verify` informa cada archivo de salida como **exacto** (SHA-256 igual al publicado) o, solo para `areas_ha.json`, **numérico**.
1. **Exacto:** todos los archivos idénticos byte a byte (misma plataforma y Python que las ejecuciones originales: macOS, Python 3.14.3).
2. **Numérico, solo superficies:** todos los archivos **excepto** `areas_ha.json` idénticos byte a byte (asignaciones, informes, GeoJSON, puntuaciones…); `areas_ha.json` con exactamente los mismos identificadores y cada superficie dentro de una tolerancia relativa de **1e-9** respecto a la referencia archivada (`results/golden/areas/`).

**Por qué:** las soluciones C, D, E y G escriben floats de precisión completa calculados con `math.sin/cos/sqrt`, y la biblioteca matemática de C difiere en las últimas cifras entre sistemas operativos (observado entre macOS y Linux en el CI); el hash de `areas_ha.json` cambia pero las puntuaciones no. A, B y F redondean a 6 decimales y son exactas en ambos.
**Tolerancia** (`benchmark/area_equivalence.py`): 1e-9 relativa, más de tres órdenes de magnitud por encima del ruido de plataforma realmente medido (macOS frente al ejecutor Linux de GitHub Actions: diferencia relativa máxima **5,1e-13** en las 94 superficies de C, D, E y G) y **seis órdenes por debajo de la tolerancia del 0,5 % de la rúbrica**; por eso solo absorbe ruido de plataforma. Un radio terrestre de 6371000 m (error 2,7e-6), un error del 0,4 % (que la rúbrica aceptaría), valores intercambiados, ausentes o sobrantes y valores no finitos se rechazan. Si una solución redondea a 6 decimales, también se admite una unidad de la última cifra, solo cuando ambos números tienen como máximo 6 decimales. `--require-exact` exige el nivel 1.

Reproducible: dataset, verdad, puntuador, arnés, puntuaciones de las soluciones archivadas, tablas y figuras. No reproducible: las sesiones de los agentes, los tiempos de desarrollo y los tokens.
Rutas configurables con `GAB_ROOT`, `GAB_FIXTURES`, `GAB_TRUTH`, `GAB_RESULTS`, `GAB_SPEC`.

Experimentos nuevos: semilla privada (`generate_dataset.py --seed N --out-dir D --truth T`), espacio de trabajo aislado (`prepare_scenarios.py`), `harness.py baseline` y `harness.py evaluate --scenario-path ... --meta ...`.
Repite cada configuración ≥ 3 veces si quieres hablar de varianza y documenta toda desviación.
