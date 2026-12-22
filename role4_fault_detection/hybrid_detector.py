"""Experimental residual-only hybrid. Not a replacement for AdaptiveMeanDetector."""
from collections import deque
from math import isfinite
from .detector import AdaptiveMeanDetector


class HybridDetector:
    """Adaptive mean OR two-sided normalized CUSUM OR guarded startup means.

    dt=0.1 s only; thresholds must be calibrated on independent healthy traces.
    Startup guard waits for five successive |r| <= 1 K samples. It reduces
    sensitivity to initial observer error but can delay faults present at reset.
    If the first residual exceeds 2 K, enter adaptive recovery. After at
    least 6 s, both adjacent 2 s windows must have |mean| <= 0.20 K and
    RMS <= 0.55 K. Restart detection with clean history when this holds.
    If not settled within 20 s, raise an unresolved-startup alarm. This
    experimental policy assumes 0.3 K cold-start noise; it cannot isolate
    an initial observer error from a simultaneous sensor/cooling fault.
    """
    def __init__(self, cusum_threshold, fast_threshold, slow_threshold, nu=0.005):
        if any(not (v > 0) for v in (cusum_threshold, fast_threshold, slow_threshold, nu)):
            raise ValueError("thresholds and nu must be positive")
        self.h = cusum_threshold
        self.fast_h = fast_threshold
        self.slow_h = slow_threshold
        self.nu = nu
        self.mean = AdaptiveMeanDetector()
        self.reset()

    def reset(self):
        self.mean.reset()
        self._first_sample = True
        self.recovering = False
        self.recovery_samples = 0
        self.recovery_timed_out = False
        self._recovery_window = deque(maxlen=40)
        self.n = 0
        self.pos = self.neg = 0.0
        self.good = 0
        self.ready = False
        self.fast = deque(maxlen=5)
        self.slow = deque(maxlen=40)
        self.cusum_score = self.fast_score = self.slow_score = 0.0

    def update(self, residual, dt):
        if not isfinite(residual) or abs(dt - 0.1) > 1e-12:
            raise ValueError("finite residual and dt=0.1 required")
        if self._first_sample:
            self._first_sample = False
            self.recovering = abs(residual) > 2.0
        if self.recovery_timed_out:
            return True
        if self.recovering:
            self.recovery_samples += 1
            self._recovery_window.append(residual)
            if self.recovery_samples >= 60:
                values = list(self._recovery_window)
                stable = all(
                    abs(sum(block) / 20) <= 0.20
                    and sum(x*x for x in block) / 20 <= 0.55**2
                    for block in (values[:20], values[20:])
                )
                if stable:
                    self.recovering = False
                    self.ready = True
                    self._recovery_window.clear()
                    # The next sample starts clean alarm histories.
                    return False
            if self.recovery_samples >= 200:
                self.recovering = False
                self.recovery_timed_out = True
                self._recovery_window.clear()
                return True
            return False
        self.n += 1
        mean_alarm = self.mean.update(residual, dt)
        startup_alarm = False
        if self.n <= 200:
            self.good = self.good + 1 if abs(residual) <= 1 else 0
            self.ready = self.ready or self.good >= 5
            value = residual if self.ready else 0.0
            self.fast.append(value)
            self.slow.append(value)
            self.fast_score = abs(sum(self.fast) / 5) if len(self.fast) == 5 else 0.0
            self.slow_score = abs(sum(self.slow) / 40) if len(self.slow) == 40 else 0.0
            startup_alarm = self.fast_score > self.fast_h or self.slow_score > self.slow_h
        if self.n >= 200:
            sigma = self.mean.threshold / self.mean.multiplier
            z = residual / sigma
            self.pos = max(0.0, self.pos + z - self.nu)
            self.neg = max(0.0, self.neg - z - self.nu)
            self.cusum_score = max(self.pos, self.neg)
        return bool(mean_alarm or startup_alarm or self.cusum_score > self.h)
