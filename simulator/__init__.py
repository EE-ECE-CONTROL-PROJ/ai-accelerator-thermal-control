"""Shared simulator package (Role 5).  Usage:

    from simulator import run_simulation, Sensor
"""
from simulator.loop import run_simulation, T_REF, DT, LOG_KEYS  # noqa: F401
from simulator.sensor import Sensor, IdealSensor  # noqa: F401
