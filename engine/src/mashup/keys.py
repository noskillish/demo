"""Musical key detection and the Camelot wheel.

Key detection uses the Krumhansl-Schmuckler method: average the song's
chroma (energy per pitch class) and correlate it against a major and a minor
key profile rotated to all 12 tonics. The best correlation wins.

The Camelot wheel numbers keys 1-12 around the circle of fifths, with "B" for
major and "A" for minor. Neighbours on the wheel mix well: the same code,
one number up or down, or the same number with the other letter (the
relative major or minor).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

PITCH_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]

# Krumhansl-Kessler key profiles, tonic first.
_MAJOR_PROFILE = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
_MINOR_PROFILE = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


@dataclass(frozen=True)
class Key:
    tonic: int  # pitch class 0-11, C = 0
    mode: str  # "major" or "minor"

    @property
    def name(self) -> str:
        return PITCH_NAMES[self.tonic] + ("m" if self.mode == "minor" else "")

    @property
    def camelot(self) -> str:
        number, letter = camelot_code(self)
        return f"{number}{letter}"

    def transposed(self, semitones: int) -> "Key":
        return Key((self.tonic + semitones) % 12, self.mode)


def camelot_code(key: Key) -> tuple[int, str]:
    """Return the Camelot number (1-12) and letter (A minor, B major)."""
    major_tonic = key.tonic if key.mode == "major" else (key.tonic + 3) % 12
    number = (major_tonic * 7 + 7) % 12 + 1  # C major -> 8B, G -> 9B, ...
    return number, "B" if key.mode == "major" else "A"


def camelot_distance(a: Key, b: Key) -> int:
    """Steps between two keys on the Camelot wheel.

    0 = same key, 1 = a harmonic neighbour (one step round the wheel, or the
    relative major/minor), higher = increasingly clashing.
    """
    na, la = camelot_code(a)
    nb, lb = camelot_code(b)
    around = min((na - nb) % 12, (nb - na) % 12)
    return around + (0 if la == lb else 1)


def detect_key(chroma: np.ndarray) -> tuple[Key, float]:
    """Detect the key from a chroma matrix (12 x frames) or vector (12).

    Returns the key and a confidence: how far the winning correlation is
    ahead of the runner-up (0 = a coin toss, ~0.3+ = clear).
    """
    profile = chroma.mean(axis=1) if chroma.ndim == 2 else chroma
    scores: list[tuple[float, Key]] = []
    for tonic in range(12):
        for mode, template in (("major", _MAJOR_PROFILE), ("minor", _MINOR_PROFILE)):
            corr = np.corrcoef(profile, np.roll(template, tonic))[0, 1]
            scores.append((float(np.nan_to_num(corr)), Key(tonic, mode)))
    scores.sort(key=lambda s: s[0], reverse=True)
    best, runner_up = scores[0], scores[1]
    return best[1], max(0.0, best[0] - runner_up[0])


def best_shift(source: Key, target: Key, max_shift: int = 6) -> tuple[int, int]:
    """Smallest pitch shift (in semitones) that makes `source` fit `target`.

    Prefers an exact key match, then a wheel neighbour, and among equals the
    smallest shift. Returns (semitones, Camelot distance after shifting).
    """
    options = []
    for shift in range(-max_shift + 1, max_shift + 1):  # -5 .. +6
        distance = camelot_distance(source.transposed(shift), target)
        # Every semitone of shift costs a little audio quality; every step on
        # the wheel costs harmony. One wheel step is worth about two semitones.
        options.append((distance * 2 + abs(shift), distance, abs(shift), shift))
    _, distance, _, shift = min(options)
    return shift, distance
