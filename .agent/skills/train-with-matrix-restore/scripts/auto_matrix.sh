#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONTROLLER_PYTHON="${CONTROLLER_PYTHON:-python3}"
exec "$CONTROLLER_PYTHON" "$SCRIPT_DIR/auto_matrix.py" "$@"
