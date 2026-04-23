# Hardware Notes

## Raspberry Pi 5
- Runs Linux userland services.
- Hosts OP25 and Skyline Python services.
- UART connected to LoRa ESP32 bridge.
- Wi-Fi AP/client mode for display nodes.

## Vehicle Adapter Path
- Bluetooth adapter expected to be **ELM327-compatible**, but implementation must remain adapter-agnostic.
- Bridge firmware should abstract AT/OBD quirks and expose clean line-delimited frames to Pi.

## ESP32 LoRa Bridge
- Responsibilities:
  - Pair/query vehicle Bluetooth adapter.
  - Optional LoRa transport side-channel.
  - Forward normalized records over UART to Pi.

## ESP3290T Display Node
- Renderer-focused endpoint.
- Subscribes to Pi websocket feed.
- Displays vehicle + radio + system status.

## ESP90T Hub/Controller
- Candidate control plane node.
- Potential responsibilities: display routing, user input, mode switching.

## Serial/UART Assumptions
- Text or JSON line framing with newline terminator.
- Configurable baud, default 115200.
- CRC/sequence optional; add if framing errors appear in field tests.
