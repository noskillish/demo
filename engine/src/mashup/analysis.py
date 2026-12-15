"""Per-track analysis: tempo, beat grid, bar starts (downbeats), key, energy."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

import librosa
import numpy as np

from .keys import Key, detect_key

ANALYSIS_SR = 22050
BEATS_PER_BAR = 4  # 4/4 covers nearly all pop, dance and hip-hop


@dataclass
class TrackAnalysis:
    title: str
    duration: float
    bpm: float
    beats: list[float]
    downbeats: list[float]
    key: str
    key_tonic: int
    key_mode: str
    camelot: str
    key_confidence: float
    loudness_db: float
    bar_energy: list[float]  # 0-1 per bar, for finding drops and quiet parts
    vocal_presence: float | None = None  # 0-1, filled in once stems exist
    stems: dict[str, str] = field(default_factory=dict)

    @property
    def key_obj(self) -> Key:
        return Key(self.key_tonic, self.key_mode)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "TrackAnalysis":
        return cls(**data)


def analyze(path: str | Path, title: str | None = None) -> TrackAnalysis:
    path = Path(path)
    y, sr = librosa.load(path, sr=ANALYSIS_SR, mono=True)
    if y.size == 0:
        raise ValueError(f"{path.name} contains no audio")
    duration = len(y) / sr

    # Tempo and beats. Low-frequency onsets (mostly kick drums) are used to
    # make sure the grid sits on the beat rather than between beats.
    low_onsets = librosa.onset.onset_strength(y=y, sr=sr, fmax=200, n_mels=16)
    onsets = librosa.onset.onset_strength(y=y, sr=sr)
    tempo, beat_frames = librosa.beat.beat_track(onset_envelope=onsets, sr=sr, units="frames")
    tracked = float(np.atleast_1d(tempo)[0])
    resolved = _resolve_tempo_family(onsets, sr, tracked)
    if resolved != tracked:
        _, beat_frames = librosa.beat.beat_track(onset_envelope=onsets, sr=sr, bpm=resolved, units="frames")
    beat_frames = _snap_to_kicks(beat_frames, low_onsets)
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)
    bpm = _bpm_from_beats(beat_times)

    # Key, from the harmonic part only so drums don't smear the chroma.
    y_harm = librosa.effects.harmonic(y)
    chroma = librosa.feature.chroma_cqt(y=y_harm, sr=sr)
    key, key_conf = detect_key(chroma)

    downbeat_times = _find_downbeats(low_onsets, sr, beat_frames, chroma)

    # The beat tracker drops weak beats at the edges (quiet intros, fade-outs).
    # Extend the grid to the whole song so "the first bar" really is the first.
    period = 60 / bpm
    beat_times = _extend_grid(beat_times, period, duration)
    downbeat_times = _extend_grid(downbeat_times, period * BEATS_PER_BAR, duration)

    # Loudness and energy per bar.
    rms = librosa.feature.rms(y=y)[0]
    loudness_db = float(20 * np.log10(np.sqrt(np.mean(y**2)) + 1e-9))
    bar_energy = _bar_energy(rms, sr, downbeat_times, duration)

    return TrackAnalysis(
        title=title or path.stem,
        duration=round(duration, 3),
        bpm=round(bpm, 2),
        beats=[round(float(t), 3) for t in beat_times],
        downbeats=[round(float(t), 3) for t in downbeat_times],
        key=key.name,
        key_tonic=key.tonic,
        key_mode=key.mode,
        camelot=key.camelot,
        key_confidence=round(key_conf, 3),
        loudness_db=round(loudness_db, 2),
        bar_energy=[round(float(e), 3) for e in bar_energy],
    )


# Beat trackers sometimes lock onto the wrong pulse: on a syncopated groove
# (a 3-3-2 kick pattern, say) the dotted-eighth pulse can look like the beat,
# giving a reading 4/3 or 3/4 of the truth, or something in between. Half and
# double readings are a different, harmless ambiguity: matching handles them.
_SWITCH_MARGIN = 1.1  # another tempo must explain the rhythm 10% better
_SAME_FAMILY = 0.04  # within 4% of the reading, its half or its double


def _resolve_tempo_family(onsets: np.ndarray, sr: int, bpm: float, hop: int = 512) -> float:
    """Check the tracker's tempo against every tempo from 55 to 200 BPM.

    Each candidate is scored by how strongly the onsets repeat after one beat,
    two beats, one bar and two bars at that tempo (bars weigh more: grooves
    repeat per bar). The tracker's reading is kept unless a tempo outside its
    half/double family clearly scores higher; then the member of the winner's
    family closest to the original reading is returned.
    """
    x = onsets - onsets.mean()
    if not np.any(x):
        return bpm
    ac = librosa.autocorrelate(x)
    ac = ac / ac[0]
    fps = sr / hop

    def score(candidate: float) -> float:
        parts = []
        for beats, weight in ((1, 1.0), (2, 1.0), (4, 1.5), (8, 1.5)):
            lag = int(round(beats * 60 / candidate * fps))
            if lag + 2 < len(ac):
                parts.append(weight * ac[max(0, lag - 1) : lag + 2].max())
        return float(np.mean(parts)) if parts else -1.0

    def family(b: float) -> list[float]:
        return [b * m for m in (1.0, 0.5, 2.0) if 55 <= b * m <= 200]

    current = max((score(m) for m in family(bpm)), default=-1.0)
    grid = np.arange(55.0, 200.0, 0.25)
    scores = np.array([score(b) for b in grid])
    best = float(grid[scores.argmax()])
    same_family = any(abs(best / m - 1) < _SAME_FAMILY for m in (bpm, bpm / 2, bpm * 2))
    if same_family or scores.max() <= current * _SWITCH_MARGIN:
        return bpm
    return min(family(best), key=lambda m: abs(np.log(m / bpm)))


def _bpm_from_beats(beat_times: np.ndarray) -> float:
    """Tempo from the average gap between beats.

    More precise than librosa's global tempo estimate, which is quantised.
    Gaps far from the median (dropouts, fills) are ignored.
    """
    if len(beat_times) < 2:
        return 120.0
    gaps = np.diff(beat_times)
    typical = gaps[np.abs(gaps / np.median(gaps) - 1) < 0.1]
    return float(60 / (typical.mean() if typical.size else np.median(gaps)))


def _extend_grid(times: np.ndarray, period: float, duration: float) -> np.ndarray:
    """Continue an evenly spaced grid backwards to 0 s and forwards to the end."""
    if len(times) == 0:
        return times
    before = times[0] - period * np.arange(int(times[0] / period), 0, -1)
    after = times[-1] + period * np.arange(1, int((duration - times[-1]) / period) + 1)
    return np.r_[before, times, after]


def _snap_to_kicks(beat_frames: np.ndarray, low_onsets: np.ndarray) -> np.ndarray:
    """Move the grid half a beat if the kicks land between the tracked beats.

    Busy off-beat hi-hats can pull the beat tracker onto the "and" of each
    beat. Kick drums nearly always sit on the beat, so if the low end hits
    harder halfway between tracked beats, the halfway points are the beats.
    """
    if len(beat_frames) < 4:
        return beat_frames
    last = len(low_onsets) - 1
    on = low_onsets[np.clip(beat_frames, 0, last)].mean()
    mids = (beat_frames[:-1] + beat_frames[1:]) // 2
    between = low_onsets[np.clip(mids, 0, last)].mean()
    if between > 1.5 * on:
        return mids
    return beat_frames


def _find_downbeats(
    low_onsets: np.ndarray, sr: int, beat_frames: np.ndarray, chroma: np.ndarray
) -> np.ndarray:
    """Pick which of every 4 beats starts a bar.

    Bars usually start with a kick drum and a chord change, so for each of the
    four possible phases we add up low-frequency punch and harmonic change on
    those beats, and take the strongest phase.
    """
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)
    if len(beat_frames) < BEATS_PER_BAR * 2:
        return beat_times[:1]

    # Strongest low-end hit within a frame or two of each beat.
    padded = np.pad(low_onsets, 2)
    kick = np.array([padded[f : f + 5].max() for f in np.clip(beat_frames, 0, len(low_onsets) - 1)])

    # sync() returns one column before the first beat, then one per beat,
    # so diff[k] is the harmonic change arriving on beat k.
    beat_chroma = librosa.util.sync(chroma, beat_frames, aggregate=np.median)
    change = np.linalg.norm(np.diff(beat_chroma, axis=1), axis=0)[: len(beat_frames)]

    def norm(v: np.ndarray) -> np.ndarray:
        return (v - v.mean()) / (v.std() + 1e-9)

    strength = norm(kick) + norm(change)
    phase = int(np.argmax([strength[p::BEATS_PER_BAR].mean() for p in range(BEATS_PER_BAR)]))
    return beat_times[phase::BEATS_PER_BAR]


def _bar_energy(rms: np.ndarray, sr: int, downbeats: np.ndarray, duration: float) -> np.ndarray:
    if len(downbeats) == 0:
        return np.array([1.0])
    times = librosa.frames_to_time(np.arange(len(rms)), sr=sr)
    edges = np.r_[downbeats, duration]
    energy = np.array(
        [rms[(times >= a) & (times < b)].mean() if np.any((times >= a) & (times < b)) else 0.0
         for a, b in zip(edges[:-1], edges[1:])]
    )
    peak = energy.max()
    return energy / peak if peak > 0 else energy
