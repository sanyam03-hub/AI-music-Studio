"""Projects and song versions. Contract: docs/Backend-Schema.md §3."""

import uuid

from fastapi import APIRouter, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from studio.api.deps import DataDir, Db
from studio.db import ProjectRow, SongVersionRow, add_song_version, utc_now
from studio.domain.song_model import SongModel
from studio.errors import ConflictingVersion, NotFound
from studio.services.export.midi import export_chords_midi

router = APIRouter(prefix="/api")


class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class Project(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    current_version: int
    created_at: str
    updated_at: str


class SongResponse(BaseModel):
    version: int
    song: SongModel


class SongSave(BaseModel):
    base_version: int
    song: SongModel
    note: str | None = None


class VersionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version: int
    created_by: str
    note: str | None
    created_at: str


class RestoreRequest(BaseModel):
    version: int


@router.post("/projects", status_code=201, response_model=Project)
def create_project(body: ProjectCreate, db: Db):
    now = utc_now()
    row = ProjectRow(id=str(uuid.uuid4()), title=body.title, created_at=now, updated_at=now)
    db.add(row)
    db.commit()
    return row


@router.get("/projects", response_model=list[Project])
def list_projects(db: Db):
    query = select(ProjectRow).where(ProjectRow.deleted_at.is_(None))
    return db.scalars(query.order_by(ProjectRow.updated_at.desc())).all()


@router.get("/projects/{project_id}", response_model=Project)
def get_project(project_id: str, db: Db):
    return live_project(db, project_id)


@router.patch("/projects/{project_id}", response_model=Project)
def rename_project(project_id: str, body: ProjectCreate, db: Db):
    row = live_project(db, project_id)
    row.title = body.title
    row.updated_at = utc_now()
    db.commit()
    return row


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(project_id: str, db: Db):
    row = live_project(db, project_id)
    row.deleted_at = utc_now()
    db.commit()


@router.get("/projects/{project_id}/song", response_model=SongResponse)
def get_song(project_id: str, db: Db, version: int | None = None):
    project = live_project(db, project_id)
    if version is None and project.current_version == 0:
        return SongResponse(version=0, song=SongModel())
    row = _version_row(db, project_id, version or project.current_version)
    return SongResponse(version=row.version, song=SongModel.model_validate_json(row.data))


@router.put("/projects/{project_id}/song")
def save_song(project_id: str, body: SongSave, db: Db):
    project = live_project(db, project_id)
    if body.base_version != project.current_version:
        raise ConflictingVersion(
            "The song changed since you loaded it. Reload and try again.",
            base_version=body.base_version,
            current_version=project.current_version,
        )
    return _add_version(db, project, body.song.model_dump_json(), body.song.schema_version, body.note)


@router.get("/projects/{project_id}/song/versions", response_model=list[VersionSummary])
def list_versions(project_id: str, db: Db):
    live_project(db, project_id)
    query = select(SongVersionRow).where(SongVersionRow.project_id == project_id)
    return db.scalars(query.order_by(SongVersionRow.version.desc())).all()


@router.post("/projects/{project_id}/song/restore")
def restore_version(project_id: str, body: RestoreRequest, db: Db):
    project = live_project(db, project_id)
    old = _version_row(db, project_id, body.version)
    return _add_version(db, project, old.data, old.schema_version, f"Restored version {old.version}")


@router.get("/projects/{project_id}/song/chords.mid")
def download_chords_midi(project_id: str, db: Db, data_dir: DataDir):
    song = get_song(project_id, db).song
    temp = data_dir / "cache" / f"{uuid.uuid4()}.mid"
    try:
        content = export_chords_midi(song, temp).read_bytes()
    finally:
        temp.unlink(missing_ok=True)
    headers = {"Content-Disposition": 'attachment; filename="chords.mid"'}
    return Response(content, media_type="audio/midi", headers=headers)


def live_project(db: Session, project_id: str) -> ProjectRow:
    row = db.get(ProjectRow, project_id)
    if row is None or row.deleted_at is not None:
        raise NotFound("Project not found", project_id=project_id)
    return row


def _version_row(db: Session, project_id: str, version: int) -> SongVersionRow:
    row = db.get(SongVersionRow, (project_id, version))
    if row is None:
        raise NotFound("Song version not found", project_id=project_id, version=version)
    return row


def _add_version(db: Session, project: ProjectRow, data: str, schema_version: int, note: str | None) -> dict:
    return {"version": add_song_version(db, project, data, schema_version, note)}
