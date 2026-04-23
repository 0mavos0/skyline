#!/usr/bin/env python3
"""Serial smoke test for live bridge telemetry frames."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from typing import Iterable

try:
    import serial
except ImportError:  # pragma: no cover - import guard for environments without pyserial
    serial = None


DEFAULT_REQUIREMENTS = {"adapter_status", "obd_activity"}
KNOWN_REQUIREMENTS = {
    "adapter_status",
    "bridge_heartbeat",
    "obd_request",
    "obd_response",
    "obd_activity",
}


def parse_requirements(raw: str) -> set[str]:
    tokens = {token.strip() for token in raw.split(",") if token.strip()}
    if not tokens:
        raise argparse.ArgumentTypeError("at least one required event token is needed")
    unknown = sorted(tokens - KNOWN_REQUIREMENTS)
    if unknown:
        raise argparse.ArgumentTypeError(
            f"unknown required token(s): {', '.join(unknown)}; valid: {', '.join(sorted(KNOWN_REQUIREMENTS))}"
        )
    return tokens


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Smoke test bridge serial JSON event flow")
    parser.add_argument("--port", default=os.getenv("SKYLINE_ESP32_PORT"), help="Serial device path")
    parser.add_argument("--baud", type=int, default=115200, help="Serial baud rate")
    parser.add_argument("--timeout", type=float, default=20.0, help="Capture timeout in seconds")
    parser.add_argument(
        "--require",
        type=parse_requirements,
        default=DEFAULT_REQUIREMENTS,
        help="Comma-separated requirements (adapter_status,obd_activity,obd_request,obd_response,bridge_heartbeat)",
    )
    parser.add_argument("--max-lines", type=int, default=300, help="Stop after this many non-empty lines")
    return parser.parse_args(argv)


def update_seen_tokens(event_type: str, seen: set[str]) -> None:
    seen.add(event_type)
    if event_type in {"obd_request", "obd_response"}:
        seen.add("obd_activity")


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.port:
        print("No serial port provided. Pass --port or set SKYLINE_ESP32_PORT.", file=sys.stderr)
        return 2

    if serial is None:
        print("Missing dependency: pyserial. Install it to run serial smoke tests.", file=sys.stderr)
        return 2

    required = set(args.require)
    seen_tokens: set[str] = set()
    seen_event_types: set[str] = set()
    lines_seen = 0
    json_frames = 0
    deadline = time.monotonic() + max(args.timeout, 1.0)

    print(
        f"[bridge-smoke] listening on {args.port} @ {args.baud} for up to {args.timeout:.1f}s "
        f"(require={','.join(sorted(required))})",
        flush=True,
    )

    try:
        with serial.Serial(args.port, baudrate=args.baud, timeout=0.2) as port:
            while time.monotonic() < deadline and lines_seen < max(args.max_lines, 1):
                raw = port.readline()
                if not raw:
                    continue

                line = raw.decode("utf-8", errors="replace").strip()
                if not line:
                    continue

                lines_seen += 1
                print(line)

                try:
                    payload = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if not isinstance(payload, dict):
                    continue

                event_type = payload.get("type")
                if not isinstance(event_type, str) or not event_type:
                    continue

                json_frames += 1
                seen_event_types.add(event_type)
                update_seen_tokens(event_type, seen_tokens)
                if required.issubset(seen_tokens):
                    print(
                        f"[bridge-smoke] PASS lines={lines_seen} json_frames={json_frames} "
                        f"seen={','.join(sorted(seen_event_types))}"
                    )
                    return 0
    except serial.SerialException as exc:
        print(f"[bridge-smoke] serial error: {exc}", file=sys.stderr)
        return 2

    missing = sorted(required - seen_tokens)
    seen_list = ",".join(sorted(seen_event_types)) if seen_event_types else "<none>"
    print(
        f"[bridge-smoke] FAIL missing={','.join(missing)} lines={lines_seen} "
        f"json_frames={json_frames} seen={seen_list}",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
