"""params.py is the one home for shared numbers (proposal D-009).  Owner: Emad (Role 5).

These tests check that every module reads the SAME numbers from params.py,
so nobody ends up with a private copy that silently drifts.
"""
import params
import thermal_model
import controllers
import inspect
from simulator import loop


def test_plant_uses_the_shared_numbers():
    for name in ("P_IDLE", "K", "F_REF", "F_MIN", "F_MAX", "CD", "CH", "RDH", "RHA", "RHA_WEAK", "TA"):
        assert getattr(thermal_model, name) == getattr(params, name), name


def test_simulator_uses_the_shared_target_and_step():
    assert loop.T_REF == params.T_REF and loop.DT == params.DT
    defaults = inspect.signature(loop.run_simulation).parameters
    assert defaults["T_ref"].default == params.T_REF and defaults["dt"].default == params.DT


def test_controller_helper_uses_the_shared_target():
    default = inspect.signature(controllers.operating_frequency).parameters["T_ref"].default
    assert default == params.T_REF


def test_numbers_make_physical_sense():
    assert 0 < params.F_MIN < params.F_MAX
    assert min(params.CD, params.CH, params.RDH, params.RHA, params.DT) > 0
    assert params.RHA_WEAK > params.RHA            # weak cooling means a larger resistance
    assert params.TA < params.T_REF
