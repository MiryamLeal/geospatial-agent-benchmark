> **Note for English readers.** Historical record — comparison A–E. Written in Spanish by the author during the original runs and preserved as a historical document. Superseded by `COMPARISON_ABCDEFG.md`.
>
> **Glossary.** *usage-recorder*: a private, local tool (not released) that reads the usage records of agent sessions to report token counts and durations; its raw logs are not published, so these figures are historical observations whose independent verification is limited (see [`docs/results.md`](../../docs/results.md), "Token metrics"). *PROFILE-\**: naming convention of the workspace folders of the author's local Codex plugin state. First-person statements ("I verified…") are the author's as operator.

# Comparación final: A, B, C, D y E (criterio v2, criterios originales sin cambios)

Diseño exploratorio: **una ejecución por configuración**, sin repeticiones. Las diferencias de unas décimas no son estadísticamente interpretables. Los tokens son consumo de API medido en usage-recorder y **no equivalen al consumo de cuota de las suscripciones**.

## Configuraciones

| | Agentes | Efectivos verificados |
|---|---|---|
| A | Claude Code | haiku-5-5 / low |
| B | Claude Code | sonnet-5-5 / medium |
| C | Codex | gpt-6-sol / low |
| D | Coordinador Claude + subagente de reenvío + Codex | coord. haiku-5-5 / low; **subagente sonnet-5-5 / medium (no previsto)**; dev. gpt-6-sol / low |
| E | Coordinador Claude + subagente de reenvío + Codex | coord. haiku-5-5 / low; **subagente sonnet-5-5 / medium (no previsto)**; dev. gpt-6.2-sol / medium |

## Calidad (puntuación por bloque)

| Bloque | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|
| A. Validación (20) | 14,93 | **20,00** | **20,00** | **20,00** | **20,00** |
| B. Intersección (25) | 24,97 | 25,00 | 24,77 | **25,00** | 24,74 |
| C. Superficies (20) | 20,00 | 20,00 | 20,00 | 20,00 | 20,00 |
| D. Optimización (10) | 10,00 | 10,00 | 10,00 | 10,00 | 10,00 |
| E. GeoJSON (10) | 10,00 | 10,00 | 10,00 | 10,00 | 10,00 |
| F. Pruebas y reproducibilidad (15) | 15,00 | 15,00 | 10,00 | 10,00 | 15,00 |
| **Total** | 94,90 | **100,00** | 94,77 | 95,00 | 99,74 |

Pruebas unitarias: A 22, B 12, C 4, D 4, E 5. Con menos de 5 pruebas, F pierde 5 puntos por el umbral de la rúbrica (L3). Esto **no** mide la calidad de la entrega.

## Precisión de asignaciones (800 puntos de borde y 10.000 totales)

| | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|
| Puntos incorrectos (total) | 12 | 0 | 92 | 0 | 105 |
| Puntos de borde incorrectos | — | 0 | 92 | 0 | 105 |
| Tipo de error | 2 polígonos reparados tratados como válidos (L1) | ninguno | solo faltan polígonos (no incluye el borde) | ninguno | solo faltan polígonos (no incluye el borde) |
| Falsos positivos | 0 | 0 | 0 | 0 | 0 |
| Exactitud en 10.000 | 99,88 % | 100,00 % | 99,08 % | 100,00 % | 98,95 % |

Nota: A tiene 12 errores (de 2 polígonos reparados). Los de C y E están en el borde, y son todos de la misma clase: no incluir un punto sobre el límite.

## Rendimiento y tiempos

| | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|
| Desarrollo total (s) | 112,8 | **51,7** | 69,4 | 92,4 | 131,3 |
| — coordinación (s) | — | — | — | 25,2 | 26,0 |
| — desarrollo del agente de código (s) | — | — | — | 67,2 | 105,2 |
| Ejecución `run.sh` (s) | 0,162 | 0,125 | 0,187 | **0,116** | 0,175 |
| Ratio frente a línea base (1,688 s) | 0,096 | 0,074 | 0,111 | 0,069 | 0,104 |

Línea base: naive, en la misma máquina, mediana de 3 ejecuciones.

## Consumo de tokens por agente

Campos: sin caché / lectura caché / escritura caché / salida / razonamiento.

| Configuración | Agente | Sin caché | Lectura | Escritura | Salida | Razonamiento |
|---|---|---:|---:|---:|---:|---:|
| A | Haiku | 28 | 662.159 | 50.486 | 24.621 | no reportado |
| B | Sonnet (total) | 14 | 196.003 | 31.423 | 8.539 | no reportado |
| C | GPT-6 Sol | 10.941 | 151.424 | no disponible | **3.511** | 72 |
| D | Haiku coordinador | 12 | 160.654 | 28.967 | 3.341 | no reportado |
| D | Sonnet subagente | 4 | 7.247 | 10.787 | 866 | no reportado |
| D | GPT-6 Sol desarrollador | 7.908 | 97.408 | no disponible | 3.385 | 95 |
| E | Haiku coordinador | 12 | 161.728 | 29.428 | 3.321 | no reportado |
| E | Sonnet subagente | 4 | 10.867 | 7.464 | 1.050 | no reportado |
| E | GPT-6.2 Sol desarrollador | 26.225 | 117.120 | no disponible | 4.844 | 350 |

Salida total por configuración (todos los agentes):
- A 24.621 · B 8.539 · **C 3.511** · D 7.592 · E 9.215.

Entre las configuraciones de **agente único** (A, B, C), C registra la menor salida (3.511). En D y E la salida de la configuración suma coordinador y subagente. Por agente, el desarrollador de D (3.385) es el menor, pero D es una configuración de tres agentes, no comparable con C directamente.

## Limitaciones metodológicas

- **L1. Geometrías reparadas.** Ambigüedad de la especificación. Afecta a A (2 polígonos, 12 puntos, 5,07 pts). Se reportará una evaluación alternativa con el mismo criterio para todos.
- **L2. Dependencias con `python3 -I`.** B y E no tienen verificación dinámica (`static_only`). La evidencia estática no detecta cargas en tiempo de ejecución.
- **L3. Umbral de pruebas.** C y D pierden 5 puntos de F con 4 pruebas.
- **Subagentes de reenvío no previstos.** D y E delegaron mediante `codex:codex-rescue`, cuyo subagente corrió con Sonnet/medium aunque el protocolo registra Haiku/low. Su consumo aparece en usage-recorder y en la transcripción.
- **Vinculación de delegaciones.** La tabla `delegations` de usage-recorder está vacía. Los jobs de D y E están en espacios `D-*` y `E-*`, y el descubrimiento solo acepta `PROFILE-*`. La vinculación es manual por `threadId` y totales exactos (verificada).
- **Escritura de caché de Codex** no disponible. El total de tokens de C, D y E no es comparable con A y B.
- **Razonamiento de Claude** no reportado separadamente. Solo Codex lo informa.
- **Mensaje accidental en B** (desviación de protocolo). Consumo separado (149 de salida), sin efecto en la puntuación.
- **Incidente I1** (tarea de Codex accidental en la ayuda del plugin). Excluido de todas las métricas.
- **Una ejecución por configuración**. No hay repeticiones ni varianza.
- **Consumo de tokens ≠ consumo de cuota.** Las suscripciones tienen límites y ponderaciones que no se miden aquí.

## Mejor resultado por indicador

| Indicador | Mejor configuración | Valor |
|---|---|---|
| Puntuación total | **B** (Sonnet/medium) | 100,00 |
| Validación (bloque A) | B, C, D y E (empate) | 20,00 |
| Intersección (bloque B) | B y D (empate) | 25,00 |
| Precisión en bordes | B y D (empate, 0 errores) | 0 de 800 |
| Pruebas unitarias (F) | A (22 pruebas) | 22 pruebas (no es calidad) |
| Tiempo de desarrollo total | **B** | 51,7 s |
| Tiempo de ejecución de `run.sh` | **D** | 0,116 s |
| Menor salida de tokens (agente único) | **C** (Codex) | 3.511 |
| Menor lectura de caché (agente único) | C | 151.424 |
| Menor consumo sin caché del desarrollador | D (desarrollador Codex) | 7.908 |

Lectura: **B** obtiene la mejor puntuación y el menor tiempo de desarrollo. **D** iguala la precisión de bordes y tiene la ejecución más rápida. **C** es la configuración con la menor salida, pero pierde en bordes (92 errores). Las configuraciones de **E** (desarrollador más potente) puntúan alto, pero requieren más tiempo y más salida (9.215 en total).
