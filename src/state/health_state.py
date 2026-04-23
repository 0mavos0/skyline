"""Runtime source health model for display payloads."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class HealthState:
    bridge_uart: bool = False
    bt_adapter: bool = False
    op25: bool = False

    def to_dict(self, *, warnings: list[str]) -> dict:
        return {
            "status": "ok" if not warnings else "degraded",
            "warnings": list(warnings),
            "bridge_uart": self.bridge_uart,
            "bt_adapter": self.bt_adapter,
            "op25": self.op25,
        }
