"""OP25 scanner integration service."""

from __future__ import annotations

import logging
from typing import Optional

from src.adapters.op25_events import OP25EventParser
from src.state.unified_state import UnifiedState

logger = logging.getLogger(__name__)


class ScannerService:
    def __init__(self, unified_state: UnifiedState) -> None:
        self.unified_state = unified_state
        self.parser = OP25EventParser()

    def handle_line(self, line: str) -> Optional[dict]:
        event = self.parser.parse_line(line)
        if not event:
            return None
        self.unified_state.health.op25 = True
        self.unified_state.radio.apply_event(event)
        logger.info("radio_update", extra={"event_type": event.get("event_type")})
        return event
