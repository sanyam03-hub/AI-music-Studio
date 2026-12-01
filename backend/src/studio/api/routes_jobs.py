"""Background jobs: start, poll, cancel. Contract: docs/Backend-Schema.md §3."""

import json
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from studio.api.deps import Db
from studio.api.routes_projects import live_project
from studio.db import AssetRow, JobRow, utc_now
from studio.errors import NotFound

router = APIRouter(prefix="/api")


class Job(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str | None
    kind: str
    status: str
    progress: float
    step: str | None
    result: Annotated[Any, BeforeValidator(lambda v: json.loads(v) if isinstance(v, str) else v)]
    error: str | None
    device: str | None
    created_at: str
    started_at: str | None
    finished_at: str | None


class DemoJobRequest(BaseModel):
    project_id: str | None = None
    steps: int = Field(20, ge=1, le=1000)
    delay_s: float = Field(0.1, ge=0, le=5)
    fail: bool = False


@router.post("/jobs/demo", status_code=202, response_model=Job)
def start_demo_job(body: DemoJobRequest, db: Db, request: Request):
    if body.project_id:
        live_project(db, body.project_id)
    params = body.model_dump(exclude={"project_id"})
    return start_job(db, request, "demo", params, body.project_id)


class AnalyzeRequest(BaseModel):
    asset_id: str


@router.post("/projects/{project_id}/analyze", status_code=202, response_model=Job)
def start_analysis(project_id: str, body: AnalyzeRequest, db: Db, request: Request):
    live_project(db, project_id)
    asset = db.get(AssetRow, body.asset_id)
    if asset is None or asset.deleted_at is not None or asset.project_id != project_id:
        raise NotFound("Asset not found in this project", asset_id=body.asset_id)
    # shortcut: always runs rhythm + key; the `steps` option from Backend-Schema arrives with stems/chords
    return start_job(db, request, "analyze_song", {"asset_id": asset.id}, project_id)


@router.get("/jobs/{job_id}", response_model=Job)
def get_job(job_id: str, db: Db):
    return _job(db, job_id)


@router.get("/projects/{project_id}/jobs", response_model=list[Job])
def list_project_jobs(project_id: str, db: Db):
    live_project(db, project_id)
    query = select(JobRow).where(JobRow.project_id == project_id)
    return db.scalars(query.order_by(JobRow.created_at.desc())).all()


@router.post("/jobs/{job_id}/cancel", response_model=Job)
def cancel_job(job_id: str, db: Db, request: Request):
    _job(db, job_id)
    request.app.state.worker.cancel(job_id)
    db.expire_all()
    return _job(db, job_id)


def start_job(db: Session, request: Request, kind: str, params: dict, project_id: str | None) -> JobRow:
    row = JobRow(
        id=str(uuid.uuid4()), project_id=project_id, kind=kind, params=json.dumps(params), created_at=utc_now()
    )
    db.add(row)
    db.commit()
    request.app.state.worker.submit(row.id)
    return row


def _job(db: Session, job_id: str) -> JobRow:
    row = db.get(JobRow, job_id)
    if row is None:
        raise NotFound("Job not found", job_id=job_id)
    return row
