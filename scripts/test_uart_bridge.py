#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.services.telemetry_service import TelemetryService
from src.state.unified_state import UnifiedState

FIXTURE_PATHS = [
    ROOT_DIR / "fixtures" / "uart" / "obdii_bridge_session.jsonl",
    ROOT_DIR / "fixtures" / "uart" / "obdii_bridge_session_pid_values.jsonl",
]


def iter_fixture_lines(path: Path) -> list[str]:
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]


def assert_vehicle(vehicle: dict) -> None:
    assert vehicle["adapter_status"] == "online", vehicle
    assert vehicle["engine_rpm"] == 1726.0, vehicle
    assert vehicle["speed_kph"] == 40.0, vehicle
    assert vehicle["coolant_temp_c"] == 42.0, vehicle
    assert round(vehicle["fuel_level_pct"] or 0.0, 1) == 20.0, vehicle


def run_fixture(path: Path) -> dict:
    unified_state = UnifiedState()
    telemetry_service = TelemetryService(unified_state)

    for line in iter_fixture_lines(path):
        telemetry_service.handle_frame(line)

    vehicle = unified_state.vehicle.to_dict()
    assert_vehicle(vehicle)
    return {"fixture": str(path), "vehicle": vehicle}


def main() -> int:
    results = [run_fixture(path) for path in FIXTURE_PATHS]
    print(json.dumps({"fixtures": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
