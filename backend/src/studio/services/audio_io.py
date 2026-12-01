"""Decode, probe and summarise audio files. No HTTP or DB here."""

import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

DECODE_TIMEOUT_S = 300


class AudioDecodeError(Exception):
    pass


@dataclass
class AudioInfo:
    sample_rate: int
    channels: int
    duration_s: float


def decode_to_wav(src: Path, dst: Path) -> AudioInfo:
    """Decode any ffmpeg-readable audio to 24-bit WAV at its own rate and channel count."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(src), "-map", "0:a:0", "-c:a", "pcm_s24le", str(dst)]
    try:
        done = subprocess.run(args, check=False, capture_output=True, text=True, timeout=DECODE_TIMEOUT_S)
    except subprocess.TimeoutExpired as exc:
        dst.unlink(missing_ok=True)
        raise AudioDecodeError("Decoding took too long.") from exc
    if done.returncode != 0:
        dst.unlink(missing_ok=True)
        raise AudioDecodeError(done.stderr.strip().splitlines()[-1] if done.stderr.strip() else "ffmpeg failed")
    info = sf.info(dst)
    return AudioInfo(info.samplerate, info.channels, info.frames / info.samplerate)


def compute_peaks(path: Path, points: int) -> list[float]:
    """Max absolute sample per bucket across all channels, for drawing a waveform."""
    # shortcut: reads the whole file and recomputes per request; cache per asset if long songs feel slow
    audio, _ = sf.read(path, dtype="float32", always_2d=True)
    mono_peak = np.abs(audio).max(axis=1)
    return [float(b.max()) if b.size else 0.0 for b in np.array_split(mono_peak, points)]
