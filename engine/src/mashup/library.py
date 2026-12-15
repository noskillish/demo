"""On-disk track library.

    <root>/tracks/<id>/source.<ext>    the uploaded file
    <root>/tracks/<id>/analysis.json   tempo, key, beat grid, ...
    <root>/tracks/<id>/stems/*.wav     vocals, drums, bass, other (optional)
    <root>/mashups/<id>.wav            rendered mashups, with a .json report

A track's id is a hash of its contents, so adding the same file twice is free.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path

from . import stems as stem_tools
from .analysis import TrackAnalysis, analyze
from .compat import Match, score_pair
from .render import RenderReport, render_mashup

AUDIO_EXTENSIONS = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".aiff", ".aif"}


def default_root() -> Path:
    return Path(os.environ.get("MASHUP_LIBRARY", "library")).resolve()


class Library:
    def __init__(self, root: Path | None = None):
        self.root = (root or default_root()).resolve()
        self.tracks_dir = self.root / "tracks"
        self.mashups_dir = self.root / "mashups"
        self.tracks_dir.mkdir(parents=True, exist_ok=True)
        self.mashups_dir.mkdir(parents=True, exist_ok=True)

    # Tracks ---------------------------------------------------------------

    def add(self, path: Path, title: str | None = None, separate: bool = False) -> tuple[str, TrackAnalysis]:
        path = Path(path)
        if path.suffix.lower() not in AUDIO_EXTENSIONS:
            raise ValueError(f"Unsupported file type: {path.suffix or 'none'}")
        track_id = _hash_file(path)
        track_dir = self.tracks_dir / track_id
        analysis_file = track_dir / "analysis.json"

        if analysis_file.exists():
            analysis = self.get(track_id)
        else:
            track_dir.mkdir(parents=True, exist_ok=True)
            source = track_dir / f"source{path.suffix.lower()}"
            shutil.copyfile(path, source)
            analysis = analyze(source, title=title or path.stem)
            self._save(track_id, analysis)

        if separate and not analysis.stems:
            analysis = self.separate(track_id)
        return track_id, analysis

    def separate(self, track_id: str) -> TrackAnalysis:
        analysis = self.get(track_id)
        analysis.stems = stem_tools.separate(self.source_path(track_id), self.tracks_dir / track_id / "stems")
        analysis.vocal_presence = round(stem_tools.vocal_presence(analysis.stems), 3)
        self._save(track_id, analysis)
        return analysis

    def get(self, track_id: str) -> TrackAnalysis:
        file = self.tracks_dir / _safe_id(track_id) / "analysis.json"
        if not file.exists():
            raise KeyError(track_id)
        return TrackAnalysis.from_dict(json.loads(file.read_text()))

    def all(self) -> dict[str, TrackAnalysis]:
        tracks = {}
        for d in sorted(self.tracks_dir.iterdir()):
            if (d / "analysis.json").exists():
                tracks[d.name] = self.get(d.name)
        return tracks

    def source_path(self, track_id: str) -> Path:
        matches = list((self.tracks_dir / _safe_id(track_id)).glob("source.*"))
        if not matches:
            raise KeyError(track_id)
        return matches[0]

    def remove(self, track_id: str) -> None:
        shutil.rmtree(self.tracks_dir / _safe_id(track_id), ignore_errors=True)

    # Discovery ------------------------------------------------------------

    def matches(self, track_id: str, role: str = "vocal") -> list[tuple[str, Match]]:
        """Rank every other track against `track_id`.

        role="vocal": `track_id` supplies the vocal, others the instrumental.
        role="instrumental": the other way round.
        """
        me = self.get(track_id)
        results = []
        for other_id, other in self.all().items():
            if other_id == track_id:
                continue
            if role == "vocal":
                match = score_pair(track_id, me, other_id, other)
            else:
                match = score_pair(other_id, other, track_id, me)
            results.append((other_id, match))
        return sorted(results, key=lambda r: r[1].score, reverse=True)

    # Mashups --------------------------------------------------------------

    def make_mashup(self, vocal_id: str, inst_id: str, max_seconds: float | None = None) -> tuple[str, RenderReport]:
        vocal, inst = self.get(vocal_id), self.get(inst_id)
        plan = score_pair(vocal_id, vocal, inst_id, inst).plan
        mashup_id = f"{vocal_id}-{inst_id}"
        out = self.mashup_path(mashup_id)
        report = render_mashup(
            vocal, self.source_path(vocal_id), inst, self.source_path(inst_id), plan, out, max_seconds
        )
        out.with_suffix(".json").write_text(json.dumps(report.to_dict(), indent=2))
        return mashup_id, report

    def mashup_path(self, mashup_id: str) -> Path:
        return self.mashups_dir / f"{_safe_id(mashup_id)}.wav"

    def _save(self, track_id: str, analysis: TrackAnalysis) -> None:
        (self.tracks_dir / track_id / "analysis.json").write_text(json.dumps(analysis.to_dict(), indent=2))


def _hash_file(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def _safe_id(value: str) -> str:
    if not value or not all(c.isalnum() or c == "-" for c in value):
        raise KeyError(value)
    return value
