> **Note for English readers.** Historical record — protocol incidents. Written in Spanish by the author during the original runs and preserved as a historical document. Identifiers of the accidental task and local paths were removed. The incident is excluded from all metrics.
>
> **Glossary.** *usage-recorder*: a private, local tool (not released) that reads the usage records of agent sessions to report token counts and durations; its raw logs are not published, so these figures are historical observations whose independent verification is limited (see [`docs/results.md`](../../docs/results.md), "Token metrics"). *PROFILE-\**: naming convention of the workspace folders of the author's local Codex plugin state. First-person statements ("I verified…") are the author's as operator.

# Incidentes del protocolo

## I1. Tarea de Codex accidental al consultar la ayuda del plugin

- **Qué pasó:** ejecuté `node codex-companion.mjs task --help` para consultar las opciones. El subcomando `task` no imprime ayuda, sino que inició una tarea real de Codex sin prompt.
- **Efecto:** se creó un hilo nuevo y se completó un turno en modelo por defecto, con sandbox de solo lectura según su propia respuesta.
- **Identificadores:** thread `[redacted-id]`; job `[redacted-job]`; rollout `[redacted-path]`.
- **Directorio:** [redacted-path] (no es un escenario).
- **Impacto en el benchmark:** ninguno sobre A, B, C ni sus resultados. Debe excluirse de cualquier métrica de D y de la base de datos de usage-recorder si se ingiere. No se borró nada.
- **Corrección:** para consultar opciones del plugin, usar solo la ayuda de nivel superior (`node codex-companion.mjs --help`), no subcomandos.
