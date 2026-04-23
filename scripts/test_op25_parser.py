#!/usr/bin/env python3
"""Fixture-style checks for OP25 event parsing."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.adapters.op25_events import OP25EventParser


FIXTURE_PATHS = [
    ROOT_DIR / "fixtures" / "op25" / "pi_capture_stdout.jsonl",
    ROOT_DIR / "fixtures" / "op25" / "pi_capture_stderr.jsonl",
]


def iter_fixture_rows(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        row = json.loads(line)
        assert isinstance(row, dict), {"fixture": str(path), "line_no": line_no, "error": "row_not_object"}
        assert isinstance(row.get("line"), str), {"fixture": str(path), "line_no": line_no, "error": "line_missing"}
        row["_fixture"] = str(path)
        row["_line_no"] = line_no
        rows.append(row)
    return rows


def load_fixture_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for path in FIXTURE_PATHS:
        assert path.exists(), {"fixture": str(path), "error": "fixture_missing"}
        cases.extend(iter_fixture_rows(path))
    return cases


def main() -> int:
    parser = OP25EventParser()
    results: list[dict] = []
    cases = load_fixture_cases()
    for case in cases:
        line = case["line"]
        expected = case.get("expect", {})
        should_parse = case.get("should_parse", bool(expected))
        event = parser.parse_line(line)
        if not should_parse:
            assert event is None, {
                "fixture": case["_fixture"],
                "line_no": case["_line_no"],
                "line": line,
                "error": "expected_none",
                "actual": event,
            }
            results.append(
                {
                    "fixture": case["_fixture"],
                    "line_no": case["_line_no"],
                    "line": line,
                    "parsed": False,
                }
            )
            continue

        assert event is not None, {
            "fixture": case["_fixture"],
            "line_no": case["_line_no"],
            "line": line,
            "error": "expected_event",
        }
        for key, expected_value in expected.items():
            assert event.get(key) == expected_value, {
                "fixture": case["_fixture"],
                "line_no": case["_line_no"],
                "line": line,
                "key": key,
                "expected": expected_value,
                "actual": event.get(key),
            }
        for required_key in ("event_type", "active", "headline", "ts", "raw"):
            assert required_key in event, {
                "fixture": case["_fixture"],
                "line_no": case["_line_no"],
                "line": line,
                "missing": required_key,
            }
        results.append(
            {
                "fixture": case["_fixture"],
                "line_no": case["_line_no"],
                "stream": case.get("stream"),
                "line": line,
                "parsed": True,
                "event": event,
            }
        )

    print(json.dumps({"fixture_cases": len(cases), "cases": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
