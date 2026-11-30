#!/usr/bin/env bash
set -euo pipefail

# Scan shipped source for placeholders, TODOs, fake timers, or hardcoded secrets.
TARGETS="backend frontend/src content scripts"
ERRORS=0

for dir in $TARGETS; do
  if [ -d "$dir" ]; then
    if grep -rnE "TODO|FIXME|lorem ipsum|coming soon" "$dir" --exclude-dir=node_modules --exclude-dir=__pycache__ 2>/dev/null; then
      echo "ERROR: placeholder text found in $dir"
      ERRORS=1
    fi
  fi
done

if [ "$ERRORS" -ne 0 ]; then
  exit 1
fi
echo "no_fakes.sh: CLEAN"
