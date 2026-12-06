# Resultados (resumen)

Tablas y gráficas completas: [../results.md](../results.md) · [`results-tables.md`](../results-tables.md) · [`results/summary.csv`](../../results/summary.csv).

## 1. Observaciones (medidas; una ejecución por configuración)
| Config. | Total oficial | Puntos erróneos /10.000 | Desarrollo (s) | Pruebas |
|---|---:|---:|---:|---:|
| A Haiku/low | 94,90 | 12 | 112,8 | 22 |
| B Sonnet/medium | **100,00** | 0 | **51,7** | 12 |
| C Codex gpt-6-sol/low | 94,77 | 92 | 69,4 | 4 |
| D Haiku → gpt-6-sol | 95,00 | 0 | 92,4 | 4 |
| E Haiku → gpt-6.2-sol | 99,74 | 105 | 131,3 | 5 |
| F Opus/medium | **100,00** | 0 | 263,3 | 25 |
| G Opus → gpt-6.2-sol | **100,00** | 0 | 156,9 | 5 |

Las siete ejecuciones son reproducibles, aprueban sus pruebas y calculan las 94 áreas válidas dentro del 0,5 %. Los 12 errores de A vienen solo de dos polígonos reparados (L1); los 92 de C y 105 de E son puntos de borde omitidos.
La coordinación (coordinador + subagente) sumó 25,2 s (D), 26,0 s (E) y 39,4 s (G). Con el criterio complementario L1-alt solo cambia A (94,90 → 100,00).

Los tokens son observaciones históricas con verificación independiente limitada ([métricas de tokens](metricas-de-tokens.md)).

**Parte de coordinación y reenvío (medida, no es una estimación causal):** 25,2 s (D), 26,0 s (E) y 39,4 s (G); tokens de salida del coordinador + reenvío: 4.207, 4.371 y 4.449, frente a 3.385, 4.844 y 5.307 del desarrollador. Las ejecuciones individuales no tienen esa división.

**Instrucciones a los coordinadores.** El agente desarrollador (Codex) recibió la especificación común. Los **agentes coordinadores de D, E y G recibieron instrucciones adicionales de delegación y supervisión** que los agentes individuales no recibieron; es una diferencia no controlada añadida al modelo, el esfuerzo y el subagente de reenvío no previsto.

## 2. Interpretaciones (hipótesis, no probadas)
En esta tarea de bordes exactos, B, F y G cumplieron la rúbrica completa y el resto perdió puntos por escollos concretos. El diseño no permite decir si la coordinación ayuda o perjudica: las configuraciones coordinadas difieren de las individuales en más que la coordinación (modelo, esfuerzo, subagente Sonnet no previsto e instrucciones adicionales) y no hay repeticiones. No se atribuye ninguna diferencia de tiempo ni de tokens a la coordinación.

## 3. Lo que este estudio **no** permite concluir
Clasificaciones entre B, F y G (o entre A, C y D); calidad general de modelos; otras tareas, lenguajes o escalas; coste real; relaciones causales sobre esfuerzo, coordinación o familia de modelos; ausencia de contaminación en modelos posteriores a la publicación.
