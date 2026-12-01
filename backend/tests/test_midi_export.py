import pretty_midi
import pytest

from studio.domain.song_model import Chord, SongModel, TempoPoint
from studio.services.export.midi import export_chords_midi

BEAT_90 = 60 / 90  # seconds per beat at 90 BPM


def _song(tempo_bpm=None):
    bar = 4 * BEAT_90
    return SongModel(
        tempo_map=[TempoPoint(time_s=0.0, bpm=tempo_bpm)] if tempo_bpm else [],
        chords=[
            Chord(id="c1", start_s=0.0, end_s=bar, label="C:maj"),
            Chord(id="c2", start_s=bar, end_s=2 * bar, label="A:min"),
            Chord(id="c3", start_s=2 * bar, end_s=2.5 * bar, label="N"),
        ],
    )


def _read(path):
    midi = pretty_midi.PrettyMIDI(str(path))
    notes = sorted(
        (n for inst in midi.instruments for n in inst.notes), key=lambda n: (n.start, n.pitch)
    )
    return midi, notes


def test_chord_midi_has_chord_notes_at_their_times_and_the_song_tempo(tmp_path):
    midi, notes = _read(export_chords_midi(_song(tempo_bpm=90), tmp_path / "chords.mid"))

    bar = 4 * BEAT_90
    assert [inst.name for inst in midi.instruments] == ["Chords"]
    assert [n.pitch for n in notes] == [48, 52, 55, 57, 60, 64]  # C3 triad, then A3 minor
    assert [n.start for n in notes] == pytest.approx([0, 0, 0, bar, bar, bar], abs=1e-3)
    assert [n.end for n in notes] == pytest.approx([bar] * 3 + [2 * bar] * 3, abs=1e-3)
    _, tempos = midi.get_tempo_changes()
    assert tempos[0] == pytest.approx(90, abs=0.01)  # MIDI stores whole µs per beat


def test_free_time_song_keeps_chords_at_their_real_seconds(tmp_path):
    midi, notes = _read(export_chords_midi(_song(tempo_bpm=None), tmp_path / "free.mid"))

    assert notes[3].start == pytest.approx(4 * BEAT_90, abs=1e-3)
    _, tempos = midi.get_tempo_changes()
    assert tempos[0] == pytest.approx(120, abs=0.01)
