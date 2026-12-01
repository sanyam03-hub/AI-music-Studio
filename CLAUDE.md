# AI Music Studio

A local, single-user music production co-pilot for one singer. It analyses songs, writes vocal harmonies and checks recordings, and hands everything to FL Studio as MIDI and WAV.

## Every session

1. Read `docs/Memory.md` first: current phase, what's done, what's next.
2. Follow `docs/Rules.md` while coding.
3. Before you end the session, update `docs/Memory.md`.

Reach for the other docs when the task touches them: `docs/Phases.md` (scope of the current phase), `docs/Architecture.md` (where code goes), `docs/Backend-Schema.md` (API and data shapes), `docs/Database.md`, `docs/Design.md` (UI work), `docs/Testing.md`, `docs/Security.md`, `docs/PRD.md` and `docs/TRD.md` (the why behind features).

## Agent skills

### Issue tracker

Issues live as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default roles (needs-triage, needs-info, ready-for-agent, ready-for-human, wontfix), recorded as a `Status:` line. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
