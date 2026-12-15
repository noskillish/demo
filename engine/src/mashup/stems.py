"""Stem separation with Demucs (optional).

Demucs splits a song into vocals, drums, bass and other. It needs PyTorch,
so it is an optional extra: `uv sync --extra stems`. Without it the engine
still analyses, matches and renders, but in "blend" mode (full mixes).
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import librosa
import numpy as np

STEM_NAMES = ("vocals", "drums", "bass", "other")
DEMUCS_MODEL = "htdemucs"


def stems_available() -> bool:
    return importlib.util.find_spec("demucs") is not None


def separate(audio_path: Path, out_dir: Path) -> dict[str, str]:
    """Split `audio_path` into stems saved as `out_dir/<stem>.wav`."""
    if not stems_available():
        raise RuntimeError("Demucs is not installed. Run `uv sync --extra stems` in engine/.")
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", DEMUCS_MODEL, "-o", tmp,
             "--filename", "{stem}.{ext}", str(audio_path)],
            check=True,
            capture_output=True,
        )
        produced = Path(tmp) / DEMUCS_MODEL
        stems = {}
        for name in STEM_NAMES:
            target = out_dir / f"{name}.wav"
            shutil.move(produced / f"{name}.wav", target)
            stems[name] = str(target)
    return stems


def vocal_presence(stems: dict[str, str], sr: int = 22050) -> float:
    """Share of the song (0-1) where the vocal is clearly audible."""
    vocals, _ = librosa.load(stems["vocals"], sr=sr, mono=True)
    rest = sum(librosa.load(stems[n], sr=sr, mono=True)[0] for n in STEM_NAMES if n != "vocals")
    n = min(len(vocals), len(rest))
    v_rms = librosa.feature.rms(y=vocals[:n])[0]
    r_rms = librosa.feature.rms(y=rest[:n])[0]
    return float(np.mean(v_rms > 0.25 * (r_rms + 1e-6)))
