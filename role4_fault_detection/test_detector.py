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


from role4_fault_detection.detector import UpDownDetector


def test_updown_threshold_2():
    detector = UpDownDetector(2.0, 2)

    assert detector.update(5, 0.1) == False
    assert detector.update(5, 0.1) == True


def test_updown_intermittent_fault():
    detector = UpDownDetector(2.0, 3)

    assert detector.update(5, 0.1) == False
    assert detector.update(5, 0.1) == False
    assert detector.update(1, 0.1) == False
    assert detector.update(5, 0.1) == False
    assert detector.update(5, 0.1) == True


def test_updown_no_negative_count():
    detector = UpDownDetector(2.0, 3)

    detector.update(0.5, 0.1)
    detector.update(0.5, 0.1)

    assert detector.count == 0


def test_updown_reset():
    detector = UpDownDetector(2.0, 3)

    detector.update(5, 0.1)
    detector.update(5, 0.1)
    detector.reset()

    assert detector.count == 0



from role4_fault_detection.detector import (
    WeightedDetector,
    AdaptiveWeightedDetector,
)


def test_weighted_normal_fault():
    detector = WeightedDetector()

    assert detector.update(3, 0.1) == False
    assert detector.count == 1

    assert detector.update(3, 0.1) == False
    assert detector.update(3, 0.1) == True


def test_weighted_severe_fault():
    detector = WeightedDetector()

    assert detector.update(7, 0.1) == False
    assert detector.count == 2

    assert detector.update(7, 0.1) == True
    assert detector.count == 4


def test_weighted_single_large_spike():
    detector = WeightedDetector(required_readings=2)

    assert detector.update(100, 0.1) == False
    assert detector.count == 2
    assert detector.abnormal_readings == 1


def test_weighted_decay():
    detector = WeightedDetector()

    detector.update(7, 0.1)
    detector.update(0.5, 0.1)

    assert detector.count == 1

    detector.update(0.5, 0.1)

    assert detector.count == 0
    assert detector.abnormal_readings == 0


def test_weighted_negative_residual():
    detector = WeightedDetector()

    assert detector.update(-7, 0.1) == False
    assert detector.count == 2
    assert detector.update(-7, 0.1) == True


def test_weighted_boundary_values():
    detector = WeightedDetector()

    detector.update(2.0, 0.1)
    assert detector.count == 0

    detector.update(5.0, 0.1)
    assert detector.count == 1

    detector.update(5.01, 0.1)
    assert detector.count == 3


def test_weighted_intermittent_fault():
    detector = WeightedDetector()

    for residual in [3, 3, 0.5, 3]:
        assert detector.update(residual, 0.1) == False

    assert detector.update(3, 0.1) == True



def test_adaptive_initial_limit():
    detector = AdaptiveWeightedDetector()

    assert detector.current_limit == 4
    assert detector.converged == False


def test_adaptive_convergence():
    detector = AdaptiveWeightedDetector()

    for _ in range(29):
        detector.update(0.2, 0.1)

    assert detector.current_limit == 4
    assert detector.converged == False

    detector.update(0.2, 0.1)

    assert detector.current_limit == 3
    assert detector.converged == True


def test_adaptive_interrupted_convergence():
    detector = AdaptiveWeightedDetector()

    for _ in range(20):
        detector.update(0.2, 0.1)

    detector.update(0.8, 0.1)

    assert detector.stable_time == 0
    assert detector.current_limit == 4

    for _ in range(29):
        detector.update(0.2, 0.1)

    assert detector.current_limit == 4

    detector.update(0.2, 0.1)

    assert detector.current_limit == 3


def test_adaptive_no_return_to_initial_limit():
    detector = AdaptiveWeightedDetector()

    for _ in range(30):
        detector.update(0.2, 0.1)

    detector.update(10, 0.1)

    assert detector.current_limit == 3
    assert detector.converged == True


def test_adaptive_fault_before_convergence():
    detector = AdaptiveWeightedDetector()

    assert detector.update(7, 0.1) == False
    assert detector.update(7, 0.1) == True

    assert detector.converged == False


def test_adaptive_fault_after_convergence():
    detector = AdaptiveWeightedDetector()

    for _ in range(30):
        detector.update(0.2, 0.1)

    assert detector.update(3, 0.1) == False
    assert detector.update(3, 0.1) == False
    assert detector.update(3, 0.1) == True


def test_adaptive_reset():
    detector = AdaptiveWeightedDetector()

    for _ in range(30):
        detector.update(0.2, 0.1)

    detector.update(7, 0.1)
    detector.reset()

    assert detector.count == 0
    assert detector.abnormal_readings == 0
    assert detector.stable_time == 0
    assert detector.converged == False
    assert detector.current_limit == 4


def test_adaptive_custom_parameters():
    detector = AdaptiveWeightedDetector(
        initial_limit=6,
        stable_limit=4,
        convergence_time=2.0,
        convergence_tol=0.3
    )

    for _ in range(10):
        detector.update(0.2, 0.2)

    assert detector.current_limit == 4
    assert detector.converged == True


import pytest


def test_invalid_high_threshold():
    with pytest.raises(ValueError):
        WeightedDetector(threshold=5, high_threshold=2)


def test_invalid_weight():
    with pytest.raises(ValueError):
        WeightedDetector(normal_weight=-1)


def test_invalid_decay():
    with pytest.raises(ValueError):
        WeightedDetector(decay=0)


def test_invalid_stable_limit():
    with pytest.raises(ValueError):
        AdaptiveWeightedDetector(
            initial_limit=3,
            stable_limit=4
        )


def test_invalid_convergence_tolerance():
    with pytest.raises(ValueError):
        AdaptiveWeightedDetector(convergence_tol=3)


def test_invalid_convergence_time():
    with pytest.raises(ValueError):
        AdaptiveWeightedDetector(convergence_time=0)


def test_invalid_dt():
    detector = AdaptiveWeightedDetector()

    with pytest.raises(ValueError):
        detector.update(3, 0)


def test_invalid_residual():
    detector = AdaptiveWeightedDetector()

    with pytest.raises(ValueError):
        detector.update(float("nan"), 0.1)