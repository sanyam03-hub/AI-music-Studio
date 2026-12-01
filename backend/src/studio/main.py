"""FastAPI app factory. API contract: docs/Backend-Schema.md §3."""

import uuid
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from studio.db import ProjectRow, SongVersionRow, make_session_factory, utc_now
from studio.domain.song_model import SongModel
from studio.errors import ConflictingVersion, NotFound, register_error_handlers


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


def create_app(data_dir: Path) -> FastAPI:
    data_dir.mkdir(parents=True, exist_ok=True)
    session_factory = make_session_factory(data_dir / "studio.db")

    def get_db():
        with session_factory() as db:
            yield db

    Db = Annotated[Session, Depends(get_db)]
    app = FastAPI(title="AI Music Studio")
    register_error_handlers(app)

    @app.post("/api/projects", status_code=201, response_model=Project)
    def create_project(body: ProjectCreate, db: Db):
        now = utc_now()
        row = ProjectRow(id=str(uuid.uuid4()), title=body.title, created_at=now, updated_at=now)
        db.add(row)
        db.commit()
        return row

    @app.get("/api/projects", response_model=list[Project])
    def list_projects(db: Db):
        query = select(ProjectRow).where(ProjectRow.deleted_at.is_(None))
        return db.scalars(query.order_by(ProjectRow.updated_at.desc())).all()

    @app.get("/api/projects/{project_id}", response_model=Project)
    def get_project(project_id: str, db: Db):
        return _live_project(db, project_id)

    @app.patch("/api/projects/{project_id}", response_model=Project)
    def rename_project(project_id: str, body: ProjectCreate, db: Db):
        row = _live_project(db, project_id)
        row.title = body.title
        row.updated_at = utc_now()
        db.commit()
        return row

    @app.get("/api/projects/{project_id}/song", response_model=SongResponse)
    def get_song(project_id: str, db: Db):
        project = _live_project(db, project_id)
        if project.current_version == 0:
            return SongResponse(version=0, song=SongModel())
        row = db.get(SongVersionRow, (project_id, project.current_version))
        return SongResponse(version=row.version, song=SongModel.model_validate_json(row.data))

    @app.put("/api/projects/{project_id}/song")
    def save_song(project_id: str, body: SongSave, db: Db):
        project = _live_project(db, project_id)
        if body.base_version != project.current_version:
            raise ConflictingVersion(
                "The song changed since you loaded it. Reload and try again.",
                base_version=body.base_version,
                current_version=project.current_version,
            )
        now = utc_now()
        project.current_version += 1
        project.updated_at = now
        db.add(
            SongVersionRow(
                project_id=project_id,
                version=project.current_version,
                schema_version=body.song.schema_version,
                data=body.song.model_dump_json(),
                created_by="user",
                note=body.note,
                created_at=now,
            )
        )
        db.commit()
        return {"version": project.current_version}

    @app.delete("/api/projects/{project_id}", status_code=204)
    def delete_project(project_id: str, db: Db):
        row = _live_project(db, project_id)
        row.deleted_at = utc_now()
        db.commit()

    return app


def _live_project(db: Session, project_id: str) -> ProjectRow:
    row = db.get(ProjectRow, project_id)
    if row is None or row.deleted_at is not None:
        raise NotFound("Project not found", project_id=project_id)
    return row
