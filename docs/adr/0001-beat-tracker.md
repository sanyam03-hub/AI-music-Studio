# 0001: Beat This! for beats, downbeats and tempo

**Status:** accepted, 2026-12-01 (Phase 1a)

## Decision
Use Beat This! (CPJKU, ISMIR 2024, checkpoint `final0`, no DBN post-processing) for beats and downbeats. Tempo is the median beat interval; meter is the median count of beats per bar. One tempo and one meter per song for now.

## Why
- Accurate on pop and on songs without drums; no DBN means it copes with tempo drift and free-feeling intros.
- MIT licence for code **and** weights, so it's fine even if the user's videos are monetised.
- Pure PyTorch: installs on Windows. The alternative, all-in-one (`allin1`), needs `natten` and `madmom`, which have no reliable Windows builds.
- Runs on CPU in seconds per song, so it doesn't wait for the GPU driver update.

## Consequences
- Weights (81 MB) download once from the official JKU server into `data/models/` via `services/model_store.py`. Python's default Windows certificate store rejected the server's valid Let's Encrypt chain; downloads verify TLS against `certifi` instead. The server is slow (~1 MB/min) and can drop connections, so downloads resume.
- Sections (1e) need another model; all-in-one would have given them for free. Revisit there.
- Tempo changes and odd meters within a song are not modelled yet (`rhythm.py` shortcut comment).
