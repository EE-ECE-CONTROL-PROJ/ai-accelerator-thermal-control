"""Tests for the fan-failure demo scene (Role 5): the scenario, the story it tells, and the figure."""

import matplotlib
matplotlib.use("Agg")

import numpy as np
import pytest

from demo import fan_failure as demo
from params import F_MIN, RHA
from role3_state_space.modern_control import Observer
from role4_fault_detection.detector import AdaptiveMeanDetector
from simulator import Sensor, run_simulation

T_END = 450.0   # enough to see the alarm, keeps the test fast


@pytest.fixture(scope="module")
def logs():
    return demo.run_demo(t_end=T_END)


def test_scenario_only_changes_rha_at_fan_failure():
    s = demo.scenario()
    assert s.rha(demo.FAN_FAIL_S - 0.1) == RHA
    assert s.rha(demo.FAN_FAIL_S) == demo.RHA_DEAD
    assert s.workload(0) == s.workload(demo.T_END - 1) == 1.0   # Role 2's S1 load, unchanged
    assert s.t_end == demo.T_END


def test_steady_state_matches_role4_number():
    # Rawi's PR 23 quotes 81.25 degC as the severe-cooling equilibrium at F_MIN.
    assert demo.steady_state_Td(F_MIN, demo.RHA_DEAD) == pytest.approx(81.25)


def test_recording_detector_does_not_change_alarms():
    def run(det):
        ctrl, obs, _ = demo.make_run("PI")
        return run_simulation(ctrl, demo.scenario(t_end=T_END), sensor=Sensor(noise_std=demo.NOISE_STD),
                              observer=obs, detector=det, seed=demo.SEED)["alarm"]
    rec = demo.RecordingDetector(AdaptiveMeanDetector())
    np.testing.assert_array_equal(run(rec), run(AdaptiveMeanDetector()))
    assert len(rec.thresholds) == int(round(T_END / 0.1))


def test_alarm_comes_after_the_fault_not_before(logs):
    for row in demo.summarize(logs):
        assert not row["false_alarm"], row
        assert 0 < row["delay_s"] < 10, row      # Role 6 reliability: severe cooling caught in ~4-5 s


def test_safe_mode_drops_to_fmin_right_after_alarm(logs):
    log = logs["PI + safe mode"]
    first = np.flatnonzero(log["alarm"])[0]
    assert np.all(log["f_applied"][first:] == F_MIN)
    assert np.any(logs["PI"]["f_applied"][first:] > F_MIN)   # PI alone is still coming down


def test_residual_mean_is_a_trailing_mean():
    log = {"t": np.arange(10) * 0.1, "residual": np.arange(10, dtype=float)}
    m = demo.residual_mean(log, window_s=0.3)
    assert np.all(np.isnan(m[:2]))
    np.testing.assert_allclose(m[2:], np.arange(1, 9))


def test_figure_draws(logs, tmp_path):
    fig, _, lines, n = demo.make_figure(logs)
    demo.draw_until(lines, logs, n, demo.FAN_FAIL_S)
    fig.savefig(tmp_path / "f.png")
    assert (tmp_path / "f.png").stat().st_size > 0
