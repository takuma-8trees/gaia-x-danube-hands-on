#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
sh run/compose.sh down
