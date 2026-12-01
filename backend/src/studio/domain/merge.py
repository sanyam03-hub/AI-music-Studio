"""Merge rule (docs/Backend-Schema.md §2): new detections never overwrite what the singer edited."""

from studio.domain.song_model import SongModel


def _edited(items) -> bool:
    return any(item.source == "edited" for item in items)


def merge_detected(base: SongModel, detected: SongModel) -> SongModel:
    """The base song with detected key and rhythm applied, except where the base holds edited values."""
    updates: dict = {"duration_s": detected.duration_s, "source_asset_id": detected.source_asset_id}
    if detected.key and not (base.key and base.key.source == "edited"):
        updates["key"] = detected.key
    if detected.tempo_map and not _edited(base.tempo_map):
        # The beat grid belongs to the tempo: an edited tempo keeps its own beats.
        updates |= {"tempo_map": detected.tempo_map, "beats_s": detected.beats_s, "downbeats_s": detected.downbeats_s}
    if detected.meter and not _edited(base.meter):
        updates["meter"] = detected.meter
    return base.model_copy(update=updates)
