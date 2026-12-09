"""Robustness runs must be repeatable: same seed -> same noise -> same metrics."""
import numpy as np

from role2_classical_control.scenarios import s2_burst
from role6_validation.benchmark import setups
from role6_validation.metrics import compute_metrics
from simulator.loop import run_simulation
from simulator.sensor import Sensor


def _pi_run(seed, noise=0.3):
    ctrl, _ = setups()["PI"]
    log = run_simulation(ctrl, s2_burst(), sensor=Sensor(noise_std=noise), seed=seed)
    return compute_metrics(log, t_start=1000.0)


def _same(a, b):
    return a.keys() == b.keys() and all(np.isclose(a[k], b[k], equal_nan=True) for k in a)


def test_same_seed_same_result():
    assert _same(_pi_run(seed=3), _pi_run(seed=3))


def test_different_seed_different_noise():
    assert _pi_run(seed=0)["f_travel_GHz"] != _pi_run(seed=1)["f_travel_GHz"]


def test_zero_noise_matches_ideal_sensor():
    ctrl, _ = setups()["PI"]
    ideal = compute_metrics(run_simulation(ctrl, s2_burst()), t_start=1000.0)
    assert _same(_pi_run(seed=0, noise=0.0), ideal)
