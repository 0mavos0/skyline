"""Radio scanner state model."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class RadioState:
    active: bool = False
    system: Optional[str] = None
    channel: Optional[str] = None
    talkgroup: Optional[str] = None
    source: Optional[str] = None
    headline: Optional[str] = None
    frequency: Optional[float] = None
    source_id: Optional[str] = None
    event_type: Optional[str] = None
    ts: Optional[str] = None
    last_event: Optional[datetime] = None

    def apply_event(self, event: dict) -> None:
        self.event_type = event.get("event_type") or self.event_type
        self.talkgroup = event.get("talkgroup") or self.talkgroup
        self.system = event.get("system") or self.system
        self.channel = event.get("channel") or self.channel
        self.headline = event.get("headline") or self.headline
        source = event.get("source") or event.get("source_id")
        if source is not None:
            self.source = str(source)
            self.source_id = str(source)

        frequency = event.get("frequency")
        if frequency is not None:
            try:
                self.frequency = float(frequency)
            except (TypeError, ValueError):
                pass

        if self.channel is None and self.frequency is not None:
            self.channel = str(self.frequency)

        if self.headline is None:
            if self.talkgroup and self.channel:
                self.headline = f"{self.talkgroup} @ {self.channel}"
            elif self.talkgroup:
                self.headline = self.talkgroup

        self.ts = event.get("ts") or event.get("timestamp") or self.ts
        active_override = event.get("active")
        if isinstance(active_override, bool):
            self.active = active_override
        else:
            self.active = self.event_type in {"call_start", "channel_update", "emergency_flag", "talkgroup_update"}
        if self.event_type == "call_end":
            self.active = False
        self.last_event = datetime.now(timezone.utc)

    def age_ms(self) -> Optional[int]:
        if not self.last_event:
            return None
        return int((datetime.now(timezone.utc) - self.last_event).total_seconds() * 1000)

    def to_dict(self) -> dict:
        return {
            "active": self.active,
            "system": self.system,
            "channel": self.channel,
            "talkgroup": self.talkgroup,
            "source": self.source,
            "headline": self.headline,
            "frequency": self.frequency,
            "source_id": self.source_id,
            "event_type": self.event_type,
            "ts": self.ts,
            "last_event": self.last_event.isoformat() if self.last_event else None,
            "age_ms": self.age_ms(),
        }
