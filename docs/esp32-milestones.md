# ESP32 Milestones

The near-term project priority is the ESP32 path, not more Pi-side feature work.
Use these milestones to decide what to build next and what to defer.

## Priority Order

### M1. Vehicle Bridge Bring-Up
Owner: `firmware/lora_esp32_bridge/` plus Pi UART ingest.

Done when:
- the ESP32 bridge boots, connects to the adapter, and emits repeatable UART frames
- the Pi ingests live bridge traffic over UART without crashing or wedging
- vehicle fields in the unified state update from real bridge data
- one captured UART fixture is checked into the repo for replay/debug coverage

Notes:
- prefer normalized JSON over raw adapter-specific parsing on the displays
- keep raw UART lines logged on the Pi for replay and diagnosis

### M2. Display Client Bring-Up
Owner: `firmware/esp3290t_display/`.

Done when:
- the display joins Wi-Fi and connects to the Pi websocket server
- the client renders the initial full snapshot and later heartbeat/state updates
- missing vehicle or radio fields degrade gracefully instead of breaking the UI
- reconnect logic recovers from Pi restarts and Wi-Fi drops

### M3. End-to-End Demo
Owner: bridge + Pi runtime + ESP3290T together.

Done when:
- a real or replayed UART vehicle update reaches the Pi and appears on the display
- stale-data behavior is visible and correct after the bridge stops sending
- the demo survives at least one disconnect/reconnect cycle without manual resets

### M4. Hub / Controller
Owner: `firmware/esp90t_hub/`.

Do not start this until M1 through M3 are stable.

Done when:
- the hub can cache the latest display snapshot for late joiners
- the hub can send a small command envelope for mode/profile changes
- renderer and hub roles stay aligned with the unified schema and transport contract

## Current TODO
- Capture the first real ESP32 bridge UART session and add it as a replay fixture for parser and display-path tests.
