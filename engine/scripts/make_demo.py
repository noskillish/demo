"""Make two original demo songs and mash them up with the engine.

    uv run python scripts/make_demo.py [OUT_DIR]

Writes to OUT_DIR (default ./demo):
    song_a.mp3   "Neon Lines": synth-pop, 126 BPM, D major, with a lead vocal
    song_b.mp3   "Low Tide": house, 120 BPM, A minor, with its own vocal
    mashup.mp3   Song A's vocal over Song B's instrumental, made by the engine

Every part is synthesised, so each song comes with exact stems (vocals,
drums, bass, other). That lets the engine run in stems mode without Demucs.
The "vocal" is a formant synthesiser singing vowels: no real voice or words.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

from mashup.library import Library
from mashup.stems import vocal_presence

SR = 44100
RNG = np.random.default_rng(7)
STEMS = ("vocals", "drums", "bass", "other")

# Vowel formants (Hz): F1, F2, F3.
VOWELS = {
    "ah": (730, 1090, 2440),
    "oh": (570, 840, 2410),
    "ee": (300, 2100, 2900),
    "eh": (530, 1840, 2480),
    "oo": (320, 870, 2240),
}


def hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def lowpass(x: np.ndarray, cutoff: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, cutoff, "lowpass", fs=SR, output="sos"), x)


def highpass(x: np.ndarray, cutoff: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, cutoff, "highpass", fs=SR, output="sos"), x)


def bandpass(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return sosfilt(butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def env(n: int, attack: float, release: float) -> np.ndarray:
    e = np.ones(n)
    a, r = min(n, int(attack * SR)), min(n, int(release * SR))
    if a:
        e[:a] = np.linspace(0, 1, a)
    if r:
        e[-r:] *= np.linspace(1, 0, r)
    return e


# --- Instruments ----------------------------------------------------------

def kick(punch: float = 1.0) -> np.ndarray:
    t = np.arange(int(0.4 * SR)) / SR
    f = 48 + 110 * np.exp(-t * 32)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
    click = RNG.standard_normal(len(t)) * np.exp(-t * 400) * 0.3
    return punch * (body + click)


def clap() -> np.ndarray:
    t = np.arange(int(0.3 * SR)) / SR
    bursts = sum(np.exp(-np.clip(t - d, 0, None) * 120) * (t >= d) for d in (0, 0.011, 0.022))
    tail = np.exp(-t * 18)
    return bandpass(RNG.standard_normal(len(t)), 900, 3500) * (0.6 * bursts + 0.5 * tail)


def snare() -> np.ndarray:
    t = np.arange(int(0.25 * SR)) / SR
    tone = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30)
    noise = highpass(RNG.standard_normal(len(t)), 1500) * np.exp(-t * 22)
    return 0.6 * tone + 0.5 * noise


def hat(open_: bool = False) -> np.ndarray:
    length = 0.3 if open_ else 0.05
    t = np.arange(int(length * SR)) / SR
    return highpass(RNG.standard_normal(len(t)), 7000, 4) * np.exp(-t * (10 if open_ else 90))


def saw(freq: float, n: int, detune_cents: float = 0) -> np.ndarray:
    f = freq * 2 ** (detune_cents / 1200)
    phase = (np.arange(n) * f / SR + RNG.random()) % 1.0
    return 2 * phase - 1


def pad_chord(midis: list[int], seconds: float) -> np.ndarray:
    n = int(seconds * SR)
    out = sum(saw(hz(m), n, d) for m in midis for d in (-7, 7))
    return lowpass(out, 1800) * env(n, 0.25, 0.3) / len(midis)


def pluck(midi: int, seconds: float) -> np.ndarray:
    n = int(seconds * SR)
    t = np.arange(n) / SR
    f = hz(midi)
    tone = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    return tone * np.exp(-t * 9) * env(n, 0.003, 0.02)


def bass_note(midi: int, seconds: float, bright: float) -> np.ndarray:
    n = int(seconds * SR)
    t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * hz(midi) * t)
    grit = lowpass(saw(hz(midi), n), 250 + 900 * bright)
    return (0.8 * sub + 0.4 * bright * grit) * env(n, 0.005, 0.04)


def voice(notes: list[tuple[float, float, int, str]], song: "Song", formant_scale: float = 1.0) -> np.ndarray:
    """Formant synthesiser: a buzzy source shaped by vowel resonances, with
    glides between notes, delayed vibrato and a little breath."""
    n = song.n
    f0 = np.zeros(n)
    amp = np.zeros(n)
    formants = np.zeros((3, n))
    prev_end, prev_hz = -1, None
    for start_beat, length_beats, midi, vowel in notes:
        s, e = int(song.time(start_beat) * SR), int(song.time(start_beat + length_beats) * SR)
        e = min(e, n)
        t = np.arange(e - s) / SR
        target = hz(midi)
        curve = np.full(e - s, target)
        if prev_hz and s - prev_end < 0.06 * SR:  # legato: glide into the note
            g = min(len(t), int(0.06 * SR))
            curve[:g] = prev_hz * (target / prev_hz) ** np.linspace(0, 1, g)
        vib_depth = np.clip((t - 0.18) / 0.25, 0, 1) * 0.22
        curve *= 2 ** (vib_depth * np.sin(2 * np.pi * 5.4 * t) / 12)
        f0[s:e] = curve
        amp[s:e] = env(e - s, 0.035, 0.07) * (0.85 + 0.15 * np.clip(t / 0.4, 0, 1))
        formants[:, s:e] = np.array(VOWELS[vowel])[:, None] * formant_scale
        prev_end, prev_hz = e, target

    # Smooth vowel changes so they morph instead of clicking.
    kernel = np.hanning(int(0.04 * SR))
    kernel /= kernel.sum()
    for i in range(3):
        held = formants[i].copy()
        filled = np.maximum.accumulate(np.where(held > 0, np.arange(n), 0))
        formants[i] = fftconvolve(held[filled], kernel, mode="same")

    active = np.nonzero(amp > 0)[0]
    phase = 2 * np.pi * np.cumsum(f0) / SR
    out = np.zeros(n)
    widths, gains = (110, 140, 230), (1.0, 0.55, 0.25)
    fa, pa = f0[active], phase[active]
    for k in range(1, 36):
        fk = k * fa
        weight = sum(g * np.exp(-((fk - formants[i, active]) / w) ** 2) for i, (w, g) in enumerate(zip(widths, gains)))
        weight = (weight + 0.03) / k**0.6 * (fk < 9000)
        out[active] += weight * np.sin(k * pa)
    breath = bandpass(RNG.standard_normal(n), 2000, 7000) * 0.02
    return (out + breath) * amp


def reverb(x: np.ndarray, seconds: float, wet: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * SR)) / SR
    ir = rng.standard_normal(len(t)) * np.exp(-t * 6.9 / seconds)
    ir = lowpass(ir, 6000)
    ir /= np.sqrt(np.sum(ir**2))
    return x + wet * fftconvolve(x, ir)[: len(x)]


# --- Songs ----------------------------------------------------------------

@dataclass
class Song:
    title: str
    bpm: float
    bars: int
    lead_in: float = 0.3

    def __post_init__(self):
        self.beat = 60 / self.bpm
        self.n = int((self.lead_in + self.bars * 4 * self.beat + 2.5) * SR)
        self.stems = {s: np.zeros((2, self.n)) for s in STEMS}

    def time(self, beat: float) -> float:
        return self.lead_in + beat * self.beat

    def put(self, stem: str, beat: float, sound: np.ndarray, gain: float = 1.0, pan: float = 0.0) -> None:
        s = int(self.time(beat) * SR)
        e = min(self.n, s + len(sound))
        left, right = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2)
        self.stems[stem][0, s:e] += gain * left * sound[: e - s]
        self.stems[stem][1, s:e] += gain * right * sound[: e - s]

    def put_stereo(self, stem: str, signal: np.ndarray, gain: float, width_ms: float = 0, seed: int = 0) -> None:
        wet_l = reverb(signal, 1.6, 0.35, seed)
        wet_r = reverb(signal, 1.6, 0.35, seed + 1)
        d = int(width_ms / 1000 * SR)
        if d:
            wet_r = np.r_[np.zeros(d), wet_r[:-d]]
        self.stems[stem][0] += gain * wet_l
        self.stems[stem][1] += gain * wet_r


def chord_tones(root: int, minor: bool, octave: int = 60) -> list[int]:
    r = octave + (root - octave) % 12
    return [r, r + (3 if minor else 4), r + 7]


def neon_lines() -> Song:
    """Synth-pop, 126 BPM, D major. Chords Bm-G-D-A. Vocal in bars 4-19 and 24-31."""
    song = Song("Neon Lines", 126, 32)
    prog = [(11, True), (7, False), (2, False), (9, False)]  # Bm G D A
    for bar in range(song.bars):
        b0 = bar * 4
        root, minor = prog[bar % 4]
        breakdown = 20 <= bar < 24
        # Drums: four on the floor, claps on 2 and 4, sixteenth hats.
        for beat in range(4):
            if not breakdown:
                song.put("drums", b0 + beat, kick(1.0 if beat == 0 else 0.85), 0.9)
            if beat in (1, 3):
                song.put("drums", b0 + beat, clap(), 0.35 if not breakdown else 0.2)
        for s in range(16):
            song.put("drums", b0 + s / 4, hat(), 0.11 if s % 2 else 0.07, pan=0.3)
        # Bass: driving eighths on the root.
        for e in range(8):
            song.put("bass", b0 + e / 2, bass_note(36 + (root - 36) % 12, song.beat / 2 * 0.9, bright=0.9), 0.45)
        # Pads.
        pad = pad_chord(chord_tones(root, minor, 57), 4 * song.beat)
        song.put("other", b0, pad, 0.35, pan=-0.2)
        song.put("other", b0, pad_chord([m + 12 for m in chord_tones(root, minor, 57)], 4 * song.beat), 0.15, pan=0.3)

    verse = [
        (0.5, .5, 66, "ah"), (1, 1, 71, "oh"), (2, .5, 69, "ee"), (2.5, 1.5, 66, "ah"),
        (4.5, .5, 67, "eh"), (5, 1, 71, "oh"), (6, .5, 74, "ah"), (6.5, 1.5, 71, "oo"),
        (8.5, .5, 69, "ah"), (9, 1, 66, "ee"), (10, .5, 64, "eh"), (10.5, 1.5, 62, "oh"),
        (12.5, .5, 61, "ah"), (13, 1, 64, "eh"), (14, 2, 69, "ah"),
        (16.5, .5, 66, "ah"), (17, 1, 71, "oh"), (18, .5, 73, "ee"), (18.5, 1.5, 74, "ah"),
        (20.5, .5, 74, "eh"), (21, 1, 71, "oh"), (22, 1, 67, "ah"), (23, 1, 71, "oo"),
        (24, 1.5, 69, "ah"), (25.5, .5, 66, "ee"), (26, 1, 64, "eh"), (27, 1, 66, "oh"),
        (28, 3, 64, "ah"),
    ]
    chorus = [
        (0, 1.5, 74, "oh"), (1.5, .5, 73, "ee"), (2, 2, 71, "ah"),
        (4, 1.5, 74, "oh"), (5.5, .5, 76, "eh"), (6, 2, 74, "ah"),
        (8, 1, 78, "ee"), (9, 1, 76, "ah"), (10, 1, 74, "oh"), (11, 1, 69, "ah"),
        (12, 2, 73, "oh"), (14, 1, 76, "eh"), (15, 1, 73, "ah"),
        (16, 1.5, 74, "oh"), (17.5, .5, 73, "ee"), (18, 2, 71, "ah"),
        (20, 1.5, 74, "oh"), (21.5, .5, 76, "eh"), (22, 2, 74, "ah"),
        (24, 1, 78, "ee"), (25, 1, 76, "ah"), (26, 2, 74, "oh"),
        (28, 2, 76, "ah"), (30, 2, 73, "oh"),
    ]
    melody = (
        [(16 + b, l, m, v) for b, l, m, v in verse]
        + [(48 + b, l, m, v) for b, l, m, v in chorus]
        + [(96 + b, l, m, v) for b, l, m, v in chorus[:-2]] + [(124, 4, 74, "ah")]
    )
    song.put_stereo("vocals", voice(melody, song), 0.5, seed=1)
    return song


def low_tide() -> Song:
    """House, 120 BPM, A minor. Chords Am-F-C-G. Its own (lower) vocal in bars 8-15 and 24-31."""
    song = Song("Low Tide", 120, 36)
    prog = [(9, True), (5, False), (0, False), (7, False)]  # Am F C G
    for bar in range(song.bars):
        b0 = bar * 4
        root, minor = prog[bar % 4]
        intro = bar < 4
        for beat in range(4):
            song.put("drums", b0 + beat, kick(1.0 if beat == 0 else 0.9), 1.0)
            song.put("drums", b0 + beat + 0.5, hat(open_=True), 0.12 if not intro else 0.07, pan=-0.2)
            if beat in (1, 3) and not intro:
                song.put("drums", b0 + beat, snare(), 0.35)
        for s in (0.75, 1.75, 2.75, 3.75):
            song.put("drums", b0 + s, hat(), 0.08, pan=0.4)
        # Bass: syncopated deep sub.
        r = 33 + (root - 33) % 12
        for beat, length, step in ((0, 0.75, 0), (1.5, 0.5, 0), (2.5, 0.5, 12), (3, 0.75, 0)):
            song.put("bass", b0 + beat, bass_note(r + step, length * song.beat, bright=0.3), 0.6)
        # Plucked arpeggio + chord stabs.
        tones = chord_tones(root, minor, 64)
        pattern = [0, 1, 2, 1, 0, 2, 1, 2]
        for i, idx in enumerate(pattern * 2):
            song.put("other", b0 + i / 4, pluck(tones[idx] + (12 if i % 8 == 6 else 0), 0.3), 0.16, pan=0.5 if i % 2 else -0.5)
        if not intro:
            song.put("other", b0, pad_chord(chord_tones(root, minor, 55), 4 * song.beat), 0.18)

    hook = [
        (0, 2, 64, "oo"), (2, 2, 60, "oh"), (4, 3, 65, "oo"), (7, 1, 64, "ah"),
        (8, 2, 67, "oh"), (10, 2, 64, "oo"), (12, 4, 62, "oh"),
        (16, 2, 64, "oo"), (18, 2, 60, "oh"), (20, 3, 65, "oo"), (23, 1, 69, "ah"),
        (24, 2, 67, "oh"), (26, 2, 64, "oo"), (28, 4, 64, "oh"),
    ]
    melody = [(32 + b, l, m - 12, v) for b, l, m, v in hook] + [(96 + b, l, m - 12, v) for b, l, m, v in hook]
    song.put_stereo("vocals", voice(melody, song, formant_scale=0.88), 0.55, seed=3)
    return song


def write_song(song: Song, out: Path) -> tuple[Path, dict[str, str]]:
    mix = sum(song.stems.values())
    gain = 10 ** (-1 / 20) / np.abs(mix).max()
    stem_dir = out / "stems" / song.title.lower().replace(" ", "_")
    stem_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, audio in song.stems.items():
        paths[name] = str(stem_dir / f"{name}.wav")
        sf.write(paths[name], (audio * gain).T, SR, subtype="FLOAT")
    mix_path = out / f"{song.title.lower().replace(' ', '_')}.wav"
    sf.write(mix_path, (mix * gain).T, SR, subtype="PCM_16")
    return mix_path, paths


def to_mp3(wav: Path, mp3: Path) -> Path:
    if shutil.which("ffmpeg") is None:
        return wav
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "192k", str(mp3)], check=True)
    return mp3


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "demo").resolve()
    shutil.rmtree(out / "library", ignore_errors=True)
    out.mkdir(parents=True, exist_ok=True)
    lib = Library(out / "library")

    ids = {}
    for label, make in (("a", neon_lines), ("b", low_tide)):
        song = make()
        print(f"Synthesising {song.title}…")
        mix_path, stem_paths = write_song(song, out)
        track_id, analysis = lib.add(mix_path, title=song.title)
        analysis.stems = stem_paths
        analysis.vocal_presence = round(vocal_presence(stem_paths), 3)
        lib._save(track_id, analysis)
        ids[label] = track_id
        print(f"  analysed: {analysis.bpm:.1f} BPM, {analysis.key} ({analysis.camelot}), "
              f"first bar at {analysis.downbeats[0]:.2f}s, vocal in {analysis.vocal_presence:.0%} of the song")
        to_mp3(mix_path, out / f"song_{label}.mp3")

    (_, match), = lib.matches(ids["a"], role="vocal")
    print(f"Match: {match.score:.0f}/100")
    for r in match.reasons:
        print(f"  + {r}")
    for w in match.warnings:
        print(f"  ! {w}")

    mashup_id, report = lib.make_mashup(ids["a"], ids["b"])
    final = to_mp3(lib.mashup_path(mashup_id), out / "mashup.mp3")
    print(f"Mashup: {report.mode} mode, {report.duration:.0f}s, vocal starts at {report.vocal_offset:+.2f}s → {final}")


if __name__ == "__main__":
    main()
