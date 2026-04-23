"""UART transport bridge for inbound frames from ESP32."""

from __future__ import annotations

import logging
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class UARTBridge:
    """Thin UART reader that forwards line-delimited frames to callbacks."""

    def __init__(self, port: str, baudrate: int = 115200) -> None:
        self.port = port
        self.baudrate = baudrate
        self._serial = None

    def connect(self) -> None:
        try:
            import serial  # type: ignore
        except ImportError:
            logger.warning("pyserial not installed; UART transport disabled")
            return

        try:
            self._serial = serial.Serial(self.port, self.baudrate, timeout=1)
        except Exception:
            self._serial = None
            logger.exception("uart_connect_failed", extra={"port": self.port, "baudrate": self.baudrate})
            return

        logger.info("uart_connected", extra={"port": self.port, "baudrate": self.baudrate})

    @property
    def is_connected(self) -> bool:
        return self._serial is not None

    def read_once(self) -> Optional[str]:
        if not self._serial:
            return None
        raw = self._serial.readline()
        if not raw:
            return None
        frame = raw.decode("utf-8", errors="replace").strip()
        logger.debug("uart_frame", extra={"frame": frame})
        return frame

    def run_forever(self, on_frame: Callable[[str], None]) -> None:
        while True:
            frame = self.read_once()
            if frame:
                on_frame(frame)
