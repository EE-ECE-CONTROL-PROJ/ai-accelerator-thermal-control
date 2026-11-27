from thermal_model import saturate_frequency, F_MIN, F_MAX


def test_inside_range_is_unchanged():
    assert saturate_frequency(1.0) == 1.0


def test_above_max_is_clipped():
    assert saturate_frequency(2.0) == F_MAX


def test_below_min_is_clipped():
    assert saturate_frequency(0.1) == F_MIN
    assert saturate_frequency(-1.0) == F_MIN


def test_limits_are_ordered():
    assert 0 < F_MIN < F_MAX


if __name__ == "__main__":
    test_inside_range_is_unchanged()
    test_above_max_is_clipped()
    test_below_min_is_clipped()
    test_limits_are_ordered()
    print("Saturation tests passed!")
