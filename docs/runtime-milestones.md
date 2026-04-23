# Skyline Runtime Milestones

Execution-ready milestones for Pi runtime bring-up, schema lock, OP25 integration, audio validation, and operator handoff.

## M1. UART/Transport Baseline

Objective:
- Establish reliable ESP32-to-Pi UART ingest and fixture-backed parser validation.

Entry criteria:
- Serial path is known (`/dev/serial0` or explicit CLI override).
- Runtime starts without requiring OP25/websocket dependencies.

Implementation checkpoints:
- Preserve raw UART frame logging before normalization.
- Validate parser output from checked-in fixtures.
- Keep adapter parsing in `src/adapters/` and orchestration in `src/services/`.

Exit checks:
- `python3 scripts/test_uart_bridge.py`
- `python3 -m src.main --help`

## M2. Display Contract Lock (`vehicle`, `radio`, `health`, `ts`)

Objective:
- Lock normalized payload fields for Pi-to-display consumers.

Entry criteria:
- UART parser updates vehicle state.

Implementation checkpoints:
- Emit top-level `ts`, `vehicle`, `radio`, and `health`.
- Preserve `payload.system` compatibility for older clients.
- Include source-health booleans for UART/Bluetooth/OP25.

Exit checks:
- `python3 scripts/test_display_contract.py`

## M3. OP25 Structured Event Integration

Objective:
- Normalize OP25 lines into structured radio events while keeping OP25 optional.

Entry criteria:
- M2 contract is passing.

Implementation checkpoints:
- Parse JSON, key/value, and freeform lines into canonical fields.
- Update radio state with `active/system/channel/talkgroup/source/headline/ts`.
- Degrade cleanly when OP25 command resolution fails.

Exit checks:
- `python3 scripts/test_op25_parser.py`
- `scripts/run_op25.sh --print-command`

## M4. Audio Endpoint Validation

Objective:
- Validate every implemented local ALSA output path with reproducible pass/fail output.

Entry criteria:
- Runtime package imports succeed on target Pi.

Implementation checkpoints:
- Enumerate all ALSA playback endpoints.
- Test selected devices (or all except `null` by default).
- Persist a structured validation report for operations.

Exit checks:
- `python3 scripts/test_audio_endpoints.py --list-only`
- `python3 scripts/test_audio_endpoints.py --all --report-json /tmp/skyline-audio-report.json`

## M5. Operator Runbook and Handoff

Objective:
- Provide a no-surprises startup and triage sequence for field operators.

Entry criteria:
- M1 through M4 checks are runnable.

Implementation checkpoints:
- Document startup order and health interpretation.
- Include known failure signatures (UART, OP25, audio) and next actions.
- Keep commands repo-local to avoid host drift.

Exit checks:
- Fresh operator can execute commands in order and identify degraded source status from payload output.

## Unified Gate Runner

Use one command to run M1-M5 checks and emit a consolidated JSON report:

```bash
scripts/milestone_gate.py --output /tmp/skyline-milestone-gate.json
```

Options:
- `--print-json` prints full report to stdout.
- `--require-op25` treats OP25 launch-resolution failures as hard M3 failures.
- `--strict-audio` treats lack of non-null ALSA endpoints as hard M4 failures.
