# Display Network

## Topology
- Pi runs websocket server for realtime state fan-out.
- ESP3290T and ESP90T-derived nodes connect over Wi-Fi.
- Clients receive unified JSON messages and render role-specific UI.

## Transport
- WebSocket for low-latency push.
- Optional HTTP endpoint for snapshot/state bootstrap.

## Client Roles
- **Renderer (ESP3290T):** visual output only.
- **Hub/Controller (ESP90T):** optional command uplink, profile switching, display orchestration.

## Reliability Notes
- Include heartbeat message every N seconds.
- Clients should reconnect with backoff.
- Server should send full snapshot on initial connect.
