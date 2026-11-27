"""The shared closed-loop simulator (PROJECT_SPEC §5).  Owner: Emad (Role 5).

Built from Wasem's (Role 2) loop in role2_classical_control/simulation.py:
same steps, same log keys, same results for his controllers. Added: a sensor
module, and slots for the observer (Role 3, Ewan) and fault detector
(Role 4, Rawi). When those are not given, the loop behaves exactly like
Wasem's original.

Order inside every time step (dt = 0.1 s):

    1. measure    T_meas    = sensor.read(Td, t)        (BEFORE the plant moves)
    2. estimate   x_hat     = observer.update(T_meas, f_prev, W, dt)
    3. detect     residual  = T_meas - x_hat[0];  alarm |= detector.update(residual, dt)
    4. control    f_req     = controller.update(T_ref, T_meas, dt[, x_hat])
    5. saturate   f_applied = saturate_frequency(f_req);  safe mode -> F_MIN
                  controller.applied(f_applied)
    6. power      P = calculate_power(W, f_applied)
    7. plant      (Td, Th) = thermal_step(Td, Th, P, dt, rha)

f_prev is the frequency applied in the PREVIOUS step (what the chip ran at
since the last measurement). At t = 0 there is none, so the observer gets None.
"""
import inspect

import numpy as np

from simulator.plant_link import calculate_power, thermal_step, saturate_frequency, F_MIN
from simulator.sensor import IdealSensor

T_REF = 75.0   # target die temperature [C] (team assumption, from Sharbel)
DT = 0.1       # time step [s] (team assumption, from Sharbel)

LOG_KEYS = ("t", "Td", "Th", "T_meas", "e", "f_req", "f_applied", "P", "W", "rha",
            "Td_hat", "Th_hat", "residual", "alarm")


def _wants_estimate(controller):
    """True if the controller's update() accepts x_hat (Role 3 style, D-004)."""
    return "x_hat" in inspect.signature(controller.update).parameters


def run_simulation(controller, scenario, T_ref=T_REF, dt=DT,
                   sensor=None, observer=None, detector=None, safe_mode=False, seed=0):
    """Run one controller on one scenario.

    sensor     Sensor object; None = ideal (T_meas = Td)
    observer   object with reset(Td0, Th0) and update(T_meas, f_prev, W, dt) -> [Td_hat, Th_hat]
    detector   object with reset() and update(residual, dt) -> bool; needs an observer
    safe_mode  if True, an alarm forces f_applied = F_MIN for the rest of the run
               (placeholder until Role 4 decides the real response)
    seed       random seed for the sensor noise

    Returns a dict of numpy arrays, one value per time step, keys LOG_KEYS.
    Td_hat, Th_hat are NaN and residual is 0 when no observer runs.
    """
    if detector is not None and observer is None:
        raise ValueError("A detector needs an observer: the residual is T_meas - Td_hat.")

    n = int(round(scenario.t_end / dt))
    log = {k: np.empty(n) for k in LOG_KEYS}
    log["alarm"] = np.zeros(n, dtype=bool)

    sensor = sensor if sensor is not None else IdealSensor()
    sensor.reset(seed)
    controller.reset()
    Td, Th = scenario.Td0, scenario.Th0
    if observer is not None:
        observer.reset(Td, Th)
    if detector is not None:
        detector.reset()
    pass_estimate = observer is not None and _wants_estimate(controller)

    f_prev, alarm = None, False
    for k in range(n):
        t = k * dt
        W = scenario.workload(t)
        rha = scenario.rha(t)

        T_meas = sensor.read(Td, t)                              # 1. measure
        x_hat, residual = (np.nan, np.nan), 0.0
        if observer is not None:
            x_hat = observer.update(T_meas, f_prev, W, dt)       # 2. estimate
            residual = T_meas - x_hat[0]
            if detector is not None:
                alarm = bool(detector.update(residual, dt)) or alarm   # 3. detect (latched)

        if pass_estimate:                                        # 4. control
            f_req = controller.update(T_ref, T_meas, dt, x_hat=x_hat)
        else:
            f_req = controller.update(T_ref, T_meas, dt)
        f_app = saturate_frequency(f_req)                        # 5. hardware limits
        if safe_mode and alarm:
            f_app = F_MIN
        controller.applied(f_app)
        P = calculate_power(W, f_app)                            # 6. power model

        for key, val in (("t", t), ("Td", Td), ("Th", Th), ("T_meas", T_meas),
                         ("e", T_ref - T_meas), ("f_req", f_req), ("f_applied", f_app),
                         ("P", P), ("W", W), ("rha", rha), ("Td_hat", x_hat[0]),
                         ("Th_hat", x_hat[1]), ("residual", residual), ("alarm", alarm)):
            log[key][k] = val

        Td, Th = thermal_step(Td, Th, P, dt, rha=rha)            # 7. plant
        f_prev = f_app

    return log
