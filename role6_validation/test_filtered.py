"""Tests for the Role 6 measurement filter wrapper."""
import math

import pytest

from role6_validation.filtered import FilteredController


class Echo:
    """Fake controller: returns the temperature it was given, records applied()."""
    name = "echo"

    def reset(self):
        self.last_applied = None

    def update(self, T_ref, T_meas, dt):
        return T_meas

    def applied(self, f):
        self.last_applied = f


def test_constant_input_passes_through():
    c = FilteredController(Echo(), tau=2.0)
    assert all(c.update(75.0, 70.0, 0.1) == 70.0 for _ in range(50))


def test_step_reaches_63_percent_near_tau():
    c = FilteredController(Echo(), tau=2.0)
    c.update(75.0, 0.0, 0.01)                     # start at 0
    for _ in range(200):                          # 2 s of a unit step
        y = c.update(75.0, 1.0, 0.01)
    assert y == pytest.approx(1 - math.exp(-1), abs=0.01)


def test_reset_and_applied_reach_the_inner_controller():
    inner = Echo()
    c = FilteredController(inner, tau=1.0)
    c.update(75.0, 10.0, 0.1)
    c.applied(1.2)
    assert inner.last_applied == 1.2
    c.reset()
    assert c.update(75.0, 50.0, 0.1) == 50.0      # filter restarts at the first reading
    assert inner.last_applied is None


def test_rejects_bad_tau():
    with pytest.raises(ValueError):
        FilteredController(Echo(), tau=0.0)
