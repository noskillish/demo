from mashup.keys import Key, best_shift, camelot_distance


def test_camelot_codes():
    assert Key(0, "major").camelot == "8B"
    assert Key(7, "major").camelot == "9B"
    assert Key(11, "major").camelot == "1B"
    assert Key(9, "minor").camelot == "8A"
    assert Key(6, "minor").camelot == "11A"


def test_camelot_distance():
    c, g, am, em = Key(0, "major"), Key(7, "major"), Key(9, "minor"), Key(4, "minor")
    assert camelot_distance(c, c) == 0
    assert camelot_distance(c, g) == 1
    assert camelot_distance(c, am) == 1  # relative minor
    assert camelot_distance(c, em) == 2
    assert camelot_distance(Key(1, "major"), c) > 1


def test_best_shift_prefers_exact_match_with_small_shift():
    assert best_shift(Key(2, "major"), Key(0, "major")) == (-2, 0)
    assert best_shift(Key(0, "major"), Key(0, "major")) == (0, 0)
    # Already neighbours: no shift needed.
    assert best_shift(Key(7, "major"), Key(0, "major")) == (0, 1)
