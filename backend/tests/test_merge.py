"""Agreed seam: your edits survive re-analysis (merge rule, docs/Backend-Schema.md §2)."""

from studio.domain.merge import merge_detected
from studio.domain.song_model import KeyInfo, MeterChange, SongModel, TempoPoint

DETECTED = SongModel(
    duration_s=30.0,
    key=KeyInfo(tonic="A", mode="minor", confidence=0.6, alternative="C:major"),
    tempo_map=[TempoPoint(time_s=0.1, bpm=99.5)],
    meter=[MeterChange(time_s=0.1, numerator=4)],
    beats_s=[0.1, 0.7, 1.3],
    downbeats_s=[0.1],
)


def test_first_analysis_fills_an_empty_song():
    merged = merge_detected(SongModel(), DETECTED)

    assert merged.key.tonic == "A"
    assert merged.tempo_map[0].bpm == 99.5
    assert merged.beats_s == [0.1, 0.7, 1.3]
    assert merged.duration_s == 30.0


def test_edited_key_is_kept_while_detected_rhythm_arrives():
    base = SongModel(key=KeyInfo(tonic="C", mode="major", source="edited"))

    merged = merge_detected(base, DETECTED)

    assert (merged.key.tonic, merged.key.mode, merged.key.source) == ("C", "major", "edited")
    assert merged.tempo_map[0].bpm == 99.5


def test_edited_tempo_keeps_its_own_beat_grid_and_meter():
    base = SongModel(
        tempo_map=[TempoPoint(time_s=0, bpm=90, source="edited")],
        meter=[MeterChange(time_s=0, numerator=3, source="edited")],
        beats_s=[0.0, 0.667],
        downbeats_s=[0.0],
    )

    merged = merge_detected(base, DETECTED)

    assert merged.tempo_map[0].bpm == 90
    assert merged.meter[0].numerator == 3
    assert merged.beats_s == [0.0, 0.667]
    assert merged.key.tonic == "A"


def test_chords_and_other_content_are_untouched():
    base = SongModel(chords=[{"id": "c1", "start_s": 0, "end_s": 2, "label": "C:maj", "source": "edited"}])

    merged = merge_detected(base, DETECTED)

    assert merged.chords[0].label == "C:maj"
