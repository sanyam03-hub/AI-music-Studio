# Database

Storage design: one SQLite file for structured data, plus a folder tree for audio. JSON shapes of the song model and API live in `Backend-Schema.md`.

## 1. Choices

- **SQLite** at `data/studio.db`, WAL mode, `foreign_keys=ON`. One user, one process: no server database needed.
- **SQLAlchemy 2.0** (typed ORM models) and **Alembic** migrations, applied automatically at startup.
- **Audio lives on disk**, never in the database. The database stores paths, hashes and metadata.
- The **song model** is stored as JSON text per version (it is read and written as a whole document, and its shape evolves with `schema_version`).
- Ids are UUID4 strings. Timestamps are UTC ISO-8601 strings with `Z` (e.g. `2026-12-01T10:15:00Z`).

## 2. Tables

### projects
| Column | Type | Notes |
|---|---|---|
| id | TEXT PK | UUID |
| title | TEXT NOT NULL | |
| current_version | INTEGER NOT NULL DEFAULT 0 | latest song_versions.version |
| created_at, updated_at | TEXT NOT NULL | |
| deleted_at | TEXT NULL | soft delete |

### song_versions
| Column | Type | Notes |
|---|---|---|
| project_id | TEXT FK → projects.id | |
| version | INTEGER | 1, 2, 3 ... per project |
| schema_version | INTEGER NOT NULL | song model schema |
| data | TEXT NOT NULL | song model JSON |
| created_by | TEXT NOT NULL | `user`, `agent`, `job:<kind>` |
| note | TEXT NULL | e.g. "Changed bar 12 to Am" |
| created_at | TEXT NOT NULL | |
| PK | (project_id, version) | |

### assets
| Column | Type | Notes |
|---|---|---|
| id | TEXT PK | UUID |
| project_id | TEXT FK | |
| kind | TEXT NOT NULL | see kinds below |
| path | TEXT NOT NULL | relative to `data/` |
| original_name | TEXT NULL | uploads only |
| sha256 | TEXT NOT NULL | content hash (cache key) |
| sample_rate | INTEGER NULL | audio only |
| channels | INTEGER NULL | |
| duration_s | REAL NULL | |
| parent_asset_id | TEXT NULL FK → assets.id | derived files |
| job_id | TEXT NULL FK → jobs.id | which job made it |
| label | TEXT NULL | e.g. "Harmony 1 – third above, take 2" |
| created_at | TEXT NOT NULL | |
| deleted_at | TEXT NULL | |

Asset kinds: `upload_song`, `upload_vocal`, `upload_backing`, `upload_take`, `upload_mix`, `stem_vocals`, `stem_drums`, `stem_bass`, `stem_other`, `preview`, `guide`, `master`, `export_pack`.

### jobs
| Column | Type | Notes |
|---|---|---|
| id | TEXT PK | UUID |
| project_id | TEXT NULL FK | |
| kind | TEXT NOT NULL | `analyze_song`, `harmonize`, `check_take`, `master_check`, `export`, `demo` |
| status | TEXT NOT NULL | `queued`, `running`, `done`, `failed`, `cancelled` |
| progress | REAL NOT NULL DEFAULT 0 | 0–1 |
| step | TEXT NULL | human text: "Separating vocals" |
| params | TEXT NOT NULL | JSON |
| result | TEXT NULL | JSON (e.g. new song version number, asset ids) |
| error | TEXT NULL | user-readable message |
| device | TEXT NULL | `cuda` / `cpu` |
| created_at, started_at, finished_at | TEXT | |

On startup, any job left `running` is set to `failed` with "Stopped because the app closed."

### analysis_cache
| Column | Type | Notes |
|---|---|---|
| key | TEXT PK | sha256(asset sha256 + analyzer + analyzer_version + params) |
| analyzer | TEXT NOT NULL | e.g. `chords.madmom`, `separation.htdemucs` |
| result | TEXT NOT NULL | JSON (or a list of asset ids for stems) |
| created_at | TEXT NOT NULL | |

### chat_messages
| Column | Type | Notes |
|---|---|---|
| id | TEXT PK | |
| project_id | TEXT NULL FK | NULL = general chat |
| role | TEXT NOT NULL | `user`, `assistant` |
| content | TEXT NOT NULL | full API content blocks as JSON (needed to replay tool use and thinking blocks unchanged) |
| input_tokens, output_tokens | INTEGER NULL | for cost display |
| created_at | TEXT NOT NULL | |

### singer_profile (single row, id = 1)
| Column | Type | Notes |
|---|---|---|
| lowest_note, highest_note | TEXT NULL | e.g. `A2`, `C5` (measured or entered) |
| comfortable_low, comfortable_high | TEXT NULL | |
| voice_type | TEXT NULL | free text |
| preferred_keys | TEXT NULL | JSON list |
| notes | TEXT NULL | free text the agent may read |
| updated_at | TEXT NOT NULL | |

### settings (key/value)
| key TEXT PK | value TEXT (JSON) |
Examples: `agent.model`, `agent.daily_limit_usd`, `export.sample_rate`.

## 3. Indexes

- `song_versions(project_id, version DESC)`
- `assets(project_id, kind)`, `assets(sha256)`
- `jobs(status, created_at)`, `jobs(project_id, created_at DESC)`
- `chat_messages(project_id, created_at)`

## 4. Files on disk

```
data/
├── studio.db
├── models/                    downloaded weights + manifest.json (source, licence, sha256)
├── cache/                     temp decode/resample files (safe to delete)
└── projects/<project_id>/
    ├── assets/<asset_id>.wav  decoded uploads, stems, previews, guides, masters
    └── exports/<YYYYMMDD-HHMMSS>/  export packs (+ .zip asset)
```

## 5. Concurrency and integrity

- Saving a song version requires `base_version == projects.current_version`; otherwise `409 ConflictingVersion` (protects against the agent and the UI editing at once).
- A job writes its new song version and assets in **one transaction** at the end, so a crash never leaves partial results.
- Files are written to a temp name and renamed into place.

## 6. Migrations

- Alembic autogenerate, then hand-check every migration.
- Song model shape changes: bump `schema_version` and add an upgrade function in `domain/song_model.py`; old versions are upgraded on read, never rewritten in place.
