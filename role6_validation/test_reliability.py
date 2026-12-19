"""Tests for the reliability outcome rules (Rawi's rules, applied by Role 6)."""
import math

import numpy as np
import pytest

from role6_validation.reliability import classify, run_case
from role2_classical_control.controllers import PIController

t = np.arange(10) * 1.0
Td = np.array([70, 71, 72, 73, 74, 80, 76, 77, 78, 79], dtype=float)


def alarm_from(k):
    a = np.zeros(10, dtype=bool)
    if k is not None:
        a[k:] = True                    # alarms are latched in the simulator
    return a


def test_healthy_run_without_alarm_is_quiet():
    assert classify(t, alarm_from(None), Td, onset=None) == ("quiet", None, None)


def test_alarm_in_healthy_run_or_before_onset_is_false():
    assert classify(t, alarm_from(3), Td, onset=None)[0] == "false"
    assert classify(t, alarm_from(3), Td, onset=5.0)[0] == "false"


def test_fault_without_alarm_is_miss():
    assert classify(t, alarm_from(None), Td, onset=5.0)[0] == "miss"


def test_hit_delay_and_peak_through_alarm():
    out, delay, peak = classify(t, alarm_from(7), Td, onset=4.0)
    assert out == "hit" and delay == 3.0
    assert peak == 80.0                 # max of Td[4..7], alarm sample included
    assert not math.isnan(peak)


def test_reproduces_rawis_slow_frozen_sensor_case():
    # PI_VALIDATION.md: seed 414, frozen sensor at 500 s, PI -> detected after 17.5 s.
    # Rawi validated PI with Kp = 0.5, Ki = 0.12, f0 = 1.146 (hard-coded in validate_pi.py),
    # so the PI is built with those gains here, independent of Role 2's current tuning.
    pi = PIController(Kp=0.5, Ki=0.12, f0=1.146)
    out, delay, _ = run_case("PI", "stuck", 500, 414, setup=(pi, None))
    assert out == "hit" and delay == pytest.approx(17.5)
