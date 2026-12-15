"""Render a mashup: the vocal of one track over the instrumental of another.

Steps:
1. Take the vocal stem of track A and the drums + bass + other stems of
   track B. Without stems, fall back to "blend" mode: A's full mix, thinned
   out, over B's full mix.
2. Bring both to a shared tempo (usually by stretching A; for big gaps both
   move halfway) and shift A to a key that fits B (Rubber Band, with formants
   preserved so voices don't turn chipmunky).
3. Line up bar starts. With stems, A's section is chosen where its vocal is
   strongest, starting on a phrase boundary (every 4 bars); otherwise A's
   first bar goes on B's first bar. With stems, the timing is then checked
   against the drums themselves ("drum lock"): A's own drum stem gets the same
   processing as its vocal and is nudged, by under a beat, to where it best
   lines up with B's drums. That catches beat grids a tracker placed on the
   off-beat, which syncopated and swung grooves easily cause.
4. Clean up and balance: cut the vocal's low end so it doesn't fight B's
   bass, match loudness, fade the ends and normalise peaks to -1 dBFS.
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
    vocal_start: float  # seconds into A's original audio that lands on B's first bar
    drum_lock: float | None  # seconds the drum lock moved the vocal (None = not applied)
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

    bed_downbeat = _steady(inst.beats, inst.downbeats[0]) if inst.downbeats else 0.0
    if abs(plan.inst_tempo_ratio - 1) > 1e-4:
        bed, _ = _stretch_and_shift(bed, plan.inst_tempo_ratio, 0, formants=False)
        bed_downbeat /= plan.inst_tempo_ratio

    # Which part of A goes on B's first bar.
    vocal_start = vocal.downbeats[0] if vocal.downbeats else 0.0
    pickup = 0.0
    if use_stems and vocal.downbeats:
        window = bed.shape[1] / SR - bed_downbeat
        if max_seconds:
            window = min(window, max_seconds - bed_downbeat)
        vocal_start = _strongest_phrase(lead, vocal.downbeats, window * plan.tempo_ratio)
        vocal_start = _steady(vocal.beats, vocal_start, window * plan.tempo_ratio)
        # Silence anything before the chosen section, keeping one beat of pickup.
        pickup = vocal_start - 60 / vocal.bpm
        lead = _mute_before(lead, pickup)

    lead, engine = _stretch_and_shift(lead, plan.tempo_ratio, plan.semitones, formants=use_stems)

    # Align bar starts. After stretching, A's timeline is divided by the ratio.
    offset = bed_downbeat - vocal_start / plan.tempo_ratio

    drum_lock = None
    if use_stems and "drums" in vocal.stems:
        drum_lock = _drum_lock(
            Path(vocal.stems["drums"]), plan.tempo_ratio, pickup, offset, bed, 60 / plan.target_bpm
        )
        if drum_lock is not None:
            offset += drum_lock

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
    if peak > 0:
        mix *= PEAK_CEILING / peak  # bring every mashup to the same peak level

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out_path, mix.T, SR, subtype="PCM_16")
    return RenderReport(
        mode="stems" if use_stems else "blend",
        stretch_engine=engine,
        vocal_offset=round(offset, 3),
        vocal_start=round(vocal_start, 3),
        drum_lock=None if drum_lock is None else round(drum_lock, 3),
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


def _drum_lock(
    drums_path: Path, tempo_ratio: float, pickup: float, offset: float, bed: np.ndarray, beat: float
) -> float | None:
    """How far to move A so its own drums land on B's: within ±0.6 beat.

    Returns None when A has too little drumming to judge by.
    """
    drums = _mute_before(_load(drums_path), pickup)
    if _active_rms(drums) < 0.01 * max(_active_rms(bed), 1e-9) or np.abs(drums).max() < 1e-3:
        return None
    drums, _ = _stretch_and_shift(drums, tempo_ratio, 0, formants=False)
    drums = _place(drums, int(round(offset * SR)), bed.shape[1])
    lag = _best_lag(_onset_envelope(drums), _onset_envelope(bed), int(0.6 * beat * _ENV_RATE))
    return None if lag is None else lag / _ENV_RATE


_ENV_SR, _ENV_HOP = 22050, 256
_ENV_RATE = _ENV_SR / _ENV_HOP  # onset-envelope frames per second


def _onset_envelope(audio: np.ndarray) -> np.ndarray:
    mono = librosa.resample(audio.mean(axis=0), orig_sr=SR, target_sr=_ENV_SR)
    return librosa.onset.onset_strength(y=mono, sr=_ENV_SR, hop_length=_ENV_HOP)


def _best_lag(moving: np.ndarray, fixed: np.ndarray, max_lag: int) -> int | None:
    """Frames to delay `moving` so it best matches `fixed` (negative = earlier)."""
    k = min(len(moving), len(fixed))
    a, b = moving[:k] - moving[:k].mean(), fixed[:k] - fixed[:k].mean()
    if not a.any() or not b.any() or k <= 2 * max_lag:
        return None
    lags = np.arange(-max_lag, max_lag + 1)
    scores = [np.dot(a[max(0, -l) : k - max(0, l)], b[max(0, l) : k - max(0, -l)]) for l in lags]
    return int(lags[int(np.argmax(scores))])


def _steady(beats: list[float], at: float, span: float = 20.0) -> float:
    """Where a steady beat grid puts the beat at `at`.

    Beat trackers jitter, especially on swung or live-played music, so one
    detected beat can be off by a good fraction of a beat. Fitting a straight
    line through the beats around it averages that out.
    """
    b = np.asarray(beats)
    near = np.nonzero((b >= at - 4.0) & (b <= at + span))[0]
    if len(near) < 8:
        return at
    slope, intercept = np.polyfit(near, b[near], 1)
    i = int(np.argmin(np.abs(b - at)))
    return float(slope * i + intercept)


def _strongest_phrase(vocals: np.ndarray, downbeats: list[float], window: float) -> float:
    """Start of the 4-bar-aligned stretch of `window` seconds with the most vocal."""
    mono = np.abs(vocals).mean(axis=0)
    energy = np.cumsum(np.r_[0.0, mono.astype(np.float64) ** 2])

    def sung(start: float) -> float:
        a = int(start * SR)
        b = min(len(mono), int((start + window) * SR))
        return energy[b] - energy[a] if b > a else 0.0

    candidates = downbeats[::4]
    return max(candidates, key=sung)


def _mute_before(audio: np.ndarray, seconds: float) -> np.ndarray:
    cut = int(max(0.0, seconds) * SR)
    if cut <= 0:
        return audio
    audio = audio.copy()
    audio[:, :cut] = 0
    ramp = min(int(0.05 * SR), audio.shape[1] - cut)
    audio[:, cut : cut + ramp] *= np.linspace(0, 1, ramp, dtype=np.float32)
    return audio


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
