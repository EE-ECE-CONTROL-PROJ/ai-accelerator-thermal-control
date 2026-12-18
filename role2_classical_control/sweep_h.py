"""
Threshold band h sweep on S1-S4 (simulated). First evidence for the choice of h (D-012).

For each h and each sensor noise level, runs the threshold controller on the same
S1-S4 scenarios as run_compare.py and reports the worst case over the scenarios:
    max over   max(T_d - T_ref, 0) [K]
    sw/min     frequency switches per minute
    mean f     mean applied frequency [GHz], averaged over S1-S4
    energy     integral of P dt [kJ], averaged over S1-S4

Sensor noise: 0 K (ideal), 0.1 K (assumed) and 0.3 K (agreed by the team, D-013).
One seed only; retune_noise.py averages 20 seeds and is the evidence for D-014.

Run from this folder:  python sweep_h.py   ->  results/sweep_h.csv
"""

import csv
import os

import numpy as np

from controllers import ThresholdController
from run_compare import scenarios, metrics, OUT_DIR
from simulation import run_simulation
from simulator.sensor import Sensor

HS = [0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0]   # band h [K]
NOISE = [0.0, 0.1, 0.3]                           # sensor noise std [K]
SEED = 1


def run():
    rows = []
    for sigma in NOISE:
        for h in HS:
            for sc, t0, _ in scenarios():
                sensor = Sensor(noise_std=sigma) if sigma > 0 else None
                log = run_simulation(ThresholdController(h=h), sc, sensor=sensor, seed=SEED)
                m = metrics(log, t0)
                minutes = (log["t"][-1] - t0) / 60.0
                rows.append({"noise std [K]": sigma, "h [K]": h, "scenario": sc.name,
                             "max over [K]": round(m["max over [K]"], 3),
                             "switches/min": round(m["switches"] / minutes, 1),
                             "mean f [GHz]": round(m["mean f [GHz]"], 4),
                             "energy [kJ]": round(m["energy [kJ]"], 2)})
    return rows


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = run()
    with open(os.path.join(OUT_DIR, "sweep_h.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for sigma in NOISE:
        print(f"\nsensor noise std = {sigma} K (worst case over S1-S4; mean f and energy averaged)")
        print(f"{'h [K]':>6} {'max over [K]':>13} {'sw/min':>7} {'mean f [GHz]':>13} {'energy [kJ]':>12}")
        for h in HS:
            r = [x for x in rows if x["noise std [K]"] == sigma and x["h [K]"] == h]
            print(f"{h:6.2f} {max(x['max over [K]'] for x in r):13.2f} {max(x['switches/min'] for x in r):7.1f} "
                  f"{np.mean([x['mean f [GHz]'] for x in r]):13.3f} {np.mean([x['energy [kJ]'] for x in r]):12.2f}")


if __name__ == "__main__":
    main()
