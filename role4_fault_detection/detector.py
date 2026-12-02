
from collections import deque
from numbers import Integral
from math import isfinite


# ==================================================
# 1. Original consecutive-readings detector
# ==================================================

class Detector:

    def __init__(self, threshold, required_readings):
        if not isfinite(threshold) or threshold < 0:
            raise ValueError("threshold must be finite and nonnegative")

        if (
            isinstance(required_readings, bool)
            or not isinstance(required_readings, Integral)
            or required_readings < 1
        ):
            raise ValueError("required_readings must be a positive integer")

        self.threshold = threshold
        self.required_readings = required_readings

        self.reset()

    def reset(self):
        self.count = 0

    def update(self, residual, dt):
        if abs(residual) > self.threshold:
            self.count += 1
        else:
            self.count = 0

        return self.count >= self.required_readings


# ==================================================
# 2. Up-down counter detector
# ==================================================

class UpDownDetector(Detector):

    def update(self, residual, dt):
        if abs(residual) > self.threshold:
            self.count += 1
        else:
            self.count = max(0, self.count - 1)

        return self.count >= self.required_readings


# ==================================================
# 3. Weighted counter detector
# ==================================================

class WeightedDetector(UpDownDetector):

    def __init__(
        self,
        threshold=2.0,
        high_threshold=5.0,
        required_readings=3,
        normal_weight=1,
        high_weight=2,
        decay=1,
        min_abnormal_readings=2
    ):
        if not isfinite(high_threshold) or high_threshold <= threshold:
            raise ValueError("high_threshold must be greater than threshold")

        parameters = {
            "normal_weight": normal_weight,
            "high_weight": high_weight,
            "decay": decay,
            "min_abnormal_readings": min_abnormal_readings
        }

        for name, value in parameters.items():
            if (
                isinstance(value, bool)
                or not isinstance(value, Integral)
                or value < 1
            ):
                raise ValueError(f"{name} must be a positive integer")

        if high_weight < normal_weight:
            raise ValueError("high_weight must be >= normal_weight")

        self.high_threshold = high_threshold
        self.normal_weight = normal_weight
        self.high_weight = high_weight
        self.decay = decay
        self.min_abnormal_readings = min_abnormal_readings

        super().__init__(threshold, required_readings)

    def reset(self):
        super().reset()
        self.abnormal_readings = 0
        self.current_limit = self.required_readings

    def _validate_sample(self, residual, dt):
        if not isfinite(residual):
            raise ValueError("residual must be finite")

        if not isfinite(dt) or dt <= 0:
            raise ValueError("dt must be finite and positive")

    def _update_counter(self, r):
        if r > self.high_threshold:
            self.count += self.high_weight
            self.abnormal_readings += 1

        elif r > self.threshold:
            self.count += self.normal_weight
            self.abnormal_readings += 1

        else:
            self.count = max(0, self.count - self.decay)

        if self.count == 0:
            self.abnormal_readings = 0

    def _fault_detected(self):
        return (
            self.count >= self.current_limit
            and self.abnormal_readings >= self.min_abnormal_readings
        )

    def update(self, residual, dt):
        self._validate_sample(residual, dt)
        self._update_counter(abs(residual))

        return self._fault_detected()


# ==================================================
# 4. Adaptive weighted counter detector
# ==================================================

class AdaptiveWeightedDetector(WeightedDetector):

    def __init__(
        self,
        threshold=2.0,
        high_threshold=5.0,
        normal_weight=1,
        high_weight=2,
        decay=1,
        initial_limit=4,
        stable_limit=3,
        convergence_tol=0.5,
        convergence_time=3.0,
        min_abnormal_readings=2
    ):
        if (
            isinstance(stable_limit, bool)
            or not isinstance(stable_limit, Integral)
            or stable_limit < 1
            or stable_limit > initial_limit
        ):
            raise ValueError("invalid stable_limit")

        if (
            not isfinite(convergence_tol)
            or not 0 <= convergence_tol <= threshold
        ):
            raise ValueError("invalid convergence_tol")

        if not isfinite(convergence_time) or convergence_time <= 0:
            raise ValueError("convergence_time must be positive")

        self.initial_limit = initial_limit
        self.stable_limit = stable_limit
        self.convergence_tol = convergence_tol
        self.convergence_time = convergence_time

        super().__init__(
            threshold=threshold,
            high_threshold=high_threshold,
            required_readings=initial_limit,
            normal_weight=normal_weight,
            high_weight=high_weight,
            decay=decay,
            min_abnormal_readings=min_abnormal_readings
        )

    def reset(self):
        super().reset()

        self.stable_time = 0.0
        self.converged = False
        self.current_limit = self.initial_limit

    def _check_convergence(self, r, dt):
        if self.converged:
            return

        if r <= self.convergence_tol:
            self.stable_time += dt
        else:
            self.stable_time = 0.0

        if self.stable_time + 1e-9 >= self.convergence_time:
            self.converged = True
            self.current_limit = self.stable_limit

    def update(self, residual, dt):
        self._validate_sample(residual, dt)

        r = abs(residual)

        self._check_convergence(r, dt)
        self._update_counter(r)

        return self._fault_detected()


class _RollingMean:
    def __init__(self, samples):
        self.values = deque(maxlen=samples)
        self.total = 0.0

    @property
    def full(self):
        return len(self.values) == self.values.maxlen

    def add(self, value):
        if self.full:
            self.total -= self.values[0]
        self.values.append(value)
        self.total += value
        return self.total / len(self.values)


class AdaptiveMeanDetector:
    """Signed residual mean with a threshold scaled by recent sensor noise.

    Defaults were calibrated on healthy simulator traces at dt=0.1 s.
    Use detector=AdaptiveMeanDetector() with an observer in run_simulation.
    Each run uses a fixed dt and starts with a 20 s warm-up.
    """

    def __init__(self, multiplier=0.09094781344961725, noise_floor=0.1):
        if not isfinite(multiplier) or multiplier <= 0:
            raise ValueError("multiplier must be finite and positive")
        if not isfinite(noise_floor) or noise_floor <= 0:
            raise ValueError("noise_floor must be finite and positive")
        self.multiplier = multiplier
        self.noise_floor = noise_floor
        self.reset()

    def reset(self):
        self._dt = None
        self._previous = None
        self._mean = None
        self._noise_windows = []
        self.threshold = self.multiplier * self.noise_floor

    def update(self, residual, dt):
        if not isfinite(residual) or not isfinite(dt) or dt <= 0:
            raise ValueError("residual must be finite and dt finite and positive")
        if self._dt is None:
            self._dt = dt
            self._mean = _RollingMean(max(1, round(20 / dt)))
            self._noise_windows = [
                _RollingMean(max(1, round(seconds / dt))) for seconds in (2, 20, 40)
            ]
        elif dt != self._dt:
            raise ValueError("dt must stay constant within a simulation run")

        difference = 0.0 if self._previous is None else residual - self._previous
        self._previous = residual
        # For independent noise, successive differences have twice its variance.
        squared_noise = difference * difference / 2
        variance = max(window.add(squared_noise) for window in self._noise_windows)
        self.threshold = self.multiplier * max(self.noise_floor, max(0, variance) ** 0.5)
        mean = self._mean.add(residual)
        return bool(self._mean.full and abs(mean) > self.threshold)
