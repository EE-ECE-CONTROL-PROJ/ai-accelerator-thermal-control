"""Tests for Role 6 metrics on small hand-made logs with known answers."""
import math

import numpy as np
import pytest

from role6_validation.metrics import compute_metrics, settling_time


def make_log(Td, f, W=1.0, P=50.0, T_ref=75.0, dt=0.1, f_req=None):
    Td = np.asarray(Td, dtype=float)
    n = len(Td)
    f = np.broadcast_to(np.asarray(f, dtype=float), (n,)).copy()
    return {
        "t": np.arange(n) * dt,
        "Td": Td,
        "e": T_ref - Td,
        "f_applied": f,
        "f_req": f.copy() if f_req is None else np.asarray(f_req, dtype=float),
        "P": np.full(n, P),
        "W": np.full(n, W),
    }


def test_constant_run_at_reference():
    m = compute_metrics(make_log([75.0] * 10, 1.0, P=40.0))
    assert m["overshoot_K"] == 0.0
    assert m["ss_error_K"] == 0.0
    assert m["settling_s"] == 0.0
    assert m["energy_J"] == pytest.approx(40.0 * 10 * 0.1)    # 40 W for 1 s
    assert m["work_GHz_s"] == pytest.approx(1.0 * 1.0 * 1.0)  # W=1, 1 GHz, 1 s
    assert m["switches"] == 0 and m["sat_pct"] == 0.0


def test_overshoot_and_signed_steady_state_error():
    m = compute_metrics(make_log([74.0, 76.0, 75.5, 75.5], 1.0), final_window=0.15)
    assert m["peak_Td_C"] == 76.0
    assert m["overshoot_K"] == pytest.approx(1.0)
    assert m["ss_error_K"] == pytest.approx(-0.5)   # last 2 samples are 0.5 K too hot
    assert m["ripple_K"] == 0.0                     # ...and steady


def test_ripple_sees_oscillation_that_the_mean_hides():
    m = compute_metrics(make_log([74.4, 75.6] * 5, 1.0))
    assert m["ss_error_K"] == pytest.approx(0.0)
    assert m["ripple_K"] == pytest.approx(1.2)


def test_settling_time_cases():
    t = np.arange(5) * 1.0
    assert settling_time(t, np.array([3, 2, 0.5, 0.2, 0.1]), band=1.0, t_start=0.0) == 2.0
    assert math.isnan(settling_time(t, np.array([0, 0, 0, 0, 2.0]), band=1.0, t_start=0.0))


def test_switches_and_saturation():
    f = [1.3, 1.3, 0.5, 0.5, 1.3]
    f_req = [2.0, 1.3, 0.1, 0.5, 1.3]    # 2 of 5 samples asked for more than the limits
    m = compute_metrics(make_log([75.0] * 5, f, f_req=f_req))
    assert m["switches"] == 2
    assert m["sat_pct"] == pytest.approx(40.0)


def test_window_excludes_early_samples():
    log = make_log([90.0, 90.0, 75.0, 75.0], 1.0, dt=1.0)
    assert compute_metrics(log, t_start=2.0)["peak_Td_C"] == 75.0
    with pytest.raises(ValueError):
        compute_metrics(log, t_start=10.0)
