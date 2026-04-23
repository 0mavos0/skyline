#!/usr/bin/env bash
set -euo pipefail

run_in_user_session() {
  if [[ -n "${SUDO_USER:-}" && "${SUDO_USER}" != "root" ]]; then
    local uid
    uid="$(id -u "${SUDO_USER}")"
    sudo -u "${SUDO_USER}" \
      env "XDG_RUNTIME_DIR=/run/user/${uid}" \
      "DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/${uid}/bus" \
      "$@"
    return
  fi

  "$@"
}

echo "=== SYSTEM ==="
uname -a
cat /etc/os-release
python3 --version

echo "=== OP25 ==="
command -v rx.py || true
command -v op25 || true
ls -ld /opt/op25 "${HOME}/op25" 2>/dev/null || true
systemctl list-unit-files 'op25*' --no-pager 2>/dev/null || true

echo "=== AUDIO STACK ==="
run_in_user_session pactl info 2>/dev/null | sed -n '1,40p' || true
run_in_user_session pactl list short sinks 2>/dev/null || true
run_in_user_session systemctl --user --no-pager --full status pipewire pipewire-pulse wireplumber 2>/dev/null || true
aplay -l || true
aplay -L | sed -n '1,120p' || true
run_in_user_session bluetoothctl devices 2>/dev/null || true
run_in_user_session bluetoothctl devices Connected 2>/dev/null || true

echo "=== SERIAL ==="
ls -l /dev/serial* /dev/ttyUSB* /dev/ttyACM* 2>/dev/null || true
