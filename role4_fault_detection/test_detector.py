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