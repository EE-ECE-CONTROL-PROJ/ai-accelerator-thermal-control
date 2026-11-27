"""
Closed-loop simulation (Role 2): now a thin link to the shared simulator.

Wasem wrote the original loop here. Role 5 (Emad) moved it into the shared
`simulator/` package so the observer (Role 3) and detector (Role 4) can plug
into the same loop. The steps and the results are unchanged; see
simulator/loop.py for the code and the order of steps.

This file stays so existing imports keep working:
    from simulation import run_simulation, T_REF, DT
"""

import os
import sys

_REPO_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from simulator import run_simulation, T_REF, DT  # noqa: E402,F401
