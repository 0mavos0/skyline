# OP25 Integration

## Objective
Extract OP25 metadata and convert it into structured events consumable by Skyline services and displays.

## Expected Inputs
- Console stdout/stderr lines from the OP25 process, or
- JSON/event stream from an OP25 sidecar if available.

## Event Fields (minimum)
- `event_type` (`call_start`, `call_end`, `channel_update`, `talkgroup_update`, `emergency_flag`)
- `active` (boolean)
- `system`
- `channel` (string channel/frequency)
- `talkgroup`
- `source` / `source_id`
- `headline`
- `ts` (ISO8601)
- `raw`

## Integration Pattern
1. Scanner service captures OP25 output.
2. Adapter parser extracts structured fields.
3. Radio state updates active/last events.
4. Health state marks OP25 source availability.
5. Display service emits unified schema event.

## Repo-Managed Profile
- Keep `trunk.tsv`, talkgroup tags, and allow/deny lists in `op25_configs/`.
- Treat `op25_configs/op25.service` as the launch template instead of hardcoding one command inside Skyline.
- Skyline resolves `rx.py` at runtime; if OP25 is not installed, radio ingest stays disabled without crashing the node.
- Use `scripts/run_op25.sh --print-command` to verify the resolved command before running it on the Pi.

## TODOs
- Expand fixture-backed parsing tests with additional Pi-captured OP25 stdout/stderr samples.
- Add optional audio clip indexing for each call segment.
- Add speech-to-text and emergency-call summarization pipeline once audio archival exists.

## Current Fixtures
- `fixtures/op25/pi_capture_stdout.jsonl`
- `fixtures/op25/pi_capture_stderr.jsonl`
- `python3 scripts/test_op25_parser.py` validates both fixture streams.
