#!/usr/bin/env python3
"""List and test local ALSA playback endpoints."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.transport.audio_output import AudioOutput


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="List or test local ALSA playback endpoints")
    parser.add_argument("--device", action="append", default=[], help="ALSA device name to test")
    parser.add_argument("--all", action="store_true", help="Play a short test tone on each detected device")
    parser.add_argument("--include-null", action="store_true", help="Include the ALSA null sink when testing")
    parser.add_argument("--duration", type=float, default=1.5, help="Tone duration in seconds")
    parser.add_argument("--frequency", type=float, default=880.0, help="Tone frequency in Hz")
    parser.add_argument("--list-only", action="store_true", help="Only list available ALSA devices")
    parser.add_argument("--report-json", help="Write a structured pass/fail report to this path")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report: dict[str, object] = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "detected": [],
        "tested": [],
        "failures": 0,
    }
    devices = AudioOutput.list_devices()
    report["detected"] = [
        {"name": device.name, "description": device.description}
        for device in devices
    ]
    if not devices:
        _maybe_write_report(args.report_json, report)
        print("No ALSA playback devices found.")
        return 1

    print("Detected ALSA playback devices:")
    for device in devices:
        description = f" - {device.description}" if device.description else ""
        print(f"{device.name}{description}")

    if args.list_only or (not args.device and not args.all):
        _maybe_write_report(args.report_json, report)
        return 0

    requested = args.device or [device.name for device in devices if args.include_null or device.name != "null"]
    seen: set[str] = set()
    targets = [name for name in requested if not (name in seen or seen.add(name))]
    if not targets:
        print(
            "No test targets selected. Re-run with --include-null or pass one or more --device values.",
            file=sys.stderr,
        )
        report["tested"] = []
        report["failures"] = 1
        _maybe_write_report(args.report_json, report)
        return 1

    failures = 0
    tested: list[dict[str, object]] = []
    for target in targets:
        print(f"Testing {target}...")
        try:
            AudioOutput(target).play_test_tone(
                duration_seconds=args.duration,
                frequency_hz=args.frequency,
            )
            tested.append({"device": target, "ok": True})
        except Exception as exc:
            failures += 1
            tested.append({"device": target, "ok": False, "error": str(exc)})
            print(f"FAILED {target}: {exc}", file=sys.stderr)

    report["tested"] = tested
    report["failures"] = failures
    _maybe_write_report(args.report_json, report)
    return 1 if failures else 0


def _maybe_write_report(path: str | None, report: dict[str, object]) -> None:
    if not path:
        return
    Path(path).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
