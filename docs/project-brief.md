# Project Skyline Mobile Node — Brief

## Purpose
Project Skyline Mobile Node is a field-deployable telemetry and situational-awareness system centered on a Raspberry Pi 5. It combines:
- Vehicle telemetry from a Bluetooth OBD adapter via LoRa/ESP32 bridge
- Public safety scanner metadata (OP25)
- Real-time display distribution to Wi-Fi ESP32 display clients

## Core Goals
1. Keep transport, parsing, and display/UI concerns modular.
2. Normalize incoming data into a unified state model.
3. Emit a single JSON schema for all display clients.
4. Support hardware swaps (adapter model, display node variants) with minimal code changes.

## Node Roles
- **Raspberry Pi 5**: compute node, orchestration, OP25 integration, websocket display server.
- **LoRa ESP32 bridge**: intermediary between Bluetooth vehicle adapter and Pi over UART.
- **ESP3290T**: display renderer client.
- **ESP90T**: display hub/controller candidate.

## Near-Term Milestones
- UART transport and decoder pipelines
- OP25 metadata parser into structured events
- Unified state fusion + websocket broadcast
- Basic display clients consuming schema v1

## Forward-Looking TODOs
- Add speech-to-text pipeline for radio snippets.
- Add emergency-call summarization (entity extraction + concise incident timeline).
