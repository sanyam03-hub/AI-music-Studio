"""The song model: one versioned document per project. Contract: docs/Backend-Schema.md §2."""

from typing import Literal

from pydantic import BaseModel, Field


class Provenance(BaseModel):
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    source: Literal["detected", "edited", "suggested"] = "detected"


class TempoPoint(Provenance):
    time_s: float
    bpm: float = Field(gt=0)


class MeterChange(Provenance):
    time_s: float
    numerator: int = 4
    denominator: int = 4


class KeyInfo(Provenance):
    tonic: str
    mode: Literal["major", "minor"]
    alternative: str | None = None


class Section(Provenance):
    id: str
    label: str
    start_s: float
    end_s: float


class Chord(Provenance):
    id: str
    start_s: float
    end_s: float
    label: str  # Harte: "A:min7", "G:maj/B", "N"
    root: str | None = None
    quality: str | None = None
    bass: str | None = None


class Note(Provenance):
    pitch: int = Field(ge=0, le=127)
    start_s: float
    end_s: float
    velocity: int = Field(default=90, ge=1, le=127)
    cents_offset: float = 0.0


class Track(BaseModel):
    id: str
    name: str
    role: Literal["song", "lead", "backing", "harmony", "stem", "beat", "other"]
    asset_id: str | None = None
    notes: list[Note] = []
    offset_s: float = 0.0


class HarmonyPart(BaseModel):
    id: str
    name: str
    kind: str
    notes: list[Note]
    regions: list[tuple[float, float]] = []
    guide_asset_id: str | None = None
    voice_preview_asset_id: str | None = None


class Arrangement(BaseModel):
    id: str
    name: str
    description: str
    parts: list[HarmonyPart]
    status: Literal["proposed", "accepted", "rejected"] = "proposed"


class SongModel(BaseModel):
    schema_version: Literal[1] = 1
    duration_s: float | None = None
    source_asset_id: str | None = None
    key: KeyInfo | None = None
    tempo_map: list[TempoPoint] = []
    meter: list[MeterChange] = []
    beats_s: list[float] = []
    downbeats_s: list[float] = []
    sections: list[Section] = []
    chords: list[Chord] = []
    tracks: list[Track] = []
    arrangements: list[Arrangement] = []
    measurements: dict[str, float] = {}
