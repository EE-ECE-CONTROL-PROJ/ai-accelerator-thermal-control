class Detector:
    def __init__(self, threshold, required_readings):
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