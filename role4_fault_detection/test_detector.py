import pytest

from .detector import Detector


def test_alarm_after_three_large_readings():
    detector = Detector(threshold=2.0, required_readings=3)
    detector.reset()

    assert detector.update(4.0, 0.1) is False
    assert detector.update(4.0, 0.1) is False
    assert detector.update(4.0, 0.1) is True


def test_normal_reading_resets_count():
    detector = Detector(threshold=2.0, required_readings=3)

    assert detector.update(4.0, 0.1) is False
    assert detector.update(4.0, 0.1) is False
    assert detector.update(0.5, 0.1) is False  # Normal reading resets the count
    assert detector.update(4.0, 0.1) is False  # First large reading again


@pytest.mark.parametrize("count", [0, -1, 1.5, True])
def test_invalid_reading_count(count):
    with pytest.raises(ValueError, match="required_readings"):
        Detector(threshold=2.0, required_readings=count)


def test_negative_threshold():
    with pytest.raises(ValueError, match="threshold"):
        Detector(threshold=-0.1, required_readings=1)


def test_zero_threshold_and_one_reading():
    detector = Detector(threshold=0.0, required_readings=1)
    assert detector.update(0.0, 0.1) is False
    assert detector.update(-0.1, 0.1) is True
