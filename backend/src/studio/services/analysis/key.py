"""Song key from the average chroma, matched against Krumhansl-Kessler key profiles."""

from pathlib import Path

import librosa
import numpy as np

from studio.domain.song_model import KeyInfo

KEY_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
PROFILES = {
    "major": np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]),
    "minor": np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]),
}
# Correlation gap to the runner-up that counts as fully confident; recalibrate in the 1c bake-off.
CONFIDENT_GAP = 0.15


def detect_key(path: Path) -> KeyInfo:
    y, sr = librosa.load(path, sr=22050, mono=True)
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr).mean(axis=1)
    scores = sorted(
        (
            (float(np.corrcoef(chroma, np.roll(profile, tonic))[0, 1]), KEY_NAMES[tonic], mode)
            for mode, profile in PROFILES.items()
            for tonic in range(12)
        ),
        reverse=True,
    )
    (best, tonic, mode), (runner_up, alt_tonic, alt_mode) = scores[:2]
    confidence = float(np.clip((best - runner_up) / CONFIDENT_GAP, 0.05, 1.0))
    return KeyInfo(tonic=tonic, mode=mode, confidence=round(confidence, 2), alternative=f"{alt_tonic}:{alt_mode}")
