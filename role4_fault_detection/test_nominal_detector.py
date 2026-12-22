"""Nominal-model regression for the proposed final Role 4 detector."""
import numpy as np
import pytest
from role4_fault_detection.model_assisted_detector import (
    ModelAssistedHybrid, DEFAULT_BIAS_THRESHOLD,
)
from role4_fault_detection.test_final_validation import simulate
from simulator.plant_link import F_MIN


def test_final_default_and_reset():
    d = ModelAssistedHybrid()
    assert d.threshold == DEFAULT_BIAS_THRESHOLD == 0.245413
    assert isinstance(d.update(0., .1), bool)
    d.reset()
    assert d.bias.count == 0 and d.hybrid.n == 0


@pytest.mark.parametrize("kind,bias,onset", [
    ("healthy", 0., 600.),
    ("bias", .5, 600.),
    ("bias", -.5, 600.),
    ("bias", -5., 500.),
    ("stuck", 0., 500.),
    ("mild", 0., 500.),
    ("severe", 0., 600.),
])
def test_nominal_detector_in_simulator(kind,bias,onset):
    factory = lambda obs: ModelAssistedHybrid(observer=obs)
    # One previously validated seed: regression, not new statistical evidence.
    log = simulate(kind,12000,bias,onset,factory=factory,safe=True)
    alarm = np.flatnonzero(log["alarm"])
    if kind == "healthy":
        assert not len(alarm)
    else:
        assert len(alarm)
        k = int(alarm[0])
        assert log["t"][k] >= onset
        assert np.all(log["alarm"][k:])
        np.testing.assert_allclose(log["f_applied"][k:],F_MIN)
