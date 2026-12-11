"""Robustness runs must be repeatable: same seed -> same noise -> same metrics."""
import numpy as np
import pytest

from role2_classical_control.scenarios import s2_burst
from role6_validation.robustness import setups, summarize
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


@pytest.mark.parametrize("name", ["Threshold", "P", "PI", "StateFB", "PI+LPF"])
def test_zero_noise_matches_ideal_sensor(name):
    def run(sensor):
        ctrl, obs = setups()[name]
        return compute_metrics(run_simulation(ctrl, s2_burst(), observer=obs, sensor=sensor), t_start=1000.0)
    assert _same(run(Sensor(noise_std=0.0)), run(None))


def test_settling_summary_uses_median_and_count():
    out = summarize([10.0, 12.0, float("nan"), 11.0, 500.0], "settling_s")
    assert out == {"settling_s": 11.5, "settling_s_settled": 4}


def test_other_metrics_use_sample_std():
    out = summarize([1.0, 3.0], "ripple_K")
    assert out["ripple_K"] == 2.0 and out["ripple_K_std"] == pytest.approx(2 ** 0.5)
