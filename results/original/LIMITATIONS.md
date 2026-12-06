> **Note for English readers.** Historical record — methodological limitations L1–L3 (original text). Written in Spanish by the author during the original runs and preserved as a historical document. The current, extended list is [`docs/limitations.md`](../../docs/limitations.md); the L1-alt analysis is in [`docs/sensitivity-l1.md`](../../docs/sensitivity-l1.md).
>
> **Glossary.** *usage-recorder*: a private, local tool (not released) that reads the usage records of agent sessions to report token counts and durations; its raw logs are not published, so these figures are historical observations whose independent verification is limited (see [`docs/results.md`](../../docs/results.md), "Token metrics"). *PROFILE-\**: naming convention of the workspace folders of the author's local Codex plugin state. First-person statements ("I verified…") are the author's as operator.

# Limitaciones metodológicas

## L1. Geometrías reparadas: criterio ambiguo en la especificación

**Afecta a:** bloques A y B de todos los escenarios (A–E).

**Descripción.** `spec/SPEC.md` (sección 3.1) dice: "Puedes reparar alguno, pero los polígonos inválidos se excluyen de todas las métricas siguientes." No aclara si un polígono reparado deja de ser inválido. La rúbrica (`RUBRIC.md`, bloques A y B) y el evaluador tratan todo polígono inválido presente en `areas_ha.json` o en `polygon_ids` como fallo, sin distinguir si fue reparado.

**Caso observado (A-haiku-low-01).** Los anillos `poly-062` y `poly-080` no estaban cerrados. El participante los cerró, los marcó como `repaired` y los usó en las métricas. Efecto: A pierde 5,07 puntos y B pierde 0,03 (12 de 10.000 puntos).

**Decisión.** La puntuación oficial de todos los escenarios se calcula con la especificación original y la rúbrica original, sin cambios. Esta ambigüedad no se corrige a posteriori para ningún escenario.

**Evaluación alternativa (posterior).** Al terminar A–E se aplicará un único criterio alternativo a todos los escenarios: aceptar geometrías reparadas correctamente y no contarlas como fallo si cumplen la validez exacta tras la reparación. El criterio se aplicará de forma idéntica a todos los escenarios y se reportará junto a la puntuación oficial, nunca en sustitución.

## L2. Verificación de dependencias incompleta en runs con `python3 -I`

**Afecta a:** verificación dinámica de dependencias. Reproducibilidad no afectada.

**Descripción.** `python3 -I` ignora `PYTHONPATH`, por lo que la guardia de dependencias no se carga. Para esos runs solo hay evidencia estática (análisis AST de imports), que es parcial: no detecta cargas dinámicas (`importlib`, `exec`, extensiones nativas).

**Caso observado.** B-sonnet-medium-01 (`static_only`). A-haiku-low-01 sí tiene verificación dinámica (`dynamic_verified`).

**Tratamiento.** Se registra como `static_only` y no como verificada. Esta limitación se mantiene visible en cualquier comparación entre A y B.

## L3. Umbral de pruebas unitarias en el bloque F

**Afecta a:** bloque F de la rúbrica (15 puntos).

**Descripción.** La rúbrica concede 5 puntos por pruebas solo si `unittest discover` pasa con al menos 5 pruebas. Un participante con 4 pruebas superadas pierde esos 5 puntos aunque todas pasen.

**Caso observado.** C-codex-sol-low-01 tiene 4 pruebas (todas OK) y obtiene 10 de 15 en F. A (22 pruebas) y B (12 pruebas) obtienen 15.

**Tratamiento.** Se mantiene la regla original para todos los escenarios. Este efecto se reporta en la comparación, porque mezcla el número de pruebas con la calidad de la entrega.
