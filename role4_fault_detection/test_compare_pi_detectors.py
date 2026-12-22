"""Regression checks for the current-PI comparison, not reliability guarantees."""
from importlib import import_module

import numpy as np
import pytest

from role4_fault_detection.compare_pi_detectors import (
    Case, DETECTORS, classify, detector_factory, evaluate, first_alarm,
    pi_config, safety_pair, simulate, summarize,
)
from role2_classical_control.run_compare import KP_PI, KI, W0, controllers
from role2_classical_control.controllers import operating_frequency
from params import RHA, T_REF


def test_current_pi_uses_role2_configuration():
    cfg = pi_config("current")
    ctrl = controllers(operating_frequency(W0, RHA, T_REF))["PI"]
    assert cfg["Kp"] == ctrl.Kp == KP_PI
    assert cfg["Ki"] == ctrl.Ki == KI
    assert cfg["f0"] == ctrl.f0
    assert pi_config("legacy") == dict(Kp=0.5, Ki=0.12, f0=1.146)


@pytest.mark.parametrize("name", DETECTORS)
@pytest.mark.parametrize("case", [Case("healthy", duration=30),
                                  Case("bias", "bias", 10, 5, duration=30)])
def test_replay_matches_online_first_alarm(name, case):
    log, obs = simulate(case, 15000, "current")
    k = first_alarm(detector_factory(name, obs), log["residual"])
    online, _ = simulate(case, 15000, "current", name)
    np.testing.assert_array_equal(log["residual"], online["residual"])
    indices = np.flatnonzero(online["alarm"])
    assert k == (int(indices[0]) if len(indices) else None)


@pytest.mark.parametrize("profile", ["rha_plus5", "rha_minus5", "cd_plus10"])
def test_mismatch_only_changes_plant_and_restores_step(profile):
    loop = import_module("simulator.loop")
    original = loop.thermal_step
    nominal, obs = simulate(Case("normal", duration=30), 15000, "current")
    stress, other = simulate(Case("stress", profile=profile, duration=30),
                             15000, "current")
    assert loop.thermal_step is original
    np.testing.assert_array_equal(obs.A, other.A)
    np.testing.assert_array_equal(obs.L, other.L)
    assert not np.allclose(nominal["Td"], stress["Td"])


def test_false_alarm_not_counted_as_successful_detection():
    case = Case("fault", "bias", 2, 5)
    log = dict(t=np.arange(4.0), Td=np.array([25, 30, 35, 40]))
    false = classify(case, log, 1)
    hit = classify(case, log, 3)
    miss = classify(case, log, None)
    rows = [dict(case="fault", pi="current", detector="test", **r)
            for r in (false, hit, miss)]
    result = summarize(rows)[0]
    assert (result["false_alarms"], result["hits"], result["misses"]) == (1, 1, 1)
    assert result["median_delay_s"] == 1
    assert result["peak_to_alarm_C"] == 40


@pytest.mark.parametrize("name", DETECTORS)
def test_current_pi_safe_mode_pair(name):
    row = safety_pair((Case("bias", "bias", 10, 5, duration=40), 15000, name))
    assert row["outcome"] == "hit"
    assert row["peak_after_on_C"] <= row["peak_after_off_C"]
