"""Role 6 (Sami): validation metrics computed from one simulator log.

Input: the log dict returned by simulator.loop.run_simulation, keys from
PROJECT_SPEC §6 (t, Td, f_req, f_applied, P, W). The error is recomputed from the
true Td (e = T_ref - Td), so sensor noise is not counted as temperature error. Every metric is computed
on the window t >= t_start only, so a run can be scored "after the event".

Units: temperature degC, temperature differences K, time s, power W,
energy J, frequency GHz.
"""
import numpy as np

from params import F_MIN, F_MAX, T_REF

SAT_TOL = 1e-9          # [GHz] f_req counts as saturated if outside [F_MIN, F_MAX] by more than this
SWITCH_TOL = 0.01       # [GHz] a step with |delta f_applied| above this is one "switch" (same as Role 2)


def _window(log, t_start):
    m = log["t"] >= t_start
    if not np.any(m):
        raise ValueError("t_start is after the end of the run")
    return {k: np.asarray(v)[m] for k, v in log.items()}


def settling_time(t, e, band, t_start, min_hold=0.0):
    """Time from t_start until |e| enters `band` [K] and never leaves it again.

    0.0 if |e| <= band for the whole window. NaN if it is still outside at the end,
    or if it stays inside for less than `min_hold` [s] before the run ends
    (an oscillation that just happens to be inside at the last samples has not settled).
    """
    outside = np.abs(e) > band
    if not outside.any():
        return 0.0
    last = np.nonzero(outside)[0][-1]
    if last == len(e) - 1 or t[-1] - t[last + 1] < min_hold:
        return float("nan")
    return float(t[last + 1] - t_start)


def compute_metrics(log, t_start=0.0, T_ref=T_REF, band=1.0, tight_band=0.5, final_window=100.0):
    """All Role 6 metrics for one run. Returns a dict {name: value}.

    band          settling band around T_ref [K]
    tight_band    second, tighter settling band [K]; shows offsets that `band` accepts
    final_window  length of the window at the end used for ss_error and ripple [s]
    """
    w = _window(log, t_start)
    t, Td, f, f_req, P, W = (w[k] for k in ("t", "Td", "f_applied", "f_req", "P", "W"))
    # Score the TRUE die temperature, not the log's e = T_ref - T_meas: with a noisy or
    # faulty sensor the controller sees T_meas, but the chip lives at Td.
    e = T_ref - Td
    dt = float(t[1] - t[0])
    last = t >= t[-1] - final_window
    saturated = (f_req < F_MIN - SAT_TOL) | (f_req > F_MAX + SAT_TOL)
    energy = float(np.sum(P) * dt)                         # rectangle rule, same dt as the plant
    work = float(np.sum(W * f) * dt)                        # throughput proxy: integral of W * f_applied
    return {
        # temperature
        "peak_Td_C": float(Td.max()),
        "overshoot_K": float(max(0.0, Td.max() - T_ref)),
        "ss_error_K": float(np.mean(e[last])),            # signed: < 0 means hotter than T_ref
        "ripple_K": float(np.ptp(Td[last])),              # peak-to-peak T_d at the end (mean hides oscillation)
        "rms_e_K": float(np.sqrt(np.mean(e ** 2))),
        "settling_s": settling_time(t, e, band, t_start, min_hold=final_window),
        "settling_tight_s": settling_time(t, e, tight_band, t_start, min_hold=final_window),
        # power / energy
        "energy_J": energy,
        "mean_P_W": float(np.mean(P)),
        # performance
        "mean_f_GHz": float(np.mean(f)),
        "work_GHz_s": work,
        "J_per_GHz_s": energy / work if work > 0 else float("nan"),   # energy per unit of work
        "sat_pct": float(100.0 * np.mean(saturated)),
        # actuator activity
        "switches": int(np.sum(np.abs(np.diff(f)) > SWITCH_TOL)),
        "f_travel_GHz": float(np.sum(np.abs(np.diff(f)))),  # total frequency movement, also counts smooth changes
    }
