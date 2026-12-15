"""How well do two tracks fit together?

A mashup here means: the vocal of track A over the instrumental of track B.
B sets the key; A is pitch-shifted to fit it. For tempo, small gaps are
closed by stretching A alone; bigger gaps are split so both tracks meet in
the middle, which keeps each change small enough to sound natural. The score
says how much the tracks have to bend, and the plan says exactly how.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .analysis import TrackAnalysis
from .keys import PITCH_NAMES, best_shift

# Beyond these, stretched or shifted vocals start to sound processed.
COMFORT_STRETCH = 0.08  # ±8% tempo change
MAX_STRETCH = 0.16
COMFORT_SEMITONES = 2
FREE_STRETCH = 0.02  # changes this small are close to inaudible
SHARE_ABOVE = 0.04  # bigger tempo gaps are split between both tracks


@dataclass
class MashupPlan:
    vocal_id: str
    instrumental_id: str
    target_bpm: float
    tempo_ratio: float  # play the vocal this many times faster (1.03 = 3% faster)
    inst_tempo_ratio: float  # same for the instrumental (1.0 = untouched)
    beat_multiplier: float  # 1, 2 or 0.5 when matching half or double time
    semitones: int  # pitch shift applied to the vocal
    key_distance: int  # Camelot steps between the keys after shifting


@dataclass
class Match:
    score: float  # 0-100
    tempo_score: float
    key_score: float
    energy_score: float
    vocal_score: float | None
    reasons: list[str]
    warnings: list[str]
    plan: MashupPlan

    def to_dict(self) -> dict:
        return asdict(self)


def score_pair(vocal_id: str, vocal: TrackAnalysis, inst_id: str, inst: TrackAnalysis) -> Match:
    reasons: list[str] = []
    warnings: list[str] = []

    # Tempo: allow half-time and double-time matches.
    candidates = [(abs(inst.bpm * m / vocal.bpm - 1), m) for m in (1.0, 2.0, 0.5)]
    _, multiplier = min(candidates)
    gap = inst.bpm * multiplier / vocal.bpm  # how much faster the vocal must go if B stays put
    if abs(gap - 1) <= SHARE_ABOVE:
        tempo_ratio, inst_ratio = gap, 1.0
    else:
        tempo_ratio, inst_ratio = gap**0.5, gap**-0.5  # meet in the middle
    target_bpm = vocal.bpm * tempo_ratio
    stretch = max(abs(tempo_ratio - 1), abs(inst_ratio - 1))
    tempo_score = max(0.0, 1 - max(0.0, stretch - FREE_STRETCH) / (MAX_STRETCH - FREE_STRETCH))
    timing = {1.0: "", 2.0: " (double time)", 0.5: " (half time)"}[multiplier]

    def change(ratio: float) -> str:
        return f"{'sped up' if ratio > 1 else 'slowed'} {abs(ratio - 1) * 100:.1f}%"

    if abs(gap - 1) < 0.01:
        reasons.append(f"Tempos already match ({vocal.bpm:.0f} vs {inst.bpm:.0f} BPM){timing}")
    elif inst_ratio == 1.0:
        reasons.append(f"Vocal {change(tempo_ratio)}{timing}")
    else:
        reasons.append(
            f"Both meet at {target_bpm:.0f} BPM{timing}: vocal {change(tempo_ratio)}, "
            f"instrumental {change(inst_ratio)}"
        )
    if stretch > COMFORT_STRETCH:
        warnings.append(f"Needs a {stretch * 100:.0f}% tempo change, which will be audible")

    # Key.
    semitones, distance = best_shift(vocal.key_obj, inst.key_obj)
    key_score = max(0.0, 1 - 0.08 * abs(semitones) - 0.35 * distance)
    shifted = vocal.key_obj.transposed(semitones)
    if semitones == 0 and distance == 0:
        reasons.append(f"Same key ({inst.key}, {inst.camelot})")
    elif semitones == 0:
        reasons.append(f"Keys sit next to each other ({vocal.camelot} → {inst.camelot})")
    else:
        direction = "up" if semitones > 0 else "down"
        reasons.append(
            f"Vocal shifted {direction} {abs(semitones)} semitone{'s' if abs(semitones) > 1 else ''} "
            f"to {PITCH_NAMES[shifted.tonic]}{'m' if shifted.mode == 'minor' else ''}"
        )
        if abs(semitones) > COMFORT_SEMITONES:
            warnings.append("Large pitch shift: the vocal may sound unnatural")
    if distance > 1:
        warnings.append("Keys clash even after shifting")
    if min(vocal.key_confidence, inst.key_confidence) < 0.05:
        warnings.append("Key detection is unsure for one of the tracks")

    # Energy: similar loudness and drive blend more naturally.
    energy_gap = abs(vocal.loudness_db - inst.loudness_db)
    energy_score = max(0.0, 1 - energy_gap / 12)

    # Vocal strength, once stems are known.
    vocal_score = None
    if vocal.vocal_presence is not None:
        vocal_score = min(1.0, vocal.vocal_presence / 0.3)
        if vocal.vocal_presence < 0.1:
            warnings.append(f"{vocal.title} has little vocal to borrow")
        elif vocal_score >= 1:
            reasons.append(f"{vocal.title} has a strong, clear vocal")

    weights = [(tempo_score, 0.4), (key_score, 0.4), (energy_score, 0.2)]
    if vocal_score is not None:
        weights.append((vocal_score, 0.2))
    total = sum(s * w for s, w in weights) / sum(w for _, w in weights)

    return Match(
        score=round(total * 100, 1),
        tempo_score=round(tempo_score, 3),
        key_score=round(key_score, 3),
        energy_score=round(energy_score, 3),
        vocal_score=None if vocal_score is None else round(vocal_score, 3),
        reasons=reasons,
        warnings=warnings,
        plan=MashupPlan(
            vocal_id=vocal_id,
            instrumental_id=inst_id,
            target_bpm=round(target_bpm, 2),
            tempo_ratio=round(tempo_ratio, 4),
            inst_tempo_ratio=round(inst_ratio, 4),
            beat_multiplier=multiplier,
            semitones=semitones,
            key_distance=distance,
        ),
    )
