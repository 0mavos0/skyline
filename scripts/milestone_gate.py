#!/usr/bin/env python3
"""Run Skyline runtime milestone gates (M1-M5) and emit a consolidated report."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import time
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = Path("/tmp/skyline-milestone-gate.json")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Skyline runtime milestone gate checks")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Path to write the JSON report")
    parser.add_argument("--timeout-seconds", type=float, default=60.0, help="Per-check timeout in seconds")
    parser.add_argument("--require-op25", action="store_true", help="Fail M3 when OP25 launch cannot be resolved")
    parser.add_argument(
        "--strict-audio",
        action="store_true",
        help="Fail M4 when no non-null ALSA endpoints are available",
    )
    parser.add_argument("--print-json", action="store_true", help="Print full report JSON to stdout")
    return parser.parse_args()


def resolve_python_bin() -> str:
    for candidate in ("python3", "python"):
        resolved = shutil.which(candidate)
        if resolved:
            return resolved
    raise RuntimeError("python interpreter not found")


def _tail_text(value: str, max_lines: int = 80, max_chars: int = 12000) -> str:
    text = value[-max_chars:]
    lines = text.splitlines()
    if len(lines) > max_lines:
        lines = lines[-max_lines:]
    return "\n".join(lines)


def run_check(
    name: str,
    command: list[str],
    *,
    timeout_seconds: float,
) -> dict[str, Any]:
    start = time.monotonic()
    timed_out = False
    try:
        result = subprocess.run(
            command,
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
            timeout=max(timeout_seconds, 1.0),
            env=os.environ.copy(),
        )
        return_code = result.returncode
        stdout = result.stdout
        stderr = result.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        return_code = 124
        stdout = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        stderr = (exc.stderr or "") if isinstance(exc.stderr, str) else ""

    duration_ms = int((time.monotonic() - start) * 1000)
    return {
        "name": name,
        "command": shlex.join(command),
        "return_code": return_code,
        "ok": return_code == 0,
        "timed_out": timed_out,
        "duration_ms": duration_ms,
        "stdout_tail": _tail_text(stdout),
        "stderr_tail": _tail_text(stderr),
    }


def parse_list_only_devices(stdout_tail: str) -> list[str]:
    devices: list[str] = []
    for raw in stdout_tail.splitlines():
        line = raw.strip()
        if not line or line.startswith("Detected ALSA playback devices"):
            continue
        name = line.split(" - ", 1)[0].strip()
        if name:
            devices.append(name)
    return devices


def milestone_status_from_checks(checks: list[dict[str, Any]]) -> str:
    return "pass" if all(check["ok"] for check in checks) else "fail"


def build_report(args: argparse.Namespace) -> dict[str, Any]:
    python_bin = resolve_python_bin()
    output_path = Path(args.output).expanduser().resolve()
    audio_report_path = output_path.with_suffix(".audio.json")

    m1_checks = [
        run_check("runtime_cli_help", [python_bin, "-m", "src.main", "--help"], timeout_seconds=args.timeout_seconds),
        run_check("uart_fixture_parser", [python_bin, "scripts/test_uart_bridge.py"], timeout_seconds=args.timeout_seconds),
    ]
    m1 = {
        "id": "M1",
        "title": "UART/Transport Baseline",
        "status": milestone_status_from_checks(m1_checks),
        "checks": m1_checks,
        "notes": [],
    }

    m2_checks = [
        run_check("display_contract", [python_bin, "scripts/test_display_contract.py"], timeout_seconds=args.timeout_seconds),
    ]
    m2 = {
        "id": "M2",
        "title": "Display Contract Lock",
        "status": milestone_status_from_checks(m2_checks),
        "checks": m2_checks,
        "notes": [],
    }

    m3_checks = [
        run_check("op25_parser_fixtures", [python_bin, "scripts/test_op25_parser.py"], timeout_seconds=args.timeout_seconds),
        run_check("op25_launch_resolution", ["scripts/run_op25.sh", "--print-command"], timeout_seconds=args.timeout_seconds),
    ]
    m3_notes: list[str] = []
    m3_status = "pass"
    parser_ok = m3_checks[0]["ok"]
    launch_ok = m3_checks[1]["ok"]
    if not parser_ok:
        m3_status = "fail"
    elif not launch_ok and args.require_op25:
        m3_status = "fail"
        m3_notes.append("OP25 launch resolution failed and --require-op25 is enabled.")
    elif not launch_ok:
        m3_status = "degraded"
        m3_notes.append("OP25 launch resolution failed; parser coverage still passed (optional component mode).")
    m3 = {
        "id": "M3",
        "title": "OP25 Structured Event Integration",
        "status": m3_status,
        "checks": m3_checks,
        "notes": m3_notes,
    }

    m4_checks = [
        run_check("audio_list_only", [python_bin, "scripts/test_audio_endpoints.py", "--list-only"], timeout_seconds=args.timeout_seconds),
    ]
    m4_notes: list[str] = []
    m4_status = "pass"
    if not m4_checks[0]["ok"]:
        m4_status = "fail"
    else:
        detected_devices = parse_list_only_devices(m4_checks[0]["stdout_tail"])
        non_null_devices = [name for name in detected_devices if name != "null"]
        m4_notes.append(f"detected_devices={','.join(detected_devices) if detected_devices else '<none>'}")
        if non_null_devices:
            m4_checks.append(
                run_check(
                    "audio_all_test",
                    [
                        python_bin,
                        "scripts/test_audio_endpoints.py",
                        "--all",
                        "--report-json",
                        str(audio_report_path),
                    ],
                    timeout_seconds=max(args.timeout_seconds, 180.0),
                )
            )
            if not m4_checks[-1]["ok"]:
                m4_status = "fail"
            m4_notes.append(f"audio_report={audio_report_path}")
        else:
            if args.strict_audio:
                m4_status = "fail"
                m4_notes.append("No non-null ALSA playback endpoints found and --strict-audio is enabled.")
            else:
                m4_status = "degraded"
                m4_notes.append("No non-null ALSA playback endpoints found; skipped --all endpoint playback.")
    m4 = {
        "id": "M4",
        "title": "Audio Endpoint Validation",
        "status": m4_status,
        "checks": m4_checks,
        "notes": m4_notes,
    }

    m5_checks: list[dict[str, Any]] = []
    for path in (ROOT_DIR / "docs" / "runtime-milestones.md", ROOT_DIR / "docs" / "runtime-runbook.md"):
        exists = path.exists()
        m5_checks.append(
            {
                "name": f"doc_exists:{path.name}",
                "command": f"test -f {path}",
                "return_code": 0 if exists else 1,
                "ok": exists,
                "timed_out": False,
                "duration_ms": 0,
                "stdout_tail": "",
                "stderr_tail": "",
            }
        )

    prior_statuses = [m1["status"], m2["status"], m3["status"], m4["status"]]
    if any(check["ok"] is False for check in m5_checks):
        m5_status = "fail"
        m5_notes = ["Runbook docs are missing."]
    elif "fail" in prior_statuses:
        m5_status = "degraded"
        m5_notes = ["Operator docs exist, but one or more automated milestone checks failed."]
    elif "degraded" in prior_statuses:
        m5_status = "degraded"
        m5_notes = ["Operator docs exist; readiness is degraded due to optional/runtime constraints."]
    else:
        m5_status = "pass"
        m5_notes = []

    m5 = {
        "id": "M5",
        "title": "Operator Runbook and Handoff",
        "status": m5_status,
        "checks": m5_checks,
        "notes": m5_notes,
    }

    milestones = [m1, m2, m3, m4, m5]
    status_counts = {
        "pass": sum(1 for milestone in milestones if milestone["status"] == "pass"),
        "degraded": sum(1 for milestone in milestones if milestone["status"] == "degraded"),
        "fail": sum(1 for milestone in milestones if milestone["status"] == "fail"),
    }
    if status_counts["fail"]:
        overall_status = "fail"
        exit_code = 1
    elif status_counts["degraded"]:
        overall_status = "degraded"
        exit_code = 0
    else:
        overall_status = "pass"
        exit_code = 0

    report = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "cwd": str(ROOT_DIR),
        "report_path": str(output_path),
        "audio_report_path": str(audio_report_path),
        "settings": {
            "timeout_seconds": args.timeout_seconds,
            "require_op25": bool(args.require_op25),
            "strict_audio": bool(args.strict_audio),
        },
        "overall": {
            "status": overall_status,
            "exit_code": exit_code,
            "milestone_status_counts": status_counts,
        },
        "milestones": milestones,
    }
    return report


def main() -> int:
    args = parse_args()
    report = build_report(args)
    output_path = Path(args.output).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if args.print_json:
        print(json.dumps(report, indent=2))
    else:
        overall = report["overall"]
        print(
            f"[milestone-gate] status={overall['status']} "
            f"pass={overall['milestone_status_counts']['pass']} "
            f"degraded={overall['milestone_status_counts']['degraded']} "
            f"fail={overall['milestone_status_counts']['fail']} "
            f"report={output_path}"
        )
    return int(report["overall"]["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
