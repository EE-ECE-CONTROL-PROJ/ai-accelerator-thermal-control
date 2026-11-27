"""Tests for the shared simulator: sensor, observer and detector slots.  Owner: Emad (Role 5).

Uses small fake observers and detectors, so the slots are tested before
Ewan (Role 3) and Rawi (Role 4) have written theirs. Run from the repo root: pytest
"""
import numpy as np
import pytest

import scenarios
from controllers import ConstantFrequency, ThresholdController, Controller
from plant import F_MIN, F_MAX
from simulator import run_simulation, Sensor, LOG_KEYS
from thermal_model import calculate_power, thermal_step


# ---------- fakes ----------

class PerfectObserver:
    """Fake observer: 'guesses' by running its own copy of the plant model.
    Records the frequency it was given each step."""
    def reset(self, Td0, Th0):
        self.x, self.f_seen = [Td0, Th0], []

    def update(self, T_meas, f_prev, W, dt):
        self.f_seen.append(f_prev)
        if f_prev is not None:
            self.x = list(thermal_step(*self.x, calculate_power(W, f_prev), dt))
        return self.x


class FrozenObserver:
    """Fake observer that never moves: its residual grows as the chip heats."""
    def reset(self, Td0, Th0):
        self.x = [Td0, Th0]

    def update(self, T_meas, f_prev, W, dt):
        return self.x


class ThresholdDetector:
    """Fake detector: alarm when |residual| > limit."""
    def __init__(self, limit):
        self.limit = limit

    def reset(self):
        pass

    def update(self, residual, dt):
        return abs(residual) > self.limit


class EstimateController(Controller):
    """Fake Role 3 controller: accepts x_hat and records it."""
    name = "estimate"

    def reset(self):
        self.seen = []

    def update(self, T_ref, T_meas, dt, x_hat=None):
        self.seen.append(x_hat)
        return 1.0


# ---------- the loop itself ----------

def test_open_loop_matches_a_hand_written_loop():
    sc = scenarios.s2_burst()
    log = run_simulation(ConstantFrequency(1.1), sc)
    Td, Th = sc.Td0, sc.Th0
    for k in range(len(log["t"])):
        assert log["Td"][k] == Td
        Td, Th = thermal_step(Td, Th, calculate_power(sc.workload(k * 0.1), 1.1), 0.1, rha=sc.rha(k * 0.1))


def test_every_run_has_the_same_keys():
    a = run_simulation(ThresholdController(), scenarios.s1_cold_start())
    b = run_simulation(ThresholdController(), scenarios.s1_cold_start(),
                       observer=FrozenObserver(), detector=ThresholdDetector(5.0))
    assert set(a) == set(b) == set(LOG_KEYS)


def test_without_observer_estimates_are_empty():
    log = run_simulation(ThresholdController(), scenarios.s1_cold_start())
    assert np.isnan(log["Td_hat"]).all() and (log["residual"] == 0).all() and not log["alarm"].any()


# ---------- sensor ----------

def test_default_sensor_is_ideal():
    log = run_simulation(ThresholdController(), scenarios.s1_cold_start())
    assert np.array_equal(log["T_meas"], log["Td"])


def test_noise_is_repeatable_with_the_same_seed():
    sc = scenarios.s1_cold_start()
    a = run_simulation(ThresholdController(), sc, sensor=Sensor(noise_std=0.5), seed=1)
    b = run_simulation(ThresholdController(), sc, sensor=Sensor(noise_std=0.5), seed=1)
    c = run_simulation(ThresholdController(), sc, sensor=Sensor(noise_std=0.5), seed=2)
    assert np.array_equal(a["T_meas"], b["T_meas"])
    assert not np.array_equal(a["T_meas"], c["T_meas"])
    assert 0.3 < np.std(a["T_meas"] - a["Td"]) < 0.7


def test_bias_fault_adds_an_offset_after_its_start():
    log = run_simulation(ConstantFrequency(1.0), scenarios.s1_cold_start(),
                         sensor=Sensor(bias=5.0, bias_start=100.0))
    before, after = log["t"] < 100, log["t"] >= 100
    assert np.allclose(log["T_meas"][before], log["Td"][before])
    assert np.allclose(log["T_meas"][after] - log["Td"][after], 5.0)


def test_stuck_fault_freezes_the_reading():
    log = run_simulation(ConstantFrequency(1.0), scenarios.s1_cold_start(),
                         sensor=Sensor(stuck_start=50.0))
    after = log["t"] >= 50
    assert np.ptp(log["T_meas"][after]) == 0          # never changes
    assert np.ptp(log["Td"][after]) > 1               # while the chip keeps heating


# ---------- observer slot (Role 3) ----------

def test_observer_gets_the_applied_previous_frequency():
    obs = PerfectObserver()
    run_simulation(ConstantFrequency(5.0), scenarios.s1_cold_start(), observer=obs)
    assert obs.f_seen[0] is None                      # nothing applied before t = 0
    assert set(obs.f_seen[1:]) == {F_MAX}             # clipped, never the requested 5 GHz


def test_perfect_observer_gives_zero_residual():
    log = run_simulation(ThresholdController(), scenarios.s4_cooling_fault(), observer=PerfectObserver())
    before_fault = log["t"] < 1000
    assert np.allclose(log["residual"][before_fault], 0.0)
    assert np.allclose(log["Td_hat"][before_fault], log["Td"][before_fault])


def test_controller_gets_the_estimate_only_if_it_asks_for_it():
    ctrl = EstimateController()
    run_simulation(ctrl, scenarios.s1_cold_start(), observer=FrozenObserver())
    assert ctrl.seen[0] is not None
    # Wasem's controllers have no x_hat argument and still run with an observer present:
    run_simulation(ThresholdController(), scenarios.s1_cold_start(), observer=FrozenObserver())


# ---------- detector slot (Role 4) ----------

def test_alarm_latches_once_raised():
    log = run_simulation(ConstantFrequency(1.0), scenarios.s1_cold_start(),
                         observer=FrozenObserver(), detector=ThresholdDetector(10.0))
    first = np.argmax(log["alarm"])
    assert first > 0 and log["alarm"][first:].all()


def test_safe_mode_drops_to_f_min_after_alarm():
    log = run_simulation(ConstantFrequency(1.2), scenarios.s1_cold_start(),
                         observer=FrozenObserver(), detector=ThresholdDetector(10.0), safe_mode=True)
    first = np.argmax(log["alarm"])
    assert (log["f_applied"][first:] == F_MIN).all()
    assert (log["f_applied"][:first] == 1.2).all()


def test_detector_without_observer_is_refused():
    with pytest.raises(ValueError):
        run_simulation(ThresholdController(), scenarios.s1_cold_start(), detector=ThresholdDetector(1.0))
