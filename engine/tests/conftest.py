"""Synthetic test tracks with a known tempo, key and bar grid."""

from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

SR = 22050
FIRST_DOWNBEAT = 0.5  # seconds


def synth_track(path: Path, bpm: float, tonic: int, mode: str, bars: int = 12) -> Path:
    """Kick on every beat (accented on beat 1), off-beat hats, and a
    I-IV-V-I (or i-iv-v-i) chord progression, one chord per bar."""
    beat = 60 / bpm
    duration = FIRST_DOWNBEAT + bars * 4 * beat + 1.0
    t = np.arange(int(duration * SR)) / SR
    y = np.zeros_like(t)
    rng = np.random.default_rng(0)

    def at(start: float, length: float):
        i0 = int(start * SR)
        return slice(i0, min(len(t), i0 + int(length * SR)))

    for n in range(bars * 4):
        start = FIRST_DOWNBEAT + n * beat
        s = at(start, 0.18)
        tt = t[s] - start
        y[s] += (1.0 if n % 4 == 0 else 0.55) * np.sin(2 * np.pi * (50 + 60 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 18)
        h = at(start + beat / 2, 0.04)
        y[h] += 0.08 * rng.standard_normal(h.stop - h.start) * np.exp(-(t[h] - start - beat / 2) * 80)

    third = 4 if mode == "major" else 3
    for bar in range(bars):
        root = tonic + [0, 5, 7, 0][bar % 4]
        start = FIRST_DOWNBEAT + bar * 4 * beat
        s = at(start, 4 * beat)
        tt = t[s] - start
        env = np.minimum(1, tt * 20) * np.exp(-tt * 0.4)
        for semis, amp in ((root - 12, 0.35), (root, 0.2), (root + third, 0.2), (root + 7, 0.2)):
            freq = 261.63 * 2 ** (semis / 12)
            y[s] += amp * env * np.sin(2 * np.pi * freq * tt)

    y = 0.8 * y / np.abs(y).max()
    sf.write(path, np.stack([y, y]).T, SR)
    return path


def synth_syncopated(path: Path, bpm: float, bars: int = 16) -> Path:
    """Kick in a 3-3-2 pattern (sixteenths 0, 3, 6, 8, 11, 14), snare on 2
    and 4, bass on the kicks. Trips naive trackers into reading 4/3 of the
    tempo."""
    sixteenth = 60 / bpm / 4
    duration = FIRST_DOWNBEAT + bars * 16 * sixteenth + 1.0
    t = np.arange(int(duration * SR)) / SR
    y = np.zeros_like(t)
    rng = np.random.default_rng(1)
    for bar in range(bars):
        for step in range(16):
            start = FIRST_DOWNBEAT + (bar * 16 + step) * sixteenth
            i0 = int(start * SR)
            if step in (0, 3, 6, 8, 11, 14):
                n = int(0.25 * SR); tt = np.arange(n) / SR; s = slice(i0, i0 + n)
                y[s] += (np.sin(2 * np.pi * (50 + 60 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 12))[: len(y[s])]
                y[s] += (0.4 * np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 6))[: len(y[s])]
            if step in (4, 12):
                n = int(0.15 * SR); s = slice(i0, i0 + n)
                y[s] += (0.5 * rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 25))[: len(y[s])]
    y = 0.8 * y / np.abs(y).max()
    sf.write(path, np.stack([y, y]).T, SR)
    return path


@pytest.fixture(scope="session")
def tracks(tmp_path_factory) -> dict[str, Path]:
    d = tmp_path_factory.mktemp("audio")
    return {
        "c_major_120": synth_track(d / "c_major_120.wav", 120, 0, "major"),
        "d_major_124": synth_track(d / "d_major_124.wav", 124, 2, "major"),
        "a_minor_100": synth_track(d / "a_minor_100.wav", 100, 9, "minor"),
        "syncopated_90": synth_syncopated(d / "syncopated_90.wav", 90),
    }
