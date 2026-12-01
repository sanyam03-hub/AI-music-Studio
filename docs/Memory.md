# Memory

The project's working memory for AI agents. Read first, update last. Keep it short: current truth only; history lives in git.

## Status

- **Current phase:** Phase 1 (Song Analyzer). Phase 0 exit check passed (user confirmed, 2026-12-01). NVIDIA driver still 512.74, so PyTorch is the CPU build.
- **Phase 1 so far:** 1a rhythm (Beat This!, ADR 0001) and 1b key written test-first; `analyze_song` job, `POST /api/projects/{id}/analyze`, merge rule (`domain/merge.py`) and the frontend Analyze panel done. Agreed Phase 1 seams: analysis on generated audio (`tests/synth.py`), analyze job over HTTP, edits survive re-analysis.
- **Verified:** 47 backend tests green with the real Beat This! model (weights in `data/models/` for the app, `backend/.pytest_cache/d/models/` for tests; sha256 in each `manifest.json`).
- **Next in Phase 1:** 1c chord bake-off (needs ~10 songs the user knows, with correct chords, in `eval/`), 1d Demucs stems, 1e sections, 1f chord/section lanes on the waveform, 1g hear a chord + piano, 1h editing, 1i export pack. Not yet tried on one of the user's real songs.
- **Last updated:** 2026-12-01

## Done

- Planning docs written: PRD, TRD, Architecture, Rules, Phases, Design, Testing, Security, Database, Backend-Schema.
- Repo on GitHub (`origin`, branch `main`); Matt Pocock skills configured (local markdown tracker in `.scratch/`, default triage labels, single-context domain docs).
- Backend (`backend/`, uv, Python 3.11; 38 tests green, ruff clean). Run tests: `cd backend && uv run pytest`. Run server: `uv run studio` (127.0.0.1:8000, data in repo `data/` or `STUDIO_DATA_DIR`).
  - `domain/theory.py` chord spelling; `domain/song_model.py` song model v1; `services/export/midi.py` chord MIDI.
  - `services/audio_io.py`: ffmpeg decode to 24-bit WAV (arg list, 300 s timeout), probe, waveform peaks.
  - `api/`: `routes_projects` (projects, song get/put/versions/restore, `chords.mid`), `routes_assets` (upload with 500 MB limit, list, get, Range audio, peaks, soft delete), `routes_jobs` (demo job, get, list, cancel). `api/deps.py` gives `Db` and `DataDir`.
  - `jobs/queue.py`: one worker thread (`JobWorker`), atomic status transitions, cancel for queued and running jobs, unfinished jobs fail on restart. `jobs/kinds.py` holds the registry (`demo` only).
  - `db.py`: tables `projects`, `song_versions`, `assets`, `jobs`; `make_session_factory` runs Alembic `upgrade head` at startup. Migrations live in `src/studio/migrations/` (new one: see the docstring in `env.py`; `alembic check` shows drift).
  - Settings: `main()` reads the repo-root `.env` (`STUDIO_DATA_DIR`, `STUDIO_MAX_UPLOAD_MB`, later `ANTHROPIC_API_KEY`); real env vars win. Agents can't create `.env*` files (permission deny rule), so the settings list lives in the `main()` docstring.
- Frontend (`frontend/`, Vite 8 + React 19 + TS 7 + Tailwind 4 + TanStack Query 5 + wavesurfer.js 8; fonts bundled). Run: `cd frontend && npm run dev` (127.0.0.1:5173, proxies `/api` to :8000). Screens: project sidebar, upload + waveform player, chord text → save → MIDI download, demo job progress. Checked in the browser: create, save chords, upload (generated WAV), play, Range 206, MIDI download, demo job progress and failure.
- Agreed test seams (with the user): chord spelling, chord MIDI export, HTTP API. Merge-rule tests deferred to Phase 1.

## Next

1. (Phase 0 code is complete: 38 tests green.)
2. Phase 0 exit check, done by the user: upload a real song through the UI file picker (the browser test generated its WAV in-page), open the downloaded `chords.mid` in FL Studio and check the tempo.
3. Human task: update the NVIDIA driver (512.74 is too old for CUDA 12 PyTorch wheels).
4. Then Phase 1. The user approved PyTorch (CPU build until the driver update), Demucs, a beat model (Beat This! or all-in-one) and librosa.

## Decisions (with reasons)

- Personal use only, never sold → non-commercial *analysis* models are fine; anything ending up in published audio must allow commercial use (YouTube monetisation counts).
- FL Studio is the studio; the app never records or writes `.flp` files.
- Time is stored in seconds; beats derived from the tempo map (free-time vocals have no grid).
- Agent: Claude Messages API + Tool Runner, `claude-opus-5-5`, running locally (tools touch local audio/GPU).
- Layout default: studio screens with an always-open chat panel (user hasn't chosen chat-first vs screens-first yet).
- Python 3.11 via `uv` (3.13 is the system default; audio ML libs prefer 3.11).
- Uploads are decoded to 24-bit WAV at the source's rate and channel count; the original upload bytes are not kept (sha256 recorded).
- Chords MIDI is a direct download for Phase 0; the export-pack job (Backend-Schema §3 Exports) replaces it in Phase 1i.

## User facts

- Singer; records freely, over own beats, and over karaoke, via an audio interface into FL Studio.
- FL Studio beginner (recording + reverb). Posts to Instagram and YouTube.
- Windows 11, GTX 1650 4 GB (FP32 only), Python 3.11/3.13, Node 22, ffmpeg 9, uv installed.

## Gotchas

- A `graft/` folder (code-search tool cache) appears in the repo root; it is gitignored.
- A hook asks for a short fact statement before creating or first editing each file; state callers, duplicates, data shapes and the user's instruction, then retry the same call.
- MIDI stores tempo as whole µs per beat: read-back BPM differs by ~1e-4 (tests use abs=0.01).
- Use `httpx2` (not `httpx`) for FastAPI's TestClient; plain httpx raises a Starlette deprecation warning.
- Another hook blocks `curl` in Bash; smoke-test with Python `urllib` or `fetch` in the browser.
- Tailwind v4: CSS-variable classes are `rounded-(--radius-card)`, not `rounded-[--radius-card]` (the bracket form silently does nothing).
- The frontend tsconfig has `erasableSyntaxOnly`: no constructor parameter properties or enums.
- Stopping `npm run dev` as a background task can leave `node vite.js` listening on 5173; check the port.
- Python's default Windows cert store rejects cloud.cp.jku.at (expired Let's Encrypt chain); `services/model_store.fetch_model` verifies with `certifi` instead. Never disable TLS checks.
- PyPI's Windows `torch` wheels are CPU-only. For the GPU build after the driver update, add a uv index for `https://download.pytorch.org/whl/cu126` with `torch`/`torchaudio` sources (pyproject has none yet).
- Synthetic test beats need a clear bar (crash on 1, syncopated kick); a plain kick-snare loop is honestly 2/4 and Beat This! says so.
- librosa's import pulls in `audioread`, which prints Python 3.13 deprecation warnings; harmless.

## Ideas / later

- Cache waveform peaks per asset if long songs feel slow (`compute_peaks` reads the whole file each request).
