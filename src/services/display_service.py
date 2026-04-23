"""Display publish service for unified schema output."""

from __future__ import annotations

import logging

from src.state.unified_state import UnifiedState
from src.transport.websocket_server import WebSocketStateServer

logger = logging.getLogger(__name__)


class DisplayService:
    def __init__(self, unified_state: UnifiedState, ws_server: WebSocketStateServer) -> None:
        self.unified_state = unified_state
        self.ws_server = ws_server

    async def publish_state(self) -> None:
        message = self.unified_state.to_message("state_update")
        await self.ws_server.broadcast_json(message)
        logger.debug("display_broadcast", extra={"message_type": message.get("message_type")})

    async def publish_heartbeat(self) -> None:
        await self.ws_server.broadcast_json(self.unified_state.to_message("heartbeat"))
