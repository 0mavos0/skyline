#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: scripts/pio_monitor.sh --target <bridge|display|hub> [options]

Options:
  --port <device>     Serial port (falls back to SKYLINE_ESP32_PORT)
  --baud <rate>       Serial baud rate (default: 115200)
  --raw               Disable monitor filters and print raw stream
  -h, --help          Show this help
EOF
}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

target=""
port=""
baud="115200"
raw="false"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      target="${2:-}"
      shift 2
      ;;
    --port)
      port="${2:-}"
      shift 2
      ;;
    --baud)
      baud="${2:-}"
      shift 2
      ;;
    --raw)
      raw="true"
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

if [[ -z "${target}" ]]; then
  echo "Missing required option: --target" >&2
  usage >&2
  exit 2
fi

case "${target}" in
  bridge)
    project_dir="${REPO_ROOT}/firmware/lora_esp32_bridge"
    ;;
  display)
    project_dir="${REPO_ROOT}/firmware/esp3290t_display"
    ;;
  hub)
    project_dir="${REPO_ROOT}/firmware/esp90t_hub"
    ;;
  *)
    echo "Invalid target '${target}'. Expected: bridge, display, hub." >&2
    exit 2
    ;;
esac

if [[ -z "${port}" ]]; then
  port="${SKYLINE_ESP32_PORT:-}"
fi

if [[ -z "${port}" ]]; then
  cat >&2 <<'EOF'
No serial port provided.
Pass --port <device> or set SKYLINE_ESP32_PORT.
EOF
  exit 2
fi

export PLATFORMIO_CORE_DIR="${PLATFORMIO_CORE_DIR:-${REPO_ROOT}/.platformio}"

monitor_args=(device monitor --port "${port}" --baud "${baud}")
if [[ "${raw}" != "true" ]]; then
  monitor_args+=(--filter time)
fi

echo "[pio_monitor] target=${target} port=${port} baud=${baud}"
(
  cd "${project_dir}"
  pio "${monitor_args[@]}"
)

