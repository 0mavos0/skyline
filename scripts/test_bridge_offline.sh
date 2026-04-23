#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"

if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  if command -v python >/dev/null 2>&1; then
    PYTHON_BIN="python"
  else
    echo "No python interpreter found. Set PYTHON_BIN or install python3." >&2
    exit 2
  fi
fi

echo "[bridge-offline] running fixture parser tests"
cd "${REPO_ROOT}"
"${PYTHON_BIN}" "${REPO_ROOT}/scripts/test_uart_bridge.py"

