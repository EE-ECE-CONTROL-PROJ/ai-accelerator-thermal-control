"""Role 6 what-if: put a first-order low-pass filter in front of any controller.

Not a Role 2 controller: it wraps one, unchanged, so the benchmark can show what a
measurement filter fixes under sensor noise (actuator chatter) and what it cannot
(T_d ripple from the slow part of the noise, inside the loop bandwidth).

Filter (backward Euler, stable for every dt > 0):
    y[k] = y[k-1] + dt / (tau + dt) * (T_meas[k] - y[k-1]),   y[0] = T_meas[0]
"""


class FilteredController:
    def __init__(self, inner, tau):
        if tau <= 0:
            raise ValueError("tau must be > 0 s")
        self.inner, self.tau = inner, float(tau)
        self.name = f"{getattr(inner, 'name', 'controller')} + LPF({self.tau:g} s)"
        self.reset()

    def reset(self):
        self.y = None
        self.inner.reset()

    def update(self, T_ref, T_meas, dt):
        if self.y is None:
            self.y = float(T_meas)
        else:
            self.y += dt / (self.tau + dt) * (T_meas - self.y)
        return self.inner.update(T_ref, self.y, dt)

    def applied(self, f_applied):
        self.inner.applied(f_applied)
