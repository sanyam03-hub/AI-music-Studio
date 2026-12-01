# TRD: AI Music Studio

Technical requirements: platform, stack, models, accuracy expectations and non-functional targets. Product intent lives in `PRD.md`; component layout in `Architecture.md`.

## 1. Platform

| Item | Value |
|---|---|
| OS | Windows 11 (native). WSL2 only if a dependency cannot run natively. |
| CPU / RAM | Laptop CPU, 16 GB RAM assumed |
| GPU | NVIDIA GTX 1650, 4 GB VRAM, Turing (sm_75), no tensor cores |
| GPU driver | **512.74 installed: too old for current PyTorch CUDA 12 wheels. Must be updated before Phase 1** (task in `Phases.md`). |
| Python | 3.11 (installed; best compatibility with audio ML libraries). Managed with `uv`. |
| Node | 22 LTS (installed) |
| ffmpeg | 9.0 (installed, on PATH) |
| DAW | FL Studio (user's install) |

### GPU rules
- Run every model in **FP32**. GTX 16-series cards have known numeric problems in FP16.
- One GPU job at a time (4 GB VRAM). Separation uses chunked processing.
- Every GPU step has a CPU fallback that is slower but correct. The UI says when it fell back.

## 2. Stack

| Layer | Choice | Why |
|---|---|---|
| Backend | Python 3.11, FastAPI, Uvicorn | All audio ML is Python |
| Data validation | Pydantic v2 | Song model and API schemas |
| Database | SQLite (WAL mode) via SQLAlchemy 2.0 + Alembic | Single user, single file, real migrations |
| Background jobs | In-process worker thread + `jobs` table | Long jobs (minutes); no Redis needed |
| Audio I/O | soundfile, ffmpeg (decode anything to WAV) | |
| DSP | numpy, scipy, librosa | Features, onsets, chroma |
| Pitch/time shift | Rubber Band (`pyrubberband` + CLI) | Formant-preserving harmony previews |
| Effects rendering | Pedalboard (Spotify) | Mix and master previews |
| MIDI | pretty_midi (writes), mido (low level) | |
| Music theory helpers | own `theory` module; music21 only if needed | Keep the core small and testable |
| Preview synth | FluidSynth + a free General MIDI SoundFont | Previews only; FL supplies real sounds |
| Frontend | React 19 + TypeScript (strict) + Vite | |
| UI styling | Tailwind CSS v4 | Design tokens from `Design.md` |
| Waveform | wavesurfer.js v7 (+ regions plugin) | Chord and section lanes |
| Browser audio | Tone.js | Chord playback, guide tones |
| Server state | TanStack Query | Caching, polling jobs |
| Agent | Claude API, Python `anthropic` SDK, Tool Runner | See §5 |
| Tests | pytest, mir_eval, Vitest, Testing Library, Playwright (later) | See `Testing.md` |
| Lint/format | ruff, pyright (basic), ESLint, Prettier | |

## 3. Models and analysis tools

All licence and availability facts below are **to verify at install time**: open the model's repository and record the licence in this table before using it. Personal use makes non-commercial analysis models acceptable. Anything whose **output ends up in a published song** must allow commercial use.

| Task | Primary | Fallback / alternative | Licence (verify) | Runs on 1650? |
|---|---|---|---|---|
| Stem separation | Demucs `htdemucs` / `htdemucs_ft` | RoFormer vocal models via `audio-separator` (small chunks) | MIT code; weights per model | Yes, chunked; CPU fallback |
| Beats, downbeats, sections | `all-in-one` (mir-aidj) | Beat This! + librosa segmentation | MIT | Yes |
| Key | librosa chroma + Krumhansl/Temperley profiles | Essentia KeyExtractor (needs WSL2) | ISC / AGPL | CPU |
| Chords | **Evaluated in Phase 1**: madmom CNN chords, BTC transformer, Chordino (NNLS) | Template matching on chroma (baseline) | BSD code / NC weights; MIT; GPL | CPU/GPU |
| Vocal pitch (f0) | RMVPE | torchcrepe, librosa pYIN | MIT / MIT / ISC | Yes |
| Notes from pitch | own segmentation (onsets + stable-pitch regions) | — | ours | CPU |
| Polyphonic audio → MIDI | Basic Pitch (Spotify) | — | Apache-2.0 | CPU |
| Mastering match | Matchering | own EQ-curve match | GPL-3 | CPU |
| Loudness | pyloudnorm (+ 4× oversampling for true peak) | — | MIT | CPU |
| Noise reduction | DeepFilterNet | noisereduce | MIT/Apache; MIT | Yes |
| Voice demo in own voice (P2) | RVC-style voice conversion | — | varies | Training slow on 4 GB |
| Audio loop generation (P2) | Stable Audio Open / ACE-Step / hosted API | — | check output rights | Mostly needs > 4 GB → hosted |

## 4. Accuracy expectations (be honest in the UI)

| Output | Expected quality | Consequence |
|---|---|---|
| Tempo / beats (steady pop) | ~90%+ correct | Show confidence; allow tap-tempo override |
| Time signature | 4/4 reliable; 3/4 vs 6/8 often confused | Ask the user when uncertain |
| Key | ~70–80% exact; relative major/minor confusion | Show alternative |
| Chords (maj/min) | ~80–85% of time correct on pop | Confidence + one-click fix |
| Chords (7ths, extended, inversions) | ~60–70% or worse | Simplify by default; "show extensions" toggle |
| Sections labels | Boundaries good, labels (verse vs chorus) moderate | Editable lane |
| Vocal pitch on a dry vocal | Very good | |
| Notes from pitch | ~80–90% right; vibrato/slides cause errors | Editable piano roll |
| Melody from a full mix | Noticeably worse (reverb, doubles) | Prefer the dry lead |
| Pitch-shifted harmony preview | Good to a 4th, artifacts at 6ths/octaves | Label as "preview", not final |
| Automatic mixing | Not professional quality | Suggestions + previews, user decides |
| Reference mastering | Good | User approves |

Every detected value stores `confidence` (0–1) and `source` (`detected`, `edited`, `suggested`). Values below 0.5 confidence are visibly marked.

## 5. Agent (Producer Chat)

- **API surface:** Claude Messages API with user-defined tools, using the Python SDK's beta Tool Runner (`client.beta.messages.tool_runner`). The loop runs in our FastAPI process because every tool touches local audio files and the local GPU. (Managed Agents was considered; rejected because tools must run on this laptop and we want no server-side session history.)
- **Model:** `claude-opus-5-5` (default; $4 / $20 per million input/output tokens, as of Nov 2026). Thinking is adaptive and cannot be disabled; use `output_config.effort = "low"` for casual chat, `"medium"` (the default) for planning tasks. The user may switch to `claude-sonnet-5-5` ($2 / $10) in settings.
- **Streaming:** always stream responses to the UI. Set `eager_input_streaming: true` on tools and validate each tool input against its schema before running it.
- **Refusal fallback:** send beta `server-side-fallback-2026-07-01` with `fallbacks: "default"`; check `stop_reason` before reading content.
- **Tool choice:** `auto` only (forced tool choice returns 400 on this model). Tools use `strict: true`.
- **Caching:** stable system prompt + tool list first, with a cache breakpoint; the song model summary after it.
- **What the model sees:** the song model as compact JSON (chords, sections, key, measurements), the singer profile, and tool results. **Never raw audio.**
- **Cost estimate:** a chat turn of ~10k input and ~1k output tokens ≈ $0.06 before caching; a typical session well under $1.
- **Key:** `ANTHROPIC_API_KEY` in `.env` (or an `ant auth login` profile). Never sent to the browser.

## 6. Non-functional requirements

| Area | Requirement |
|---|---|
| Analysis time | 4-minute song, full analysis (separation + beats + key + chords + sections) under 3 min on the 1650; under 10 min on CPU |
| Harmony | 3 arrangements + previews for a 3-minute vocal under 2 min |
| UI responsiveness | Interactions under 100 ms; long work always runs as a job with progress |
| Playback | Chord highlight drift under 30 ms versus audio |
| Audio quality | Originals never modified; internal processing at the source sample rate, float32; exports 24-bit WAV (48 kHz or source rate) |
| Reliability | A crashed job never corrupts a project; jobs resume as `failed` with a readable error after restart |
| Storage | Analysis results cached by file hash; re-opening a project never re-analyses |
| Privacy | Audio never leaves the laptop. Only text/JSON goes to the Claude API. |
| Offline | Everything except the chat agent works without internet once models are downloaded |
| Extensibility | New analysis or generation features plug in as tools without changing the song model's core fields |

## 7. External services

| Service | Use | Cost |
|---|---|---|
| Claude API | Producer Chat | Pay per token (§5) |
| Model hubs (GitHub, Hugging Face) | One-time weight downloads | Free |

No other network calls.
