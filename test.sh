#!/bin/sh
# Harmonizer for NVDA - run the automatic tests (needs numpy)
set -e
cd "$(dirname "$0")"
python3 tests/run_tests.py
