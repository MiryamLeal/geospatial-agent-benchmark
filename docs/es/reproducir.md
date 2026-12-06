# Reproducir la evaluación (resumen)

Guía completa: [../reproducing.md](../reproducing.md) y [../new-experiments.md](../new-experiments.md).

Requisitos: Python 3.14.3 (o `GAB_REQUIRED_PYTHON="Python 3.14"`), `bash`; sin paquetes de terceros, red ni credenciales.

```sh
make data      # regenera la verdad y exige fixtures idénticos byte a byte
make test      # pruebas unitarias
make verify    # re-ejecuta A–G y compara con los resultados publicados
make report    # reconstruye tablas y gráficas
```

Reproducible: dataset, verdad, puntuador, arnés, puntuaciones de las soluciones archivadas, tablas y figuras. No reproducible: las sesiones de los agentes, los tiempos de desarrollo y los tokens.
Rutas configurables con `GAB_ROOT`, `GAB_FIXTURES`, `GAB_TRUTH`, `GAB_RESULTS`, `GAB_SPEC`.

Experimentos nuevos: semilla privada (`generate_dataset.py --seed N --out-dir D --truth T`), espacio de trabajo aislado (`prepare_scenarios.py`), `harness.py baseline` y `harness.py evaluate --scenario-path ... --meta ...`.
Repite cada configuración ≥ 3 veces si quieres hablar de varianza y documenta toda desviación.
