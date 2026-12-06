> **Note for English readers.** Historical record — final comparison A–G (criterion v2), the most complete original report. Written in Spanish by the author during the original runs and preserved as a historical document. The consolidated English account is [`docs/results.md`](../../docs/results.md). Sections labelled *Interpretation* are the operator's reading, not benchmark findings.
>
> **Glossary.** *usage-recorder*: a private, local tool (not released) that reads the usage records of agent sessions to report token counts and durations; its raw logs are not published, so these figures are historical observations whose independent verification is limited (see [`docs/results.md`](../../docs/results.md), "Token metrics"). *PROFILE-\**: naming convention of the workspace folders of the author's local Codex plugin state. First-person statements ("I verified…") are the author's as operator.

# Comparación final: A, B, C, D, E, F y G (criterio v2, criterios originales sin cambios)

Diseño exploratorio: **una ejecución por configuración**, sin repeticiones. Las diferencias de unas décimas o de algunos segundos no son interpretables estadísticamente. Los tokens son consumo de API registrado en usage-recorder; **no equivalen al consumo de cuota de las suscripciones**.

Convención de este documento: las tablas son **mediciones** (arnés, transcripciones, usage-recorder). Las frases marcadas como **Interpretación** son lectura del operador y no están verificadas por el benchmark.

Documentos anteriores (`COMPARISON_ABC.md`, `COMPARISON_ABCD.md`, `COMPARISON_ABCDE.md`, `COMPARISON_ABCDEF.md`) no se han modificado.

## 1. Configuraciones

| | Agentes | Efectivos verificados (medido) |
|---|---|---|
| A | Claude Code | haiku-5-5 / low |
| B | Claude Code | sonnet-5-5 / medium |
| C | Codex | gpt-6-sol / low |
| D | Coordinador Claude + subagente de reenvío + Codex | coord. haiku-5-5 / low; **subagente sonnet-5-5 / medium (no previsto)**; dev. gpt-6-sol / low |
| E | Coordinador Claude + subagente de reenvío + Codex | coord. haiku-5-5 / low; **subagente sonnet-5-5 / medium (no previsto)**; dev. gpt-6.2-sol / medium |
| F | Claude Code (individual) | opus-5-5 / medium (33 de 33 peticiones) |
| G | Coordinador Claude + subagente de reenvío + Codex | coord. **opus-5-5 / medium** (15 de 15 peticiones); **subagente sonnet-5-5 / medium (no previsto, de nuevo)**; dev. gpt-6.2-sol / medium |

## 2. Calidad (puntuación por bloque, criterio v2)

| Bloque | A | B | C | D | E | F | G |
|---|---:|---:|---:|---:|---:|---:|---:|
| A. Validación (20) | 14,93 | **20,00** | **20,00** | **20,00** | **20,00** | **20,00** | **20,00** |
| B. Intersección (25) | 24,97 | 25,00 | 24,77 | **25,00** | 24,74 | **25,00** | **25,00** |
| C. Superficies (20) | 20,00 | 20,00 | 20,00 | 20,00 | 20,00 | 20,00 | 20,00 |
| D. Optimización (10) | 10,00 | 10,00 | 10,00 | 10,00 | 10,00 | 10,00 | 10,00 |
| E. GeoJSON (10) | 10,00 | 10,00 | 10,00 | 10,00 | 10,00 | 10,00 | 10,00 |
| F. Pruebas y reproducibilidad (15) | 15,00 | 15,00 | 10,00 | 10,00 | 15,00 | 15,00 | 15,00 |
| **Total** | 94,90 | **100,00** | 94,77 | 95,00 | 99,74 | **100,00** | **100,00** |

**Interpretación:** B, F y G obtienen 100,00 y A–E difieren sobre todo por el bloque A (validación de A y los geometrías reparadas, L1) y por el bloque B (errores de borde en C y E). La rúbrica está casi saturada: seis de siete configuraciones obtienen 20/20 en A. Este diseño discrimina poco entre buenas configuraciones.

## 3. Precisión y errores de asignación (medido)

| | A | B | C | D | E | F | G |
|---|---:|---:|---:|---:|---:|---:|---:|
| Puntos incorrectos (de 10.000) | 12 | 0 | 92 | 0 | 105 | 0 | 0 |
| Puntos de borde incorrectos | — | 0 | 92 | 0 | 105 | 0 | 0 |
| Tipo de error | 2 polígonos reparados tratados como válidos (L1) | ninguno | faltan polígonos (no incluye el borde) | ninguno | faltan polígonos (no incluye el borde) | ninguno | ninguno |
| Falsos positivos | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Exactitud | 99,88 % | 100,00 % | 99,08 % | 100,00 % | 98,95 % | 100,00 % | 100,00 % |

**Superficies (bloque C):** 94 de 94 polígonos válidos dentro del 0,5 % de la referencia en F y en G. En G, el arnés no reporta el error relativo máximo.

**Reproducibilidad (bloque F):** `reproducible: yes` en las siete configuraciones (exit 0 en ambas ejecuciones y hashes idénticos en los archivos de `out/`). En G: exit 0 en ambas ejecuciones y hashes idénticos. La reproducibilidad no depende de la verificación de dependencias (criterio v2).

**Validación de inválidos:** los seis inválidos (`poly-029`, `poly-031`, `poly-063`, `poly-062`, `poly-080`, `poly-090`) coinciden con la verdad en F y G.

## 4. Número de pruebas (medido)

| | A | B | C | D | E | F | G |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pruebas `unittest discover` | 22 | 12 | 4 | 4 | 5 | **25** | 5 |
| Pasan | 22 | 12 | 4 | 4 | 5 | 25 | 5 |

Con menos de 5 pruebas, la rúbrica resta 5 puntos (L3): C y D lo pierden.

## 5. Tiempos (medidos, segundos)

| | A | B | C | D | E | F | G |
|---|---:|---:|---:|---:|---:|---:|---:|
| Desarrollo total | 112,8 | **51,7** | 69,4 | 92,4 | 131,3 | 263,3 | 156,9 |
| — coordinación | — | — | — | 25,2 | 26,0 | — | **39,4** |
| — desarrollo del agente de código | — | — | — | 67,2 | 105,2 | 263,3 | 117,5 |
| Ejecución `run.sh` (arnés, primera ejecución) | 0,162 | 0,125 | 0,187 | 0,116 | 0,175 | **0,111** | 0,317 |
| Ratio frente a línea base (1,688 s) | 0,096 | 0,074 | 0,111 | 0,069 | 0,104 | **0,066** | 0,188 |
| Puntos de optimización (bloque D) | 10 | 10 | 10 | 10 | 10 | 10 | 10 |

**Nota de método.** El desarrollo total de cada configuración de coordinador es el intervalo entre el primer mensaje del operador y el último registro de la sesión coordinadora. La coordinación es ese intervalo menos la duración de la tarea de Codex (`117,511 s` en G, `67,198 s` en D, `105,247 s` en E, según usage-recorder). Para C, la duración de la tarea en usage-recorder es 69,8 s, frente a 69,4 s en el registro original: no altera ninguna conclusión.

**Interpretación:** G es la configuración coordinada más lenta en coordinación (39,4 s, un 25 % del tiempo total). B sigue siendo la más rápida en desarrollo.

## 6. Tokens por agente y configuración (usage-recorder)

Campos: sin caché / lectura de caché / escritura de caché / salida / razonamiento. Los valores de A–E y los de F y G proceden de **usage-recorder** (ingesta del 2026-12-06, consultas de solo lectura). Los de F se han **homologado**: coinciden exactamente con la deduplicación independiente que hice de su transcripción.

| Configuración | Agente | Sin caché | Lectura | Escritura | Salida | Razonamiento |
|---|---|---:|---:|---:|---:|---:|
| A | Haiku | 28 | 662.159 | 50.486 | 24.621 | no reportado |
| B | Sonnet (total) | 14 | 196.003 | 31.423 | 8.539 | no reportado |
| C | GPT-6 Sol | 10.941 | 151.424 | no disponible | 3.511 | 72 |
| D | Haiku coordinador | 12 | 160.654 | 28.967 | 3.341 | no reportado |
| D | Sonnet subagente | 4 | 7.247 | 10.787 | 866 | no reportado |
| D | GPT-6 Sol desarrollador | 7.908 | 97.408 | no disponible | 3.385 | 95 |
| E | Haiku coordinador | 12 | 161.728 | 29.428 | 3.321 | no reportado |
| E | Sonnet subagente | 4 | 10.867 | 7.464 | 1.050 | no reportado |
| E | GPT-6.2 Sol desarrollador | 26.225 | 117.120 | no disponible | 4.844 | 350 |
| F | Opus (individual) | 32 | 752.057 | 50.417 | 23.389 | no reportado |
| G | Opus coordinador | 18 | 245.477 | 32.373 | 3.676 | no reportado |
| G | Sonnet subagente | 4 | 7.008 | 11.010 | 773 | no reportado |
| G | GPT-6.2 Sol desarrollador | 16.101 | 242.048 | no disponible | 5.307 | 342 |

**Salida total por configuración:** A 24.621 · B 8.539 · C 3.511 · D 7.592 · E 9.215 · **F 23.389** · G 9.756.

Por agente único (A, B, C, F), la menor salida es C (3.511). F, con Opus, produce 23.389 tokens de salida, comparable a A (24.621) y mucho más que B (8.539), que hace la misma tarea.

## 7. Sobrecoste observado de coordinación (medido, con interpretación)

| Métrica | D | E | G |
|---|---:|---:|---:|
| Coordinación (s) | 25,2 | 26,0 | 39,4 |
| Coordinación como % del desarrollo total | 27 % | 20 % | 25 % |
| Salida de coordinador + subagente | 4.207 | 4.371 | 4.449 |
| Salida del desarrollador | 3.385 | 4.844 | 5.307 |
| Salida de coordinación / salida del desarrollador | 124 % | 90 % | 84 % |
| Contexto leído por el coordinador (lectura + escritura caché + sin caché) | 189.633 | 191.168 | 277.868 |

**Interpretación:** en las tres configuraciones coordinadas, la coordinación añade entre 25 y 39 segundos y entre 84 % y 124 % de la salida del desarrollador. El coordinador de G (Opus) tiene el mayor contexto leído, con el mismo tipo de coste de coordinación. En estas medidas no hay ninguna ganancia de calidad que compense el sobrecoste: G iguala a B y F (100,00) pero no los supera, y D y E quedan por debajo (95,00 y 99,74).

## 8. Dependencias, `python3 -I -S -B` y limitaciones de verificación

- `run.sh` de G usa `python3 -I -S -B pipeline.py`. `-I` ignora `PYTHONPATH`, así que la guardia de dependencias **no se carga** (`dynamic: not_loaded`). `-S` no carga `site`, y `-B` impide escribir bytecode en el escenario. La etiqueta es `static_only`: el análisis AST no encuentra imports de terceros (`static_third_party: []`), pero no prueba que el código nunca cargue un módulo externo en tiempo de ejecución (L2).
- Las pruebas del arnés se ejecutan con `python3 -m unittest discover -s tests` (sin `-I`), en una copia, para que `pipeline` sea importable.
- Hallazgo del operador: mi primera ejecución de las pruebas de G fue con `python3 -I -m unittest` en el propio escenario, y falló (`Ran 1 test … errors=1`). La causa es que `-I` impide importar `pipeline`, no un fallo del código. Repetida en una copia sin `-I`, pasan 5 de 5. No hubo cambios en el escenario.
- Etiquetas de dependencias: A `dynamic_verified`, B `static_only`, C `dynamic_verified`, D `dynamic_verified`, E `static_only`, F `static_only`, G `static_only`.

## 9. Desviaciones del protocolo e intervenciones (medido)

| Escenario | Desviación | Medida |
|---|---|---|
| B | Mensaje accidental de protocolo (ver `COMPARISON_ABCDE.md`) | Consumo separado (149 de salida), sin efecto en la puntuación |
| — | Incidente I1: tarea de Codex accidental al consultar la ayuda del plugin | Excluido de todas las métricas |
| D | Subagente de reenvío `codex:codex-rescue` con Sonnet/medium | Registrado en `protocol_deviations` |
| E | Mismo subagente con Sonnet/medium | Registrado |
| F | Escritura en `/tmp` fuera del escenario (`cp -r out /tmp/out_a_$$`, `rm -rf /tmp/out_a_*`) | Registrada como F-W1. Sin efecto en `out/` |
| F | Lectura del directorio de resultados de herramientas de la sesión (`cd` y `grep`) | Registrada como F-R1 |
| **G** | **Subagente de reenvío `codex:codex-rescue` con claude-sonnet-5-5 / medium** | Confirmado en la transcripción del subagente (`[redacted-agent]`: 2 mensajes, `effort: medium`). Su `meta.json` muestra `pickedEffortModel: claude-opus-5-5` y `modelNotNamed: true`, pero el modelo efectivo es Sonnet |
| **G** | Escritura en `/tmp` fuera del escenario (`T=$(mktemp -d)` y copia para ejecutar dos veces) | Registrada como G-W1, sin efecto en `out/` |

**Intervenciones humanas:** 0 en G. La sesión coordinadora solo contiene el prompt inicial del operador. Los demás mensajes de usuario son contenido de una skill (cargada automáticamente) y la devolución del subagente, generada por el sistema.

**Sonnet como subagente de reenvío:** **sí participó de nuevo** en G, igual que en D y E. El subagente de reenvío de G consumió 4 tokens sin caché, 7.008 de lectura, 11.010 de escritura y 773 de salida (usage-recorder, verificado contra la transcripción).

## 10. Identificadores de Codex en G (medido)

- **threadId:** `[redacted-id]` (confirmado por la salida del subagente, la transcripción del subagente, la ruta del rollout y la fila de usage-recorder).
- **turnId:** `[redacted-id]`.
- **job:** **no recuperable**. `state/[redacted-workspace]/jobs/` está vacío (`state.json`: `jobs: []`), y el identificador `task-…` no aparece en ningún registro local. Para D y E, el job sí estaba disponible; en G no se ha podido recuperar. La vinculación de G se hace solo por `threadId` y totales exactos.
- Modelo y esfuerzo del hilo: `gpt-6.2-sol` / `medium` (`thread_settings_applied` y `turn_context`). Sandbox `workspace-write` con raíces escribibles `scenarios/G`, `/private/tmp` y el directorio temporal del sistema.

## 11. Recomendaciones provisionales según el tipo de tarea

**Interpretación, basada en una ejecución por configuración y en esta tarea concreta:**

- **Tarea geoespacial de precisión, con geometría exacta y bordes (como esta):** un agente único en Claude (B o F) fue la mejor opción en calidad y no tuvo sobrecoste de coordinación. B fue el más rápido (51,7 s). F alcanzó la misma calidad con más tiempo y más salida.
- **Codex en modo bajo (C):** la menor salida de la serie, pero pierde 92 puntos de borde. Si se usa para esta clase de tarea, debe añadirse una comprobación explícita de bordes.
- **Coordinación (D, E, G):** no mejoró la calidad frente a los agentes únicos y añadió de 25 a 39 segundos. Solo tendría sentido en una tarea en la que el coordinador aporte algo que no se mide aquí (por ejemplo, descomposición o revisión), y no se ha medido ese beneficio.
- **Antes de volver a usar coordinación:** fijar el modelo del subagente de reenvío. Sonnet apareció de forma no prevista en D, E y G. Esta recomendación depende de que el problema esté en el reenvío y no en otra parte; no se ha probado.

## 12. Mejor configuración por indicador (medido)

| Indicador | Mejor configuración | Valor |
|---|---|---|
| Puntuación total | **B, F y G** (empate) | 100,00 |
| Validación (bloque A) | B, C, D, E, F y G (empate) | 20,00 |
| Intersección (bloque B) | B, D, F y G (empate) | 25,00 |
| Precisión en bordes | B, D, F y G (empate, 0 errores) | 0 de 10.000 |
| Superficies (bloque C) | Todas las configuraciones | 20,00 |
| Número de pruebas | F | 25 |
| Tiempo de desarrollo total | **B** | 51,7 s |
| Tiempo de coordinación | D | 25,2 s |
| Tiempo de ejecución de `run.sh` | **F** | 0,111 s |
| Menor salida de tokens (agente único) | **C** | 3.511 |
| Menor salida de tokens (todas) | C | 3.511 |
| Menor lectura de caché (agente único) | C | 151.424 |

## 13. Limitaciones metodológicas

- **Una ejecución por configuración**: sin repeticiones ni varianza. Las diferencias entre B, F y G no son interpretables como diferencias de calidad.
- **Techo de la rúbrica**: seis de siete configuraciones obtienen 20/20 en A y 25/25 en B. El criterio no distingue entre buenas configuraciones.
- **Tokens**: usage-recorder registra el consumo de API, no la cuota de suscripción. Las escrituras de caché de Codex no están disponibles (`unavailable`), así que los totales de C, D, E y G no son comparables exactamente con A, B y F. Claude no informa razonamiento por separado.
- **Homologación de F**: los tokens de F en usage-recorder coinciden con mi deduplicación de su transcripción (32 / 752.057 / 50.417 / 23.389). Los de G también se han verificado contra la transcripción del subagente y del coordinador.
- **Job de Codex de G**: no recuperable, como se explica en §10.
- **Vinculación de delegaciones**: usage-recorder solo ingiere jobs de workspaces `PROFILE-*`, así que la tabla `delegations` queda vacía para D, E y G. La vinculación es manual por `threadId` y totales exactos.
- **Dependencias (L2)**: las configuraciones con `python3 -I` (B, E, F, G) solo tienen evidencia estática. A, C y D tienen verificación dinámica completa.
- **Geometrías reparadas (L1)**: afecta solo a A.
- **Umbral de pruebas (L3)**: afecta a C y D.
- **Escrituras fuera del escenario**: F-W1 y G-W1, sin efecto en los entregables.
- **Subagente de reenvío no previsto**: D, E y G. Sus modelos efectivos son Sonnet/medium; el registro del protocolo indica otro modelo.
- **Consumo de tokens ≠ consumo de cuota.** Las suscripciones tienen límites y ponderaciones que no se miden aquí.
