#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
command -v git >/dev/null
docker compose version
if python3 -c 'import cryptography' 2>/dev/null; then
  python3 -m venv --system-site-packages --without-pip .venv
else
  python3 -m venv .venv
  .venv/bin/python -m pip install cryptography==41.0.7
fi
.venv/bin/python run/setup.py
.venv/bin/python run/fixtures.py
sh run/compose.sh config --quiet
printf '\nReady: sh run/up.sh\n'
