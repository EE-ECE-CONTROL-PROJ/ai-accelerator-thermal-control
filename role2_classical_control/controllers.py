"""
Role 2 controllers.

Every controller has the same interface, so the simulator can run any of them:

    controller.reset()                     # before each run
    f_req = controller.update(T_ref, T_meas, dt)   # every sample
    controller.applied(f_applied)          # told what the GPU actually got

Sign convention (SYSTEM_ARCHITECTURE.md): e = T_ref - T_meas.
    e > 0  -> chip too cool -> raise f
    e < 0  -> chip too hot  -> lower f

Status: ConstantFrequency, ThresholdController, PController and
PIController (with conditional-clamping anti-windup) are done.
Gains are Wasem's design choices: STUDY_NOTES §11 (P), §12 (PI) and D-014 (retune for noise).
"""

from plant import F_MIN, F_MAX
from params import T_REF  # shared target temperature (D-010); plant.py puts params on the path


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


class PController(Controller):
    """Proportional control around an operating point.

        f_req = f0 + Kp * e,    e = T_ref - T_meas

    f0 [GHz]: frequency that holds T_ref at the design operating point
              (from the steady-state formula, see operating_frequency()).
    Kp [GHz/K]: proportional gain. Kp > 0 because more f means more heat.

    e > 0 (too cool) -> f above f0; e < 0 (too hot) -> f below f0.
    """

    def __init__(self, Kp, f0):
        self.Kp = Kp
        self.f0 = f0
        self.name = f"P, Kp = {Kp} GHz/K"

    def update(self, T_ref, T_meas, dt):
        e = T_ref - T_meas
        return self.f0 + self.Kp * e


class PIController(Controller):
    """Proportional-integral control around an operating point, with anti-windup.

        f_req = f0 + Kp * e + Ki * I,    I = integral of e dt,    e = T_ref - T_meas

    f0 [GHz]:        feedforward from the design point (see operating_frequency()).
                     The integrator only has to supply the CHANGE from f0.
    Kp [GHz/K]:      proportional gain.
    Ki [GHz/(K*s)]:  integral gain. The PI zero is at s = -Ki/Kp.

    Why the integral: in steady state I stops changing only when e = 0, so the
    integrator holds whatever frequency change the new operating point needs
    (P needs a nonzero error for that). Final value theorem: e_ss = 0 for a step
    disturbance, valid because the closed loop is stable for Ki > 0 (Routh).

    Anti-windup, conditional clamping (STUDY_NOTES §8, option (a)): freeze the
    integrator only when integrating would push further into saturation:
        (f_try > F_MAX and e > 0)  or  (f_try < F_MIN and e < 0)
    where f_try is the output with the integral from the previous step.
    f_try > F_MAX is the same information as "f_applied < f_req" after
    Sharbel's saturate_frequency(), just known before the call, with no lag.
    When e changes sign the integrator runs again at once, so it can unwind.
    """

    def __init__(self, Kp, Ki, f0, anti_windup=True):
        self.Kp = Kp
        self.Ki = Ki
        self.f0 = f0
        self.anti_windup = anti_windup
        self.name = f"PI, Kp = {Kp} GHz/K, Ki = {Ki} GHz/(K·s)" + ("" if anti_windup else ", no anti-windup")
        self.reset()

    def reset(self):
        self.I = 0.0          # integral of e [K*s]
        self.frozen = False   # True in a step where the integrator was clamped

    def update(self, T_ref, T_meas, dt):
        e = T_ref - T_meas
        f_try = self.f0 + self.Kp * e + self.Ki * self.I
        self.frozen = self.anti_windup and (
            (f_try > F_MAX and e > 0) or (f_try < F_MIN and e < 0)
        )
        if not self.frozen:
            self.I += e * dt  # rectangle rule, same dt as the simulator
        return self.f0 + self.Kp * e + self.Ki * self.I


def operating_frequency(W0, rha, T_ref=T_REF):
    """f0 that holds T_d = T_ref in steady state at workload W0 and cooling rha.

    Steady state: T_ref = T_a + (R_dh + R_ha) * P0
    Power model:  P0 = P_idle + K * W0 * (f0 / f_ref)^2
    """
    from plant import TA, RDH, P_IDLE, K, F_REF
    P0 = (T_ref - TA) / (RDH + rha)
    return F_REF * ((P0 - P_IDLE) / (K * W0)) ** 0.5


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
