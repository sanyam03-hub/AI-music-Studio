# Rules for AI coding agents

Read this before writing code. `Memory.md` says where the project is; this file says how to work in it.

## Session discipline

1. Start: read `docs/Memory.md`, then the current phase in `docs/Phases.md`.
2. Work on **one phase slice at a time**: the next unchecked item in the current phase. Anything outside it goes into `Memory.md` under "Ideas / later", not into code.
3. End: update `docs/Memory.md` (done, in progress, next, decisions, gotchas). A session is unfinished until Memory.md is current.
4. Commit in small steps with conventional messages (`feat:`, `fix:`, `test:`, `docs:`, `chore:`). Commit only when the user asks or the phase plan says so.

## How to build

- **Tracer bullets.** Each slice goes end to end (service → API → UI → export) before widening.
- **Test first for logic.** Music theory, harmony engine, note segmentation, MIDI export, song model merges and API contracts are written red-green with pytest (`/tdd` skill). See `Testing.md`.
- **Services are pure.** Code in `backend/studio/services/` takes domain objects and paths and returns results. It holds no HTTP, database or LLM code. Placement rules: `Architecture.md` §4.
- **Smallest complete change.** Reuse what exists in the codebase; add an abstraction only when a second real use appears.
- **Keep the song model the single source of truth.** Read and write through `domain/song_model.py`; bump `schema_version` and add a migration function when its shape changes.
- **User edits win.** Merges preserve every value with `source: "edited"`.
- **Assets are immutable.** Write new files with new asset ids; record `parent_asset_id`.

## Libraries

Use the stack in `TRD.md` §2–3. Before adding any new dependency:
1. Check whether the stack already covers it.
2. Check its licence and record it in `TRD.md` §3.
3. Ask the user, naming the package and why.

Pinned choices:
| Need | Use | Instead of |
|---|---|---|
| HTTP API | FastAPI | Flask, Django |
| DB access | SQLAlchemy 2.0 + Alembic | raw SQL strings in routes |
| Validation | Pydantic v2 | dataclasses for API shapes |
| Audio decode | ffmpeg via subprocess (argument list) | audioread, pydub |
| Audio arrays | soundfile + numpy (float32) | wave module |
| MIDI | pretty_midi | hand-written MIDI bytes |
| Pitch shift | Rubber Band | librosa.effects.pitch_shift (lower quality) |
| Claude | official `anthropic` SDK, Tool Runner | raw HTTP, LangChain, OpenAI shims |
| Frontend data | TanStack Query | hand-rolled fetch caches |
| Styling | Tailwind with tokens from `Design.md` | inline colour literals |

Out of the core app: yt-dlp or any platform downloader, cloud storage SDKs, analytics/telemetry.

## Errors

- Raise domain exceptions from `studio/errors.py` (`NotFound`, `InvalidAudio`, `JobFailed`, `ConflictingVersion`, ...). The API turns them into JSON `{"error": code, "message": text, "detail": {...}}` with the right HTTP status.
- Jobs catch everything at the top level, store `error` (a readable sentence for the user plus the traceback in logs) and set status `failed`. A failed job never leaves a half-written song version.
- Write messages for a singer, not a programmer: "The file looks like MP3 but couldn't be decoded. Try exporting it again as WAV."
- When the GPU fails or runs out of memory, retry once on CPU and record `device: "cpu"` in the result.
- Surface uncertainty instead of guessing: low confidence goes to the UI as a flag, never as a silently chosen value.

## Code style

- Python: type hints everywhere, `ruff` clean, functions under ~40 lines, docstrings only for the why.
- TypeScript: `strict` on, no `any`; API types generated from the backend OpenAPI schema.
- Names follow the glossary (`GLOSSARY.md` once it exists): song model, asset, job, arrangement, part, take, export pack, singer profile.
- Comments explain why, in one line. A known shortcut gets `# shortcut: <limit>, <when to upgrade>`.

## Audio quality

- Process in float32 at the source sample rate; resample only inside a model's wrapper.
- Never normalise, trim or overwrite a user upload.
- Exports: 24-bit WAV, start at 0:00, no dithering surprises, peak-safe (no clipping introduced by us).

## Safety and rights

- Bind the server to `127.0.0.1` only. Secrets come from `.env`. Details: `Security.md`.
- Agent tools are an explicit allow-list. Deleting or overwriting anything requires a UI confirmation.
- Send the Claude API text and JSON only, never audio.
- Model weights: record licence and source; load with `weights_only=True` / safetensors.

## When unsure

Ask the user one question rather than guessing, especially about musical taste, scope, or anything that changes the song model's shape.
