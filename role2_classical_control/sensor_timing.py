"""
Do the Role 2 controllers tolerate a sensor that refreshes slowly, like a real GPU's?

Measured on Wasem's laptop (NVIDIA GTX 1650 Max-Q, 19 Dec 2026, NVML): the temperature reading is
refreshed every 0.455 s and repeated in between, and the extra delay at a refresh is at most about
0.1 s. Here the sensor gets a 0.45 s refresh, 0 to 0.5 s extra delay and the agreed 0.3 K noise
(D-013), drawn once per refresh. This is a robustness check; the shared Sensor is not changed.

Columns
    over        worst S1-S4 of the 20-seed mean of max(T_d - T_ref) after the event [K]
    jitter      std of f_applied, last 300 s of S2 [MHz]
    error       mean of T_d - T_ref, 1 to 10 s after the S2 burst [K]
    ripple      std of T_d from 30 s after the S2 burst to the end [K]
    settle      time until |T_d - T_ref| stays below 0.05 K after the burst, no noise [s]
Threshold rows have no S2 columns except jitter: the controller keeps oscillating.

Run from this folder:  python sensor_timing.py   ->  results/sensor_timing.csv   (about 1-3 min)
All numbers are SIMULATED.
"""

import csv
import os
from multiprocessing import Pool

import numpy as np

from plant import RHA
from controllers import PIController, ThresholdController, operating_frequency
from run_compare import scenarios, W0, OUT_DIR
from simulation import run_simulation, T_REF
from simulator.sensor import Sensor

SIGMA = 0.3                  # [K], agreed by the team (D-013)
HOLD = 0.45                  # [s], measured refresh period (rounded)
DT = 0.1                     # [s], simulation step
SEEDS = range(400, 420)
CONTROLLERS = [("PI", (0.5, 0.12)), ("PI", (0.25, 0.06)), ("PI", (0.25, 0.12)),
               ("Threshold", (0.5,)), ("Threshold", (0.75,))]
TIMINGS = [(0.0, 0.0)] + [(HOLD, d) for d in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)]   # (refresh, delay) [s]


class SlowSensor(Sensor):
    """A new noisy reading every `hold` s (hold = 0: every step), of T_d as it was `delay` s ago."""
    name = "slow sensor"

    def __init__(self, hold=HOLD, delay=0.0, noise_std=SIGMA):
        self.hold, self.n_delay = hold, int(round(delay / DT))
        super().__init__(noise_std=noise_std)

    def reset(self, seed=0):
        super().reset(seed)
        self.history, self.value = [], None
        self.next_refresh = self.rng.uniform(0, self.hold) if self.hold else 0.0   # random phase

    def read(self, Td, t):
        self.history.append(Td)
        if self.value is None or t >= self.next_refresh - 1e-9:
            old = self.history[max(0, len(self.history) - 1 - self.n_delay)]
            self.value = old + (self.rng.normal(0.0, self.noise_std) if self.noise_std else 0.0)
            while self.hold and self.next_refresh <= t + 1e-9:
                self.next_refresh += self.hold
        return self.value


def make(kind, gains):
    if kind == "Threshold":
        return ThresholdController(h=gains[0])
    return PIController(*gains, operating_frequency(W0, RHA))


def one(job):
    """One run. Returns over [K], jitter [MHz], error [K], ripple [K], settle [s]."""
    kind, gains, (hold, delay), i_sc, seed = job
    sc, t0, _ = scenarios()[i_sc]
    log = run_simulation(make(kind, gains), sc, seed=seed or 0,
                         sensor=SlowSensor(hold, delay, 0.0 if seed is None else SIGMA))
    t, x = log["t"], log["Td"] - T_REF
    x0 = x[t >= t0]
    late = np.nonzero(np.abs(x0) > 0.05)[0]
    return (x0.max(), 1e3 * log["f_applied"][t >= t[-1] - 300.0].std(), x0[10:100].mean(),
            x0[300:].std(), DT * (late[-1] + 1) if late.size else 0.0)


def main():
    jobs = [(k, g, tm, i, s) for k, g in CONTROLLERS for tm in TIMINGS for i in range(4) for s in SEEDS]
    jobs += [(k, g, tm, 1, None) for k, g in CONTROLLERS for tm in TIMINGS]
    with Pool() as pool:
        res = dict(zip(jobs, pool.map(one, jobs, chunksize=16)))

    rows = []
    for k, g in CONTROLLERS:
        for tm in TIMINGS:
            m = np.array([np.mean([res[k, g, tm, i, s] for s in SEEDS], axis=0) for i in range(4)])
            pi = k == "PI"
            settle = round(res[k, g, tm, 1, None][4], 1)
            settle = "never" if settle > 700 else settle        # oscillates to the end of the run
            rows.append({"controller": k, "gains": " / ".join(map(str, g)), "refresh [s]": tm[0],
                         "delay [s]": tm[1], "over [K]": round(m[:, 0].max(), 3),
                         "jitter [MHz]": round(m[1, 1], 1),
                         "error [K]": round(m[1, 2], 3) if pi else "",
                         "ripple [K]": round(m[1, 3], 3) if pi else "",
                         "settle [s]": settle if pi else ""})
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "sensor_timing.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print("  ".join(f"{a}={b}" for a, b in r.items() if b != ""))


if __name__ == "__main__":
    main()
