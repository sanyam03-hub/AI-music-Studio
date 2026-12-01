"""Analysis services on generated audio with known answers (agreed seam: analysis on test audio)."""

import numpy as np
import pytest
import soundfile as sf
from synth import A_MINOR, D_MAJOR, SR, chords, drums

from studio.services.analysis.key import detect_key
from studio.services.analysis.rhythm import detect_rhythm


def _write(tmp_path, name, audio):
    path = tmp_path / name
    sf.write(path, audio, SR)
    return path


def test_rhythm_finds_tempo_beats_downbeats_and_meter(tmp_path, models_dir):
    rhythm = detect_rhythm(_write(tmp_path, "drums.wav", drums(bpm=100)), models_dir)

    assert rhythm.tempo_map[0].bpm == pytest.approx(100, abs=1.5)
    assert rhythm.meter[0].numerator == 4
    assert np.median(np.diff(rhythm.beats_s)) == pytest.approx(0.6, abs=0.02)
    assert np.median(np.diff(rhythm.downbeats_s)) == pytest.approx(2.4, abs=0.05)
    assert len(rhythm.beats_s) >= 30


@pytest.mark.parametrize(("progression", "tonic", "mode"), [(A_MINOR, "A", "minor"), (D_MAJOR, "D", "major")])
def test_key_is_found_with_confidence_and_an_alternative(tmp_path, progression, tonic, mode):
    key = detect_key(_write(tmp_path, "chords.wav", chords(progression)))

    assert (key.tonic, key.mode) == (tonic, mode)
    assert key.source == "detected"
    assert 0 < key.confidence <= 1
    assert key.alternative and key.alternative != f"{tonic}:{mode}"
