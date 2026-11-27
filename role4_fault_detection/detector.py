from numbers import Integral


class Detector:
    def __init__(self, threshold, required_readings):
        if isinstance(required_readings, bool) or not isinstance(required_readings, Integral) or required_readings < 1:
            raise ValueError("required_readings must be a positive integer")
        if threshold < 0:
            raise ValueError("threshold must be nonnegative")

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
