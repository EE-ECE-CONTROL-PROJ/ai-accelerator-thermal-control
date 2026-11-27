"""
Single place where Role 2 imports Sharbel's (Role 1) plant model.

If the plant moves or its folder name changes (Role 5 will define the
final layout), only this file needs to change.
"""

import os
import sys

_ROLE1_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "role1_thermal_model")
if _ROLE1_DIR not in sys.path:
    sys.path.insert(0, _ROLE1_DIR)

from thermal_model import (  # noqa: E402
    calculate_power,
    thermal_step,
    saturate_frequency,
    F_MIN,
    F_MAX,
    TA,
    RHA,
    RHA_WEAK,
    RDH,
    P_IDLE,
    K,
    F_REF,
)

__all__ = [
    "calculate_power", "thermal_step", "saturate_frequency",
    "F_MIN", "F_MAX", "TA", "RHA", "RHA_WEAK", "RDH", "P_IDLE", "K", "F_REF",
]
