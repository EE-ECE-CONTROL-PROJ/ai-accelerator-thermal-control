"""Role 5 integration tests: do the modules fit together the way PROJECT_SPEC.md says?

Owner: Emad (Role 5). Run from the repo root:  pytest

Role 1 and Role 2 test their own modules. These tests check the JOINS between them:
the controller interface, the simulator's order of steps, saturation, the log
schema, and that the linear model (Role 3 will use it) matches the simulated plant.
"""
import inspect
import math

import numpy as np
import pytest

import controllers
import scenarios
import thermal_model
from controllers import Controller, ConstantFrequency, ThresholdController
from plant import F_MIN, F_MAX, TA, RHA
from simulation import run_simulation

# PROJECT_SPEC section 6: every run returns at least these keys (new keys may be added, D-008).
LOG_KEYS = {"t", "Td", "Th", "T_meas", "e", "f_req", "f_applied", "P", "W", "rha"}

ALL_SCENARIOS = [scenarios.s1_cold_start, scenarios.s2_burst,
                 scenarios.s3_heavy_light_heavy, scenarios.s4_cooling_fault]


def all_controllers():
    """One instance of every controller class in controllers.py.
    New controllers are picked up automatically; one that needs constructor
    arguments must be added to example_args, or this fails loudly (D-009)."""
    # Example constructor arguments for controllers that need them.
    # These are only for interface checks, not design values.
    example_args = {"ConstantFrequency": (1.0,), "PController": (0.5, 1.146),
                    "PIController": (0.5, 0.12, 1.146)}
    out = []
    for name, cls in inspect.getmembers(controllers, inspect.isclass):
        if issubclass(cls, Controller) and cls is not Controller:
            out.append(cls(*example_args.get(name, ())))
    return out


class RecordingController(Controller):
    """Fake controller: asks for a fixed f and remembers what applied() told it."""
    name = "recording"

    def __init__(self, f):
        self.f, self.seen = f, []

    def reset(self):
        self.seen = []

    def update(self, T_ref, T_meas, dt):
        return self.f

    def applied(self, f_applied):
        self.seen.append(f_applied)


# ---------- interface (PROJECT_SPEC 4.2) ----------

@pytest.mark.parametrize("ctrl", all_controllers(), ids=lambda c: type(c).__name__)
def test_every_controller_follows_the_interface(ctrl):
    ctrl.reset()
    f = ctrl.update(75.0, 70.0, 0.1)
    assert isinstance(f, (int, float)) and math.isfinite(f)
    ctrl.applied(F_MAX)                      # must exist and not crash
    assert isinstance(ctrl.name, str) and ctrl.name


@pytest.mark.parametrize("ctrl", all_controllers(), ids=lambda c: type(c).__name__)
def test_reset_makes_runs_repeatable(ctrl):
    a = run_simulation(ctrl, scenarios.s2_burst())
    b = run_simulation(ctrl, scenarios.s2_burst())   # same object, reset() inside
    assert np.array_equal(a["Td"], b["Td"])


# ---------- simulator contract (PROJECT_SPEC 5 and 6) ----------

def test_log_has_the_agreed_keys_and_lengths():
    log = run_simulation(ThresholdController(), scenarios.s1_cold_start())
    assert LOG_KEYS <= set(log)                         # nothing renamed or removed
    n = len(log["t"])
    assert all(len(v) == n for v in log.values())


def test_measurement_is_taken_before_the_plant_moves():
    log = run_simulation(ThresholdController(), scenarios.s1_cold_start())
    assert np.array_equal(log["T_meas"], log["Td"])     # ideal sensor, same sample
    assert np.allclose(log["e"], 75.0 - log["T_meas"])  # e = T_ref - T_meas


@pytest.mark.parametrize("make", ALL_SCENARIOS, ids=lambda m: m.__name__)
@pytest.mark.parametrize("ctrl", all_controllers(), ids=lambda c: type(c).__name__)
def test_applied_frequency_always_within_limits(ctrl, make):
    log = run_simulation(ctrl, make())
    assert log["f_applied"].min() >= F_MIN and log["f_applied"].max() <= F_MAX
    assert np.all(np.isfinite(log["Td"]))


def test_controller_is_told_the_applied_not_the_requested_frequency():
    ctrl = RecordingController(5.0)                     # asks for far above F_MAX
    run_simulation(ctrl, scenarios.s1_cold_start())
    assert max(ctrl.seen) == F_MAX


def test_power_matches_applied_frequency():
    log = run_simulation(ConstantFrequency(5.0), scenarios.s1_cold_start())
    expected = [thermal_model.calculate_power(w, f) for w, f in zip(log["W"], log["f_applied"])]
    assert np.allclose(log["P"], expected)


# ---------- physics signs and numerics ----------

def test_higher_frequency_makes_the_chip_hotter():
    cool = run_simulation(ConstantFrequency(0.8), scenarios.s1_cold_start())
    hot = run_simulation(ConstantFrequency(1.2), scenarios.s1_cold_start())
    assert hot["Td"][-1] > cool["Td"][-1]


def test_weaker_cooling_makes_the_chip_hotter():
    log = run_simulation(ConstantFrequency(1.0), scenarios.s4_cooling_fault())
    before = log["Td"][log["t"] < 1000][-1]
    assert log["Td"][-1] > before


def test_halving_dt_barely_changes_the_result():
    sc = scenarios.s1_cold_start()
    a = run_simulation(ConstantFrequency(1.0), sc, dt=0.1)
    b = run_simulation(ConstantFrequency(1.0), sc, dt=0.05)
    assert abs(a["Td"][-1] - b["Td"][-1]) < 0.05


# ---------- Role 1 linear model vs simulated plant (feeds Role 3) ----------

def test_state_space_poles_are_stable_and_match_time_constants():
    A, _ = thermal_model.state_space_matrices(rha=RHA)
    poles = np.linalg.eigvals(np.array(A))
    assert np.all(poles.real < 0)
    # the slow pole sets the warm-up time; open loop must settle within S1's length
    slowest = 1 / min(abs(poles.real))
    assert 5 * slowest < scenarios.s1_cold_start().t_end


def test_state_space_steady_state_matches_simulation():
    A, B = thermal_model.state_space_matrices(rha=RHA)
    P = thermal_model.calculate_power(1.0, 1.0)
    x_ss = -np.linalg.solve(np.array(A), np.array(B).flatten() * P)   # 0 = A x + B P
    log = run_simulation(ConstantFrequency(1.0), scenarios.s1_cold_start())
    assert abs((x_ss[0] + TA) - log["Td"][-1]) < 0.2
