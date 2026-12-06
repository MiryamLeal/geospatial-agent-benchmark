#!/bin/sh
# Entry point: runs the full pipeline and writes the results to out/.
set -eu
cd "$(dirname "$0")"
exec python3 -I geobench.py --input input --output out
