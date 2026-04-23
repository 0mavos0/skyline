# ESP3290T Display Firmware

## Role
Renderer client for Skyline unified display messages.

## Current Milestone
M2: display client bring-up.

## Responsibilities
- Connect to Pi websocket endpoint.
- Parse unified JSON schema v1.
- Render vehicle/radio/system status with graceful handling of missing fields.

## Exit Criteria
- Wi-Fi join succeeds without manual intervention after power-up.
- WebSocket snapshot and heartbeat messages are both rendered.
- Vehicle and radio sections tolerate missing or stale fields.
- Reconnect/backoff works after Pi restarts or temporary Wi-Fi loss.

## Notes
- Keep rendering logic decoupled from transport/reconnect handling.
- Do not push raw OBD parsing into the display client.
