"""Reproduce the Role 4 PI experiment described in PI_VALIDATION.md."""
from pathlib import Path
from statistics import median
import sys

import numpy as np

# Role 2 uses bare imports of plant and controllers.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "role2_classical_control"))
from controllers import PIController
from scenarios import s1_cold_start
from role3_state_space.modern_control import Observer
from role4_fault_detection.detector import AdaptiveMeanDetector
from simulator import Sensor, run_simulation


class NoiseStepSensor(Sensor):
    def read(self, Td, t):
        self.noise_std = 0.3 if t < 500 else 1.0
        return super().read(Td, t)


def run_case(case, onset, seed):
    scenario = s1_cold_start()
    sensor = NoiseStepSensor()
    if case == "bias":
        sensor.bias, sensor.bias_start = 5.0, onset
    elif case == "stuck":
        sensor.stuck_start = onset
    elif case in ("weak cooling", "severe cooling"):
        resistance = 0.7 if case == "weak cooling" else 2.2
        scenario.rha = lambda t: 0.5 if t < onset else resistance

    log = run_simulation(
        PIController(Kp=0.5, Ki=0.12, f0=1.146), scenario, dt=0.1,
        sensor=sensor, observer=Observer(), detector=AdaptiveMeanDetector(),
        safe_mode=False, seed=seed,
    )
    alarms = np.flatnonzero(log["alarm"])
    if not alarms.size:
        return ("quiet" if onset is None else "miss"), None, None
    first = alarms[0]
    if onset is None or log["t"][first] < onset:
        return "false", None, None
    start = np.searchsorted(log["t"], onset)
    return "hit", log["t"][first] - onset, max(log["Td"][start:first + 1])


def main():
    cases = [("healthy", None), ("bias", 500), ("stuck", 500),
             ("weak cooling", 500), ("weak cooling", 600), ("severe cooling", 600)]
    print("case,onset_s,runs,false_alarm_runs,hits,misses,median_delay_s,max_delay_s,peak_Td_C")
    for case, onset in cases:
        results = [run_case(case, onset, seed) for seed in range(400, 420)]
        outcomes = [status for status, _, _ in results]
        delays = [delay for status, delay, _ in results if status == "hit"]
        peaks = [peak for status, _, peak in results if status == "hit"]
        metrics = (f"{median(delays):.2f},{max(delays):.2f},{max(peaks):.2f}"
                   if delays else ",,")
        print(f"{case},{onset or ''},{len(results)},{outcomes.count('false')},"
              f"{len(delays)},{outcomes.count('miss')},{metrics}", flush=True)


if __name__ == "__main__":
    main()
