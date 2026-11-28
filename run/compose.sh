#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
test -s .lab/private/compliance.key || { echo 'Run sh run/setup.sh first' >&2; exit 1; }
export LAB_PRIVATE_KEY="$(cat .lab/private/compliance.key)"
export LAB_CERTIFICATE="$(cat .lab/private/compliance.crt)"
if [ -n "${LAB_SUBNET:-}" ]; then
  exec docker compose -f docker-compose.yml -f docker-compose.network.yml "$@"
fi
exec docker compose -f docker-compose.yml "$@"
