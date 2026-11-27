"""
Test scenarios S1-S4 (Role 2).

Each scenario says how the workload W(t) and the cooling R_ha(t) change
over time, plus the initial temperatures. Every controller must be run on
the SAME scenarios so the comparison is fair.

Status: WORKLOAD_SCENARIOS.md is a proposal. The numbers marked
ASSUMPTION below (workload levels, event times, durations) are
placeholders chosen by Wasem so the code can run; the team has not
agreed on them yet.
"""

from dataclasses import dataclass
from typing import Callable

from plant import TA, RHA, RHA_WEAK


@dataclass
class Scenario:
    name: str
    description: str
    t_end: float                      # simulation length [s]
    workload: Callable[[float], float]  # W(t), 0..1
    rha: Callable[[float], float]       # R_ha(t) [K/W]
    Td0: float = TA                   # initial die temperature [C]
    Th0: float = TA                   # initial heatsink temperature [C]


# ASSUMPTION: all events happen at t = 1000 s. The slowest thermal time
# constant is about 61-85 s, so after 1000 s the system has settled.
T_EVENT = 1000.0


def s1_cold_start(rha=RHA):
    """S1: start at ambient, full workload from t = 0."""
    return Scenario(
        name="S1",
        description="Cold start, constant heavy load (W = 1)",
        t_end=800.0,
        workload=lambda t: 1.0,
        rha=lambda t: rha,
    )


def s2_burst(w0=0.8, dw=0.2, rha=RHA):
    """S2: settle at heavy load w0, then a step burst of +dw at T_EVENT.

    ASSUMPTION: w0 = 0.8, dw = 0.2. w0 is above 0.62, the load where
    the chip starts to need throttling with F_MAX = 1.3 GHz, so the
    controller is active (not stuck at F_MAX) before the burst.
    """
    return Scenario(
        name="S2",
        description=f"Heavy load W = {w0} then burst to {w0 + dw} at t = {T_EVENT:.0f} s",
        t_end=T_EVENT + 800.0,
        workload=lambda t: w0 if t < T_EVENT else w0 + dw,
        rha=lambda t: rha,
    )


def s3_heavy_light_heavy(w_heavy=1.0, w_light=0.3, duration=400.0, rha=RHA):
    """S3: heavy, then light for `duration` seconds, then heavy again.

    ASSUMPTION: W = 1.0 / 0.3 / 1.0, light phase 400 s.
    """
    t1, t2 = T_EVENT, T_EVENT + duration
    return Scenario(
        name="S3",
        description=f"W = {w_heavy} → {w_light} at t = {t1:.0f} s → {w_heavy} at t = {t2:.0f} s",
        t_end=t2 + 800.0,
        workload=lambda t: w_light if t1 <= t < t2 else w_heavy,
        rha=lambda t: rha,
    )


def s4_cooling_fault(rha_after=RHA_WEAK, w=1.0):
    """S4: heavy load, cooling fault (R_ha steps up) at T_EVENT.

    Default fault: R_ha 0.5 -> 0.7 K/W (Sharbel's weak-cooling value).
    """
    return Scenario(
        name="S4",
        description=f"W = {w}, cooling fault R_ha {RHA} → {rha_after} K/W at t = {T_EVENT:.0f} s",
        t_end=T_EVENT + 800.0,
        workload=lambda t: w,
        rha=lambda t: RHA if t < T_EVENT else rha_after,
    )
