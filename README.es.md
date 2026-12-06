# The Token Games: A Geospatial AI Agent Benchmark

> *Repositorio: `geospatial-agent-benchmark`* · [English](README.md) · Código: MIT · Datos, resultados y documentación: CC BY 4.0

Benchmark **exploratorio** que compara configuraciones de agentes de programación con IA (agentes individuales y parejas coordinador → desarrollador) en una tarea
geoespacial controlada: validar polígonos, asignar 10.000 puntos a polígonos con **semántica exacta de borde**, calcular superficies de igual área, exportar GeoJSON, escribir pruebas y producir salidas idénticas byte a byte.
Conviene distinguir dos tipos de reproducibilidad:
- **Reproducible aquí — la evaluación de las soluciones archivadas:** datos, verdad de referencia, puntuador y arnés están en el repositorio (solo biblioteca estándar); cualquiera puede regenerarlos y volver a puntuar A–G hasta obtener las puntuaciones publicadas (`make verify`). Las salidas son idénticas byte a byte en la plataforma original; en otras, solo `areas_ha.json` puede diferir en las últimas cifras y se comprueba con una tolerancia numérica estricta ([detalles](docs/es/reproducir.md)).
- **No reproducible — las sesiones originales de los agentes:** dependen de servicios propietarios y no deterministas, con versiones de modelo que cambian; las sesiones, sus duraciones y sus tokens no pueden recrearse ni verificarse de forma independiente desde este repositorio.

![Puntuaciones](figures/scores.svg)

**Observaciones principales (una ejecución por configuración; no son clasificaciones):** tres de siete configuraciones alcanzaron 100,00 / 100 (Claude Sonnet y Opus individuales, y una pareja coordinada por Opus);
las demás perdieron puntos por problemas concretos: semántica de polígonos reparados, puntos de borde omitidos y pocas pruebas. En las ejecuciones coordinadas (D, E, G) los pasos de coordinación y reenvío midieron 25–39 s y 4,2–4,4 mil tokens de salida; como además difieren de las individuales en modelo, esfuerzo e instrucciones, **no se atribuye ningún efecto a la coordinación.**
Con una ejecución por configuración y una rúbrica saturada, **ninguna diferencia es estadísticamente interpretable.** Lee [docs/es/resultados.md](docs/es/resultados.md) y [docs/es/limitaciones.md](docs/es/limitaciones.md) antes de citar cifras.

## Inicio rápido
```sh
python3 --version   # ejecuciones oficiales: Python 3.14.3 (GAB_REQUIRED_PYTHON="Python 3.14" relaja la comprobación)
make data           # regenera la verdad; los fixtures deben coincidir byte a byte
make test           # pruebas unitarias
make verify         # re-ejecuta las soluciones A-G; debe reproducir exactamente las puntuaciones publicadas
```

## Contenido
`spec/` (instrucción única que recibió cada agente, en español, y condiciones), `data/fixtures/` (dataset sintético, semilla `20261205`), `benchmark/` (generador, geometría de referencia exacta, puntuador, arnés, guardia de importaciones, línea base, análisis de sensibilidad),
`solutions/agents/A–G` (código producido por cada configuración, sin modificar), `results/original/` (registro original anonimizado: puntuaciones, registros, comparativas, incidentes y correcciones, en español), `results/sensitivity/` (evaluación complementaria L1-alt),
`docs/` (metodología, rúbrica, limitaciones, resultados, reproducción, nuevos experimentos; inglés y `docs/es/`), `tools/`.

La verdad de referencia (`build/truth.json`) **no se versiona**: se regenera de forma determinista desde la semilla.

## Diferencias importantes entre configuraciones
Los agentes coordinadores de D, E y G recibieron **instrucciones adicionales de delegación y supervisión** además de la especificación común; los agentes individuales no. Junto con las diferencias de modelo y esfuerzo y el subagente de reenvío no previsto, las configuraciones no son equivalentes: las diferencias entre ejecuciones individuales y coordinadas son solo descriptivas.

## Alcance honesto
Una tarea, datos sintéticos, una ejecución por configuración, protocolo exploratorio con aislamiento parcial, evaluadora = autora del benchmark, tokens ≠ coste. Los tokens son observaciones históricas de una herramienta local privada cuyos registros no se publican; su verificación independiente es limitada ([docs/es/metricas-de-tokens.md](docs/es/metricas-de-tokens.md)).
El benchmark se construyó con ayuda de IA (ChatGPT, Claude, Codex); ver [PROVENANCE.md](PROVENANCE.md).

Documentos: [metodología](docs/es/metodologia.md) · [limitaciones](docs/es/limitaciones.md) · [resultados](docs/es/resultados.md) · [reproducción](docs/es/reproducir.md) · [rúbrica](docs/rubric.es.md) · [especificación](spec/SPEC.md) · [sensibilidad L1](docs/es/sensibilidad-l1.md).

## Sin afiliación
Es un proyecto personal e independiente. **No está afiliado, respaldado ni patrocinado por OpenAI ni por Anthropic, ni tiene ninguna conexión con ellas.** ChatGPT, Codex y OpenAI son marcas de OpenAI; Claude, Claude Code y Anthropic son marcas de Anthropic.
Los nombres de productos y modelos se usan solo para identificar las herramientas utilizadas o evaluadas, tal como se registraron en las ejecuciones.

## Licencias
Código: MIT ([LICENSE](LICENSE)). Datos, resultados, figuras, especificación y documentación: CC BY 4.0 ([LICENSE-DATA.md](LICENSE-DATA.md), que asigna cada ruta a una licencia). Cita: [CITATION.cff](CITATION.cff). Repositorio previsto: https://github.com/MiryamLeal/geospatial-agent-benchmark (versión inicial v0.1.0).
