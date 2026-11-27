"""
Role 2 controllers.

Every controller has the same interface, so the simulator can run any of them:

    controller.reset()                     # before each run
    f_req = controller.update(T_ref, T_meas, dt)   # every sample
    controller.applied(f_applied)          # told what the GPU actually got

Sign convention (SYSTEM_ARCHITECTURE.md): e = T_ref - T_meas.
    e > 0  -> chip too cool -> raise f
    e < 0  -> chip too hot  -> lower f

Status: ConstantFrequency and ThresholdController are done.
P and PI controllers come next, after the gain design on paper
(Routh + predicted steady-state error) is done by Wasem.
"""

from plant import F_MIN, F_MAX


class Controller:
    """Base class: defines the interface. Not used directly."""

    name = "base"

    def reset(self):
        pass

    def update(self, T_ref, T_meas, dt):
        raise NotImplementedError

    def applied(self, f_applied):
        # Called after saturation. Only PI with anti-windup needs it.
        pass


class ConstantFrequency(Controller):
    """Open loop: always ask for the same frequency (no feedback).

    Used as the baseline: "what happens without control?"
    """

    def __init__(self, f):
        self.f = f
        self.name = f"Open loop, f = {f} GHz"

    def update(self, T_ref, T_meas, dt):
        return self.f


class ThresholdController(Controller):
    """On/off control with hysteresis.

    If T_meas > T_ref + h  -> chip too hot  -> F_MIN
    If T_meas < T_ref - h  -> chip too cool -> F_MAX
    In between, keep the previous choice (that is the hysteresis:
    it stops the frequency from switching every sample around T_ref).

    h: half-width of the band [K]
    """

    def __init__(self, h=1.0, f_low=F_MIN, f_high=F_MAX):
        self.h = h
        self.f_low = f_low
        self.f_high = f_high
        self.name = f"Threshold, h = {h} K"
        self.reset()

    def reset(self):
        self.f = self.f_high   # start at full speed

    def update(self, T_ref, T_meas, dt):
        e = T_ref - T_meas
        if e < -self.h:        # too hot
            self.f = self.f_low
        elif e > self.h:       # too cool
            self.f = self.f_high
        return self.f
