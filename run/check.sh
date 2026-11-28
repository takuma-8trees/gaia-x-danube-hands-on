#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
.venv/bin/python run/check.py
.venv/bin/python src/loire/probe.py --direct
.venv/bin/python src/loire/probe.py
