"""Model-assisted small-bias channel for the nominal project model. AI-assisted.

No change to HybridDetector or simulator interfaces. Valid for the nominal
Euler model, known observer A/L/C, and matching initial state. A cooling or
plant-model mismatch also affects the reconstructed signal: not isolation.
"""
from collections import deque
from math import isfinite
import numpy as np
from role3_state_space.modern_control import Observer
from .hybrid_detector import HybridDetector

LIMITS = (24.36831743, 1.57892167, 1.07190578)
# Run #69: 1.10 times maximum on 100 healthy calibration traces.
# Rounded upward to six decimal places; fixed for nominal-model use.
DEFAULT_BIAS_THRESHOLD = 0.245413


class ReconstructedBiasScore:
    """Difference of adjacent 60-second means of reconstructed error."""
    def __init__(self, observer=None, window_seconds=60.0):
        observer = Observer() if observer is None else observer
        self.A = np.asarray(observer.A, dtype=float)
        self.L = np.asarray(observer.L, dtype=float).reshape(2)
        self.C = np.asarray(observer.C, dtype=float).reshape(2)
        self.window = round(window_seconds / 0.1)
        if self.window < 1:
            raise ValueError("window must contain at least one sample")
        self.reset()

    def reset(self):
        self.q = np.zeros(2)
        self.old = deque()
        self.new = deque()
        self.old_sum = self.new_sum = 0.0
        self.score = 0.0
        self.count = 0
        self.enabled = True

    def update(self, residual, dt):
        if not isfinite(residual) or abs(dt-0.1) > 1e-12:
            raise ValueError("finite residual and dt=0.1 required")
        if self.count == 0 and abs(residual) > 2.0:
            self.enabled = False
        self.count += 1
        if not self.enabled:
            return 0.0
        # q[k] is observer correction relative to nominal open-loop model.
        # q[k+1]=(I+dt*A)q[k]+dt*L*r[k]; reconstructed error r[k]+C*q[k].
        value = residual + float(self.C @ self.q)
        self.q += dt * (self.A @ self.q + self.L * residual)
        self.new.append(value)
        self.new_sum += value
        if len(self.new) > self.window:
            moved = self.new.popleft()
            self.new_sum -= moved
            self.old.append(moved)
            self.old_sum += moved
        if len(self.old) > self.window:
            self.old_sum -= self.old.popleft()
        if len(self.old) == self.window:
            self.score = abs(self.new_sum-self.old_sum)/self.window
        return self.score


class ModelAssistedHybrid:
    """Final nominal-model candidate; team review required before integration.

    Supply the actual observer when using a non-default observer design.
    This detects anomalies, not their cause; dt must be 0.1 s.
    """
    def __init__(self, threshold=DEFAULT_BIAS_THRESHOLD, observer=None):
        if not isfinite(threshold) or threshold <= 0:
            raise ValueError("threshold must be finite and positive")
        self.threshold = threshold
        self.hybrid = HybridDetector(*LIMITS)
        self.bias = ReconstructedBiasScore(observer)

    def reset(self):
        self.hybrid.reset()
        self.bias.reset()

    def update(self, residual, dt):
        alarm = self.hybrid.update(residual, dt)
        score = self.bias.update(residual, dt)
        return bool(alarm or score > self.threshold)
