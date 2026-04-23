"""Parser for generic ELM327-like OBD responses.

Do not assume one adapter model; this parser only maps common PID responses.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class OBDAdapterParser:
    PID_MAP = {
        "0C": {"field": "engine_rpm", "unit": "rpm", "decoder": lambda a, b: ((a * 256) + b) / 4.0},
        "0D": {"field": "speed_kph", "unit": "kph", "decoder": lambda a: float(a)},
        "05": {"field": "coolant_temp_c", "unit": "c", "decoder": lambda a: float(a - 40)},
        "2F": {"field": "fuel_level_pct", "unit": "%", "decoder": lambda a: (100.0 / 255.0) * a},
    }
    LEGACY_STATUS_MAP = {
        ("BOOT", "START"): "booting",
        ("BT", "SEARCHING"): "searching",
        ("BT", "CONNECTED"): "online",
        ("BT", "DISCONNECTED"): "offline",
    }

    def parse_frame(self, frame: str) -> Optional[Dict[str, Any]]:
        frame = frame.strip()
        if not frame:
            return None

        parsed = self._parse_json_frame(frame)
        if parsed:
            return parsed

        parsed = self._parse_legacy_bridge_frame(frame)
        if parsed:
            return parsed

        return self._parse_raw_elm_response(frame, raw_frame=frame)

    def _parse_json_frame(self, frame: str) -> Optional[Dict[str, Any]]:
        if not frame.startswith("{"):
            return None

        try:
            obj = json.loads(frame)
        except json.JSONDecodeError:
            logger.warning("vehicle_json_decode_error", extra={"frame": frame})
            return None

        if obj.get("source") != "vehicle":
            return None

        if obj.get("type") == "obd_response":
            parsed = self._normalize_json_obd_response(obj)
            if parsed:
                return parsed

        return obj

    def _normalize_json_obd_response(self, obj: Dict[str, Any]) -> Dict[str, Any]:
        normalized = dict(obj)
        pid = normalized.get("pid")
        if isinstance(pid, str):
            pid = pid.upper()
            normalized["pid"] = pid

        raw = normalized.get("raw")
        if isinstance(raw, str):
            parsed = self._parse_raw_elm_response(raw, raw_frame=raw)
            if parsed:
                for key, value in normalized.items():
                    parsed[key] = value
                return parsed

        if {"field", "value"} <= normalized.keys():
            mapping = self.PID_MAP.get(pid) if isinstance(pid, str) else None
            if mapping:
                normalized.setdefault("unit", mapping["unit"])
            return normalized

        mapping = self.PID_MAP.get(pid) if isinstance(pid, str) else None
        if mapping and "value" in normalized:
            normalized.setdefault("field", mapping["field"])
            normalized.setdefault("unit", mapping["unit"])
            return normalized

        return normalized

    def _parse_legacy_bridge_frame(self, frame: str) -> Optional[Dict[str, Any]]:
        parts = frame.split("|")
        if len(parts) < 2:
            return None

        prefix = parts[0].upper()
        if prefix == "STS" and len(parts) >= 3:
            category = parts[1].upper()
            value = parts[2].upper()
            return {
                "source": "vehicle",
                "type": "adapter_status",
                "adapter_status": self.LEGACY_STATUS_MAP.get((category, value), value.lower()),
                "status_category": category.lower(),
                "status_value": value.lower(),
                "raw": frame,
            }

        if prefix == "CMD":
            pid = parts[1][-2:].upper()
            return {
                "source": "vehicle",
                "type": "obd_request",
                "pid": pid,
                "raw": frame,
            }

        if prefix == "RSP" and len(parts) >= 3:
            request_pid = parts[1][-2:].upper()
            payload = parts[2].strip()
            parsed = self._parse_raw_elm_response(payload, raw_frame=frame)
            if not parsed:
                return {
                    "source": "vehicle",
                    "type": "obd_unknown",
                    "pid": request_pid,
                    "raw": frame,
                }
            parsed["pid"] = request_pid
            parsed["raw"] = frame
            return parsed

        if prefix == "HB":
            status = parts[2].lower() if len(parts) >= 3 else "ok"
            return {
                "source": "vehicle",
                "type": "bridge_heartbeat",
                "adapter_status": "online" if status == "ok" else status,
                "heartbeat_status": status,
                "raw": frame,
            }

        return None

    def _parse_raw_elm_response(self, frame: str, *, raw_frame: str) -> Optional[Dict[str, Any]]:
        # Fallback: raw ELM-style hex response, e.g. "41 0C 1A F8"
        parts = frame.split()
        if len(parts) < 3 or parts[0] != "41":
            return None

        pid = parts[1].upper()
        mapping = self.PID_MAP.get(pid)
        if not mapping:
            return {"source": "vehicle", "type": "obd_unknown", "pid": pid, "raw": frame}

        field = mapping["field"]
        decoder = mapping["decoder"]
        try:
            data = [int(x, 16) for x in parts[2:]]
            value = decoder(*data)
        except Exception:
            logger.exception("vehicle_decode_error", extra={"pid": pid, "frame": frame})
            return None

        return {
            "source": "vehicle",
            "type": "obd_response",
            "pid": pid,
            "field": field,
            "value": value,
            "unit": mapping["unit"],
            "raw": raw_frame,
        }
