> **Note for English readers.** Historical record — corrections of earlier statements. Written in Spanish by the author during the original runs and preserved as a historical document. Where a correction conflicts with an older document, the correction prevails; the older text is intentionally left in place.
>
> **Glossary.** *usage-recorder*: a private, local tool (not released) that reads the usage records of agent sessions to report token counts and durations; its raw logs are not published, so these figures are historical observations whose independent verification is limited (see [`docs/results.md`](../../docs/results.md), "Token metrics"). *PROFILE-\**: naming convention of the workspace folders of the author's local Codex plugin state. First-person statements ("I verified…") are the author's as operator.

# Correcciones de registros

## C-D1. Subagente de reenvío de D: sí figura en usage-recorder

- **Afirmación original** (`D-haiku-coord-gpt6sol-dev-01/meta.json` y `COMPARISON_ABCD.md`): el subagente `codex:codex-rescue` (Sonnet/medium) "no está en usage-recorder".
- **Corrección:** falso. Sus dos mensajes de Sonnet (4 sin caché, 7.247 de lectura de caché, 10.787 de escritura de caché, 866 de salida) están en `claude_usage` dentro de la misma tarea del coordinador (`[redacted-hash]`), como filas separadas por modelo.
- **Impacto:** ninguna puntuación. Solo afecta a la descripción de la verificabilidad del consumo.
- **Registro original:** `result.json` de D se conserva sin cambios; esta corrección prevalece.

## C-D2. Verificabilidad del subagente

El subagente de D (y el de E) sí pueden verificarse en usage-recorder, y también en sus transcripciones. El consumo total de D (coordinador + subagente + desarrollador) se puede verificar íntegro.
