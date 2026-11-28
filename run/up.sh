#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
sh run/compose.sh build --parallel
sh run/compose.sh up -d
.venv/bin/python run/check.py --wait-only
