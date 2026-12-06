#!/bin/sh
set -e
cd "$(dirname "$0")"
exec python3 -I -c 'import os, sys; sys.path.insert(0, os.getcwd()); import geobench; geobench.main(os.getcwd())'
