#!/usr/bin/env bash
# Rerun the full Stage 2 extraction from scratch. See docs/extraction.md.
set -e

cd "$(dirname "$0")/.."

# The venv's Python is .venv/bin/python on macOS and Linux, and
# .venv/Scripts/python in Git Bash on Windows.
if [ -x .venv/bin/python ]; then
    PYTHON=.venv/bin/python
else
    PYTHON=.venv/Scripts/python
fi

"$PYTHON" extract/extract_pub718.py
"$PYTHON" extract/extract_beverages.py
