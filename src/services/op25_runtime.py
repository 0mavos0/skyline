"""Helpers for resolving a repo-managed OP25 launch command."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import shlex
import shutil
from typing import Sequence

DEFAULT_HTTP_ENDPOINT = "http:127.0.0.1:65532"
DEFAULT_AUDIO_DEVICE = "plughw:Loopback,0,0"
DEFAULT_SERVICE_FILE = "op25.service"
DEFAULT_TRUNK_FILE = "trunk.tsv"


@dataclass(frozen=True)
class OP25LaunchSpec:
    command: str
    config_dir: Path
    source: str
    working_dir: Path | None


def resolve_op25_launch(
    explicit_command: str | None = None,
    *,
    config_dir: str | Path = "op25_configs",
    http_endpoint: str | None = None,
    audio_device: str | None = None,
) -> tuple[OP25LaunchSpec | None, str | None]:
    if explicit_command:
        resolved_dir = Path(config_dir).expanduser().resolve()
        return OP25LaunchSpec(
            command=explicit_command,
            config_dir=resolved_dir,
            source="explicit_command",
            working_dir=None,
        ), None

    resolved_dir = Path(config_dir).expanduser().resolve()
    if not resolved_dir.exists():
        return None, f"op25_config_dir_missing:{resolved_dir}"

    trunk_file = resolved_dir / DEFAULT_TRUNK_FILE
    if not trunk_file.exists():
        return None, f"op25_trunk_file_missing:{trunk_file}"

    service_file = resolved_dir / DEFAULT_SERVICE_FILE
    tokens = _load_service_execstart(service_file)
    if not tokens:
        return None, f"op25_service_execstart_missing:{service_file}"

    rx_index = _find_rx_token(tokens)
    if rx_index is None:
        return None, f"op25_rx_token_missing:{service_file}"

    rx_path = _resolve_rx_path(tokens[rx_index])
    if rx_path is None:
        return None, "op25_rx_not_installed"
    tokens[rx_index] = rx_path

    _set_option(tokens, "-T", str(trunk_file))
    _set_option(tokens, "-l", http_endpoint or DEFAULT_HTTP_ENDPOINT)
    _set_option(tokens, "-O", audio_device or DEFAULT_AUDIO_DEVICE)

    return OP25LaunchSpec(
        command=shlex.join(tokens),
        config_dir=resolved_dir,
        source="service_template",
        working_dir=resolved_dir,
    ), None


def _load_service_execstart(service_file: Path) -> list[str] | None:
    value = _load_service_value(service_file, "ExecStart")
    if not value:
        return None
    return shlex.split(value)


def _load_service_value(service_file: Path, key: str) -> str | None:
    if not service_file.exists():
        return None

    for line in service_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line.startswith(f"{key}="):
            continue
        _, value = line.split("=", 1)
        if not value.strip():
            continue
        return value
    return None


def _find_rx_token(tokens: Sequence[str]) -> int | None:
    for index, token in enumerate(tokens):
        if token == "rx.py" or token.endswith("/rx.py"):
            return index
    return None


def _resolve_rx_path(preferred: str) -> str | None:
    candidates = [
        preferred,
        shutil.which(preferred) if os.sep not in preferred else None,
        shutil.which("rx.py"),
        "/opt/op25/gr-op25_repeater/apps/rx.py",
        str(Path.home() / "op25/gr-op25_repeater/apps/rx.py"),
        "/usr/local/op25/gr-op25_repeater/apps/rx.py",
    ]

    for candidate in candidates:
        if not candidate:
            continue
        resolved = Path(candidate).expanduser()
        if resolved.exists():
            return str(resolved)
    return None


def _set_option(tokens: list[str], option: str, value: str) -> None:
    try:
        index = tokens.index(option)
    except ValueError:
        tokens.extend([option, value])
        return

    if index + 1 >= len(tokens):
        tokens.append(value)
        return

    tokens[index + 1] = value
