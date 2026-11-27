"""Tests for the Role 2 simulation loop. Run from this folder: python -m pytest"""

from plant import F_MAX, F_MIN, TA, RDH, RHA, P_IDLE, K
from controllers import ConstantFrequency, ThresholdController
from scenarios import s1_cold_start, s4_cooling_fault
from simulation import run_simulation


def test_open_loop_reaches_formula_steady_state():
    log = run_simulation(ConstantFrequency(F_MAX), s1_cold_start())
    expected = TA + (RDH + RHA) * (P_IDLE + K * 1.0 * F_MAX ** 2)
    assert abs(log["Td"][-1] - expected) < 0.2


def test_saturation_is_applied():
    log = run_simulation(ConstantFrequency(5.0), s1_cold_start())
    assert (log["f_req"] == 5.0).all()
    assert (log["f_applied"] == F_MAX).all()

    log = run_simulation(ConstantFrequency(0.0), s1_cold_start())
    assert (log["f_applied"] == F_MIN).all()


def test_threshold_lowers_f_when_hot_and_raises_when_cool():
    ctrl = ThresholdController(h=1.0)
    ctrl.reset()
    assert ctrl.update(75.0, 80.0, 0.1) == F_MIN   # too hot
    assert ctrl.update(75.0, 70.0, 0.1) == F_MAX   # too cool
    assert ctrl.update(75.0, 75.5, 0.1) == F_MAX   # inside band: keep previous


def test_threshold_keeps_temperature_near_target():
    log = run_simulation(ThresholdController(h=1.0), s1_cold_start())
    late = log["Td"][log["t"] > 400]
    assert late.max() < 80.0 and late.min() > 70.0


def test_scenario_applies_fault_mid_run():
    log = run_simulation(ConstantFrequency(1.0), s4_cooling_fault())
    assert log["rha"][0] == RHA
    assert log["rha"][-1] > RHA
