"""Vehicle telemetry state model."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class VehicleState:
    speed_kph: Optional[float] = None
    engine_rpm: Optional[float] = None
    coolant_temp_c: Optional[float] = None
    fuel_level_pct: Optional[float] = None
    adapter_status: str = "unknown"
    last_update: Optional[datetime] = None

    def touch(self) -> None:
        self.last_update = datetime.now(timezone.utc)
        self.adapter_status = "online"

    def age_ms(self) -> Optional[int]:
        if not self.last_update:
            return None
        return int((datetime.now(timezone.utc) - self.last_update).total_seconds() * 1000)

    def to_dict(self) -> dict:
        return {
            "speed_kph": self.speed_kph,
            "engine_rpm": self.engine_rpm,
            "coolant_temp_c": self.coolant_temp_c,
            "fuel_level_pct": self.fuel_level_pct,
            "adapter_status": self.adapter_status,
            "last_update": self.last_update.isoformat() if self.last_update else None,
            "age_ms": self.age_ms(),
        }
