# Memory

The project's working memory for AI agents. Read first, update last. Keep it short: current truth only; history lives in git.

## Status

- **Current phase:** Phase 0 (Spine), starting.
- **Last updated:** 2026-12-01

## Done

- Planning docs written: PRD, TRD, Architecture, Rules, Phases, Design, Testing, Security, Database, Backend-Schema.
- Repo initialised (`main`), Matt Pocock skills configured (local markdown tracker in `.scratch/`, default triage labels, single-context domain docs).
- Phase 0 backend, first slices (TDD, 20 tests green, ruff clean):
  - `backend/` uv project (src layout, Python 3.11). Run tests: `cd backend && uv run pytest`. Run server: `uv run studio` (127.0.0.1:8000, data in repo `data/` or `STUDIO_DATA_DIR`).
  - `domain/theory.py`: `chord_pitches(label, octave)` (Harte labels, slash bass, `N`, ValueError on bad labels).
  - `domain/song_model.py`: song model v1 exactly as Backend-Schema §2.
  - `services/export/midi.py`: `export_chords_midi(song, path)`; first tempo only, 120 BPM for free time.
  - `db.py` (SQLAlchemy, SQLite WAL; tables `projects`, `song_versions`), `errors.py` (`{error, message, detail}`), `main.py` (`create_app(data_dir)`): projects CRUD + soft delete, song GET/PUT with 409 on stale `base_version`.
- Agreed test seams (with the user): chord spelling, chord MIDI export, HTTP API. Merge-rule tests deferred to Phase 1.

## In progress

- Phase 0 backend: remaining API surface.

## Next

1. Song versions list/restore; Alembic migrations (replace `create_all`); `.env` config.
2. Upload API (ffmpeg decode, immutable assets, `assets` table), audio streaming with Range, waveform peaks.
3. Job queue (worker thread, `jobs` table, demo job, cancel, restart → failed).
4. Move routes from `main.py` into `api/` modules once a second route group lands.
5. Phase 0 frontend: Vite + React + Tailwind tokens, project list, upload, waveform player.
6. Human task: update NVIDIA driver (512.74 is too old for CUDA 12 PyTorch wheels).

## Decisions (with reasons)

- Personal use only, never sold → non-commercial *analysis* models are fine; anything ending up in published audio must allow commercial use (YouTube monetisation counts).
- FL Studio is the studio; the app never records or writes `.flp` files.
- Time is stored in seconds; beats derived from the tempo map (free-time vocals have no grid).
- Agent: Claude Messages API + Tool Runner, `claude-opus-5-5`, running locally (tools touch local audio/GPU).
- Layout default: studio screens with an always-open chat panel (user hasn't chosen chat-first vs screens-first yet).
- Python 3.11 via `uv` (3.13 is the system default; audio ML libs prefer 3.11).

## User facts

- Singer; records freely, over own beats, and over karaoke, via an audio interface into FL Studio.
- FL Studio beginner (recording + reverb). Posts to Instagram and YouTube.
- Windows 11, GTX 1650 4 GB (FP32 only), Python 3.11/3.13, Node 22, ffmpeg 9, uv installed.

## Gotchas

- A `graft/` folder (code-search tool cache) appears in the repo root; it is gitignored.
- A hook asks for a short fact statement before creating new files; state callers, duplicates, data shapes and the user's instruction, then retry.
- MIDI stores tempo as whole µs per beat: read-back BPM differs by ~1e-4 (tests use abs=0.01).
- Use `httpx2` (not `httpx`) for FastAPI's TestClient; plain httpx raises a Starlette deprecation warning.
- Another hook blocks `curl` in Bash; smoke-test the server with Python `urllib` instead.

## Ideas / later

- (empty)
