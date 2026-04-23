"""Unified state + schema envelope builder."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from src.state.health_state import HealthState
from src.state.radio_state import RadioState
from src.state.vehicle_state import VehicleState


@dataclass
class UnifiedState:
    node_id: str = "pi5-main"
    schema_version: str = "1.1"
    vehicle: VehicleState = field(default_factory=VehicleState)
    radio: RadioState = field(default_factory=RadioState)
    health: HealthState = field(default_factory=HealthState)
    warnings: list[str] = field(default_factory=list)

    def to_message(self, message_type: str = "state_update") -> dict:
        now = datetime.now(timezone.utc)
        vehicle = self.vehicle.to_dict()
        radio = self.radio.to_dict()
        health = self.health.to_dict(warnings=self.warnings)
        return {
            "schema_version": self.schema_version,
            "message_type": message_type,
            "node_id": self.node_id,
            "timestamp": now.isoformat(),
            "ts": int(now.timestamp() * 1000),
            "vehicle": vehicle,
            "radio": radio,
            "health": health,
            # Backward-compatible envelope used by earlier display clients.
            "payload": {
                "vehicle": vehicle,
                "radio": radio,
                "system": {
                    "health": health["status"],
                    "warnings": list(self.warnings),
                    "bridge_uart": health["bridge_uart"],
                    "bt_adapter": health["bt_adapter"],
                    "op25": health["op25"],
                },
            },
        }
