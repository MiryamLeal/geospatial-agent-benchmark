> **Note for English readers.** Historical record — criterion changes v1 → v2. Written in Spanish by the author during the original runs and preserved as a historical document. Made after results were known; see [`docs/methodology.md`](../../docs/methodology.md).
>
> **Glossary.** *usage-recorder*: a private, local tool (not released) that reads the usage records of agent sessions to report token counts and durations; its raw logs are not published, so these figures are historical observations whose independent verification is limited (see [`docs/results.md`](../../docs/results.md), "Token metrics"). *PROFILE-\**: naming convention of the workspace folders of the author's local Codex plugin state. First-person statements ("I verified…") are the author's as operator.

# Metodología: cambios de criterio del arnés

## Versión v1 (original, conservada en `v1/`)

- Reproducibilidad: `reproducible` dependía de que la ejecución 1 tuviera estado `ok`, y `ok` exigía que la guardia de dependencias se cargara.
- Dependencias: solo verificación dinámica (guardia). Si la guardia no se cargaba, la ejecución quedaba como `guard_not_loaded`.

## Problema detectado (B-sonnet-medium-01)

`run.sh` de B usa `python3 -I`. Ese modo ignora `PYTHONPATH`, así que la guardia no se carga. Como consecuencia, el arnés v1:
1. marcó la ejecución como inválida, aunque el código solo importa biblioteca estándar;
2. calculó `reproducible = no` aunque las dos ejecuciones producían archivos idénticos.

Efecto: el bloque F de B daba 10 en lugar de 15 (total 95,0 en v1 frente a 100,0 en v2).

## Corrección C1: reproducibilidad independiente de la guardia

`reproducible = True` si y solo si las dos ejecuciones terminan con código 0, `out/` no está vacío y los hashes SHA-256 de todos los archivos coinciden. No depende del estado de la guardia.

## Corrección C2: `python3 -I` aceptado, con evidencia en dos niveles

- **Verificación dinámica** (guardia): se registra `verified` si la guardia se carga en las dos ejecuciones, `not_loaded` si no, y `violation` si bloquea algún import.
- **Evidencia estática** (AST): analiza todos los `.py` del escenario (excepto `out/`) y clasifica los imports de nivel superior como biblioteca estándar, locales al escenario o de terceros. **Es evidencia parcial**: no demuestra que el código nunca cargue un módulo externo en tiempo de ejecución.
- **Etiqueta de dependencias:** `dynamic_verified` (guardia cargada y sin violaciones), `static_only` (guardia no cargada, estático correcto), `failed` (violación dinámica o import de terceros).

## Qué no cambia

- Puntuación de los bloques A–E, rúbrica y cálculo de tiempos.
- Código de los participantes: no se modificó. Los hashes de `out/` son idénticos entre v1 y v2 (verificado).
- Puntuaciones v1 conservadas en `v1/` y en `index.csv` (criterio `v1`).

## Pruebas de regresión

`test_harness.py` (operador): independencia de reproducibilidad respecto a la guardia, clasificación de dependencias, detección de imports de terceros, exclusión de `out/`, error de sintaxis, y comprobación estática de A y B. Suite completa del operador: 31 pruebas, todas OK.

## Resultados (v1 → v2)

| Escenario | v1 total | v2 total | Reproducible v2 | Dependencias v2 |
|---|---:|---:|:---:|---|
| A-haiku-low-01 | 94,9 | 94,9 | sí | dynamic_verified |
| B-sonnet-medium-01 | 95,0 | 100,0 | sí | static_only (guardia no cargada con `-I`) |

El cambio afecta solo al bloque F de B (reproducibilidad: 10 → 15). A no cambia.
