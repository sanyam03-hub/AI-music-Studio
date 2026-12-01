import pytest

from studio.domain.theory import chord_pitches


@pytest.mark.parametrize(
    ("label", "octave", "expected"),
    [
        ("C:maj", 4, [60, 64, 67]),
        ("A:min7", 3, [57, 60, 64, 67]),
        ("Bb:7", 3, [58, 62, 65, 68]),
        ("F#:dim", 4, [66, 69, 72]),
        ("D:sus4", 4, [62, 67, 69]),
        ("E:maj7", 3, [52, 56, 59, 63]),
    ],
)
def test_chord_pitches_spells_chord_from_root_in_octave(label, octave, expected):
    assert chord_pitches(label, octave) == expected


def test_slash_chord_puts_bass_note_below_the_chord():
    # G major over B: B3 in the bass, then G4 B4 D5
    assert chord_pitches("G:maj/B", 4) == [59, 67, 71, 74]


def test_no_chord_has_no_pitches():
    assert chord_pitches("N") == []


@pytest.mark.parametrize("label", ["H:maj", "C:weird", "Cmaj", ""])
def test_unreadable_label_raises_value_error(label):
    with pytest.raises(ValueError):
        chord_pitches(label)
