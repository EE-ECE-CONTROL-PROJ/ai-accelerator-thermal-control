"""Role 6 (Sami): does fault detection depend on which controller runs?

Run from the repo root:   python -m role6_validation.reliability
Writes role6_validation/results/reliability.csv.

Role 4 (Rawi) validated his detector with PI only (role4_fault_detection/PI_VALIDATION.md).
This runs the SAME experiment for every controller: Rawi's fault cases, onsets, noisy
sensor (NoiseStepSensor: 0.3 K, then 1.0 K from 500 s), seeds 400-419, cold start at
full load (S1), his default Observer + AdaptiveMeanDetector, safe mode off.
Controllers are the five setups from robustness.py. The observer runs for every
controller to make the residual; only StateFB also uses its estimate for control.

Outcome per run (Rawi's rules): first latched alarm before onset or in a healthy run
-> false alarm; fault run without alarm -> miss; else hit, delay = t_alarm - onset,
peak = max true Td from onset through the alarm. All results are SIMULATED.
"""
import csv
import os
from statistics import median

import numpy as np

from role6_validation.robustness import setups
from role6_validation.benchmark import OUT_DIR
from role2_classical_control.scenarios import s1_cold_start
from role3_state_space.modern_control import Observer
from role4_fault_detection.detector import AdaptiveMeanDetector
from role4_fault_detection.validate_pi import NoiseStepSensor
from simulator.loop import run_simulation

CASES = [("healthy", None), ("bias", 500), ("stuck", 500),
         ("weak cooling", 500), ("weak cooling", 600), ("severe cooling", 600)]   # Rawi's list
SEEDS = range(400, 420)                                                          # Rawi's seeds
SLOW_S = 5.0   # [s] Role 6 choice: count of slow detections, so one outlier max is not read as typical


def classify(t, alarm, Td, onset):
    """(outcome, delay_s, peak_Td_C) for one run, Rawi's rules."""
    hits = np.flatnonzero(alarm)
    if not hits.size:
        return ("quiet" if onset is None else "miss"), None, None
    first = hits[0]
    if onset is None or t[first] < onset:
        return "false", None, None
    start = int(np.searchsorted(t, onset))
    return "hit", float(t[first] - onset), float(np.max(Td[start:first + 1]))


def run_case(name, case, onset, seed, setup=None):
    """One run. `setup` = (controller, observer or None) overrides setups()[name];
    `name` is then only a label and is not used."""
    scenario = s1_cold_start()
    sensor = NoiseStepSensor()
    if case == "bias":
        sensor.bias, sensor.bias_start = 5.0, onset
    elif case == "stuck":
        sensor.stuck_start = onset
    elif case in ("weak cooling", "severe cooling"):
        r = 0.7 if case == "weak cooling" else 2.2
        scenario.rha = lambda t, r=r: 0.5 if t < onset else r
    ctrl, obs = setup if setup is not None else setups()[name]
    log = run_simulation(ctrl, scenario, sensor=sensor, observer=obs or Observer(),
                         detector=AdaptiveMeanDetector(), safe_mode=False, seed=seed)
    return classify(log["t"], log["alarm"], log["Td"], onset)


def run_all():
    rows = []
    for case, onset in CASES:
        for name in setups():
            res = [run_case(name, case, onset, s) for s in SEEDS]
            out = [r[0] for r in res]
            delays = [r[1] for r in res if r[0] == "hit"]
            peaks = [r[2] for r in res if r[0] == "hit"]
            rows.append({
                "case": case, "onset_s": onset if onset is not None else "", "controller": name,
                "runs": len(res), "false_alarms": out.count("false"), "hits": len(delays),
                "misses": out.count("miss"),
                "median_delay_s": round(median(delays), 2) if delays else float("nan"),
                "max_delay_s": round(max(delays), 2) if delays else float("nan"),
                "delays_over_5s": sum(d > SLOW_S for d in delays),
                "peak_Td_C": round(max(peaks), 2) if peaks else float("nan"),
            })
            print(rows[-1], flush=True)
    return rows


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = run_all()
    with open(os.path.join(OUT_DIR, "reliability.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
