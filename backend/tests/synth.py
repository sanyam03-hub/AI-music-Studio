"""Generated test audio with known answers (no real recordings in tests)."""

import numpy as np

SR = 22050
A_MINOR = [[57, 60, 64], [62, 65, 69], [64, 68, 71], [57, 60, 64]]  # Am Dm E Am (G# rules out C major)
D_MAJOR = [[62, 66, 69], [67, 71, 74], [69, 73, 76], [62, 66, 69]]  # D G A D


def drums(bpm=100.0, bars=10):
    """4/4 pop beat with a clear bar: crash on 1, kick on 1, 3 and 3-and, snare on 2 and 4, eighth hi-hats.

    (A plain kick-snare-kick-snare loop repeats every two beats, so 2/4 is an equally right answer.)
    """
    rng = np.random.default_rng(0)
    beat = 60 / bpm
    out = np.zeros(int(SR * beat * 4 * bars) + SR)

    def hit(t, sound):
        i = int(t * SR)
        out[i : i + len(sound)] += sound[: len(out) - i]

    n = np.arange(int(0.15 * SR)) / SR
    kick = np.sin(2 * np.pi * (60 + 90 * np.exp(-n * 30)) * n) * np.exp(-n * 25)
    snare = rng.normal(0, 0.5, len(n)) * np.exp(-n * 35)
    hat = rng.normal(0, 0.15, len(n) // 3) * np.exp(-n[: len(n) // 3] * 80)
    m = np.arange(int(1.2 * SR)) / SR
    crash = rng.normal(0, 0.35, len(m)) * np.exp(-m * 3)
    for bar in range(bars):
        t0 = bar * 4 * beat
        hit(t0, crash)
        for k in (0, 2, 2.5):
            hit(t0 + k * beat, kick)
        for s in (1, 3):
            hit(t0 + s * beat, snare)
        for e in range(8):
            hit(t0 + e * beat / 2, hat)
    return out / np.abs(out).max() * 0.8


def chords(progression, seconds=2.0, repeats=3):
    """Organ-like triads (fundamental + 2 harmonics) with a bass note an octave below the root."""
    t = np.arange(int(SR * seconds)) / SR
    env = np.minimum(1, t * 20) * np.minimum(1, (seconds - t) * 20)
    blocks = []
    for midi_notes in progression * repeats:
        block = np.zeros_like(t)
        for k, note in enumerate([midi_notes[0] - 12, *midi_notes]):
            f = 440 * 2 ** ((note - 69) / 12)
            for h, amp in ((1, 1.0), (2, 0.4), (3, 0.2)):
                block += (1.3 if k == 0 else 1.0) * amp * np.sin(2 * np.pi * f * h * t)
        blocks.append(block * env)
    out = np.concatenate(blocks)
    return out / np.abs(out).max() * 0.8


def song(progression=A_MINOR, bpm=120.0):
    """Chords (one bar each, three passes) over the drum beat, so both rhythm and key are detectable."""
    harmony = chords(progression, seconds=60 / bpm * 4, repeats=3)
    beat = drums(bpm=bpm, bars=len(progression) * 3)[: len(harmony)]
    return (0.6 * harmony + 0.5 * np.pad(beat, (0, len(harmony) - len(beat)))) / 1.1
