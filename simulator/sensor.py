"""Die-temperature sensor (PROJECT_SPEC §4.3).  Owner: Emad (Role 5); fault options for Rawi (Role 4).

The sensor sits between the plant and everyone else: it turns the true die
temperature Td into the reading T_meas that the controller and observer see.

    sensor.reset(seed)        before every run
    sensor.read(Td, t)        every time step -> T_meas [degC]

With the default settings it is ideal: T_meas = Td exactly, which is what
Wasem's original loop assumed.
"""
import numpy as np


class Sensor:
    name = "sensor"

    def __init__(self, noise_std=0.0, bias=0.0, bias_start=None, stuck_start=None):
        """
        noise_std    Gaussian noise, standard deviation [K]. 0 = no noise.
        bias         constant offset added to the reading [K] (sensor fault)
        bias_start   time [s] the bias appears; None = never
        stuck_start  time [s] the reading freezes at its last value; None = never
        """
        self.noise_std = noise_std
        self.bias = bias
        self.bias_start = bias_start
        self.stuck_start = stuck_start
        self.reset()

    def reset(self, seed=0):
        # A fixed seed makes every run repeatable, so comparisons are fair.
        self.rng = np.random.default_rng(seed)
        self.last = None

    def read(self, Td, t):
        if self.stuck_start is not None and t >= self.stuck_start and self.last is not None:
            return self.last                      # stuck: repeat the last reading
        T_meas = Td
        if self.noise_std > 0:
            T_meas += self.rng.normal(0.0, self.noise_std)
        if self.bias_start is not None and t >= self.bias_start:
            T_meas += self.bias
        self.last = T_meas
        return T_meas


class IdealSensor(Sensor):
    """T_meas = Td exactly. The default when no sensor is given."""
    name = "ideal sensor"

    def __init__(self):
        super().__init__()
