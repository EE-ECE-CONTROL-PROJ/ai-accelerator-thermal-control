"""
Closed-loop simulation (Role 2).

Order inside every time step (dt = 0.1 s, Sharbel's value):

    1. measure    T_meas = T_d            (sampled BEFORE the plant moves)
    2. control    f_req  = controller.update(T_ref, T_meas, dt)
    3. saturate   f_app  = saturate_frequency(f_req)
    4. power      P      = calculate_power(W(t), f_app)
    5. plant      (T_d, T_h) = thermal_step(T_d, T_h, P, dt, R_ha(t))

ASSUMPTION: ideal sensor (T_meas = T_d exactly: no noise, bias or
delay). The team hasn't decided on a sensor model yet.
"""

import numpy as np

from plant import calculate_power, thermal_step, saturate_frequency

T_REF = 75.0   # target die temperature [C] (Sharbel's message, team assumption)
DT = 0.1       # time step [s] (Sharbel's message, team assumption)


def run_simulation(controller, scenario, T_ref=T_REF, dt=DT):
    """Run one controller on one scenario.

    Returns a dict of numpy arrays, one value per time step:
    t, Td, Th, T_meas, e, f_req, f_applied, P, W, rha
    """
    n = int(round(scenario.t_end / dt))
    log = {k: np.empty(n) for k in
           ("t", "Td", "Th", "T_meas", "e", "f_req", "f_applied", "P", "W", "rha")}

    controller.reset()
    Td, Th = scenario.Td0, scenario.Th0

    for k in range(n):
        t = k * dt
        W = scenario.workload(t)
        rha = scenario.rha(t)

        T_meas = Td                                   # 1. ideal sensor
        f_req = controller.update(T_ref, T_meas, dt)  # 2. controller
        f_app = saturate_frequency(f_req)             # 3. hardware limits
        controller.applied(f_app)
        P = calculate_power(W, f_app)                 # 4. power model

        log["t"][k] = t
        log["Td"][k] = Td
        log["Th"][k] = Th
        log["T_meas"][k] = T_meas
        log["e"][k] = T_ref - T_meas
        log["f_req"][k] = f_req
        log["f_applied"][k] = f_app
        log["P"][k] = P
        log["W"][k] = W
        log["rha"][k] = rha

        Td, Th = thermal_step(Td, Th, P, dt, rha=rha)  # 5. plant

    return log
