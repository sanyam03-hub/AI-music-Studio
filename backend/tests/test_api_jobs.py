import time

import pytest
from fastapi.testclient import TestClient

from studio.main import create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as c:
        yield c


def _wait_for(client, job_id, status, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] == status:
            return job
        time.sleep(0.02)
    raise AssertionError(f"job never reached {status}: {job}")


def test_demo_job_runs_to_completion_with_progress(client):
    pid = client.post("/api/projects", json={"title": "Song"}).json()["id"]

    started = client.post("/api/jobs/demo", json={"project_id": pid, "steps": 5, "delay_s": 0.01})

    assert started.status_code == 202
    assert started.json()["kind"] == "demo"
    job = _wait_for(client, started.json()["id"], "done")
    assert job["progress"] == 1.0
    assert job["result"] == {"counted": 5}
    assert job["started_at"] and job["finished_at"]
    assert [j["id"] for j in client.get(f"/api/projects/{pid}/jobs").json()] == [job["id"]]


def test_running_job_can_be_cancelled(client):
    job_id = client.post("/api/jobs/demo", json={"steps": 1000, "delay_s": 0.01}).json()["id"]
    _wait_for(client, job_id, "running")

    client.post(f"/api/jobs/{job_id}/cancel")

    job = _wait_for(client, job_id, "cancelled")
    assert job["progress"] < 1.0


def test_queued_job_behind_another_can_be_cancelled(client):
    first = client.post("/api/jobs/demo", json={"steps": 1000, "delay_s": 0.01}).json()["id"]
    second = client.post("/api/jobs/demo", json={"steps": 5, "delay_s": 0.01}).json()["id"]

    assert client.post(f"/api/jobs/{second}/cancel").json()["status"] == "cancelled"

    client.post(f"/api/jobs/{first}/cancel")
    _wait_for(client, first, "cancelled")
    assert client.get(f"/api/jobs/{second}").json()["started_at"] is None


def test_failing_job_reports_a_readable_error(client):
    job_id = client.post("/api/jobs/demo", json={"steps": 4, "delay_s": 0.01, "fail": True}).json()["id"]

    job = _wait_for(client, job_id, "failed")

    assert "demo failure" in job["error"]


def test_unfinished_jobs_fail_after_a_restart(tmp_path):
    # No `with`: the first app never starts its worker, like an app that closed mid-queue.
    job_id = TestClient(create_app(tmp_path)).post("/api/jobs/demo", json={"steps": 5}).json()["id"]

    with TestClient(create_app(tmp_path)) as restarted:
        job = restarted.get(f"/api/jobs/{job_id}").json()

    assert job["status"] == "failed"
    assert job["error"] == "Stopped because the app closed."


def test_missing_job_returns_404(client):
    assert client.get("/api/jobs/nope").status_code == 404
