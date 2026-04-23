# Skyline Pi Runtime Runbook

This runbook is the operator path from startup to validated runtime health.

## 1. Baseline Checks

Run from repo root:

```bash
python3 -m src.main --help
python3 scripts/test_uart_bridge.py
python3 scripts/test_display_contract.py
python3 scripts/test_op25_parser.py
```

Expected:
- each command exits `0`
- fixture tests produce JSON summaries

Single-command gate alternative:

```bash
scripts/milestone_gate.py --output /tmp/skyline-milestone-gate.json
```

## 2. OP25 Launch Readiness (Optional Component)

```bash
scripts/run_op25.sh --print-command
```

Expected:
- prints resolved `rx.py` command when OP25 is available
- prints `op25_*` reason and exits non-zero if not available

If unavailable, Skyline should continue with `health.op25=false` and warning metadata.

## 3. Runtime Startup

```bash
python3 -m src.main --uart-port /dev/serial0
```

Expected log events:
- `runtime_started`
- `uart_connected` (or `uart_not_connected`)
- `op25_started` when OP25 is available

## 4. Audio Endpoint Validation

```bash
python3 scripts/test_audio_endpoints.py --list-only
python3 scripts/test_audio_endpoints.py --all --report-json /tmp/skyline-audio-report.json
```

Expected:
- list-only prints detected ALSA targets
- all-test writes structured pass/fail report JSON

## 5. Health Interpretation

Display payload fields:
- `health.bridge_uart`: Pi UART source is receiving/connected
- `health.bt_adapter`: vehicle adapter path is currently online
- `health.op25`: OP25 process/event source is active
- `health.status`: `ok` when `warnings` is empty, otherwise `degraded`

## 6. Common Failure Signatures

1. `uart_not_connected`
- Meaning: serial port open failed or pyserial unavailable.
- Action: verify device path, permissions, and `pyserial` install.

2. `op25_unavailable` or `op25_rx_not_installed`
- Meaning: OP25 config exists but `rx.py` cannot be resolved.
- Action: verify OP25 install and `op25_configs/op25.service` template pathing.

3. `op25_disabled_after_failures`
- Meaning: OP25 restarted quickly three times and auto-disabled.
- Action: inspect SDR/runtime environment (`rtl_test`, USB visibility, audio sink).

4. Audio script reports only `null`
- Meaning: ALSA sees no practical sink in current session.
- Action: verify logged-in user session audio state and attached output hardware.
