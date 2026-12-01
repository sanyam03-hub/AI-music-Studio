# Phases

The build order. Each phase ends with something the singer can use, and an exit check that proves it works. Work top to bottom; a phase starts only when the previous exit check passes (unless marked independent).

Difficulty: ● low, ●● medium, ●●● high.

---

## Phase 0: Spine ●
**Goal:** the skeleton every module hangs on, proven end to end with a fake analysis.

- [x] Backend project (`uv`, Python 3.11, FastAPI, ruff, pytest) and `uv run studio` entry point
- [x] Config from `.env`; data folder layout (`data/studio.db`, `data/projects/`)
- [x] SQLite + SQLAlchemy models + first Alembic migration (run automatically at startup)
- [x] Song model v1 in Pydantic (key, tempo map, beats, sections, chords; confidence and source on detected values)
- [x] Projects API: create, list, get, rename, soft delete
- [x] Upload API: validate, decode to WAV with ffmpeg, store as immutable asset, probe duration/sample rate
- [x] Audio streaming endpoint with HTTP Range (for the waveform), plus waveform peaks
- [x] Job queue: worker thread, progress, cancel, failure handling; a `demo` job kind
- [x] Song API: get current/any version, save edited version (optimistic version check), list/restore versions
- [x] MIDI export of a chord timeline (pretty_midi), round-trip tested; download at `/song/chords.mid`
- [x] Frontend: Vite + React + TS + Tailwind with `Design.md` tokens; project list, create, upload, waveform player, chords → MIDI, demo job
- [ ] Task (human): update the NVIDIA driver to a version that supports CUDA 12 wheels; confirm `torch.cuda.is_available()`

**Exit check:** create a project, upload a WAV, see and play its waveform, run the demo job with live progress, export a hand-typed chord list as MIDI and open it in FL Studio at the right tempo.

---

## Phase 1: Song Analyzer ●●
**Goal:** upload a song, get a trustworthy chord timeline you can play along with.

- [x] 1a. Rhythm: beats, downbeats, tempo map, time signature (Beat This!, ADR 0001; one tempo/meter per song for now)
- [x] 1b. Key with confidence and alternative (Krumhansl-Kessler profiles on chroma; confidence to be calibrated in 1c)
- [x] `analyze_song` job + `POST /analyze` + merge rule (edited values kept) + Analyze button and key/BPM summary
- [ ] 1c. **Chord model bake-off**: evaluate 2–3 chord recognisers on 10 songs the user knows (annotations in `eval/`, mir_eval metrics); pick one and record it as an ADR
- [ ] 1d. Stem separation (Demucs, chunked, cached) feeding chords and later modules
- [ ] 1e. Sections (boundaries + labels)
- [ ] 1f. Analyzer screen: waveform + chord lane + section lane synced to playback; confidence marks
- [ ] 1g. Click a chord: hear it (Tone.js, choose instrument), see it on the piano
- [ ] 1h. Edit chords, sections, key, tempo; edits saved as versions and never overwritten
- [ ] 1i. Export chords MIDI + stems into an export pack

**Exit check:** on 3 of the user's songs, the chord timeline needs ≤ 1 fix per 8 bars after the chosen model; exported MIDI lines up with the song in FL.

Risks: chord accuracy on the user's genres (mitigated by the bake-off and the edit UI); separation time on 4 GB (chunking, caching, CPU fallback).

---

## Phase 2: Producer Chat v1 ●●
**Goal:** the friend-like agent exists and can drive the Analyzer.

- [ ] Chat panel (streaming via SSE), message history per project
- [ ] Claude Tool Runner with tools: get song summary, run analysis, edit chord/section, explain chord, export
- [ ] Singer profile (range, comfortable keys, voice notes), editable in settings, used in prompts
- [ ] Confirmation flow for destructive tools
- [ ] Prompt caching and token/cost display per session

**Exit check:** "What's the progression in the chorus and why does it work?" gets a correct, beginner-friendly answer grounded in the song model; "change bar 12 to Am" creates a revertible version.

---

## Phase 3: Harmony Studio ●●●
**Goal:** upload your vocal, get 3–4 harmony arrangements you can hear, choose and record.

- [ ] 3a. Vocal f0 (RMVPE) → note segmentation → editable notes lane
- [ ] 3b. Chord source: from analysed backing track, from the song, or suggested from the melody (2–3 options) for free recordings
- [ ] 3c. Harmony engine: chord- and scale-aware candidates per melody note, voice-leading cost, range limits from the singer profile, rules for passing notes and sustained notes
- [ ] 3d. Arrangement templates: thirds above/below, sixths, octave layer, fifths, sustained pads, response fills, doubles; 3–4 arrangements per song
- [ ] 3e. Previews: MIDI guide tone (FluidSynth) and pitch-shifted lead (Rubber Band, formant-preserving)
- [ ] 3f. Harmony screen: parts as lanes with entry/exit markers; solo / all / with lead
- [ ] 3g. Export guide pack (per-part WAV + MIDI, lead, chords, README)
- [ ] 3h. Agent tools: propose, explain and tweak arrangements

**Exit check:** for 2 of the user's recordings (one over karaoke, one free), at least one arrangement is liked and recorded in FL using the guide pack.

---

## Phase 4: Take Checker + Mastering Check ●●
**Goal:** check recorded harmonies and get a song ready for YouTube and Instagram.

- [ ] 4a. Align a take to its guide/lead (cross-correlation + DTW)
- [ ] 4b. Per-note pitch error (cents) and per-phrase timing error report, with fix suggestions
- [ ] 4c. Takes organised and labelled per part
- [ ] 4d. Loudness, true peak, clipping, dynamic range, tonal balance, stereo width
- [ ] 4e. YouTube / Instagram presets (−14 LUFS, −1 dBTP) and reference-based master (Matchering)
- [ ] 4f. Before/after A/B with level matching; user approves the export

**Exit check:** a real take gets a report the user agrees with; a mastered song measures within ±1 LU of target with no true-peak overs.

---

## Phase 5: Beat and Arrangement Studio ●●●
**Goal:** create drum, bass and keys parts as MIDI that follow the song.

- [ ] Pattern library (drums per style, time signature, swing) and humanisation
- [ ] Prompt → structured parameters (agent) → deterministic MIDI rendering
- [ ] Chord-following bass, keys and pad parts per section; energy per section
- [ ] Manual controls (BPM, meter, swing, instruments, sections)
- [ ] Reference feel extraction (tempo, groove density, energy), never melody/chords
- [ ] Preview render; MIDI per instrument into the export pack
- [ ] Optional: AI audio loops via a model/API whose output licence allows publishing

**Exit check:** "slow 4/4 acoustic pop, minimal verse, bigger chorus" produces a MIDI arrangement that plays correctly in FL over the user's chords.

---

## Phase 6: Mix Assistant ●●●
**Goal:** understandable, previewable mix suggestions for FL Studio.

- [ ] Stem analysis: masking between tracks, harshness/sibilance, levels, dynamics, noise
- [ ] Chain proposals per channel mapped to FL stock plugins with exact settings
- [ ] Preview render with Pedalboard; before/after
- [ ] Learning mode explanations (what, why, which frequencies, what to tweak in FL)
- [ ] Reference comparison (vocal presence, balance, width, energy)
- [ ] Vocal cleanup helpers (noise reduction, alignment of doubles)

**Exit check:** applying the suggested chain in FL audibly improves a real mix, and the user can explain why.

---

## Later (unscheduled)
- Demos sung in the user's own voice (voice conversion trained on their vocals)
- FL Studio live link (piano-roll scripts, MIDI scripting)
- Custom-trained chord model on the user's corrected timelines
- Voice instructions (speech to text) in the chat
