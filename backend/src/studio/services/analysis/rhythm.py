"""Beats, downbeats, tempo and meter with Beat This! (CPJKU, MIT code and weights)."""

from dataclasses import dataclass
from functools import cache
from itertools import pairwise
from pathlib import Path

import numpy as np
import soundfile as sf

from studio.domain.song_model import MeterChange, TempoPoint
from studio.services.model_store import fetch_model


@dataclass
class Rhythm:
    beats_s: list[float]
    downbeats_s: list[float]
    tempo_map: list[TempoPoint]
    meter: list[MeterChange]


CHECKPOINT_URL = "https://cloud.cp.jku.at/public.php/dav/files/7ik4RrBKTS273gp/final0.ckpt"


@cache
def _tracker(checkpoint: Path, device: str):
    from beat_this.inference import Audio2Beats

    return Audio2Beats(checkpoint_path=str(checkpoint), device=device, dbn=False)


def detect_rhythm(path: Path, models_dir: Path, device: str = "cpu") -> Rhythm:
    checkpoint = fetch_model(CHECKPOINT_URL, models_dir / "beat_this-final0.ckpt", licence="MIT (CPJKU/beat_this)")
    audio, sr = sf.read(path, dtype="float32", always_2d=True)
    beats, downbeats = (np.asarray(x, dtype=float) for x in _tracker(checkpoint, device)(audio.mean(axis=1), sr))
    if len(beats) < 2:
        return Rhythm([], [], [], [])  # free time or silence: no grid
    # shortcut: one tempo and one meter for the whole song; add change points when real songs need them
    bpm = 60 / float(np.median(np.diff(beats)))
    bars = [np.sum((beats >= a - 0.05) & (beats < b - 0.05)) for a, b in pairwise(downbeats)]
    numerator = int(np.median(bars)) if bars else 4
    return Rhythm(
        beats_s=[round(float(b), 3) for b in beats],
        downbeats_s=[round(float(d), 3) for d in downbeats],
        tempo_map=[TempoPoint(time_s=round(float(beats[0]), 3), bpm=round(bpm, 2))],
        meter=[MeterChange(time_s=round(float(downbeats[0] if len(downbeats) else beats[0]), 3), numerator=numerator)],
    )
