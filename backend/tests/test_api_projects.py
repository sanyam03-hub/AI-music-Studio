import pytest
from fastapi.testclient import TestClient

from studio.main import create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as c:
        yield c


def test_created_project_appears_in_the_list(client):
    created = client.post("/api/projects", json={"title": "My first cover"})

    assert created.status_code == 201
    project = created.json()
    assert project["title"] == "My first cover"
    assert project["current_version"] == 0
    listed = client.get("/api/projects").json()
    assert [p["id"] for p in listed] == [project["id"]]


def _new_project(client, title="Song"):
    return client.post("/api/projects", json={"title": title}).json()


def test_project_can_be_fetched_and_renamed(client):
    project = _new_project(client)

    renamed = client.patch(f"/api/projects/{project['id']}", json={"title": "Final title"})

    assert renamed.status_code == 200
    assert client.get(f"/api/projects/{project['id']}").json()["title"] == "Final title"


def test_missing_project_returns_readable_404(client):
    response = client.get("/api/projects/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {
        "error": "not_found",
        "message": "Project not found",
        "detail": {"project_id": "does-not-exist"},
    }


def test_new_project_starts_with_an_empty_song_at_version_0(client):
    project = _new_project(client)

    body = client.get(f"/api/projects/{project['id']}/song").json()

    assert body["version"] == 0
    assert body["song"]["chords"] == []
    assert body["song"]["schema_version"] == 1


def test_saving_a_song_creates_the_next_version_and_stale_saves_conflict(client):
    pid = _new_project(client)["id"]
    song = {"chords": [{"id": "c1", "start_s": 0, "end_s": 2, "label": "C:maj", "source": "edited"}]}

    saved = client.put(f"/api/projects/{pid}/song", json={"base_version": 0, "song": song})
    stale = client.put(f"/api/projects/{pid}/song", json={"base_version": 0, "song": song})

    assert saved.status_code == 200
    assert saved.json() == {"version": 1}
    assert stale.status_code == 409
    assert stale.json()["error"] == "conflicting_version"
    current = client.get(f"/api/projects/{pid}/song").json()
    assert current["version"] == 1
    assert current["song"]["chords"][0]["label"] == "C:maj"
    assert client.get(f"/api/projects/{pid}").json()["current_version"] == 1


def test_deleted_project_disappears_from_list_and_lookup(client):
    project = _new_project(client)

    assert client.delete(f"/api/projects/{project['id']}").status_code == 204

    assert client.get("/api/projects").json() == []
    assert client.get(f"/api/projects/{project['id']}").status_code == 404
