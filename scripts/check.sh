#!/bin/sh
set -eu
cd "$(dirname "$0")/.."

buf format --diff --exit-code
buf lint
buf build
python3 scripts/check-reference.py
