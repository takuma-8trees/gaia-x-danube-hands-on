#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
.venv/bin/python run/fixtures.py
.venv/bin/python run/check.py
