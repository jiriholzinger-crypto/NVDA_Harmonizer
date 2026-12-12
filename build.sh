#!/bin/sh
# Harmonizer for NVDA - build the add-on (output in dist/)
# Usage: ./build.sh [--version 1.4.0] [--strict]
set -e
cd "$(dirname "$0")"
python3 buildTools/build.py "$@"
