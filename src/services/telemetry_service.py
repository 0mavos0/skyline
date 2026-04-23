"""Vehicle telemetry ingestion service."""

from __future__ import annotations

import logging

from src.adapters.elm327 import OBDAdapterParser
from src.state.unified_state import UnifiedState

logger = logging.getLogger(__name__)


class TelemetryService:
    def __init__(self, unified_state: UnifiedState) -> None:
        self.unified_state = unified_state
        self.parser = OBDAdapterParser()

    def handle_frame(self, frame: str) -> None:
        parsed = self.parser.parse_frame(frame)
        if not parsed:
            return

        self.unified_state.health.bridge_uart = True
        event_type = parsed.get("type")
        if event_type == "obd_response":
            field = parsed.get("field")
            value = parsed.get("value")
            if field and hasattr(self.unified_state.vehicle, field):
                setattr(self.unified_state.vehicle, field, value)
            self.unified_state.vehicle.touch()
            self.unified_state.health.bt_adapter = True
            logger.info("vehicle_update", extra={"field": field, "value": value})
            return

        if event_type in {"adapter_status", "bridge_heartbeat"}:
            status = parsed.get("adapter_status")
            if status:
                self.unified_state.vehicle.adapter_status = status
                if status in {"online", "connected", "ok"}:
                    self.unified_state.health.bt_adapter = True
                elif status in {"offline", "disconnected", "error"}:
                    self.unified_state.health.bt_adapter = False
                logger.info("vehicle_adapter_status", extra={"status": status, "event_type": event_type})
