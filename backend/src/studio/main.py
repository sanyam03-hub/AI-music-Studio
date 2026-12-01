"""FastAPI app factory. API contract: docs/Backend-Schema.md §3."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from studio.api import routes_assets, routes_jobs, routes_projects
from studio.db import make_session_factory
from studio.errors import register_error_handlers
from studio.jobs.kinds import REGISTRY
from studio.jobs.queue import JobWorker


def create_app(data_dir: Path, max_upload_bytes: int = 500_000_000, models_dir: Path | None = None) -> FastAPI:
    data_dir.mkdir(parents=True, exist_ok=True)
    session_factory = make_session_factory(data_dir / "studio.db")
    worker = JobWorker(session_factory, REGISTRY, data_dir, models_dir or data_dir / "models")

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        worker.start()
        yield
        worker.stop()

    app = FastAPI(title="AI Music Studio", lifespan=lifespan)
    app.state.data_dir = data_dir
    app.state.max_upload_bytes = max_upload_bytes
    app.state.session_factory = session_factory
    app.state.worker = worker
    register_error_handlers(app)
    for module in (routes_projects, routes_assets, routes_jobs):
        app.include_router(module.router)
    return app
