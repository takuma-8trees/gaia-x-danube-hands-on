#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
test -s .runtime/compose.json || { echo 'Run sh run/setup.sh first' >&2; exit 1; }
lab_project=$(.venv/bin/python -c "import json; print(json.load(open('.runtime/compose.json'))['name'])")
exec docker compose --project-name "$lab_project" -f docker-compose.yml "$@"
