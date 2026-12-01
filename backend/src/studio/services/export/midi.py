"""MIDI export for FL Studio."""

from pathlib import Path

import pretty_midi

from studio.domain.song_model import SongModel
from studio.domain.theory import chord_pitches

FREE_TIME_BPM = 120.0  # free recordings have no tempo; notes still sit at their real seconds


def export_chords_midi(song: SongModel, path: Path, octave: int = 3) -> Path:
    """Write the chord timeline as one 'Chords' piano track, timed in seconds."""
    # shortcut: only the first tempo is written; add tempo changes when Phase 1 detects them
    bpm = song.tempo_map[0].bpm if song.tempo_map else FREE_TIME_BPM
    midi = pretty_midi.PrettyMIDI(initial_tempo=bpm)
    track = pretty_midi.Instrument(program=0, name="Chords")
    for chord in song.chords:
        for pitch in chord_pitches(chord.label, octave):
            track.notes.append(
                pretty_midi.Note(velocity=80, pitch=pitch, start=chord.start_s, end=chord.end_s)
            )
    midi.instruments.append(track)
    path.parent.mkdir(parents=True, exist_ok=True)
    midi.write(str(path))
    return path
