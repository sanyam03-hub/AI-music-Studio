"""Uploaded and generated audio files. Contract: docs/Backend-Schema.md §3."""

import hashlib
import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Form, Query, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from studio.api.deps import DataDir, Db
from studio.api.routes_projects import live_project
from studio.db import AssetRow, utc_now
from studio.errors import NotFound, UnsupportedAudio, UploadTooLarge
from studio.services.audio_io import AudioDecodeError, compute_peaks, decode_to_wav

router = APIRouter(prefix="/api")

UploadKind = Literal["upload_song", "upload_vocal", "upload_backing", "upload_take", "upload_mix"]
CHUNK = 1024 * 1024


class Asset(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    kind: str
    label: str | None
    original_name: str | None
    sample_rate: int | None
    channels: int | None
    duration_s: float | None
    parent_asset_id: str | None
    created_at: str


@router.post("/projects/{project_id}/assets", status_code=201, response_model=Asset)
def upload_asset(
    project_id: str,
    db: Db,
    data_dir: DataDir,
    request: Request,
    file: UploadFile,
    kind: Annotated[UploadKind, Form()],
    label: Annotated[str | None, Form()] = None,
):
    live_project(db, project_id)
    limit = request.app.state.max_upload_bytes
    asset_id = str(uuid.uuid4())
    temp = data_dir / "cache" / f"{asset_id}.upload"
    temp.parent.mkdir(parents=True, exist_ok=True)
    rel_path = f"projects/{project_id}/assets/{asset_id}.wav"
    try:
        digest, size = hashlib.sha256(), 0
        with temp.open("wb") as out:
            while chunk := file.file.read(CHUNK):
                size += len(chunk)
                if size > limit:
                    raise UploadTooLarge(f"Files can be at most {limit // 1_000_000} MB.", limit_bytes=limit)
                digest.update(chunk)
                out.write(chunk)
        try:
            info = decode_to_wav(temp, data_dir / rel_path)
        except AudioDecodeError as exc:
            raise UnsupportedAudio("This file doesn't look like audio we can read.", reason=str(exc)) from exc
    finally:
        temp.unlink(missing_ok=True)

    row = AssetRow(
        id=asset_id,
        project_id=project_id,
        kind=kind,
        path=rel_path,
        original_name=file.filename,
        sha256=digest.hexdigest(),
        sample_rate=info.sample_rate,
        channels=info.channels,
        duration_s=info.duration_s,
        label=label,
        created_at=utc_now(),
    )
    db.add(row)
    db.commit()
    return row


@router.get("/projects/{project_id}/assets", response_model=list[Asset])
def list_assets(project_id: str, db: Db, kind: str | None = None):
    live_project(db, project_id)
    query = select(AssetRow).where(AssetRow.project_id == project_id, AssetRow.deleted_at.is_(None))
    if kind:
        query = query.where(AssetRow.kind == kind)
    return db.scalars(query.order_by(AssetRow.created_at)).all()


@router.get("/assets/{asset_id}", response_model=Asset)
def get_asset(asset_id: str, db: Db):
    return live_asset(db, asset_id)


@router.get("/assets/{asset_id}/audio")
def stream_audio(asset_id: str, db: Db, data_dir: DataDir):
    return FileResponse(data_dir / live_asset(db, asset_id).path, media_type="audio/wav")


@router.get("/assets/{asset_id}/peaks")
def get_peaks(asset_id: str, db: Db, data_dir: DataDir, points: Annotated[int, Query(ge=1, le=20000)] = 2000):
    return {"peaks": compute_peaks(data_dir / live_asset(db, asset_id).path, points)}


@router.delete("/assets/{asset_id}", status_code=204)
def delete_asset(asset_id: str, db: Db):
    live_asset(db, asset_id).deleted_at = utc_now()
    db.commit()


def live_asset(db: Session, asset_id: str) -> AssetRow:
    row = db.get(AssetRow, asset_id)
    if row is None or row.deleted_at is not None:
        raise NotFound("Asset not found", asset_id=asset_id)
    return row
