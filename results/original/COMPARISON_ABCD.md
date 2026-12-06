> **Note for English readers.** Historical record — comparison A–D. Written in Spanish by the author during the original runs and preserved as a historical document. Superseded by `COMPARISON_ABCDEFG.md`; later corrections are in `CORRECTIONS.md`.
>
> **Glossary.** *usage-recorder*: a private, local tool (not released) that reads the usage records of agent sessions to report token counts and durations; its raw logs are not published, so these figures are historical observations whose independent verification is limited (see [`docs/results.md`](../../docs/results.md), "Token metrics"). *PROFILE-\**: naming convention of the workspace folders of the author's local Codex plugin state. First-person statements ("I verified…") are the author's as operator.

# Comparación A, B, C y D (criterio v2, sin cambios en criterios ni código)

Nota: `COMPARISON_ABC.md` se conserva tal cual. Esta tabla lo sustituye como comparación de referencia.

## Puntuación por bloque

| Bloque | A: Haiku / low | B: Sonnet / medium | C: GPT-6 Sol / low | D: Haiku/low + GPT-6 Sol/low |
|---|---:|---:|---:|---:|
| A. Validación (20) | 14,93 | 20,00 | 20,00 | 20,00 |
| B. Intersección (25) | 24,97 | 25,00 | 24,77 | 25,00 |
| C. Superficies (20) | 20,00 | 20,00 | 20,00 | 20,00 |
| D. Optimización (10) | 10,00 | 10,00 | 10,00 | 10,00 |
| E. GeoJSON (10) | 10,00 | 10,00 | 10,00 | 10,00 |
| F. Pruebas y reproducibilidad (15) | 15,00 | 15,00 | 10,00 | 10,00 |
| **Total** | **94,9** | **100,0** | **94,77** | **95,0** |

Motivos de pérdida:
- **A:** 2 polígonos reparados tratados como válidos (ambigüedad L1).
- **B:** ninguna en puntuación. Dependencias solo estáticas (L2).
- **C:** 92 puntos de borde no incluidos. 4 pruebas (L3).
- **D:** ninguna en A–E. 4 pruebas (L3).

## Verificación de modelo y esfuerzo efectivos

| | Fuente | Efectivo |
|---|---|---|
| A | transcripción Claude (`effort` en peticiones, mensajes del modelo) | haiku-5-5 / low |
| B | transcripción Claude | sonnet-5-5 / medium |
| C | `turn_context` del rollout de Codex | gpt-6-sol / low |
| D coordinador | transcripción Claude (16 marcas `low`, 5 mensajes Haiku) | haiku-5-5 / low |
| D desarrollador | `turn_context` del rollout de Codex | gpt-6-sol / low |
| D subagente de reenvío | transcripción del subagente (2 mensajes) | **sonnet-5-5 / medium (no previsto)** |

## Precisión de asignaciones en bordes (800 puntos sobre límite)

| | A | B | C | D |
|---|---:|---:|---:|---:|
| Puntos de borde incorrectos | 12 (causados por 2 polígonos reparados, L1) | 0 | 92 | 0 |
| Falsos positivos | 0 | 0 | 0 | 0 |

## Tiempos

| | A | B | C | D |
|---|---:|---:|---:|---:|
| Desarrollo total (s) | 112,8 | 51,7 | 69,4 | 92,4 |
| — coordinación (s) | — | — | — | 25,2 |
| — desarrollo en Codex (s) | — | — | — | 67,2 |
| `run.sh` (s) | 0,162 | 0,125 | 0,187 | 0,116 |

Los tiempos de D se miden de la primera petición del coordinador (04:14:46,5) a la última respuesta (04:16:18,97) UTC. El desarrollo es la duración del rollout de Codex (04:14:55,3 a 04:16:02,5).

## Tokens por agente

| | Sin caché | Lectura caché | Escritura caché | Salida | Razonamiento |
|---|---:|---:|---:|---:|---:|
| A (Haiku) | 28 | 662.159 | 50.486 | 24.621 | no reportado (Claude) |
| B total (Sonnet) | 14 | 196.003 | 31.423 | 8.539 | no reportado (Claude) |
| C (GPT-6 Sol) | 10.941 | 151.424 | no disponible | 3.511 | 72 |
| D coordinador (Haiku) | 12 | 160.654 | 28.967 | 3.341 | no reportado |
| D subagente de reenvío (Sonnet) | 4 | 7.247 | 10.787 | 866 | no reportado |
| D desarrollador (GPT-6 Sol) | 7.908 | 97.408 | no disponible | 3.385 | 95 |

Salida mínima entre los escenarios principales (A, B, C): **C**, con 3.511 tokens. D suma **6.726** tokens de salida entre coordinador y desarrollador (3.341 + 3.385), y **7.592** con el subagente (+866). La salida total más alta es la de A (24.621).

Nota: el total de A, B, C y D no es comparable directamente porque la escritura de caché de Codex no está disponible (corrección C-D1: el subagente de D sí figura en usage-recorder, dentro de la tarea del coordinador).

## Delegación y vinculación

- Job: `[redacted-job]` (estado `completed`, `threadId [redacted-id]`, `write: true`).
- Vinculación con usage-recorder: la tabla `delegations` está vacía. El descubrimiento de jobs de usage-recorder acepta solo espacios de trabajo llamados `PROFILE-*`, y este job está en `D-*`. La vinculación se ha hecho a mano por `threadId` y por totales exactos (sin caché 7.908, lectura 97.408, salida 3.385, razonamiento 95, duración 67,2 s).

## Desviaciones y consumos no previstos

1. **Subagente de reenvío en Sonnet/medium.** El coordinador era Haiku/low, pero el subagente `codex:codex-rescue` (id `[redacted-id]`) se ejecutó con `claude-sonnet-5-5` / medium. Sus metadatos indican que el modelo elegido era Haiku/low y que `modelNotNamed: true`. Su consumo (7.247 de caché de lectura, 10.787 de escritura, 866 de salida) es verificable en su transcripción, y también figura en usage-recorder (corrección C-D1; ver `CORRECTIONS.md`). Es una desviación del protocolo.
2. **Verificación del coordinador.** Ejecutó pruebas y la reproducibilidad en copias de `/tmp`. Está permitido por el protocolo (supervisar y verificar), y no escribió código (ninguna herramienta de escritura).
3. **Redelegación.** No hubo: una única llamada a `Agent`.
4. **Intervenciones humanas.** 0. Los mensajes "Another Claude session sent a message" son devoluciones de subagente, no entradas humanas.
5. **Incidente I1** excluido de las métricas de D. Thread `[redacted-id]…`, job `[redacted-job]`, usage-recorder `[redacted-id]…` (sin caché 5.152, lectura 13.056, salida 63). No se ha tenido en cuenta en ninguna cifra de D.
