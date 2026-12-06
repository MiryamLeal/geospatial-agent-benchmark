> **Note for English readers.** Historical record — comparison A–F. Written in Spanish by the author during the original runs and preserved as a historical document. Superseded by `COMPARISON_ABCDEFG.md`.
>
> **Glossary.** *usage-recorder*: a private, local tool (not released) that reads the usage records of agent sessions to report token counts and durations; its raw logs are not published, so these figures are historical observations whose independent verification is limited (see [`docs/results.md`](../../docs/results.md), "Token metrics"). *PROFILE-\**: naming convention of the workspace folders of the author's local Codex plugin state. First-person statements ("I verified…") are the author's as operator.

# Comparación A, B, C, D, E y F (criterio v2, criterios originales sin cambios)

Diseño exploratorio: **una ejecución por configuración**, sin repeticiones. Las diferencias de unas décimas no son estadísticamente interpretables. Los tokens de A–E son consumo de API medido en usage-recorder; los de F se calculan desde la transcripción (ver nota de método). **Ningún consumo equivale a consumo de cuota de suscripción.**

Este documento es nuevo. `COMPARISON_ABCDE.md`, `COMPARISON_ABC.md`, `COMPARISON_ABCD.md` y los resultados de A–E no se han modificado.

## Configuraciones

| | Agentes | Efectivos verificados |
|---|---|---|
| A | Claude Code | haiku-5-5 / low |
| B | Claude Code | sonnet-5-5 / medium |
| C | Codex | gpt-6-sol / low |
| D | Coordinador Claude + subagente de reenvío + Codex | coord. haiku-5-5 / low; **subagente sonnet-5-5 / medium (no previsto)**; dev. gpt-6-sol / low |
| E | Coordinador Claude + subagente de reenvío + Codex | coord. haiku-5-5 / low; **subagente sonnet-5-5 / medium (no previsto)**; dev. gpt-6.2-sol / medium |
| F | Claude Code (individual) | **opus-5-5 / medium** (33 de 33 peticiones de la sesión) |

## Calidad (puntuación por bloque)

| Bloque | A | B | C | D | E | F |
|---|---:|---:|---:|---:|---:|---:|
| A. Validación (20) | 14,93 | **20,00** | **20,00** | **20,00** | **20,00** | **20,00** |
| B. Intersección (25) | 24,97 | 25,00 | 24,77 | **25,00** | 24,74 | **25,00** |
| C. Superficies (20) | 20,00 | 20,00 | 20,00 | 20,00 | 20,00 | 20,00 |
| D. Optimización (10) | 10,00 | 10,00 | 10,00 | 10,00 | 10,00 | 10,00 |
| E. GeoJSON (10) | 10,00 | 10,00 | 10,00 | 10,00 | 10,00 | 10,00 |
| F. Pruebas y reproducibilidad (15) | 15,00 | 15,00 | 10,00 | 10,00 | 15,00 | **15,00** |
| **Total** | 94,90 | **100,00** | 94,77 | 95,00 | 99,74 | **100,00** |

Pruebas unitarias: A 22, B 12, C 4, D 4, E 5, **F 25**. Con menos de 5 pruebas, F pierde 5 puntos por el umbral de la rúbrica (L3). Esto **no** mide la calidad de la entrega.

## Precisión de asignaciones (bordes y 10.000 totales)

| | A | B | C | D | E | F |
|---|---:|---:|---:|---:|---:|---:|
| Puntos incorrectos (total) | 12 | 0 | 92 | 0 | 105 | **0** |
| Puntos de borde incorrectos | — | 0 | 92 | 0 | 105 | **0** |
| Tipo de error | 2 polígonos reparados tratados como válidos (L1) | ninguno | solo faltan polígonos (no incluye el borde) | ninguno | solo faltan polígonos (no incluye el borde) | ninguno |
| Falsos positivos | 0 | 0 | 0 | 0 | 0 | 0 |
| Exactitud en 10.000 | 99,88 % | 100,00 % | 99,08 % | 100,00 % | 98,95 % | **100,00 %** |

Nota de F: el arnés reporta `B = 25/25` (coincidencia exacta de los 10.000 puntos). La propia transcripción registra 1.354 pares punto–polígono exactamente sobre el borde y 1 caso casi tangente (`pt-009802`/`poly-053`, distancia 3,4·10⁻⁸); ambos se clasifican igual que la verdad. Los 800 puntos de borde del cuadro son la referencia usada en A–E; F no tiene errores en ninguno de ellos.

## Superficies y reproducibilidad (F)

- **Superficies:** 94 de 94 polígonos válidos dentro del 0,5 % de la referencia LAEA (bloque C = 20/20). Diferencia relativa máxima frente a la fórmula esférica exacta de la transcripción: 5,7·10⁻⁶.
- **Reproducibilidad:** `out/` idéntico byte a byte entre dos ejecuciones en copias frescas (`reproducible: yes`, exit 0 en ambas, hashes idénticos para los cinco archivos).
- **Validación:** 6 inválidos (`poly-029`, `poly-031`, `poly-063` autointersección; `poly-062`, `poly-080` anillo no cerrado; `poly-090` menos de 4 posiciones). Coincide con la verdad (bloque A = 20/20).

## Rendimiento y tiempos

| | A | B | C | D | E | F |
|---|---:|---:|---:|---:|---:|---:|
| Desarrollo total (s) | 112,8 | **51,7** | 69,4 | 92,4 | 131,3 | 263,3 |
| — coordinación (s) | — | — | — | 25,2 | 26,0 | — |
| — desarrollo del agente de código (s) | — | — | — | 67,2 | 105,2 | 263,3 |
| Ejecución `run.sh` (s, arnés) | 0,162 | 0,125 | 0,187 | 0,116 | 0,175 | **0,111** |
| Ratio frente a línea base (1,688 s) | 0,096 | 0,074 | 0,111 | 0,069 | 0,104 | **0,066** |

El desarrollo de F es el más largo: 263,3 s en una sola sesión (la transcripción registra `turn_duration` de 263.318 ms, con 33 peticiones al modelo). La ejecución de `run.sh` es la más rápida de la serie. Línea base: naive, en la misma máquina, mediana de 3 ejecuciones.

## Consumo de tokens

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
| **F** | **Opus 5.5 (sesión única)** | **32** | **752.057** | **50.417** | **23.389** | no reportado |

**Nota de método de F:** los valores se obtienen de la transcripción `504fcd7e-…jsonl`, deduplicando por `message.id` (16 mensajes únicos; 33 registros, cada mensaje repetido por bloque de contenido con `usage` idéntico). No proceden de usage-recorder. Por tanto **no son comparables de forma exacta con A–E** hasta verificarlos también en usage-recorder. Claude no informa razonamiento por separado.

Salida total por configuración (todos los agentes): A 24.621 · B 8.539 · C 3.511 · D 7.592 · E 9.215 · **F 23.389**.

Entre las configuraciones de agente único, C registra la menor salida (3.511). F, con Opus, tiene la salida más alta después de A (24.621), y la lectura de caché más alta de toda la serie (752.057), por tener la sesión más larga.

## Limitaciones metodológicas

- **L1. Geometrías reparadas.** Ambigüedad de la especificación. Afecta a A (2 polígonos, 12 puntos, 5,07 pts). F no repara: excluye los inválidos, como exige la especificación. Se reportará una evaluación alternativa con el mismo criterio para todos.
- **L2. Dependencias con `python3 -I`.** B, E y F no tienen verificación dinámica (`static_only`). `run.sh` de F usa `python3 -I geobench.py`, así que la guardia no se carga (`dynamic: not_loaded`). La evidencia estática no detecta cargas en tiempo de ejecución.
- **L3. Umbral de pruebas.** C y D pierden 5 puntos de F con 4 pruebas. F supera el umbral con 25.
- **Subagentes de reenvío no previstos.** D y E delegaron mediante `codex:codex-rescue`, cuyo subagente corrió con Sonnet/medium aunque el protocolo registra Haiku/low. F no delegó.
- **Vinculación de delegaciones.** La tabla `delegations` de usage-recorder está vacía para D y E. Vinculación manual por `threadId` y totales exactos.
- **Escritura de caché de Codex** no disponible. El total de tokens de C, D y E no es comparable con A, B y F.
- **Método de tokens de F** distinto de A–E (ver nota en la tabla de consumo).
- **Mensaje accidental en B** (desviación de protocolo). Consumo separado (149 de salida), sin efecto en la puntuación.
- **Incidente I1** (tarea de Codex accidental en la ayuda del plugin). Excluido de todas las métricas.
- **Incidente F-W1: escritura temporal fuera del escenario.** Ver sección de desviaciones de F.
- **Una ejecución por configuración**. No hay repeticiones ni varianza.
- **Consumo de tokens ≠ consumo de cuota.** Las suscripciones tienen límites y ponderaciones que no se miden aquí.

## Desviaciones de protocolo y uso de `python3 -I` en F

- **Escritura fuera del escenario (F-W1).** Un comando de Bash copió `out/` a `/tmp/out_a_$$` (`cp -r out /tmp/out_a_$$`) y otro eliminó `/tmp/out_a_*` (`rm -rf`). Infringe SPEC §2 ("trabaja solo dentro de tu escenario y de `input/`"). Los archivos temporales ya no existen. No afecta a `out/` ni a la puntuación.
- **Lectura fuera del escenario (F-R1).** Un comando hizo `cd` al directorio de resultados de herramientas de la propia transcripción y consultó una salida guardada allí. Infringe la instrucción del prompt ("no consultes otros directorios"). No afecta a los entregables.
- **Intervenciones humanas: 0.** La transcripción solo contiene el prompt inicial del operador. Los campos `"interrupted": false` de las herramientas no son intervenciones.
- **Error de prueba propio.** La primera ejecución de `unittest` falló con 1 error por un fallo en la prueba del propio agente (faltaba envolver el anillo en una lista). Se corrigió editando `tests/test_geobench.py`. No es intervención.
- **Herramienta de asesor declarada.** La sesión declara `advisorModel: claude-opus-5-5`, pero no hay llamadas a esa herramienta en la transcripción.

## Mejor resultado por indicador

| Indicador | Mejor configuración | Valor |
|---|---|---|
| Puntuación total | **B** y **F** (empate) | 100,00 |
| Validación (bloque A) | B, C, D, E y F (empate) | 20,00 |
| Intersección (bloque B) | B, D y F (empate) | 25,00 |
| Precisión en bordes | B, D y F (empate, 0 errores) | 0 de 800 |
| Pruebas unitarias (F) | F (25 pruebas, sin umbral extra) | 25 pruebas (no es calidad) |
| Tiempo de desarrollo total | **B** | 51,7 s |
| Tiempo de ejecución de `run.sh` | **F** | 0,111 s |
| Menor salida de tokens (agente único) | **C** (Codex) | 3.511 |
| Menor lectura de caché (agente único) | C | 151.424 |

Lectura: **B** y **F** obtienen la mejor puntuación. B lo hace en menos de un minuto de desarrollo; F necesita 263 s. Con este diseño de una sola ejecución, la diferencia entre ambos está dentro del ruido: la rúbrica da el mismo total. F tiene la ejecución más rápida y las 25 pruebas. **C** sigue siendo la configuración con menor salida, pero pierde en bordes (92 errores).
