"""Music theory helpers: note names, chord spelling.

Chord labels use Harte-style notation: "A:min7", "G:maj/B", "N" (no chord).
"""

PITCH_CLASSES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# Semitones above the root for each chord quality.
CHORD_INTERVALS = {
    "maj": (0, 4, 7),
    "min": (0, 3, 7),
    "dim": (0, 3, 6),
    "aug": (0, 4, 8),
    "sus2": (0, 2, 7),
    "sus4": (0, 5, 7),
    "5": (0, 7),
    "7": (0, 4, 7, 10),
    "maj7": (0, 4, 7, 11),
    "min7": (0, 3, 7, 10),
    "dim7": (0, 3, 6, 9),
    "hdim7": (0, 3, 6, 10),
    "minmaj7": (0, 3, 7, 11),
    "maj6": (0, 4, 7, 9),
    "min6": (0, 3, 7, 9),
}


def pitch_class(name: str) -> int:
    """'F#' -> 6, 'Bb' -> 10."""
    if not name or name[0] not in PITCH_CLASSES:
        raise ValueError(f"Unknown note name: {name!r}")
    pc = PITCH_CLASSES[name[0]]
    for accidental in name[1:]:
        if accidental == "#":
            pc += 1
        elif accidental == "b":
            pc -= 1
        else:
            raise ValueError(f"Unknown note name: {name!r}")
    return pc % 12


def chord_pitches(label: str, octave: int = 4) -> list[int]:
    """MIDI pitches of a chord, root placed in `octave` (C4 = 60).

    A slash bass ("G:maj/B") goes in the octave below the root.
    """
    if label == "N":
        return []
    root, sep, rest = label.partition(":")
    quality, _, bass = rest.partition("/")
    if not sep or quality not in CHORD_INTERVALS:
        raise ValueError(f"Unreadable chord label: {label!r}")
    base = 12 * (octave + 1) + pitch_class(root)
    pitches = [base + interval for interval in CHORD_INTERVALS[quality]]
    if bass:
        pitches.insert(0, 12 * octave + pitch_class(bass))
    return pitches
