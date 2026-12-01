# Backend Schema

The contracts: the song model (Pydantic), the REST API, job kinds and agent tools. Storage tables are in `Database.md`. The running backend serves the authoritative OpenAPI document at `/api/openapi.json`; this file is the design that code must match.

## 1. Conventions

- Base path `/api`. JSON in and out, `snake_case` fields.
- Times in **seconds** (float) on the audio timeline; beats/bars are derived from `tempo_map`.
- Notes are MIDI numbers (60 = C4). Chords use Harte-style labels (`C:maj`, `A:min7`, `G:maj/B`, `N` = no chord).
- Detected values carry `confidence` (0–1) and `source` (`detected` | `edited` | `suggested`).
- Errors: `{"error": "not_found", "message": "Project not found", "detail": {}}` with the matching HTTP status (400, 404, 409, 413, 415, 422, 500).

## 2. Song model (schema_version 1)

```python
class Provenance(BaseModel):
    confidence: float = 1.0          # 0–1
    source: Literal["detected", "edited", "suggested"] = "detected"

class TempoPoint(Provenance):        # tempo map entry; source="edited" when the singer typed it
    time_s: float
    bpm: float

class MeterChange(Provenance):
    time_s: float
    numerator: int                   # 4
    denominator: int                 # 4

class KeyInfo(Provenance):
    tonic: str                       # "A"
    mode: Literal["major", "minor"]
    alternative: str | None = None   # "C major"

class Section(Provenance):
    id: str
    label: str                       # "intro" | "verse" | "pre_chorus" | "chorus" | "bridge" | "outro" | free text
    start_s: float
    end_s: float

class Chord(Provenance):
    id: str
    start_s: float
    end_s: float
    label: str                       # Harte: "A:min7"
    root: str | None                 # "A", None for N
    quality: str | None              # "min7"
    bass: str | None = None          # "G" for slash chords

class Note(Provenance):
    pitch: int                       # MIDI number
    start_s: float
    end_s: float
    velocity: int = 90
    cents_offset: float = 0.0        # measured average deviation (takes/lead)

class Track(BaseModel):              # an audio or MIDI layer known to the project
    id: str
    name: str                        # "Lead vocal"
    role: Literal["song", "lead", "backing", "harmony", "stem", "beat", "other"]
    asset_id: str | None = None
    notes: list[Note] = []           # melody/part notes when applicable
    offset_s: float = 0.0            # alignment to the song timeline

class HarmonyPart(BaseModel):
    id: str
    name: str                        # "Third above"
    kind: str                        # "third_above" | "third_below" | "sixth_above" | "octave" | "fifth" | "pad" | "response" | "double"
    notes: list[Note]
    regions: list[tuple[float, float]]   # where the part sings (entry/exit)
    guide_asset_id: str | None = None    # MIDI-tone guide WAV
    voice_preview_asset_id: str | None = None  # pitch-shifted lead preview

class Arrangement(BaseModel):
    id: str
    name: str                        # "Warm chorus stack"
    description: str                 # why it works, plain language
    parts: list[HarmonyPart]
    status: Literal["proposed", "accepted", "rejected"] = "proposed"

class SongModel(BaseModel):
    schema_version: Literal[1] = 1
    duration_s: float | None = None
    source_asset_id: str | None = None   # the main analysed audio
    key: KeyInfo | None = None
    tempo_map: list[TempoPoint] = []
    meter: list[MeterChange] = []
    beats_s: list[float] = []
    downbeats_s: list[float] = []
    sections: list[Section] = []
    chords: list[Chord] = []
    tracks: list[Track] = []
    arrangements: list[Arrangement] = []
    measurements: dict[str, float] = {}  # e.g. {"lufs_integrated": -15.2, "true_peak_db": -0.4}
```

Merge rule: when a job writes new detections, any item whose `source == "edited"` in the base version is kept unchanged.

## 3. REST API

### Projects
| Method | Path | Body / query | Returns |
|---|---|---|---|
| GET | `/api/projects` | | `[ProjectSummary]` |
| POST | `/api/projects` | `{title}` | `Project` (201) |
| GET | `/api/projects/{id}` | | `Project` |
| PATCH | `/api/projects/{id}` | `{title}` | `Project` |
| DELETE | `/api/projects/{id}` | | 204 (soft delete) |

`Project = {id, title, current_version, created_at, updated_at}`

### Assets
| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/api/projects/{id}/assets` | multipart: `file`, `kind` (`upload_song` / `upload_vocal` / `upload_backing` / `upload_take` / `upload_mix`), `label?` | `Asset` (201) |
| GET | `/api/projects/{id}/assets` | `?kind=` | `[Asset]` |
| GET | `/api/assets/{asset_id}` | | `Asset` |
| GET | `/api/assets/{asset_id}/audio` | Range header supported | `audio/wav` stream |
| GET | `/api/assets/{asset_id}/peaks` | `?points=2000` | `{peaks: [float]}` for the waveform |
| DELETE | `/api/assets/{asset_id}` | | 204 (soft) |

`Asset = {id, project_id, kind, label, original_name, sample_rate, channels, duration_s, parent_asset_id, created_at}`

### Song model
| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/api/projects/{id}/song` | `?version=` | `{version, song: SongModel}` |
| PUT | `/api/projects/{id}/song` | `{base_version, song, note?}` | `{version}`, 409 on stale base |
| GET | `/api/projects/{id}/song/versions` | | `[{version, created_by, note, created_at}]` |
| POST | `/api/projects/{id}/song/restore` | `{version}` | `{version}` (new version copying the old one) |

### Jobs
| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/api/projects/{id}/analyze` | `{asset_id, steps?: ["separate","rhythm","key","chords","sections"]}` | `Job` (202) |
| POST | `/api/projects/{id}/harmony` | `{lead_asset_id, chord_source: "song" \| "backing" \| "suggest", backing_asset_id?, arrangements?: 3}` | `Job` (202) |
| POST | `/api/projects/{id}/takes/check` | `{take_asset_id, part_id}` | `Job` (202) |
| POST | `/api/projects/{id}/master/check` | `{mix_asset_id, target: "youtube" \| "instagram" \| "custom", reference_asset_id?}` | `Job` (202) |
| POST | `/api/projects/{id}/exports` | `{items: ["chords_midi","stems","harmony_guides","lead","master"], arrangement_id?}` | `Job` (202) |
| POST | `/api/jobs/demo` | `{project_id?, steps?: 20, delay_s?: 0.1, fail?: false}` (Phase 0 only) | `Job` (202) |
| GET | `/api/jobs/{job_id}` | | `Job` |
| GET | `/api/projects/{id}/jobs` | | `[Job]` |
| POST | `/api/jobs/{job_id}/cancel` | | `Job` |

`Job = {id, project_id, kind, status, progress, step, result, error, device, created_at, started_at, finished_at}`

### Exports
| Method | Path | Returns |
|---|---|---|
| GET | `/api/exports/{asset_id}/download` | zip file |
| POST | `/api/exports/{asset_id}/reveal` | opens the folder in Windows Explorer |

### Chat
| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/api/chat` | `{project_id?, message}` | SSE stream: `text`, `tool_start`, `tool_result`, `confirm_request`, `usage`, `done`, `error` events |
| POST | `/api/chat/confirm` | `{request_id, approved}` | resumes the pending tool |
| GET | `/api/projects/{id}/chat` | | `[ChatMessage]` (display form) |
| DELETE | `/api/projects/{id}/chat` | | 204 |

### Profile and settings
| Method | Path | Body | Returns |
|---|---|---|---|
| GET / PUT | `/api/profile` | `SingerProfile` | `SingerProfile` |
| GET / PATCH | `/api/settings` | partial map | settings map |
| GET | `/api/health` | | `{ok, version, cuda: bool, device_name}` |

## 4. Job kinds

| Kind | Steps (progress text) | Writes |
|---|---|---|
| `demo` | counts to 100% (Phase 0 only) | nothing |
| `analyze_song` | decoding → separating → beats → key → chords → sections | stems (assets), new song version |
| `harmonize` | pitch → notes → chords → arrangements → previews | preview/guide assets, new song version |
| `check_take` | aligning → pitch → timing → report | report in job result, take track in song |
| `master_check` | measuring → (matching) → rendering | master asset, measurements in song |
| `export` | collecting → rendering MIDI → copying WAV → zipping | `export_pack` asset |

## 5. Agent tools (Producer Chat)

Each tool is a thin wrapper over the same service the REST route uses. All use `strict: true` schemas.

| Tool | Purpose | Confirmation |
|---|---|---|
| `get_song_summary(project_id)` | Key, tempo, sections, chord progression per section, measurements | no |
| `get_singer_profile()` | Range, keys, notes | no |
| `start_analysis(project_id, asset_id)` | Queue `analyze_song` | no |
| `get_job(job_id)` | Progress/result | no |
| `edit_chords(project_id, edits[])` | Change chord labels/times → new version | no (revertible) |
| `edit_sections(project_id, edits[])` | → new version | no (revertible) |
| `explain_chord(project_id, chord_id)` | Roman numeral, function, why it fits | no |
| `start_harmony(project_id, lead_asset_id, chord_source)` | Queue `harmonize` | no |
| `tweak_arrangement(project_id, arrangement_id, instruction)` | Structured edit (drop part, change interval in region) → new version | no (revertible) |
| `start_export(project_id, items[])` | Queue `export` | no |
| `update_singer_profile(fields)` | Save profile changes | yes |
| `delete_project(project_id)` | Soft delete | **yes** |
