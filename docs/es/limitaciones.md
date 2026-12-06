# Limitaciones y amenazas a la validez (resumen)

Versión completa: [../limitations.md](../limitations.md). Las limitaciones originales L1–L3 se conservan en [`results/original/LIMITATIONS.md`](../../results/original/LIMITATIONS.md).

**Diseño estadístico.** Una ejecución por configuración (sin varianza; B, F y G con 100,00 no son ordenables). Rúbrica saturada (6 de 7 sacan 20/20 en A; 3 de 7 llegan a 100,00, 4 de 7 con L1-alt). Sin aleatorización ni ciego; la autora diseñó y operó todo. Una sola tarea, datos sintéticos, solo biblioteca estándar, instrucciones en español.

**Instrumento.** L1: la especificación no aclara si un polígono reparado deja de ser inválido; la rúbrica lo penaliza (afecta a A). L2: con `python3 -I` solo hay evidencia estática de dependencias (B, E, F, G). L3: los 5 puntos de pruebas exigen ≥ 5 pruebas (C y D tienen 4). La corrección v1→v2 fue posterior a los resultados. El generador y la verdad son públicos: usar semillas privadas en experimentos nuevos; la cadena canario es pública y solo detecta copias accidentales.

**Identidad byte a byte entre plataformas.** Solo está garantizada en la plataforma de las ejecuciones originales; en otros sistemas `areas_ha.json` de C, D, E y G puede diferir en las últimas cifras (biblioteca matemática) sin cambiar las puntuaciones. La verificación tiene un nivel exacto y otro numérico estrictamente acotado ([reproducir](reproducir.md)).

**Medición.** Los tokens son uso de API, no cuota ni coste; Codex no informa escrituras de caché, así que los totales no son comparables con Claude. Tokens y tiempos de desarrollo proceden de registros privados; los enlaces de delegación de D, E y G fueron manuales y el trabajo de Codex de G no se pudo recuperar. Los tiempos de `run.sh` (≈ 0,1–0,3 s) son de una sola máquina.

**Desviaciones del protocolo.** Los coordinadores de D, E y G recibieron instrucciones adicionales de delegación y supervisión que los agentes individuales no recibieron, y además hubo un subagente de reenvío no previsto (Sonnet/medium): las configuraciones coordinadas difieren en más que la coordinación y no se atribuye ninguna diferencia de tiempo o tokens a ella; escrituras/lecturas fuera del escenario (F-W1, F-R1, G-W1) sin efecto en `out/`; incidente I1 (tarea de Codex accidental, excluida); aislamiento parcial aceptado; corrección C-D1 (el subagente de D sí figura en los registros).

**Conflictos y sesgo.** Herramientas de IA construyeron el benchmark y a la vez son evaluadas (ChatGPT, Claude, Codex). Se invita a una revisión independiente. Las versiones de los modelos pueden dejar de estar disponibles: las sesiones de agente no se pueden repetir exactamente.
