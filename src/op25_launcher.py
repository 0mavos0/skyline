"""CLI wrapper for launching repo-managed OP25."""

from __future__ import annotations

import argparse
import os
import sys

from src.services.op25_runtime import resolve_op25_launch


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Resolve and launch OP25 from repo-managed config")
    parser.add_argument(
        "--config-dir",
        default=os.getenv("SKYLINE_OP25_CONFIG_DIR", "op25_configs"),
        help="Path to the repo-managed OP25 config directory",
    )
    parser.add_argument(
        "--http-endpoint",
        default=os.getenv("SKYLINE_OP25_HTTP_ENDPOINT"),
        help="Override the OP25 HTTP metadata endpoint",
    )
    parser.add_argument(
        "--audio-device",
        default=os.getenv("SKYLINE_OP25_AUDIO_DEVICE"),
        help="Override the OP25 audio output device",
    )
    parser.add_argument(
        "--print-command",
        action="store_true",
        help="Print the resolved command instead of executing it",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    spec, reason = resolve_op25_launch(
        config_dir=args.config_dir,
        http_endpoint=args.http_endpoint,
        audio_device=args.audio_device,
    )
    if spec is None:
        print(reason or "op25_unavailable", file=sys.stderr)
        return 1

    if args.print_command:
        print(spec.command)
        return 0

    if spec.working_dir is not None:
        os.chdir(spec.working_dir)
    os.execvp("/bin/sh", ["/bin/sh", "-lc", spec.command])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
