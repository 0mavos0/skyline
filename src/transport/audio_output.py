"""Audio output abstraction for OP25 or future voice pipelines."""

from __future__ import annotations

from dataclasses import dataclass
import math
import logging
import shutil
import subprocess

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AudioDevice:
    name: str
    description: str


class AudioOutput:
    def __init__(self, sink: str = "default") -> None:
        self.sink = sink

    @staticmethod
    def list_devices() -> list[AudioDevice]:
        aplay_path = shutil.which("aplay")
        if not aplay_path:
            return []

        result = subprocess.run(
            [aplay_path, "-L"],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            logger.warning("audio_device_probe_failed", extra={"return_code": result.returncode})
            return []

        devices: list[AudioDevice] = []
        current_name: str | None = None
        description_lines: list[str] = []
        for raw_line in result.stdout.splitlines():
            if not raw_line.strip():
                continue
            if raw_line[:1].isspace():
                if current_name:
                    description_lines.append(raw_line.strip())
                continue

            if current_name:
                devices.append(AudioDevice(current_name, " ".join(description_lines).strip()))
            current_name = raw_line.strip()
            description_lines = []

        if current_name:
            devices.append(AudioDevice(current_name, " ".join(description_lines).strip()))

        return devices

    def play_chunk(self, pcm_bytes: bytes, *, sample_rate: int = 8000, channels: int = 1) -> None:
        aplay_path = shutil.which("aplay")
        if not aplay_path:
            raise RuntimeError("aplay_not_installed")

        process = subprocess.run(
            [
                aplay_path,
                "-q",
                "-D",
                self.sink,
                "-f",
                "S16_LE",
                "-r",
                str(sample_rate),
                "-c",
                str(channels),
            ],
            input=pcm_bytes,
            check=False,
            capture_output=True,
        )
        if process.returncode != 0:
            error = process.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(error or f"aplay_failed:{process.returncode}")

        logger.info("audio_chunk_played", extra={"bytes": len(pcm_bytes), "sink": self.sink})

    def play_test_tone(
        self,
        *,
        duration_seconds: float = 1.5,
        frequency_hz: float = 880.0,
        sample_rate: int = 22050,
    ) -> None:
        pcm = _generate_sine_wave(
            duration_seconds=duration_seconds,
            frequency_hz=frequency_hz,
            sample_rate=sample_rate,
        )
        self.play_chunk(pcm, sample_rate=sample_rate, channels=1)


def _generate_sine_wave(
    *,
    duration_seconds: float,
    frequency_hz: float,
    sample_rate: int,
) -> bytes:
    total_samples = max(int(duration_seconds * sample_rate), 1)
    amplitude = 0.35 * 32767
    frames = bytearray()

    for index in range(total_samples):
        value = int(amplitude * math.sin(2.0 * math.pi * frequency_hz * (index / sample_rate)))
        frames.extend(value.to_bytes(2, byteorder="little", signed=True))

    return bytes(frames)
