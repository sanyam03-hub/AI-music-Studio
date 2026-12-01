# Security

The threat model is small: one user, one laptop, no public server. The realistic risks are leaking the API key, a malicious file or model weight, the agent doing something destructive, and audio leaving the machine.

## 1. Network exposure

- Backend binds to `127.0.0.1:8000` only; never `0.0.0.0`.
- CORS allows only the Vite dev origin (`http://localhost:5173`) and the bundled app origin.
- No inbound connections from other devices. If phone access is ever wanted, it needs its own design (auth, TLS).
- Outbound network calls are limited to: the Claude API, and one-time model weight downloads from known sources.

## 2. Secrets

- `ANTHROPIC_API_KEY` lives in `backend/.env` (gitignored) or an `ant auth login` profile.
- The key is never sent to the browser, never logged, never written into the database or exports.
- `.env.example` documents variable names with placeholder values.

## 3. Uploaded files

- Size limit: 500 MB per upload (configurable).
- Accepted types are checked by **probing with ffmpeg/soundfile**, not by trusting the extension or MIME type.
- Files are stored under generated ids (`<asset_id>.wav`); the original filename is kept only as metadata.
- Every path is built from ids under `data/projects/<project_id>/` and resolved/checked to stay inside `data/` (no path traversal).
- ffmpeg and other tools run via `subprocess` with an **argument list**, never `shell=True`, never with user text in the command string.
- Decoding has a timeout; a file that hangs the decoder fails the job cleanly.

## 4. Model weights and dependencies

- Download weights only from the model's official repository; record source URL, licence and SHA-256 in `TRD.md`/`data/models/manifest.json`.
- Prefer `safetensors`; when PyTorch checkpoints are unavoidable, load with `torch.load(..., weights_only=True)`.
- Dependencies are locked (`uv.lock`, `package-lock.json`). Run `pip-audit` and `npm audit` at each phase exit.

## 5. The agent

- Tools are an explicit allow-list defined in `agent/tools.py`. The agent has **no** shell, file-system, or arbitrary-URL tools.
- Tool inputs are validated against their schemas before running.
- Destructive or irreversible tools (delete project, delete asset, overwrite settings) do not execute; they return a confirmation request that the user approves in the UI.
- Every agent change to the song model is a new version with `created_by: "agent"`, revertible in one click.
- Text inside uploaded files' metadata (ID3 titles, comments) is treated as data, never as instructions to the agent.
- Spending: show tokens and estimated cost per session; a configurable daily spending limit stops the agent with a clear message.

## 6. Privacy

- Audio never leaves the laptop. The agent receives only song-model JSON, measurements and text.
- Chat history is stored locally in SQLite and can be deleted per project.
- No telemetry or analytics.

## 7. Data safety

- Originals are immutable; nothing in the app overwrites a user upload.
- Project delete is soft (`deleted_at`); a separate "empty trash" action removes files after confirmation.
- Backup = copy the `data/` folder. A "Back up now" button (later) zips it.

## 8. Rights and licences

- Personal use. Analysing songs the user has access to is for study.
- Anything that ends up in a published song comes from the user or from tools whose output licence allows commercial use (YouTube monetisation counts as commercial).
- No platform downloaders (YouTube, Spotify) in the core app.
