"""Job kinds the worker can run: kind name -> fn(ctx, params) -> result dict."""

import time

import soundfile as sf

from studio.db import AssetRow, ProjectRow, SongVersionRow, add_song_version
from studio.domain.merge import merge_detected
from studio.domain.song_model import SongModel
from studio.jobs.queue import JobContext, JobFn
from studio.services.analysis.key import detect_key
from studio.services.analysis.rhythm import detect_rhythm


def demo(ctx: JobContext, params: dict) -> dict:
    """Phase 0 only: counts to 100% so the UI's progress and cancel can be checked."""
    steps, delay = params.get("steps", 20), params.get("delay_s", 0.1)
    for i in range(steps):
        time.sleep(delay)
        if params.get("fail") and i == steps // 2:
            raise RuntimeError("demo failure (asked for by the fail option)")
        ctx.report((i + 1) / steps, f"Counting {i + 1} of {steps}")
    return {"counted": steps}


def analyze_song(ctx: JobContext, params: dict) -> dict:
    """Rhythm and key of one asset, merged into a new song version (edited values are kept)."""
    with ctx.sessions() as db:
        asset = db.get(AssetRow, params["asset_id"])
        path, project_id = ctx.data_dir / asset.path, asset.project_id

    ctx.report(0.05, "Finding the beat")
    rhythm = detect_rhythm(path, ctx.models_dir)
    ctx.report(0.6, "Finding the key")
    key = detect_key(path)
    ctx.report(0.9, "Saving")
    detected = SongModel(
        duration_s=round(sf.info(path).duration, 3),
        source_asset_id=params["asset_id"],
        key=key,
        tempo_map=rhythm.tempo_map,
        meter=rhythm.meter,
        beats_s=rhythm.beats_s,
        downbeats_s=rhythm.downbeats_s,
    )
    with ctx.sessions() as db:
        project = db.get(ProjectRow, project_id)
        current = db.get(SongVersionRow, (project_id, project.current_version))
        base = SongModel.model_validate_json(current.data) if current else SongModel()
        merged = merge_detected(base, detected)
        version = add_song_version(db, project, merged.model_dump_json(), 1, "Analysis", created_by="analysis")
    return {"version": version}


REGISTRY: dict[str, JobFn] = {"demo": demo, "analyze_song": analyze_song}
