# Escenario B: validación, pertenencia y áreas geoespaciales

Solo biblioteca estándar (Python 3.14.3). Código en `geobench.py`.

## Ejecutar
    ./run.sh            # lee input/, escribe out/
    python3 -m unittest discover -s tests

## Decisiones
- Coordenadas convertidas a enteros exactos (×1e12): pertenencia y validez sin errores de redondeo; borde y vértices cuentan como dentro.
- Inválidos (no cerrados, <4 posiciones, autointersecciones, vértices repetidos, área cero) se excluyen; no se repara ninguno (todos los válidos tienen `status: valid`).
- Índice de rejilla uniforme sobre cajas envolventes.
- Área: Lambert Azimuthal Equal Area esférica centrada en [-101, 25], R=6371008.7714 m, en ha redondeadas a 6 decimales.
- Salida JSON con claves ordenadas y separadores compactos: byte a byte reproducible.
