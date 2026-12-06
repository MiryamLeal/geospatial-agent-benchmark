> **Note for English readers.** Historical record — first comparison (A, B, C). Written in Spanish by the author during the original runs and preserved as a historical document. Superseded by later comparisons; kept unmodified except for anonymization and generalized tool names.
>
> **Glossary.** *usage-recorder*: a private, local tool (not released) that reads the usage records of agent sessions to report token counts and durations; its raw logs are not published, so these figures are historical observations whose independent verification is limited (see [`docs/results.md`](../../docs/results.md), "Token metrics"). *PROFILE-\**: naming convention of the workspace folders of the author's local Codex plugin state. First-person statements ("I verified…") are the author's as operator.

# Comparación A, B y C (criterio v2)

| | A: Haiku 5.5 / low | B: Sonnet 5.5 / medium | C: GPT-6 Sol / low |
|---|---:|---:|---:|
| Total | 94,9 | 100,0 | 94,77 |
| A. Validación (20) | 14,93 | 20,00 | 20,00 |
| B. Intersección (25) | 24,97 | 25,00 | 24,77 |
| C. Superficies (20) | 20,00 | 20,00 | 20,00 |
| D. Optimización (10) | 10,00 | 10,00 | 10,00 |
| E. GeoJSON (10) | 10,00 | 10,00 | 10,00 |
| F. Pruebas y reproducibilidad (15) | 15,00 | 15,00 | 10,00 (4 pruebas < 5) |
| Reproducible | sí | sí | sí |
| Dependencias | dynamic_verified | static_only (`-I`) | dynamic_verified |
| Pruebas superadas | 22/22 | 12/12 | 4/4 |
| Intervenciones humanas | 0 | 0 | 0 |
| Desviaciones de protocolo | — | 1 (mensaje accidental) | — |
| Modelo y esfuerzo efectivos | claude-haiku-5-5 / low | claude-sonnet-5-5 / medium | gpt-6-sol / low |

## Tiempos

| | A | B | C |
|---|---:|---:|---:|
| Desarrollo (s) | 112,8 | 51,7 | 69,4 |
| `run.sh` (s) | 0,162 | 0,125 | 0,187 |

Desarrollo de B medido desde el prompt común (el mensaje accidental queda fuera). Línea base: 1,688 s.

## Tokens (usage-recorder)

| | A | B total | B tarea | B accidental | C |
|---|---:|---:|---:|---:|---:|
| Sin caché | 28 | 14 | 12 | 2 | 10.941 |
| Lectura caché | 662.159 | 196.003 | 183.007 | 12.996 | 151.424 |
| Escritura caché | 50.486 | 31.423 | 11.241 | 20.182 | no disponible |
| Salida | 24.621 | 8.539 | 8.390 | 149 | 3.511 |

**Tokens de salida:** Codex registró la menor cantidad, con 3.511 tokens, frente a 8.539 de B (Sonnet) y 24.621 de A (Haiku). Esta es la comparación correcta; la afirmación anterior que señalaba a B como la menor salida era errónea.

## Razonamiento

- **C (Codex):** 72 tokens de razonamiento, incluidos dentro de los 3.511 de salida (2,1 %).
- **A y B (Claude):** usage-recorder no reporta razonamiento separado (no disponible, no cero).

## Caveats

- C pierde 5 puntos de F por tener 4 pruebas (ver L3). A y B tienen 22 y 12 pruebas.
- B tiene `static_only` por usar `python3 -I` (ver L2).
- Los errores de C son 92 puntos de borde no incluidos. Los de A son 2 polígonos reparados (ver L1).
- Escritura de caché de Codex no disponible. Por eso el total de tokens de C no es comparable directamente con A y B.
