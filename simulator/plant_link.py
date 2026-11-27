"""The one place the shared simulator imports Sharbel's (Role 1) plant model.

Same idea as role2_classical_control/plant.py: if the plant folder moves,
only this file changes.
"""
import os
import sys

_ROLE1_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "role1_thermal_model")
if _ROLE1_DIR not in sys.path:
    sys.path.insert(0, _ROLE1_DIR)

from thermal_model import calculate_power, thermal_step, saturate_frequency, F_MIN, F_MAX  # noqa: E402,F401
