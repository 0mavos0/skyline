# Project Skyline Mobile Node

Modular scaffold for a Raspberry Pi 5-based mobile node that fuses vehicle telemetry, OP25 scanner metadata, and Wi-Fi display distribution.

## Repository Layout
- `docs/` architecture, hardware notes, data flow, and schema
- `src/transport/` UART + websocket + audio transport abstractions
- `src/adapters/` protocol parsers (vehicle and OP25)
- `src/state/` state models and unified schema envelope
- `src/services/` orchestration services for telemetry, scanner, and display publish
- `firmware/` per-device firmware notes and contracts

## Design Principles
- Separation of concerns:
  - Transport = movement of bytes/messages
  - Adapters = parsing/normalization
  - State = canonical in-memory representation
  - Services = orchestration/business flow
- Structured JSON logging for machine-readable diagnostics
- Adapter-agnostic vehicle integration (ELM327-compatible, not hard-coded)
- Unified display schema for all clients

## Quick Start (Scaffold)
1. Install Python 3.11+
2. Optional deps:
   - `pyserial` for UART
   - `websockets` for display server
3. Run:
   - `python -m src.main`

## Pi Runtime Notes
- Repo-managed OP25 inputs live under `op25_configs/`.
- `scripts/run_op25.sh --print-command` shows the resolved `rx.py` launch command from `op25_configs/op25.service`.
- `python -m src.main --uart-port /dev/serial0` auto-enables OP25 only when `rx.py` is actually installed.
- `python scripts/test_audio_endpoints.py --list-only` lists ALSA targets.
- `python scripts/test_audio_endpoints.py --device default:CARD=vc4hdmi0` plays a short tone on one endpoint.
- `python scripts/test_audio_endpoints.py --all --report-json /tmp/skyline-audio-report.json` captures endpoint pass/fail results.
- `python scripts/test_display_contract.py` validates the top-level `vehicle/radio/health/ts` contract.
- `python scripts/test_op25_parser.py` validates OP25 line normalization against fixture files under `fixtures/op25/`.
- `scripts/milestone_gate.py --output /tmp/skyline-milestone-gate.json` runs consolidated M1-M5 checks.
- `sudo ./init_shell.sh` probes system state, but now routes user-session audio checks through the original login user.

## ESP32 Flash + Test Helpers
- Generic flash helper:
  - `scripts/pio_flash.sh --target bridge --port /dev/ttyUSB0`
- Optional immediate monitor after upload:
  - `scripts/pio_flash.sh --target bridge --port /dev/ttyUSB0 --monitor`
- Standalone serial monitor:
  - `scripts/pio_monitor.sh --target bridge --port /dev/ttyUSB0`
- Target wrappers:
  - `scripts/flash_bridge.sh --port /dev/ttyUSB0`
  - `scripts/flash_display.sh --port /dev/ttyUSB0`
  - `scripts/flash_hub.sh --port /dev/ttyUSB0`
- Bridge offline parser test:
  - `scripts/test_bridge_offline.sh`
- Bridge live serial smoke test:
  - `scripts/test_bridge_serial_smoke.py --port /dev/ttyUSB0 --timeout 20`
- One-shot bridge verification flow:
  - `scripts/bridge_quickcheck.sh --port /dev/ttyUSB0`
- Serial port fallback:
  - If `--port` is omitted, scripts use `SKYLINE_ESP32_PORT`.

## ESP32 Milestones
- M1: bring up `firmware/lora_esp32_bridge/` until real UART bridge traffic updates Pi vehicle state.
- M2: bring up `firmware/esp3290t_display/` until it renders websocket snapshots and heartbeat updates.
- M3: validate the end-to-end bridge-to-Pi-to-display loop, including reconnect and stale-data behavior.
- M4: keep `firmware/esp90t_hub/` deferred until M1 through M3 are stable.
- Current TODO: capture a real ESP32 UART session and turn it into a replay fixture for parser/display-path tests.

See `docs/esp32-milestones.md` for milestone definitions and exit criteria.

## Runtime Milestones and Runbook
- `docs/runtime-milestones.md` defines Pi runtime milestones M1-M5 with entry/exit checks.
- `docs/runtime-runbook.md` is the operator startup + triage checklist for field validation.
