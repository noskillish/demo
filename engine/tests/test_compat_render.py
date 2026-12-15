import numpy as np
import pytest
import soundfile as sf

from mashup.analysis import analyze
from mashup.compat import score_pair
from mashup.render import render_mashup


@pytest.fixture(scope="module")
def analysed(tracks):
    return {name: analyze(path) for name, path in tracks.items()}


def test_close_tracks_score_high_with_the_right_plan(analysed):
    m = score_pair("d", analysed["d_major_124"], "c", analysed["c_major_120"])
    assert m.plan.semitones == -2
    assert m.plan.key_distance == 0
    assert m.plan.tempo_ratio == pytest.approx(120 / 124, rel=0.03)
    assert m.plan.inst_tempo_ratio == 1.0  # small gap: only the vocal moves
    assert m.score > 80


def test_big_tempo_gaps_are_split_between_both_tracks(analysed):
    import dataclasses

    fast = dataclasses.replace(analysed["c_major_120"], bpm=136.0)
    m = score_pair("d", analysed["d_major_124"], "c", fast)
    gap = 136.0 / analysed["d_major_124"].bpm
    assert m.plan.tempo_ratio == pytest.approx(gap**0.5, rel=1e-3)
    assert m.plan.inst_tempo_ratio == pytest.approx(gap**-0.5, rel=1e-3)
    # Both end up at the same tempo.
    assert analysed["d_major_124"].bpm * m.plan.tempo_ratio == pytest.approx(136.0 * m.plan.inst_tempo_ratio, rel=1e-3)
    assert any("meet" in r for r in m.reasons)


def test_distant_tracks_score_lower(analysed):
    close = score_pair("d", analysed["d_major_124"], "c", analysed["c_major_120"])
    far = score_pair("a", analysed["a_minor_100"], "c", analysed["c_major_120"])
    assert far.score < close.score
    assert far.warnings


def test_render_blend_mode(tmp_path, tracks, analysed):
    vocal, inst = analysed["d_major_124"], analysed["c_major_120"]
    plan = score_pair("d", vocal, "c", inst).plan
    out = tmp_path / "mash.wav"
    report = render_mashup(vocal, tracks["d_major_124"], inst, tracks["c_major_120"], plan, out)
    audio, sr = sf.read(out)
    assert report.mode == "blend"
    assert audio.shape[1] == 2
    assert audio.shape[0] / sr == pytest.approx(inst.duration, abs=0.1)
    assert np.abs(audio).max() <= 1.0
    assert np.abs(audio).max() > 0.3


def test_best_lag_finds_a_known_offset():
    from mashup.render import _best_lag

    rng = np.random.default_rng(0)
    fixed = np.zeros(2000)
    fixed[rng.choice(2000, 120, replace=False)] = 1.0
    moving = np.roll(fixed, -17)  # 17 frames early
    assert _best_lag(moving, fixed, 40) == 17
