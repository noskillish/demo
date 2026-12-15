"""Render a mashup: the vocal of one track over the instrumental of another.

Steps:
1. Take the vocal stem of track A and the drums + bass + other stems of
   track B. Without stems, fall back to "blend" mode: A's full mix, thinned
   out, over B's full mix.
2. Stretch A to B's tempo and shift it to a key that fits B (Rubber Band,
   with formants preserved so voices don't turn chipmunky).
3. Line up A's first bar start with B's first bar start.
4. Clean up and balance: cut the vocal's low end so it doesn't fight B's
   bass, match loudness, fade the ends and keep peaks under 0 dBFS.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

from .analysis import TrackAnalysis
from .compat import MashupPlan
from .stems import STEM_NAMES

SR = 44100
PEAK_CEILING = 10 ** (-1 / 20)  # -1 dBFS


@dataclass
class RenderReport:
    mode: str  # "stems" or "blend"
    stretch_engine: str  # "rubberband" or "librosa"
    vocal_offset: float  # seconds: where A's material starts in the output
    duration: float
    plan: MashupPlan

    def to_dict(self) -> dict:
        return asdict(self)


def rubberband_available() -> bool:
    return shutil.which("rubberband") is not None


def render_mashup(
    vocal: TrackAnalysis,
    vocal_source: Path,
    inst: TrackAnalysis,
    inst_source: Path,
    plan: MashupPlan,
    out_path: Path,
    max_seconds: float | None = None,
) -> RenderReport:
    use_stems = "vocals" in vocal.stems and all(n in inst.stems for n in STEM_NAMES if n != "vocals")
    if use_stems:
        lead = _load(Path(vocal.stems["vocals"]))
        bed = sum(_load(Path(inst.stems[n])) for n in STEM_NAMES if n != "vocals")
    else:
        lead = _load(vocal_source)
        bed = _load(inst_source)

    lead, engine = _stretch_and_shift(lead, plan.tempo_ratio, plan.semitones, formants=use_stems)

    # Align bar starts. After stretching, A's timeline is divided by the ratio.
    lead_downbeat = (vocal.downbeats[0] if vocal.downbeats else 0.0) / plan.tempo_ratio
    bed_downbeat = inst.downbeats[0] if inst.downbeats else 0.0
    offset = bed_downbeat - lead_downbeat
    lead = _place(lead, int(round(offset * SR)), bed.shape[1])

    # Mix.
    lead = _highpass(lead, 120 if use_stems else 300)
    if not use_stems:
        bed = _highpass(bed, 40)  # keep sub-bass from doubling up
    lead *= _active_rms(bed) / max(_active_rms(lead), 1e-9) * (1.0 if use_stems else 0.7)
    mix = bed + lead

    if max_seconds:
        mix = mix[:, : int(max_seconds * SR)]
    mix = _fade(mix, fade_in=0.05, fade_out=min(3.0, mix.shape[1] / SR / 4))
    peak = np.abs(mix).max()
    if peak > PEAK_CEILING:
        mix *= PEAK_CEILING / peak

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out_path, mix.T, SR, subtype="PCM_16")
    return RenderReport(
        mode="stems" if use_stems else "blend",
        stretch_engine=engine,
        vocal_offset=round(offset, 3),
        duration=round(mix.shape[1] / SR, 3),
        plan=plan,
    )


def _load(path: Path) -> np.ndarray:
    audio, _ = librosa.load(path, sr=SR, mono=False)
    if audio.ndim == 1:
        audio = np.stack([audio, audio])
    return audio[:2].astype(np.float32)


def _stretch_and_shift(
    audio: np.ndarray, tempo_ratio: float, semitones: int, formants: bool
) -> tuple[np.ndarray, str]:
    if abs(tempo_ratio - 1) < 1e-4 and semitones == 0:
        return audio, "none"
    if rubberband_available():
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "in.wav", Path(tmp) / "out.wav"
            sf.write(src, audio.T, SR, subtype="FLOAT")
            cmd = ["rubberband", "-q", "--fine", "-T", f"{tempo_ratio:.6f}", "-p", str(semitones)]
            if formants:
                cmd.append("--formant")
            subprocess.run([*cmd, str(src), str(dst)], check=True, capture_output=True)
            out, _ = sf.read(dst, dtype="float32", always_2d=True)
            return out.T, "rubberband"
    # Fallback: phase vocoder. Works, but smears transients more.
    out = []
    for channel in audio:
        ch = librosa.effects.time_stretch(channel, rate=tempo_ratio)
        if semitones:
            ch = librosa.effects.pitch_shift(ch, sr=SR, n_steps=semitones)
        out.append(ch)
    return np.stack(out), "librosa"


def _place(audio: np.ndarray, offset: int, length: int) -> np.ndarray:
    """Shift `audio` by `offset` samples and fit it to `length` samples."""
    out = np.zeros((audio.shape[0], length), dtype=np.float32)
    if offset >= 0:
        chunk = audio[:, : max(0, length - offset)]
        out[:, offset : offset + chunk.shape[1]] = chunk
    else:
        chunk = audio[:, -offset : -offset + length]
        out[:, : chunk.shape[1]] = chunk
    return out


def _highpass(audio: np.ndarray, cutoff: float) -> np.ndarray:
    sos = butter(4, cutoff, btype="highpass", fs=SR, output="sos")
    return sosfiltfilt(sos, audio, axis=1).astype(np.float32)


def _active_rms(audio: np.ndarray) -> float:
    """RMS over the parts that aren't silence, so intros don't skew the level."""
    mono = audio.mean(axis=0)
    frames = librosa.feature.rms(y=mono, frame_length=4096, hop_length=2048)[0]
    if frames.max() <= 0:
        return 0.0
    active = frames[frames > frames.max() * 10 ** (-30 / 20)]
    return float(np.sqrt(np.mean(active**2)))


def _fade(audio: np.ndarray, fade_in: float, fade_out: float) -> np.ndarray:
    n_in, n_out = int(fade_in * SR), int(fade_out * SR)
    if n_in:
        audio[:, :n_in] *= np.linspace(0, 1, n_in, dtype=np.float32)
    if n_out:
        audio[:, -n_out:] *= np.linspace(1, 0, n_out, dtype=np.float32)
    return audio
