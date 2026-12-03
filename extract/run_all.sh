#!/usr/bin/env bash
# Rerun the full Stage 2 extraction from scratch. See docs/extraction.md.
set -e

cd "$(dirname "$0")/.."

.venv/bin/python extract/extract_pub718.py
.venv/bin/python extract/extract_beverages.py
