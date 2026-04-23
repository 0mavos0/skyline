"""WebSocket transport for display clients."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Set

logger = logging.getLogger(__name__)


class WebSocketStateServer:
    def __init__(self, host: str = "0.0.0.0", port: int = 8765) -> None:
        self.host = host
        self.port = port
        self.clients: Set[object] = set()

    async def _handler(self, websocket) -> None:  # websocket type from websockets lib
        self.clients.add(websocket)
        logger.info("ws_client_connected", extra={"client_count": len(self.clients)})
        try:
            async for _ in websocket:
                pass
        finally:
            self.clients.discard(websocket)
            logger.info("ws_client_disconnected", extra={"client_count": len(self.clients)})

    async def broadcast_json(self, payload: dict) -> None:
        if not self.clients:
            return
        message = json.dumps(payload)
        await asyncio.gather(*(client.send(message) for client in self.clients), return_exceptions=True)

    async def start(self) -> None:
        try:
            import websockets  # type: ignore
        except ImportError:
            logger.warning("websockets package not installed; server not started")
            return

        async with websockets.serve(self._handler, self.host, self.port):
            logger.info("ws_server_started", extra={"host": self.host, "port": self.port})
            await asyncio.Future()
