# Architecture

How the app is put together: components, data flow, folder structure and the key design decisions. Stack details and model choices live in `TRD.md`; data shapes in `Backend-Schema.md` and `Database.md`.

## 1. Big picture

```
┌──────────────────── Browser: React app (localhost:5173) ───────────────────┐
│  Projects │ Analyzer │ Harmony │ Takes │ Master │ (Mix, Beats later)       │
│  Waveform + chord/section lanes · Piano · Transport │ Producer Chat panel  │
└────────────┬─────────────────────────────────────────────┬──────────────────┘
             │ REST (JSON), audio streams                   │ SSE (chat stream)
┌────────────▼─────────────────────────────────────────────▼──────────────────┐
│ FastAPI backend (127.0.0.1:8000)                                             │
│   api/        HTTP routes: thin, validate, call services                     │
│   agent/      Producer Chat: Claude Tool Runner over the same services       │
│   jobs/       Worker thread: runs long services, records progress            │
└────────────┬─────────────────────────────────────────────────────────────────┘
             │ plain Python calls
┌────────────▼─────────────────────────────────────────────────────────────────┐
│ services/  (the tool layer: deterministic, testable, no HTTP, no LLM)        │
│   analysis/   separate · rhythm · key · chords · sections · pitch            │
│   harmony/    melody→notes · chord suggestions · harmonizer · previews       │
│   takes/      align · pitch/timing report                                    │
│   master/     loudness · true peak · reference match                         │
│   export/     MIDI · WAV · FL export pack                                    │
│   domain/     song model (Pydantic) · music theory                           │
└────────────┬───────────────────────────────┬─────────────────────────────────┘
             │                               │
┌────────────▼──────────────┐   ┌────────────▼──────────────┐   ┌──────────────┐
│ SQLite  data/studio.db    │   │ Files  data/projects/<id>/│──▶│ FL Studio    │
│ projects, song versions,  │   │ audio assets (immutable), │   │ drag in MIDI │
│ assets, jobs, chat, cache │   │ previews, export packs    │   │ & WAV        │
└───────────────────────────┘   └───────────────────────────┘   └──────────────┘
```

## 2. Design decisions

Each decision gets an ADR in `docs/adr/` when it is first challenged or extended.

1. **FL Studio is the studio.** We analyse, suggest, generate parts and check work. Recording, real instruments, plugins and the final mix happen in FL. The app never writes `.flp` files.
2. **One song model per project.** Key, tempo map, beats, sections, chords, melodies, arrangements: one versioned JSON document that every module reads and writes. Modules never keep private copies.
3. **Buttons and the agent call the same services.** The agent is a convenience layer; every agent action is also reachable from the UI.
4. **Code decides music; the LLM explains and chooses.** Which harmony note fits is computed by the harmony engine. The LLM picks among options, explains them and turns prompts into parameters. It never sees raw audio.
5. **Time is stored in seconds; beats are derived.** Audio is the truth, and free-time recordings have no grid. The tempo map (when one exists) converts seconds ↔ beats/bars for display and MIDI export.
6. **Assets are immutable.** Uploads and generated audio are never overwritten. A processed file is a new asset that points to its parent.
7. **Every change is a new song version.** Edits, detections and agent changes create versions with a `created_by`. Undo = restore a version.
8. **Detected vs edited.** Each detected value carries `confidence` and `source`. User edits (`source: edited`) are never overwritten by re-analysis.
9. **One heavy job at a time.** A single worker thread owns the GPU. Light jobs still queue behind it; that is acceptable for one user.
10. **Analysis results are cached by content hash** (`sha256` of the audio + analyzer name + version + params).

## 3. Data flows

### 3.1 Analyse a song
```
upload → assets row + file saved (data/projects/<id>/assets/<asset_id>.wav, decoded via ffmpeg)
POST /analyze → job queued
worker: separate (cache) → rhythm (beats, downbeats, tempo, meter)
        → key → chords (on harmonic stems) → sections
        → merge into a new song version (keeps all `edited` values)
UI polls job → fetches song → renders lanes
```

### 3.2 Harmonise a vocal
```
upload lead vocal (+ backing track, or reuse analysed song)
POST /harmony → job
worker: f0 (RMVPE) → notes → chords: from backing | from song | suggest from melody
        → harmonizer builds 3–4 arrangements (range-limited by singer profile)
        → render previews: MIDI guide (FluidSynth) + pitch-shifted lead (Rubber Band)
        → new song version with arrangements; preview assets saved
UI: play parts solo/together/with lead → user accepts one → export pack
```

### 3.3 Producer Chat turn
```
UI POST /chat (SSE) → agent builds context: system prompt + tool list (cached)
      + compact song summary + singer profile + recent messages
→ Claude Tool Runner loop: tool_use → our service (or job) → tool_result
→ streamed text to UI; any song change shows as a new version the user can revert
Destructive tools (delete, overwrite) return "needs confirmation" → UI asks the user
```

### 3.4 Export to FL Studio
```
POST /exports {items} → job → data/projects/<id>/exports/<timestamp>/
   song.mid (tracks: chords, bass, melody, harmony parts)
   wav/ lead.wav, harmony_1_third_above_guide.wav, ... (24-bit, start at 0:00)
   README.txt (where each file goes, project tempo, key)
   mix-notes.txt (when the Mix Assistant produced settings)
→ zipped asset for download; folder also opens in Explorer
```

## 4. Folder structure

```
AI music Studio/
├── CLAUDE.md                 agent entry point
├── docs/                     PRD, TRD, Architecture, Rules, Phases, Design, Memory,
│   ├── agents/               Testing, Security, Database, Backend-Schema
│   └── adr/                  decision records (created when needed)
├── backend/
│   ├── pyproject.toml        uv-managed; Python 3.11
│   ├── alembic.ini
│   ├── migrations/           Alembic versions
│   ├── src/studio/           (uv src layout)
│   │   ├── main.py           FastAPI app factory, lifespan (DB, worker)
│   │   ├── config.py         settings from env (.env), paths
│   │   ├── errors.py         domain exceptions → HTTP problem responses
│   │   ├── api/              routes_projects, routes_assets, routes_song,
│   │   │                     routes_jobs, routes_exports, routes_chat, routes_profile
│   │   ├── db/               models.py (SQLAlchemy), session.py, repo functions
│   │   ├── jobs/             queue.py (worker thread), registry of job kinds
│   │   ├── domain/           song_model.py (Pydantic), theory.py (notes, chords, keys)
│   │   ├── services/
│   │   │   ├── audio_io.py   decode/encode, probe, resample
│   │   │   ├── analysis/     separation.py, rhythm.py, key.py, chords.py,
│   │   │   │                 sections.py, pitch.py
│   │   │   ├── harmony/      notes.py, chord_suggest.py, engine.py, previews.py
│   │   │   ├── takes/        align.py, report.py
│   │   │   ├── master/       loudness.py, match.py
│   │   │   └── export/       midi.py, pack.py
│   │   └── agent/            orchestrator.py, tools.py, prompts.py
│   └── tests/
│       ├── unit/             theory, harmony engine, midi, song model
│       ├── integration/      API + DB + worker with synthetic audio
│       └── fixtures/         generators for synthetic test audio
├── frontend/
│   ├── package.json, vite.config.ts, tsconfig.json
│   └── src/
│       ├── main.tsx, App.tsx, routes
│       ├── lib/              api client, types (generated from OpenAPI), audio helpers
│       ├── components/       Waveform, ChordLane, SectionLane, Piano, Transport,
│       │                     ConfidenceBadge, JobProgress
│       ├── features/         projects/, analyzer/, harmony/, takes/, master/, chat/
│       └── styles/           tokens.css (from Design.md), index.css
├── eval/                     accuracy harness; eval/songs/ is gitignored
├── fl-template/              README: how to build the FL Studio template once
├── .scratch/                 local issue tracker
└── data/                     gitignored: studio.db, projects/, models/, cache/
```

Rules of placement:
- `services/` never imports from `api/`, `agent/` or `db/`. Services take and return domain objects and file paths.
- `api/` and `agent/` are the only callers of services; `jobs/` runs them.
- Frontend `features/<module>/` owns its screens and hooks; shared UI goes in `components/`.

## 5. Runtime

- `uv run studio` starts FastAPI on `127.0.0.1:8000`, runs migrations, starts the worker.
- `npm run dev` in `frontend/` starts Vite on `localhost:5173`, proxying `/api` to the backend.
- Later: one launcher script starts both and opens the browser.

## 6. FL Studio integration (what is and isn't possible)

| Capability | Status |
|---|---|
| Multi-track MIDI import | Supported: our main hand-off |
| WAV stems/guides aligned at 0:00 | Supported: drag into the playlist |
| FL template with mixer routing matching export names | User builds once; documented in `fl-template/` |
| Mix settings for FL stock plugins | As written per-channel notes + audible preview |
| Piano-roll Python scripts (`.pyscript`) generating notes inside FL | Possible later (P2) |
| MIDI scripting via a virtual MIDI port (mixer volume/pan) | Possible later, limited |
| Writing `.flp` files or third-party plugin settings | Not supported (proprietary, fragile) |
