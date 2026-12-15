from fastapi.testclient import TestClient

from mashup.api import create_app
from mashup.library import Library


def test_upload_match_and_mashup(tmp_path, tracks):
    client = TestClient(create_app(Library(tmp_path / "lib")))
    assert client.get("/api/health").json()["ok"]

    ids = {}
    for name in ("c_major_120", "d_major_124"):
        with open(tracks[name], "rb") as f:
            r = client.post("/api/tracks", files={"file": (f"{name}.wav", f, "audio/wav")})
        assert r.status_code == 200, r.text
        ids[name] = r.json()["id"]
        assert r.json()["title"] == name

    assert len(client.get("/api/tracks").json()) == 2

    matches = client.get(f"/api/tracks/{ids['d_major_124']}/matches").json()
    assert matches[0]["id"] == ids["c_major_120"]
    assert matches[0]["plan"]["semitones"] == -2

    r = client.post("/api/mashups", json={
        "vocal_id": ids["d_major_124"], "instrumental_id": ids["c_major_120"], "max_seconds": 5,
    })
    assert r.status_code == 200, r.text
    audio = client.get(r.json()["audio_url"])
    assert audio.status_code == 200
    assert audio.content[:4] == b"RIFF"


def test_rejects_bad_input(tmp_path):
    client = TestClient(create_app(Library(tmp_path / "lib")))
    r = client.post("/api/tracks", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 400
    assert client.get("/api/tracks/doesnotexist/matches").status_code == 404
    assert client.get("/api/mashups/..%2Fsecret/audio").status_code == 404
