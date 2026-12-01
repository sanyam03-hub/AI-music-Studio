"""Agreed seam: the analyze job over HTTP (wiring, progress, result; accuracy is tested elsewhere)."""

import time

import pytest
import soundfile as sf
from fastapi.testclient import TestClient
from synth import A_MINOR, SR, song

from studio.main import create_app


@pytest.fixture
def client(tmp_path, models_dir):
    with TestClient(create_app(tmp_path / "data", models_dir=models_dir)) as c:
        yield c


def _wait_done(client, job_id, timeout=300.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] not in ("queued", "running"):
            return job
        time.sleep(0.2)
    raise AssertionError(f"analysis still running after {timeout}s")


def test_analysis_writes_key_and_rhythm_into_a_new_song_version(client, tmp_path):
    pid = client.post("/api/projects", json={"title": "Song"}).json()["id"]
    path = tmp_path / "song.wav"
    sf.write(path, song(A_MINOR, bpm=120), SR)
    with path.open("rb") as f:
        asset = client.post(f"/api/projects/{pid}/assets", files={"file": ("song.wav", f)}, data={"kind": "upload_song"}).json()

    started = client.post(f"/api/projects/{pid}/analyze", json={"asset_id": asset["id"]})

    assert started.status_code == 202
    assert started.json()["kind"] == "analyze_song"
    job = _wait_done(client, started.json()["id"])
    assert job["status"] == "done", job["error"]
    assert job["result"] == {"version": 1}
    result = client.get(f"/api/projects/{pid}/song").json()["song"]
    assert result["tempo_map"][0]["bpm"] == pytest.approx(120, abs=2)
    assert (result["key"]["tonic"], result["key"]["mode"]) == ("A", "minor")
    assert result["beats_s"] and result["source_asset_id"] == asset["id"]
    assert result["duration_s"] == pytest.approx(24, abs=0.5)
    assert client.get(f"/api/projects/{pid}/song/versions").json()[0]["created_by"] == "analysis"


def test_analyzing_an_asset_that_is_not_in_the_project_is_refused(client):
    pid = client.post("/api/projects", json={"title": "Song"}).json()["id"]

    response = client.post(f"/api/projects/{pid}/analyze", json={"asset_id": "nope"})

    assert response.status_code == 404
