"""Adapter/parser for OP25 metadata lines into structured events."""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

KEY_VALUE_RE = re.compile(
    r"(?:^|\s)([a-zA-Z][a-zA-Z0-9_]{0,24})\s*[:=]\s*(.+?)(?=\s+[a-zA-Z][a-zA-Z0-9_]{0,24}\s*[:=]|$)"
)
TG_RE = re.compile(r"(?:tg(?:id)?|talkgroup)\s*[:= ]\s*([A-Za-z0-9 _-]+)", re.IGNORECASE)
FREQ_RE = re.compile(r"(?:freq(?:uency)?)\s*[:= ]\s*([0-9.]+)", re.IGNORECASE)
SRC_RE = re.compile(r"(?:src(?:id)?|source)\s*[:= ]\s*([A-Za-z0-9_-]+)", re.IGNORECASE)
SYS_RE = re.compile(r"(?:sys(?:tem)?|network|nac)\s*[:= ]\s*([A-Za-z0-9 _-]+)", re.IGNORECASE)
CHANNEL_RE = re.compile(r"(?:chan(?:nel)?)\s*[:= ]\s*([A-Za-z0-9._:-]+)", re.IGNORECASE)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_float(raw: Any) -> Optional[float]:
    if raw is None:
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def _infer_event_type(lower_line: str) -> str:
    if "call start" in lower_line or "voice grant" in lower_line:
        return "call_start"
    if "call end" in lower_line or "call terminate" in lower_line:
        return "call_end"
    if "emergency" in lower_line:
        return "emergency_flag"
    if "talkgroup" in lower_line or "tgid" in lower_line:
        return "talkgroup_update"
    return "channel_update"


def _infer_active(event_type: str) -> bool:
    return event_type in {"call_start", "channel_update", "talkgroup_update", "emergency_flag"}


def _clean_optional(value: Any) -> Optional[str]:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned or None


def _trim_inline_tokens(value: Optional[str]) -> Optional[str]:
    if not value:
        return value
    lowered = value.lower()
    for token in (" src=", " source=", " freq=", " frequency=", " chan=", " channel=", " sys=", " system="):
        index = lowered.find(token)
        if index > 0:
            return value[:index].strip()
    return value


class OP25EventParser:
    def parse_line(self, line: str) -> Optional[Dict[str, Any]]:
        if not line:
            return None

        if line.startswith("{"):
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                logger.warning("op25_json_decode_error", extra={"line": line})
            else:
                if isinstance(payload, dict):
                    return self._normalize_event(payload, raw_line=line)

        lower = line.lower()
        if not any(k in lower for k in ("tg", "freq", "talkgroup", "source", "call", "channel", "sys", "nac")):
            return None

        fields = self._extract_key_values(line)
        event_type = _clean_optional(fields.get("event_type")) or _infer_event_type(lower)

        talkgroup = (
            _clean_optional(fields.get("talkgroup"))
            or _clean_optional(fields.get("tgid"))
            or _clean_optional(fields.get("tg"))
        )
        if not talkgroup:
            tg = TG_RE.search(line)
            talkgroup = _clean_optional(tg.group(1)) if tg else None
        talkgroup = _trim_inline_tokens(talkgroup)

        source = _clean_optional(fields.get("source")) or _clean_optional(fields.get("src"))
        if not source:
            src = SRC_RE.search(line)
            source = _clean_optional(src.group(1)) if src else None

        system = _clean_optional(fields.get("system")) or _clean_optional(fields.get("sys"))
        if not system:
            system_match = SYS_RE.search(line)
            system = _clean_optional(system_match.group(1)) if system_match else None
        system = _trim_inline_tokens(system)

        frequency = _safe_float(fields.get("frequency") or fields.get("freq"))
        if frequency is None:
            freq = FREQ_RE.search(line)
            frequency = _safe_float(freq.group(1)) if freq else None

        channel = _clean_optional(fields.get("channel")) or _clean_optional(fields.get("chan"))
        if not channel:
            channel_match = CHANNEL_RE.search(line)
            channel = _clean_optional(channel_match.group(1)) if channel_match else None
        if not channel and frequency is not None:
            channel = str(frequency)

        ts = _now_iso()
        return {
            "event_type": event_type,
            "active": _infer_active(event_type) if event_type != "call_end" else False,
            "system": system,
            "channel": channel,
            "talkgroup": talkgroup,
            "source": source,
            "source_id": source,
            "frequency": frequency,
            "headline": line.strip(),
            "raw": line,
            "ts": ts,
            "timestamp": ts,
        }

    def _extract_key_values(self, line: str) -> Dict[str, str]:
        pairs: Dict[str, str] = {}
        for key, value in KEY_VALUE_RE.findall(line):
            normalized_key = key.strip().lower().replace(" ", "_")
            normalized_value = value.strip().strip('"')
            if normalized_value:
                pairs[normalized_key] = normalized_value
        return pairs

    def _normalize_event(self, payload: Dict[str, Any], *, raw_line: str) -> Dict[str, Any]:
        event_type = _clean_optional(payload.get("event_type")) or _clean_optional(payload.get("type"))
        event_type = event_type or _infer_event_type(raw_line.lower())

        talkgroup = (
            _clean_optional(payload.get("talkgroup"))
            or _clean_optional(payload.get("tgid"))
            or _clean_optional(payload.get("tg"))
        )
        source = (
            _clean_optional(payload.get("source"))
            or _clean_optional(payload.get("source_id"))
            or _clean_optional(payload.get("src"))
        )
        system = (
            _clean_optional(payload.get("system"))
            or _clean_optional(payload.get("sys"))
            or _clean_optional(payload.get("network"))
        )
        frequency = _safe_float(payload.get("frequency") or payload.get("freq"))
        channel = _clean_optional(payload.get("channel")) or _clean_optional(payload.get("chan"))
        if not channel and frequency is not None:
            channel = str(frequency)

        ts = _clean_optional(payload.get("ts")) or _clean_optional(payload.get("timestamp")) or _now_iso()
        headline = _clean_optional(payload.get("headline")) or _clean_optional(payload.get("raw")) or raw_line.strip()

        active_value = payload.get("active")
        if isinstance(active_value, bool):
            active = active_value
        else:
            active = _infer_active(event_type) if event_type != "call_end" else False

        return {
            "event_type": event_type,
            "active": active,
            "system": system,
            "channel": channel,
            "talkgroup": talkgroup,
            "source": source,
            "source_id": source,
            "frequency": frequency,
            "headline": headline,
            "raw": raw_line,
            "ts": ts,
            "timestamp": ts,
        }
