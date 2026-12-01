import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from studio.main import create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(data_dir=tmp_path / "data", max_upload_bytes=1_000_000)) as c:
        yield c


@pytest.fixture
def tone_wav(tmp_path):
    """1 s stereo 440 Hz sine at amplitude 0.5."""
    t = np.arange(44100) / 44100
    wave = 0.5 * np.sin(2 * np.pi * 440 * t)
    path = tmp_path / "my take.wav"
    sf.write(path, np.column_stack([wave, wave]), 44100, subtype="PCM_24")
    return path


def _project(client):
    return client.post("/api/projects", json={"title": "Song"}).json()["id"]


def _upload(client, pid, path, kind="upload_song"):
    with open(path, "rb") as f:
        return client.post(
            f"/api/projects/{pid}/assets",
            files={"file": (path.name, f, "application/octet-stream")},
            data={"kind": kind, "label": "Lead"},
        )


def test_uploaded_wav_is_probed_and_listed(client, tone_wav):
    pid = _project(client)

    response = _upload(client, pid, tone_wav)

    assert response.status_code == 201
    asset = response.json()
    assert asset["kind"] == "upload_song"
    assert asset["original_name"] == "my take.wav"
    assert asset["label"] == "Lead"
    assert (asset["sample_rate"], asset["channels"]) == (44100, 2)
    assert asset["duration_s"] == pytest.approx(1.0, abs=0.01)
    assert [a["id"] for a in client.get(f"/api/projects/{pid}/assets").json()] == [asset["id"]]
    assert client.get(f"/api/assets/{asset['id']}").json()["id"] == asset["id"]


def test_audio_streams_with_range_requests(client, tone_wav):
    asset_id = _upload(client, _project(client), tone_wav).json()["id"]

    partial = client.get(f"/api/assets/{asset_id}/audio", headers={"Range": "bytes=0-99"})

    assert partial.status_code == 206
    assert partial.headers["content-type"] == "audio/wav"
    assert len(partial.content) == 100
    assert partial.content[:4] == b"RIFF"


def test_peaks_summarise_the_waveform(client, tone_wav):
    asset_id = _upload(client, _project(client), tone_wav).json()["id"]

    peaks = client.get(f"/api/assets/{asset_id}/peaks", params={"points": 100}).json()["peaks"]

    assert len(peaks) == 100
    assert max(peaks) == pytest.approx(0.5, abs=0.01)


def test_non_audio_file_is_rejected_and_not_stored(client, tmp_path):
    pid = _project(client)
    fake = tmp_path / "notes.mp3"
    fake.write_text("this is not audio")

    response = _upload(client, pid, fake)

    assert response.status_code == 400
    assert response.json()["error"] == "unsupported_audio"
    assert client.get(f"/api/projects/{pid}/assets").json() == []


def test_unknown_kind_is_rejected(client, tone_wav):
    assert _upload(client, _project(client), tone_wav, kind="stem_vocals").status_code == 422


def test_upload_over_the_size_limit_is_rejected(client, tmp_path):
    big = tmp_path / "big.wav"
    big.write_bytes(b"\0" * 1_000_001)

    response = _upload(client, _project(client), big)

    assert response.status_code == 413
    assert response.json()["error"] == "upload_too_large"


def test_deleted_asset_disappears(client, tone_wav):
    pid = _project(client)
    asset_id = _upload(client, pid, tone_wav).json()["id"]

    assert client.delete(f"/api/assets/{asset_id}").status_code == 204

    assert client.get(f"/api/assets/{asset_id}").status_code == 404
    assert client.get(f"/api/projects/{pid}/assets").json() == []
