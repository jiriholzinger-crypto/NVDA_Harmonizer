#!/bin/sh
# Harmonizer for NVDA - publish a new version: ./release.sh 1.4.0
set -e
cd "$(dirname "$0")"
python3 buildTools/release.py "$@"
