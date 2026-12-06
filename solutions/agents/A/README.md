# Escenario A: validación, intersección y superficies

Implementación en Python 3.14 (solo biblioteca estándar) de la especificación de `INSTRUCTIONS.md`.

## Comando

Desde la raíz de este escenario:

```sh
./run.sh
```

`run.sh` no recibe argumentos. Lee `input/` y escribe `out/` (se sobrescribe). Si el script no tiene permiso de ejecución, usar `bash run.sh`.

Pruebas:

```sh
python3 -m unittest discover -s tests
```

## Estructura

- `run.sh`: punto de entrada (`python3 -B -m geoassign`).
- `geoassign/geometry.py`: proyección LAEA esférica (centro `[-101, 25]`, R = 6371008.7714 m), áreas, pertenencia con borde (tolerancia 1e-12°), autointersección.
- `geoassign/validate.py`: validación y reparación de anillos.
- `geoassign/pipeline.py`: flujo completo y exportación.
- `tests/`: unittest para validación, geometría y exportación (incluye determinismo).

## Decisiones de implementación

- **Inválido sin reparación**: no es Polygon o no tiene anillo; menos de cuatro posiciones (en bruto o tras reparar); autointersección entre aristas no adyacentes (los contactos en vértices también cuentan).
- **Reparable**: anillo no cerrado (se añade la primera posición) y posiciones consecutivas duplicadas (se eliminan). Estos polígonos tienen `status: "repaired"`, entran en las métricas y **no** aparecen en `report.json`. Si se quiere que `report.json` liste también los reparados, es un cambio de una línea en `pipeline.py`.
- **Pertenencia**: primero filtro por caja envolvente, luego distancia a aristas ≤ 1e-12° (borde y vértices) y regla de cruce para el interior.
- **Áreas**: shoelace sobre el anillo proyectado, en hectáreas, redondeadas a 6 decimales.
- **Determinismo**: sin aleatoriedad ni conjuntos sin ordenar; ids ordenados; JSON con `indent=2`, UTF-8 y `\n` final.

## Resultado con los datos de entrada

- Polígonos inválidos: `poly-029`, `poly-031`, `poly-063` (autointersección) y `poly-090` (3 posiciones).
- Reparados: `poly-062`, `poly-080` (anillo no cerrado).
- Puntos: 10.000; 8.199 sin polígono.

## Limitaciones

- Los anillos interiores (huecos) no se consideran: solo se usa el anillo exterior. Los datos de entrada tienen un único anillo por polígono.
- No se intenta reparar autointersecciones (no hay `buffer(0)` en la biblioteca estándar).
