"""HTTP API for the web app. Run with `mashup serve`.

Analysis and rendering run inside the request for now. That is fine for a
few tracks on one machine; a job queue is the next step once stems (which
take about a minute per song on a CPU) are switched on.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .library import AUDIO_EXTENSIONS, Library
from .render import rubberband_available
from .stems import stems_available


class MashupRequest(BaseModel):
    vocal_id: str
    instrumental_id: str
    max_seconds: float | None = None


def create_app(library: Library | None = None) -> FastAPI:
    lib = library or Library()
    app = FastAPI(title="Mashup engine")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def track_or_404(track_id: str):
        try:
            return lib.get(track_id)
        except KeyError:
            raise HTTPException(404, "Track not found") from None

    @app.get("/api/health")
    def health():
        return {
            "ok": True,
            "stems": stems_available(),
            "rubberband": rubberband_available(),
            "tracks": len(lib.all()),
        }

    @app.get("/api/tracks")
    def list_tracks():
        return [{"id": tid, **a.to_dict()} for tid, a in lib.all().items()]

    @app.post("/api/tracks")
    def upload_track(file: UploadFile = File(...), separate: bool = Form(False)):
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in AUDIO_EXTENSIONS:
            raise HTTPException(400, f"Unsupported file type: {suffix or 'none'}")
        if separate and not stems_available():
            raise HTTPException(400, "Stem separation is not installed on the engine")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / f"upload{suffix}"
            with open(path, "wb") as out:
                while chunk := file.file.read(1 << 20):
                    out.write(chunk)
            try:
                track_id, analysis = lib.add(path, title=Path(file.filename or "").stem, separate=separate)
            except Exception as exc:  # undecodable audio and the like
                raise HTTPException(422, f"Could not analyse the file: {exc}") from exc
        return {"id": track_id, **analysis.to_dict()}

    @app.get("/api/tracks/{track_id}")
    def get_track(track_id: str):
        return {"id": track_id, **track_or_404(track_id).to_dict()}

    @app.delete("/api/tracks/{track_id}")
    def delete_track(track_id: str):
        track_or_404(track_id)
        lib.remove(track_id)
        return {"ok": True}

    @app.post("/api/tracks/{track_id}/stems")
    def separate_track(track_id: str):
        track_or_404(track_id)
        if not stems_available():
            raise HTTPException(400, "Stem separation is not installed on the engine")
        return {"id": track_id, **lib.separate(track_id).to_dict()}

    @app.get("/api/tracks/{track_id}/audio")
    def track_audio(track_id: str):
        track_or_404(track_id)
        return FileResponse(lib.source_path(track_id))

    @app.get("/api/tracks/{track_id}/matches")
    def track_matches(track_id: str, role: str = "vocal"):
        track_or_404(track_id)
        if role not in ("vocal", "instrumental"):
            raise HTTPException(400, "role must be 'vocal' or 'instrumental'")
        return [{"id": other_id, **m.to_dict()} for other_id, m in lib.matches(track_id, role)]

    @app.post("/api/mashups")
    def make_mashup(req: MashupRequest):
        track_or_404(req.vocal_id)
        track_or_404(req.instrumental_id)
        if req.vocal_id == req.instrumental_id:
            raise HTTPException(400, "Pick two different tracks")
        mashup_id, report = lib.make_mashup(req.vocal_id, req.instrumental_id, req.max_seconds)
        return {"id": mashup_id, "audio_url": f"/api/mashups/{mashup_id}/audio", **report.to_dict()}

    @app.get("/api/mashups/{mashup_id}/audio")
    def mashup_audio(mashup_id: str):
        try:
            path = lib.mashup_path(mashup_id)
        except KeyError:
            raise HTTPException(404, "Mashup not found") from None
        if not path.exists():
            raise HTTPException(404, "Mashup not found")
        return FileResponse(path, media_type="audio/wav")

    return app
