# Unified Display Message Schema (v1.1)

All display output uses a single envelope schema.

## Envelope
```json
{
  "schema_version": "1.1",
  "message_type": "state_update",
  "node_id": "pi5-main",
  "ts": 1776763200123,
  "timestamp": "2026-04-21T12:00:00Z",
  "vehicle": {},
  "radio": {},
  "health": {},
  "payload": {
    "vehicle": {},
    "radio": {},
    "system": {}
  }
}
```

## `vehicle`
```json
{
  "speed_kph": 58.1,
  "engine_rpm": 1850,
  "coolant_temp_c": 87,
  "fuel_level_pct": 43,
  "adapter_status": "online",
  "last_update": "2026-04-21T12:00:00Z",
  "age_ms": 220
}
```

## `radio`
```json
{
  "active": true,
  "system": "county-p25",
  "channel": "853.1125",
  "talkgroup": "Fire Dispatch",
  "source": "12345",
  "headline": "Fire Dispatch @ 853.1125",
  "frequency": 853.1125,
  "source_id": "12345",
  "event_type": "call_start",
  "ts": "2026-04-21T12:00:00Z",
  "last_event": "2026-04-21T12:00:00Z",
  "age_ms": 510
}
```

## `health`
```json
{
  "status": "ok",
  "warnings": [],
  "bridge_uart": true,
  "bt_adapter": true,
  "op25": true
}
```

## `payload.system` (compatibility)
```json
{
  "health": "ok",
  "warnings": [],
  "bridge_uart": true,
  "bt_adapter": true,
  "op25": true
}
```

## Notes
- Preferred consumer contract is top-level `vehicle`, `radio`, `health`, and `ts`.
- `payload` is kept for backward compatibility with earlier display clients.
- Unknown fields may be added by producers; clients should ignore unrecognized keys.
- `message_type` values: `state_update`, `heartbeat`, `alert`.
