"""One worker thread runs jobs in order (Architecture §9: one heavy job at a time)."""

import json
import logging
import queue
import threading
from collections.abc import Callable
from pathlib import Path

from sqlalchemy import update
from sqlalchemy.orm import sessionmaker

from studio.db import JobRow, utc_now

log = logging.getLogger(__name__)

STOPPED_MESSAGE = "Stopped because the app closed."


class JobCancelled(Exception):
    pass


class JobContext:
    """Handed to a job function so it can report progress and notice a cancel."""

    def __init__(self, worker: "JobWorker", job_id: str):
        self._worker = worker
        self.job_id = job_id
        self.sessions = worker._sessions
        self.data_dir = worker.data_dir
        self.models_dir = worker.models_dir

    def report(self, progress: float, step: str | None = None) -> None:
        if self.job_id in self._worker._cancel_requested:
            raise JobCancelled
        self._worker._set(self.job_id, progress=progress, step=step)


JobFn = Callable[[JobContext, dict], dict | None]


class JobWorker:
    def __init__(self, session_factory: sessionmaker, registry: dict[str, JobFn], data_dir: Path, models_dir: Path):
        self._sessions = session_factory
        self._registry = registry
        self.data_dir = data_dir
        self.models_dir = models_dir
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._cancel_requested: set[str] = set()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._fail_unfinished()
        self._thread = threading.Thread(target=self._loop, name="job-worker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        with self._sessions() as db:
            running = db.query(JobRow.id).filter(JobRow.status == "running").all()
        self._cancel_requested.update(job_id for (job_id,) in running)
        self._queue.put(None)
        if self._thread:
            self._thread.join(timeout=10)

    def submit(self, job_id: str) -> None:
        self._queue.put(job_id)

    def cancel(self, job_id: str) -> None:
        self._cancel_requested.add(job_id)
        self._transition(job_id, "queued", status="cancelled", finished_at=utc_now())

    def _loop(self) -> None:
        while (job_id := self._queue.get()) is not None:
            if self._transition(job_id, "queued", status="running", started_at=utc_now(), device="cpu"):
                self._run(job_id)
            self._cancel_requested.discard(job_id)

    def _run(self, job_id: str) -> None:
        with self._sessions() as db:
            job = db.get(JobRow, job_id)
            kind, params = job.kind, json.loads(job.params)
        try:
            result = self._registry[kind](JobContext(self, job_id), params)
        except JobCancelled:
            self._set(job_id, status="cancelled", finished_at=utc_now())
        except Exception as exc:
            log.exception("job %s (%s) failed", job_id, kind)
            self._set(job_id, status="failed", error=str(exc) or type(exc).__name__, finished_at=utc_now())
        else:
            result_json = json.dumps(result) if result is not None else None
            self._set(job_id, status="done", progress=1.0, result=result_json, finished_at=utc_now())

    def _fail_unfinished(self) -> None:
        with self._sessions() as db:
            db.execute(
                update(JobRow)
                .where(JobRow.status.in_(["queued", "running"]))
                .values(status="failed", error=STOPPED_MESSAGE, finished_at=utc_now())
            )
            db.commit()

    def _transition(self, job_id: str, from_status: str, **values) -> bool:
        """Atomic status change; False if the job was no longer in from_status."""
        with self._sessions() as db:
            done = db.execute(
                update(JobRow).where(JobRow.id == job_id, JobRow.status == from_status).values(**values)
            )
            db.commit()
            return done.rowcount == 1

    def _set(self, job_id: str, **values) -> None:
        with self._sessions() as db:
            db.execute(update(JobRow).where(JobRow.id == job_id).values(**values))
            db.commit()
