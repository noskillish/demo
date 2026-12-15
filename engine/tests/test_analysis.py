import pytest

from mashup.analysis import analyze
from conftest import FIRST_DOWNBEAT


@pytest.mark.parametrize(
    "name,bpm,key",
    [("c_major_120", 120, "C"), ("d_major_124", 124, "D"), ("a_minor_100", 100, "Am")],
)
def test_detects_tempo_and_key(tracks, name, bpm, key):
    a = analyze(tracks[name])
    assert a.bpm == pytest.approx(bpm, rel=0.03)
    assert a.key == key
    assert len(a.bar_energy) == len(a.downbeats)


def test_finds_bar_starts(tracks):
    a = analyze(tracks["c_major_120"])
    bar = 4 * 60 / 120
    # The grid reaches back to the very first bar, even if the tracker skipped it.
    assert abs(a.downbeats[0] - FIRST_DOWNBEAT) < 0.06
    # Every detected downbeat lands on a real bar line (within 60 ms).
    for t in a.downbeats:
        offset = (t - FIRST_DOWNBEAT) % bar
        assert min(offset, bar - offset) < 0.06
