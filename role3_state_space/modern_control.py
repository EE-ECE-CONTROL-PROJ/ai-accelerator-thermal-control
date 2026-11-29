"""Role 3: nominal thermal observer and observer-based state feedback.

Internal states are temperature rises above ambient [K], input is power [W].
Public estimates are absolute temperatures [deg C]; controller output is GHz.
Design assumptions: nominal cooling, measured/known workload for observer,
fixed nominal workload for controller. No claim of nonlinear global stability.
"""
import numpy as np
from scipy.signal import place_poles

from role1_thermal_model import thermal_model as plant


def _model():
    A, B = plant.state_space_matrices()
    C, D = plant.output_matrices()
    return tuple(np.asarray(m, dtype=float) for m in (A, B, C, D))


def _stable_pair(poles):
    poles = np.asarray(poles, dtype=float)
    if poles.shape != (2,) or not np.all(np.isfinite(poles)) or np.any(poles >= 0):
        raise ValueError("Choose two finite negative real continuous-time poles")
    if poles[0] == poles[1]:
        raise ValueError("Use distinct poles for this single-input design")
    return poles


def _check_dt(dt, poles):
    if not np.isfinite(dt) or dt <= 0 or np.any(np.abs(1 + dt * poles) >= 1):
        raise ValueError("dt must be positive and within the nominal Euler stability range")


def controllability_matrix(A, B):
    return np.column_stack((B, A @ B))


def observability_matrix(A, C):
    return np.vstack((C, C @ A))


class Observer:
    """Luenberger observer, returning the current prior estimate.

    The shared loop measures before stepping the plant. At sample k we advance
    using the previous sample's residual, workload and actual frequency.
    This is forward Euler for xhat_dot = A*xhat + B*P + L*(y-C*xhat).
    The returned estimate is pre-correction at sample k, so the simulator's
    T_meas - Td_hat is the innovation, not an artificially zero residual.
    """

    def __init__(self, poles=(-0.4, -0.6)):
        self.A, self.B, self.C, self.D = _model()
        self.poles = _stable_pair(poles)
        if np.linalg.matrix_rank(observability_matrix(self.A, self.C)) != 2:
            raise ValueError("Thermal model is not observable")
        self.L = place_poles(self.A.T, self.C.T, self.poles).gain_matrix.T
        self.reset(plant.TA, plant.TA)

    def reset(self, Td0, Th0):
        self._x = np.array([Td0, Th0], dtype=float) - plant.TA
        self._previous = None

    def update(self, T_meas, f_applied, W, dt):
        _check_dt(dt, self.poles)
        if self._previous is not None:
            if f_applied is None:
                raise ValueError("Previous applied frequency is required after initial sample")
            prev_W, prev_dt, prev_residual = self._previous
            power = plant.calculate_power(prev_W, f_applied)
            self._x += prev_dt * (
                self.A @ self._x + self.B[:, 0] * power
                + self.L[:, 0] * prev_residual
            )
        elif f_applied is not None:
            raise ValueError("First sample after reset must have f_applied=None")
        if not 0 <= W <= 1 or not np.isfinite(T_meas):
            raise ValueError("Invalid workload or temperature measurement")
        residual = float(T_meas - plant.TA - (self.C @ self._x)[0])
        self._previous = (W, dt, residual)
        return (self._x + plant.TA).copy()


class StateFeedbackController:
    """Nominal pole-placement controller using estimated die/heatsink states.

    P_req = P_eq - Kx @ (xhat - x_eq).
    Convert desired power to frequency using nominal workload (not measured W).
    Saturation is owned by the simulator. No integral action: tracking offset
    at other workloads and cooling conditions is expected.
    """

    name = "observer-based-state-feedback"

    def __init__(self, poles=(-0.08, -0.25), nominal_workload=1.0):
        if not 0 < nominal_workload <= 1:
            raise ValueError("Nominal workload must be in (0, 1]")
        self.nominal_workload = nominal_workload
        self.A, self.B, self.C, self.D = _model()
        self.poles = _stable_pair(poles)
        if np.linalg.matrix_rank(controllability_matrix(self.A, self.B)) != 2:
            raise ValueError("Thermal model is not controllable")
        self.Kx = place_poles(self.A, self.B, self.poles).gain_matrix
        self.reset()

    def reset(self):
        self.last_applied = None

    def update(self, T_ref, T_meas, dt, x_hat=None):
        _check_dt(dt, self.poles)
        if x_hat is None:
            raise ValueError("State feedback requires an Observer in run_simulation")
        x = np.asarray(x_hat, dtype=float) - plant.TA
        if x.shape != (2,) or not np.all(np.isfinite(x)):
            raise ValueError("x_hat must contain two finite temperatures in deg C")
        p_eq = (T_ref - plant.TA) / (plant.RDH + plant.RHA)
        x_eq = -np.linalg.solve(self.A, self.B[:, 0] * p_eq)
        p_req = p_eq - float((self.Kx @ (x - x_eq))[0])
        # Real nonnegative inverse of the nominal quadratic power map.
        return float(plant.F_REF * np.sqrt(max(0.0, p_req - plant.P_IDLE)
                                           / (plant.K * self.nominal_workload)))

    def applied(self, f_applied):
        self.last_applied = float(f_applied)
