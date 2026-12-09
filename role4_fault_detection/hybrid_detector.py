"""Experimental residual-only hybrid. Not a replacement for AdaptiveMeanDetector."""
from collections import deque
from math import inf, isfinite
from .detector import AdaptiveMeanDetector


class HybridDetector:
    """Adaptive mean OR two-sided normalized CUSUM OR guarded startup means.

    dt=0.1 s only; thresholds must be calibrated on independent healthy traces.
    Startup guard waits for five successive |r| <= 1 K samples. It reduces
    sensitivity to initial observer error but can delay faults present at reset.
    If the first residual exceeds 2 K, quarantine the first 20 s of data
    from ALL alarm paths. This is a provisional policy for known cold-start
    noise (0.3 K), not a way to distinguish initial error from a real fault.
    After quarantine the normal detection paths restart with clean history.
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
        self._recovery_remaining = 0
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
            if abs(residual) > 2.0:
                self._recovery_remaining = 200
        if self._recovery_remaining:
            self._recovery_remaining -= 1
            # No startup transient enters the mean, noise or CUSUM history.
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
