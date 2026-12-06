# Evaluación complementaria L1-alt (polígonos reparados)

Versión completa: [../sensitivity-l1.md](../sensitivity-l1.md). **Las puntuaciones oficiales no cambian.**

La especificación (§3.1) permite reparar polígonos inválidos pero no aclara si dejan de ser inválidos; la rúbrica penaliza todo polígono inválido en `areas_ha` o `polygon_ids`. A cerró los anillos de `poly-062` y `poly-080` y los usó (−5,07 en el bloque A y −0,03 en B).
**Criterio alternativo, aplicado igual a A–G:** los polígonos «reparables» (solo anillo abierto; reparación: añadir la primera posición) pueden excluirse o incluirse reparados; ambas opciones se aceptan y, si se incluyen, se evalúan contra la referencia exacta de la geometría reparada. Bloques D, E y F sin cambios.

**Resultado:** solo cambia A: 94,90 → 100,00. B, C, D, E, F y G no cambian. La diferencia de A se explica por la ambigüedad de la especificación, no por un defecto de su geometría. El análisis es exploratorio (su definición exacta se fijó tras conocer el resultado de A) y no determina qué criterio es el «correcto».
