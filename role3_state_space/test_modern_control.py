import numpy as np
import pytest

from role1_thermal_model import thermal_model as plant
from role3_state_space.modern_control import (
    Observer, StateFeedbackController, controllability_matrix, observability_matrix,
)
from simulator.loop import run_simulation
from role2_classical_control.scenarios import s1_cold_start, s2_burst


def test_ranks_and_poles():
    o, c = Observer(), StateFeedbackController()
    assert np.linalg.matrix_rank(observability_matrix(o.A, o.C)) == 2
    assert np.linalg.matrix_rank(controllability_matrix(c.A, c.B)) == 2
    assert np.allclose(sorted(np.linalg.eigvals(o.A - o.L @ o.C)), sorted(o.poles))
    assert np.allclose(sorted(np.linalg.eigvals(c.A - c.B @ c.Kx)), sorted(c.poles))


def test_observer_wrong_initial_guess_and_workload_step():
    o = Observer()
    o.reset(30, 35)
    td, th = 55., 48.
    f_prev = None
    errors = []
    for k in range(500):
        w = .3 if k < 100 else 1.
        estimate = o.update(td, f_prev, w, .1)
        errors.append(np.linalg.norm(estimate - [td, th]))
        f_prev = 1.1
        td, th = plant.thermal_step(td, th, plant.calculate_power(w, f_prev), .1)
    assert errors[0] > 10
    assert errors[-1] < 1e-4


def test_reference_equilibrium():
    c = StateFeedbackController()
    p = (75 - plant.TA) / (plant.RDH + plant.RHA)
    f = c.update(75, 75, .1, [75, plant.TA + p * plant.RHA])
    assert plant.calculate_power(1., f) == pytest.approx(p)
    with pytest.raises(ValueError):
        c.update(75, 75, .1)


@pytest.mark.parametrize("scenario", [s1_cold_start, s2_burst])
def test_shared_simulator(scenario):
    c, o = StateFeedbackController(), Observer()
    sc = scenario()
    a = run_simulation(c, sc, observer=o)
    b = run_simulation(c, sc, observer=o)
    assert np.array_equal(a["Td"], b["Td"])
    assert np.all(np.isfinite(a["Th_hat"]))
    assert np.max(np.abs(a["Td"] - a["Td_hat"])) < 1e-6
    assert np.max(np.abs(a["Th"] - a["Th_hat"])) < 1e-6
    assert np.min(a["f_applied"]) >= plant.F_MIN
    assert np.max(a["f_applied"]) <= plant.F_MAX
    assert abs(a["Td"][-1] - 75) < .1
