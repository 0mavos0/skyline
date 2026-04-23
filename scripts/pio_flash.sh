#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: scripts/pio_flash.sh --target <bridge|display|hub> [options]

Options:
  --port <device>     Serial port (falls back to SKYLINE_ESP32_PORT)
  --env <name>        PlatformIO env override
  --monitor           Start serial monitor after successful upload
  --no-build          Skip compile and upload existing build artifacts
  --verbose           Verbose PlatformIO output
  -h, --help          Show this help
EOF
}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

target=""
port=""
env_name=""
monitor="false"
no_build="false"
verbose="false"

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
    --env)
      env_name="${2:-}"
      shift 2
      ;;
    --monitor)
      monitor="true"
      shift
      ;;
    --no-build)
      no_build="true"
      shift
      ;;
    --verbose)
      verbose="true"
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
    default_env="esp32_bridge"
    ;;
  display)
    project_dir="${REPO_ROOT}/firmware/esp3290t_display"
    default_env="esp3290t_display"
    ;;
  hub)
    project_dir="${REPO_ROOT}/firmware/esp90t_hub"
    default_env="esp90t_hub"
    ;;
  *)
    echo "Invalid target '${target}'. Expected: bridge, display, hub." >&2
    exit 2
    ;;
esac

if [[ -z "${env_name}" ]]; then
  env_name="${default_env}"
fi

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

run_args=(run -e "${env_name}" -t upload --upload-port "${port}")
if [[ "${no_build}" == "true" ]]; then
  run_args=(run -e "${env_name}" -t nobuild -t upload --upload-port "${port}")
fi
if [[ "${verbose}" == "true" ]]; then
  run_args+=(--verbose)
fi

echo "[pio_flash] target=${target} env=${env_name} port=${port}"
(
  cd "${project_dir}"
  pio "${run_args[@]}"
)

if [[ "${monitor}" == "true" ]]; then
  exec "${SCRIPT_DIR}/pio_monitor.sh" --target "${target}" --port "${port}"
fi

