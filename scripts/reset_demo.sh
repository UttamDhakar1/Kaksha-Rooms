#!/usr/bin/env bash
# Wipe and re-seed the demo room to a clean state (no pending drafts, seeded doubts and history).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PYTHON:-$ROOT/.venv/Scripts/python}"
[[ -x "$PY" ]] || PY=python
cd "$ROOT/backend"
"$PY" seed/seed.py "$@"
