#!/usr/bin/env python3
import argparse
from pathlib import Path
import sys
import time

DEFAULT_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "uart" / "obdii_bridge_session.jsonl"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Replay a sample ESP32 UART bridge session")
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument("--interval", type=float, default=0.5)
    return parser.parse_args()


def iter_messages(path: Path) -> list[str]:
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]


def main() -> int:
    args = parse_args()
    for msg in iter_messages(args.fixture):
        print(msg, flush=True)
        time.sleep(max(args.interval, 0.0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
