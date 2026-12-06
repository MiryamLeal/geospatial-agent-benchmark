#!/usr/bin/env bash
# Punto de entrada único: genera out/ a partir de input/ (sin argumentos).
set -euo pipefail
cd "$(dirname "$0")"
exec python3 -B -m geoassign
