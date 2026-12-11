#!/bin/bash
# Rebuild the whole database from the raw source files (Step 22).
#
#     ./rebuild.sh
#
# Runs every stage in order and stops at the first error (set -e):
#   extract -> transform -> check the JSON -> create tables -> load -> verify
# It never downloads the sources again (extract/download.py does that), and
# only the database owner can run it, because only the owner can drop tables.
set -e

cd "$(dirname "$0")"
START=$SECONDS

# DATABASE_URL comes from .env, which is never committed.
if [ ! -f .env ]; then
    echo "No .env file: copy .env.example to .env and fill in your login." >&2
    exit 1
fi
source .env

# The venv's Python is .venv/bin/python on macOS and Linux, and
# .venv/Scripts/python in Git Bash on Windows.
if [ -x .venv/bin/python ]; then
    PYTHON=.venv/bin/python
else
    PYTHON=.venv/Scripts/python
fi

# Print the fractions (8⅞) correctly on Windows too.
export PYTHONIOENCODING=utf-8 PGCLIENTENCODING=UTF8

echo "== 1. Extract (Stage 2)"
extract/run_all.sh

echo "== 2. Transform (Stage 3)"
"$PYTHON" transform/transform.py

echo "== 3. Check the JSON against the raw sources"
"$PYTHON" transform/check_json.py

echo "== 4. Create the tables (Stage 4)"
psql "$DATABASE_URL" -q -v ON_ERROR_STOP=1 -f store/schema.sql

echo "== 5. Load the JSON"
"$PYTHON" store/load.py

echo "== 6. Verify the database"
psql "$DATABASE_URL" -q -v ON_ERROR_STOP=1 -f store/verify.sql

echo "== Rebuilt the whole database in $((SECONDS - START)) seconds."
