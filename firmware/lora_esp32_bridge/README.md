# LoRa ESP32 Bridge Firmware

## Role
Bridges Bluetooth vehicle adapter traffic to Raspberry Pi via UART (and optionally LoRa).

## Current Milestone
M1: vehicle bridge bring-up.

## Responsibilities
- Query adapter with configurable PID schedule.
- Normalize responses into line-delimited JSON for Pi ingestion.
- Handle reconnection/backoff when adapter drops.
- Render local OLED debug pages on Heltec V2-class boards during bench bring-up.

## Test Default
- Bluetooth target peer name defaults to `OBDII`.
- UART baud defaults to `115200`.
- Heartbeat interval defaults to `2000 ms`.
- Reconnect interval defaults to `5000 ms`.
- PID poll interval defaults to `1200 ms`.
- Response timeout defaults to `2500 ms`.
- PID schedule defaults to `010C`, `010D`, `0105`, `012F`.

## Exit Criteria
- Boot and adapter-status frames are visible on the Pi UART side.
- Real PID responses are normalized into Pi-consumable frames.
- Reconnect/backoff survives adapter drops without a full power cycle.
- A captured UART fixture exists for replay and parser regression coverage.

## UART Output Target
See `docs/message-schema.md` and `docs/vehicle-data-path.md` for envelope and payload expectations.

## OLED Debug Pages
- Page 1: bridge state, peer name, Bluetooth/init flags, last PID, pending age.
- Page 2: request/response/heartbeat/UART ages plus last unhandled adapter line.
- Page 3: UART baud, frames sent, decode errors, timeout count, unhandled count.
- Page 4: latest RPM, speed, coolant, and fuel values with stale age handling.

## Build Note
- The OLED path is compiled only when `heltec.h` is available; headless builds still emit the same UART JSON contract.
