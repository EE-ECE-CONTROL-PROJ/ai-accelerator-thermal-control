"""
Retune of PI and the threshold band for the agreed sensor noise, 0.3 K (D-013). Evidence for D-014.

Every candidate runs on S1-S4 with the same 20 noise seeds, plus once with an ideal sensor.
PI columns
    jitter       std of f_applied, last 300 s of S2 [MHz]. Theory: about Kp * sigma.
    at limit     time with f_req outside [F_MIN, F_MAX], last 300 s of S2 [%]
    travel       sum |delta f_applied| per minute after the S2 burst [GHz/min]
    over noise   worst S1-S4 of the seed-mean max(T_d - T_ref) [K]
    S2 peak      max(T_d - T_ref) after the burst, ideal sensor [K]
    S2 settle    time until |e| stays below 0.05 K after the burst, ideal sensor [s]
    PM, DM       phase margin [deg] and delay margin [s], linear model after the burst (W = 1)
Threshold columns: worst S1-S4 of the seed means.

Run from this folder:  python retune_noise.py   ->  results/retune_noise.csv   (about 1-2 min)
All numbers are SIMULATED.
"""

import csv
import os
from multiprocessing import Pool

import numpy as np

from plant import RHA, F_MIN, F_MAX
from params import K, P_IDLE, F_REF, CD, CH, RDH
from controllers import PIController, ThresholdController, operating_frequency
from run_compare import scenarios, W0, OUT_DIR
from run_pi import settle_time
from simulation import run_simulation, T_REF
from simulator.sensor import Sensor

SIGMA = 0.3                  # [K], agreed by the team (D-013)
SEEDS = range(400, 420)
PI_GAINS = [(0.5, 0.12), (0.35, 0.084), (0.25, 0.06), (0.25, 0.12), (0.15, 0.036)]
BANDS = [0.5, 0.75, 1.0]


def margins(kp, ki, w=1.0, rha=RHA):
    """Crossover [rad/s], phase margin [deg], delay margin [s] of L = C * g * P_T at workload w."""
    g = 2 * K * w * operating_frequency(w, rha) / F_REF ** 2
    om = np.logspace(-3, 2, 200_000)
    s = 1j * om
    plant = (RDH * rha * CH * s + RDH + rha) / (
        RDH * rha * CD * CH * s ** 2 + (CD * (RDH + rha) + rha * CH) * s + 1)
    loop = (kp + ki / s) * g * plant
    i = np.nonzero(np.abs(loop) > 1)[0][-1]
    pm = 180 + np.degrees(np.unwrap(np.angle(loop)))[i]
    return om[i], pm, np.radians(pm) / om[i]


def one(job):
    """One run. Returns over [K], jitter [MHz], at limit [%], travel [GHz/min], switches/min, settle [s]."""
    kind, gains, i_sc, seed = job
    sc, t0, _ = scenarios()[i_sc]
    ctrl = (PIController(*gains, operating_frequency(W0, RHA)) if kind == "PI"
            else ThresholdController(h=gains[0]))
    sensor = None if seed is None else Sensor(noise_std=SIGMA)
    log = run_simulation(ctrl, sc, sensor=sensor, seed=seed or 0)
    m, last = log["t"] >= t0, log["t"] >= log["t"][-1] - 300.0
    df = np.abs(np.diff(log["f_applied"][m]))
    minutes = m.sum() * 0.1 / 60.0
    f_req = log["f_req"][last]
    return (max(0.0, log["Td"][m].max() - T_REF), 1e3 * log["f_applied"][last].std(),
            100 * np.mean((f_req > F_MAX) | (f_req < F_MIN)), df.sum() / minutes,
            (df > 0.01).sum() / minutes, settle_time(log["t"][m] - t0, T_REF - log["Td"][m], 0.05))


def main():
    cands = [("PI", g) for g in PI_GAINS] + [("Threshold", (h,)) for h in BANDS]
    jobs = [(k, g, i, s) for k, g in cands for i in range(4) for s in [None, *SEEDS]]
    with Pool() as pool:
        res = dict(zip(jobs, pool.map(one, jobs, chunksize=8)))

    rows = []
    for k, g in cands:
        noisy = np.array([np.mean([res[k, g, i, s] for s in SEEDS], axis=0) for i in range(4)])
        ideal = np.array([res[k, g, i, None] for i in range(4)])
        row = {"controller": k, "Kp [GHz/K]": "", "Ki [GHz/(K s)]": "", "h [K]": "",
               "over noise [K]": noisy[:, 0].max(), "over ideal [K]": ideal[:, 0].max(),
               "switches/min noise": noisy[:, 4].max()}
        if k == "PI":
            _, pm, dm = margins(*g)
            row.update({"Kp [GHz/K]": g[0], "Ki [GHz/(K s)]": g[1], "jitter [MHz]": noisy[1, 1],
                        "at limit [%]": noisy[1, 2], "travel [GHz/min]": noisy[1, 3],
                        "S2 peak ideal [K]": ideal[1, 0], "S2 settle ideal [s]": ideal[1, 5],
                        "PM [deg]": pm, "DM [s]": dm})
        else:
            row["h [K]"] = g[0]
        rows.append({a: (round(float(b), 3) if isinstance(b, float) else b) for a, b in row.items()})

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "retune_noise.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print("  ".join(f"{a}={b}" for a, b in r.items() if b != ""))


if __name__ == "__main__":
    main()
