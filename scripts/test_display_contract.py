#!/usr/bin/env python3
"""Validate the normalized display contract emitted by UnifiedState."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.services.scanner_service import ScannerService
from src.services.telemetry_service import TelemetryService
from src.state.unified_state import UnifiedState


def run_contract_check() -> dict:
    unified_state = UnifiedState()
    telemetry = TelemetryService(unified_state)
    scanner = ScannerService(unified_state)

    telemetry.handle_frame('{"source":"vehicle","type":"adapter_status","adapter_status":"online"}')
    telemetry.handle_frame('{"source":"vehicle","type":"obd_response","pid":"0D","field":"speed_kph","value":54.0}')
    scanner.handle_line("CALL START tg=2201 freq=853.1125 src=4512 sys=County-P25")

    message = unified_state.to_message("state_update")

    assert "ts" in message, message
    assert "vehicle" in message and isinstance(message["vehicle"], dict), message
    assert "radio" in message and isinstance(message["radio"], dict), message
    assert "health" in message and isinstance(message["health"], dict), message

    health = message["health"]
    for key in ("status", "warnings", "bridge_uart", "bt_adapter", "op25"):
        assert key in health, message

    # Preserve backward compatibility with older clients consuming payload.system.
    payload = message.get("payload")
    assert isinstance(payload, dict), message
    assert "vehicle" in payload and "radio" in payload and "system" in payload, message
    assert payload["system"]["health"] in {"ok", "degraded"}, message

    return {
        "schema_version": message["schema_version"],
        "message_type": message["message_type"],
        "top_level_keys": sorted(k for k in message.keys() if k in {"ts", "vehicle", "radio", "health"}),
        "health": health,
        "radio_headline": message["radio"].get("headline"),
    }


def main() -> int:
    result = run_contract_check()
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
