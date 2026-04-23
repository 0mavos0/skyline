"""Project Skyline Mobile Node entrypoint."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
from typing import Sequence

from src.services.display_service import DisplayService
from src.services.op25_runtime import resolve_op25_launch
from src.services.scanner_service import ScannerService
from src.services.telemetry_service import TelemetryService
from src.state.unified_state import UnifiedState
from src.transport.uart_bridge import UARTBridge
from src.transport.websocket_server import WebSocketStateServer

logger = logging.getLogger(__name__)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "time": self.formatTime(record, self.datefmt),
        }
        for key, value in record.__dict__.items():
            if key not in {
                "args",
                "asctime",
                "created",
                "exc_info",
                "exc_text",
                "filename",
                "funcName",
                "levelname",
                "levelno",
                "lineno",
                "module",
                "msecs",
                "message",
                "msg",
                "name",
                "pathname",
                "process",
                "processName",
                "relativeCreated",
                "stack_info",
                "thread",
                "threadName",
            }:
                payload[key] = value
        return json.dumps(payload)


def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    level_name = os.getenv("SKYLINE_LOG_LEVEL", "INFO").upper()
    root.setLevel(getattr(logging, level_name, logging.INFO))


def _env_int(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    try:
        return int(raw_value)
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    try:
        return float(raw_value)
    except ValueError:
        return default


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Skyline mobile node runtime")
    parser.add_argument("--ws-host", default=os.getenv("SKYLINE_WS_HOST", "0.0.0.0"))
    parser.add_argument("--ws-port", type=int, default=_env_int("SKYLINE_WS_PORT", 8765))
    parser.add_argument("--broadcast-hz", type=float, default=_env_float("SKYLINE_BROADCAST_HZ", 2.0))
    parser.add_argument(
        "--heartbeat-seconds",
        type=float,
        default=_env_float("SKYLINE_HEARTBEAT_SECONDS", 5.0),
    )
    parser.add_argument("--uart-port", default=os.getenv("SKYLINE_UART_PORT"))
    parser.add_argument("--uart-baudrate", type=int, default=_env_int("SKYLINE_UART_BAUDRATE", 115200))
    parser.add_argument(
        "--uart-idle-sleep",
        type=float,
        default=_env_float("SKYLINE_UART_IDLE_SLEEP", 0.05),
    )
    parser.add_argument("--op25-cmd", default=os.getenv("SKYLINE_OP25_CMD"))
    parser.add_argument(
        "--op25-config-dir",
        default=os.getenv("SKYLINE_OP25_CONFIG_DIR", "op25_configs"),
    )
    parser.add_argument(
        "--op25-http-endpoint",
        default=os.getenv("SKYLINE_OP25_HTTP_ENDPOINT"),
    )
    parser.add_argument(
        "--op25-audio-device",
        default=os.getenv("SKYLINE_OP25_AUDIO_DEVICE"),
    )
    parser.add_argument(
        "--op25-restart-seconds",
        type=float,
        default=_env_float("SKYLINE_OP25_RESTART_SECONDS", 2.0),
    )
    return parser.parse_args(argv)


def add_warning_once(unified_state: UnifiedState, warning: str) -> None:
    if warning not in unified_state.warnings:
        unified_state.warnings.append(warning)


async def state_publish_loop(display_service: DisplayService, broadcast_hz: float) -> None:
    interval = 1.0 / max(broadcast_hz, 0.1)
    while True:
        await display_service.publish_state()
        await asyncio.sleep(interval)


async def heartbeat_loop(display_service: DisplayService, heartbeat_seconds: float) -> None:
    interval = max(heartbeat_seconds, 0.5)
    while True:
        await display_service.publish_heartbeat()
        await asyncio.sleep(interval)


async def uart_ingest_loop(
    bridge: UARTBridge,
    telemetry_service: TelemetryService,
    unified_state: UnifiedState,
    idle_sleep_seconds: float,
) -> None:
    await asyncio.to_thread(bridge.connect)
    if not bridge.is_connected:
        unified_state.health.bridge_uart = False
        add_warning_once(unified_state, "uart_not_connected")
        logger.warning("uart_not_connected", extra={"port": bridge.port, "baudrate": bridge.baudrate})
    else:
        unified_state.health.bridge_uart = True

    idle_sleep_seconds = max(idle_sleep_seconds, 0.01)
    while True:
        frame = await asyncio.to_thread(bridge.read_once)
        if frame:
            logger.debug("uart_frame_raw", extra={"frame": frame})
            telemetry_service.handle_frame(frame)
            continue
        await asyncio.sleep(idle_sleep_seconds)


async def _consume_op25_stream(
    stream: asyncio.StreamReader | None,
    stream_name: str,
    scanner_service: ScannerService,
) -> None:
    if stream is None:
        return

    while True:
        raw = await stream.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").strip()
        if not line:
            continue

        event = scanner_service.handle_line(line)
        if event is not None:
            logger.debug(
                "op25_line_parsed",
                extra={"stream": stream_name, "event_type": event.get("event_type")},
            )
            continue

        if stream_name == "stdout":
            logger.debug("op25_line_raw", extra={"stream": stream_name, "line": line})
        else:
            logger.warning("op25_stderr", extra={"stream": stream_name, "line": line})


async def op25_ingest_loop(
    scanner_service: ScannerService,
    unified_state: UnifiedState,
    command: str,
    working_dir: str | None,
    restart_seconds: float,
) -> None:
    restart_seconds = max(restart_seconds, 0.5)
    quick_failures = 0
    unified_state.health.op25 = False
    while True:
        start_time = asyncio.get_running_loop().time()
        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=working_dir,
            )
        except Exception:
            unified_state.health.op25 = False
            logger.exception("op25_start_failed", extra={"command": command, "working_dir": working_dir})
            await asyncio.sleep(restart_seconds)
            continue

        unified_state.health.op25 = True
        logger.info("op25_started", extra={"command": command, "pid": process.pid, "working_dir": working_dir})
        try:
            await asyncio.gather(
                _consume_op25_stream(process.stdout, "stdout", scanner_service),
                _consume_op25_stream(process.stderr, "stderr", scanner_service),
            )
            return_code = await process.wait()
            logger.warning("op25_exited", extra={"return_code": return_code})
        except asyncio.CancelledError:
            logger.info("op25_stopping", extra={"pid": process.pid})
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=5)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
            raise

        unified_state.health.op25 = False
        if asyncio.get_running_loop().time() - start_time < 5:
            quick_failures += 1
        else:
            quick_failures = 0

        if quick_failures >= 3:
            add_warning_once(unified_state, "op25_disabled_after_failures")
            logger.error(
                "op25_disabled_after_failures",
                extra={"failures": quick_failures, "working_dir": working_dir},
            )
            return

        await asyncio.sleep(restart_seconds)


async def run_runtime(args: argparse.Namespace) -> None:
    unified_state = UnifiedState()
    ws_server = WebSocketStateServer(host=args.ws_host, port=args.ws_port)
    display_service = DisplayService(unified_state, ws_server)
    telemetry_service = TelemetryService(unified_state)
    scanner_service = ScannerService(unified_state)
    op25_launch, op25_reason = resolve_op25_launch(
        args.op25_cmd,
        config_dir=args.op25_config_dir,
        http_endpoint=args.op25_http_endpoint,
        audio_device=args.op25_audio_device,
    )

    tasks: list[asyncio.Task] = [
        asyncio.create_task(ws_server.start(), name="ws_server"),
        asyncio.create_task(state_publish_loop(display_service, args.broadcast_hz), name="state_publish"),
        asyncio.create_task(heartbeat_loop(display_service, args.heartbeat_seconds), name="heartbeat"),
    ]

    if args.uart_port:
        bridge = UARTBridge(port=args.uart_port, baudrate=args.uart_baudrate)
        tasks.append(
            asyncio.create_task(
                uart_ingest_loop(bridge, telemetry_service, unified_state, args.uart_idle_sleep),
                name="uart_ingest",
            )
        )
    else:
        add_warning_once(unified_state, "uart_disabled_no_port")
        logger.warning("uart_disabled_no_port")

    if op25_launch:
        tasks.append(
            asyncio.create_task(
                op25_ingest_loop(
                    scanner_service,
                    unified_state,
                    op25_launch.command,
                    str(op25_launch.working_dir) if op25_launch.working_dir else None,
                    args.op25_restart_seconds,
                ),
                name="op25_ingest",
            )
        )
    else:
        unified_state.health.op25 = False
        add_warning_once(unified_state, op25_reason or "op25_unavailable")
        logger.warning("op25_unavailable", extra={"reason": op25_reason})

    logger.info(
        "runtime_started",
        extra={
            "ws_host": args.ws_host,
            "ws_port": args.ws_port,
            "broadcast_hz": args.broadcast_hz,
            "heartbeat_seconds": args.heartbeat_seconds,
            "uart_enabled": bool(args.uart_port),
            "op25_enabled": bool(op25_launch),
            "op25_source": op25_launch.source if op25_launch else None,
            "op25_config_dir": str(op25_launch.config_dir) if op25_launch else os.path.abspath(args.op25_config_dir),
        },
    )

    try:
        await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def main(argv: Sequence[str] | None = None) -> None:
    configure_logging()
    args = parse_args(argv)
    await run_runtime(args)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
