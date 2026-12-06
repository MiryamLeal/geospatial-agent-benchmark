# Métricas de tokens: observaciones históricas con verificación independiente limitada

Las cifras de tokens (`results/tokens.csv`, tablas, figura `output_tokens.svg` y los documentos históricos) son **observaciones históricas** registradas durante las ejecuciones originales. Se reportan tal como se registraron y **hoy un tercero no puede rederivarlas**.

- **Origen:** una herramienta local privada (`usage-recorder` en los documentos históricos; no publicada) leyó los registros de uso que escriben los clientes de los agentes y los agregó por ejecución y rol. En varias ejecuciones la autora contrastó el agregado con el registro de sesión mediante una deduplicación independiente; los enlaces coordinador→desarrollador de D, E y G fueron manuales (por identificador de hilo y totales exactos), y el trabajo de Codex de G no se pudo recuperar.
- **Por qué es limitada la verificación:** los registros brutos contienen prompts, código e identificadores locales y no se publican; los identificadores que permitirían cotejar se eliminaron al anonimizar; las sesiones no son deterministas.
- **Significado:** uso a nivel de API, **no** coste ni consumo de cuota de suscripción. Codex no informa escrituras de caché y Claude no separa el razonamiento, de modo que los totales entre familias no son exactamente comparables. Usa los tokens de salida como dato descriptivo, no como clasificación de eficiencia.
- Las puntuaciones del benchmark **no dependen** de los tokens.

Versión en inglés: [../token-metrics.md](../token-metrics.md).
