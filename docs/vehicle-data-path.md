# Vehicle Data Path

## Flow
1. Bluetooth adapter queried by ESP32 bridge.
2. ESP32 translates adapter-specific responses into generic OBD records.
3. UART frame sent Pi-bound.
4. Pi transport layer ingests raw frame.
5. Adapter parser maps payload into structured telemetry.
6. Unified state updated and broadcast to displays.

## Design Constraints
- Avoid direct dependency on one adapter fingerprint.
- Keep raw frame capture for debugging and replay.
- Separate parser from transport for offline testability.

## Suggested Message Frame (UART)
```json
{"source":"vehicle","type":"obd_response","pid":"0C","field":"engine_rpm","value":1850,"unit":"rpm","raw":"41 0C 1C E8","ts":"2026-04-21T12:00:00Z"}
```

The Pi parser should also accept the normalized PID/value shape without `raw` or `field`, for example:

```json
{"source":"vehicle","type":"obd_response","pid":"0C","value":1850,"unit":"rpm","ts":"2026-04-21T12:00:00Z"}
```

## Failure Handling
- Timeout vehicle source independently from radio source.
- Mark stale data with `age_ms` in unified output.
- Record parser errors without crashing service loop.
