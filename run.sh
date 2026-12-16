#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if command -v python3 >/dev/null 2>&1; then
  exec python3 "$ROOT_DIR/run.py" "$@"
elif command -v python >/dev/null 2>&1; then
  exec python "$ROOT_DIR/run.py" "$@"
else
  echo "Python 3 is required. Install python3 and try again." >&2
  exit 1
fi
