#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: scripts/bridge_quickcheck.sh [options]

Options:
  --port <device>     Serial port (falls back to SKYLINE_ESP32_PORT)
  --timeout <sec>     Serial smoke timeout in seconds (default: 20)
  --skip-flash        Skip flashing step
  --skip-smoke        Skip serial smoke step
  -h, --help          Show this help
EOF
}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"

port=""
timeout_seconds="20"
skip_flash="false"
skip_smoke="false"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --port)
      port="${2:-}"
      shift 2
      ;;
    --timeout)
      timeout_seconds="${2:-}"
      shift 2
      ;;
    --skip-flash)
      skip_flash="true"
      shift
      ;;
    --skip-smoke)
      skip_smoke="true"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  if command -v python >/dev/null 2>&1; then
    PYTHON_BIN="python"
  else
    echo "No python interpreter found. Set PYTHON_BIN or install python3." >&2
    exit 2
  fi
fi

echo "[bridge-quickcheck] offline parser coverage"
"${SCRIPT_DIR}/test_bridge_offline.sh"

if [[ "${skip_flash}" != "true" ]]; then
  flash_args=()
  if [[ -n "${port}" ]]; then
    flash_args+=(--port "${port}")
  fi
  echo "[bridge-quickcheck] flash bridge firmware"
  "${SCRIPT_DIR}/flash_bridge.sh" "${flash_args[@]}"
fi

if [[ "${skip_smoke}" != "true" ]]; then
  smoke_args=(--timeout "${timeout_seconds}")
  if [[ -n "${port}" ]]; then
    smoke_args+=(--port "${port}")
  fi
  echo "[bridge-quickcheck] serial smoke check"
  cd "${REPO_ROOT}"
  "${PYTHON_BIN}" "${REPO_ROOT}/scripts/test_bridge_serial_smoke.py" "${smoke_args[@]}"
fi

echo "[bridge-quickcheck] done"

