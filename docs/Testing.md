# Testing

How we prove the app works: what is tested, with which tools, and what "done" means for a phase.

## 1. Layers

| Layer | Tool | What it covers | Speed |
|---|---|---|---|
| Unit | pytest | Music theory, harmony engine, note segmentation, song model merge/migrations, MIDI export, loudness maths | < 1 s each |
| Integration | pytest + FastAPI `TestClient` + temp SQLite | API contracts, upload → asset → job → song version, errors, version conflicts | seconds |
| Model wrappers | pytest, marker `slow` (and `gpu`) | Each analysis wrapper on synthetic audio: shapes, units, CPU fallback | minutes |
| Accuracy eval | `eval/` harness + mir_eval | Real-song accuracy for chords, beats, key, sections | manual run |
| Frontend unit | Vitest + Testing Library | Lanes, chord editor, piano, hooks | < 1 s each |
| End to end | Playwright (from Phase 1) | Upload → analyse → edit → export, on a short synthetic song | ~1 min |
| Listening check | Human (the singer) | Previews, harmonies, masters: does it *sound* right? | per phase exit |

Commands (once the projects exist):
- `uv run pytest` (unit + integration, skips `slow`/`gpu`)
- `uv run pytest -m slow` (model wrappers)
- `uv run python -m eval.run --task chords` (accuracy report)
- `npm test` in `frontend/`

## 2. Synthetic test audio (no copyrighted files in the repo)

Fixtures are **generated in code** so expected answers are known exactly:
- Chord progressions rendered with FluidSynth or additive sine tones at a known BPM, key and meter (e.g. C–G–Am–F at 90 BPM, 4/4).
- Click tracks for beat/downbeat tests, including tempo changes and 3/4.
- Sung-like test vocals: sine/sawtooth with vibrato, slides and gaps following a known melody, for pitch and note segmentation.
- A "take" generator: the guide melody with injected timing offsets and pitch errors, for the Take Checker.
- Loudness fixtures: pink noise at known LUFS; inter-sample peaks for true-peak tests.

Generators live in `backend/tests/fixtures/`; outputs are cached in a temp folder, never committed.

## 3. Accuracy evaluation (real songs)

- The user places 10 songs they know in `eval/songs/` (gitignored) and we write reference annotations together (`eval/annotations/<song>.json`: chords with times, key, BPM, sections), seeded from the app's own output and corrected by ear.
- Metrics (mir_eval): chords **WCSR majmin** and **sevenths**, segmentation quality; beats **F-measure**; key **weighted score**; sections boundary **hit rate @ 0.5 s**.
- Each run writes `eval/reports/<date>-<task>.md`. Phase 1's chord bake-off decision cites one of these reports.
- Target for the chosen chord model: WCSR majmin ≥ 0.80 on the user's set.

## 4. Rules

- Logic is written test first (red → green → refactor) with the `/tdd` skill.
- Every bug fix starts with a failing test that reproduces it.
- Tests assert behaviour through public functions or the HTTP API, not private helpers.
- Tolerances are explicit: times ±30 ms for beats, ±50 ms for chord boundaries, ±20 cents for pitch.
- Mark slow model tests `@pytest.mark.slow`; GPU-only tests `@pytest.mark.gpu` (skipped when CUDA is unavailable).
- No network in tests. The Claude API is replaced by a fake client that replays recorded tool-use turns.

## 5. Definition of done (per phase slice)

- Tests for the new behaviour exist and pass; existing tests still pass.
- `ruff` and type checks are clean.
- The feature works end to end in the running app (checked in the browser).
- Exports open correctly in FL Studio when the slice produces exports.
- `Memory.md` updated.
