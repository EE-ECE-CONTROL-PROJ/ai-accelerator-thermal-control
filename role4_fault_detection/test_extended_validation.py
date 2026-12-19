"""Role 4 exploratory comparison, using the actual simulator. AI-assisted draft.
Run: python -m pytest -q role4_fault_detection/test_extended_validation.py
Results are written to the pytest terminal; no acceptance limits are assumed.
"""
from statistics import median
import numpy as np
from controllers import PIController
from scenarios import s1_cold_start
from role3_state_space.modern_control import Observer
from role4_fault_detection.detector import (
    Detector, UpDownDetector, WeightedDetector,
    AdaptiveWeightedDetector, AdaptiveMeanDetector,
)
from simulator import Sensor, run_simulation
from params import F_MIN

DT = 0.1
SEEDS = range(600, 620)

class NoiseStepSensor(Sensor):
    def read(self, Td, t):
        self.noise_std = 0.3 if t < 500 else 1.0
        return super().read(Td, t)

def factories():
    return {
        "Original": lambda: Detector(2.0, 3),
        "UpDown": lambda: UpDownDetector(2.0, 3),
        "Weighted": WeightedDetector,
        "AdaptiveWeighted": AdaptiveWeightedDetector,
        "AdaptiveMean": AdaptiveMeanDetector,
    }

def simulate(kind, onset, seed, bias=5.0, safe=False, detector=None, duration=800):
    scenario = s1_cold_start()
    scenario.t_end = duration
    sensor = NoiseStepSensor()
    if kind == "bias":
        sensor.bias, sensor.bias_start = bias, onset
    elif kind == "stuck":
        sensor.stuck_start = onset
    elif kind in ("mild", "severe"):
        resistance = 0.7 if kind == "mild" else 2.2
        scenario.rha = lambda t: 0.5 if t < onset else resistance
    return run_simulation(
        PIController(Kp=0.5, Ki=0.12, f0=1.146), scenario, dt=DT,
        sensor=sensor, observer=Observer(), detector=detector,
        safe_mode=safe, seed=seed,
    )

def first_alarm(detector, residual):
    detector.reset()
    for k, r in enumerate(residual):
        if detector.update(float(r), DT):
            return k * DT
    return None

def summarize(alarms, onset):
    false = sum(a is not None and (onset is None or a < onset) for a in alarms)
    delays = [a-onset for a in alarms if a is not None and onset is not None and a >= onset]
    misses = sum(a is None for a in alarms) if onset is not None else 0
    return f"false={false} hits={len(delays)} misses={misses} median={median(delays):.2f} max={max(delays):.2f}" if delays else f"false={false} hits=0 misses={misses} median=NA max=NA"

def test_extended_validation(request):
    # Same residual trace for all algorithms: safe mode is disabled,
    # so alarms have no effect on controller or plant.
    report = request.config.pluginmanager.get_plugin("terminalreporter")
    def emit(line):
        if report is not None:
            report.write_line(line)
        else:
            print(line)
    cases = [
        ("healthy", None), ("bias", 500), ("stuck", 500),
        ("mild", 500), ("mild", 600), ("severe", 600),
    ]
    for kind, onset in cases:
        traces = [simulate(kind, onset, seed)["residual"] for seed in SEEDS]
        for name, factory in factories().items():
            alarms = [first_alarm(factory(), trace) for trace in traces]
            emit(f"ROLE4_COMPARE {kind} {onset} {name} {summarize(alarms, onset)}")
    # Early faults: reduced duration still leaves over 80 s after injection.
    for kind in ("bias", "stuck", "severe"):
        for onset in (1, 5, 10, 19):
            alarms = [first_alarm(AdaptiveMeanDetector(), simulate(kind, onset, seed, duration=120)["residual"]) for seed in SEEDS]
            emit(f"ROLE4_EARLY {kind} {onset} {summarize(alarms, onset)}")
    for bias in (0.5, -0.5, 1.0, -1.0):
        alarms = [first_alarm(AdaptiveMeanDetector(), simulate("bias", 500, seed, bias=bias)["residual"]) for seed in SEEDS]
        emit(f"ROLE4_SMALL bias={bias} {summarize(alarms, 500)}")
    # Pair safe-mode and no-safe-mode simulations using the same seed.
    for kind, onset, bias in (("bias",500,-5), ("stuck",500,5), ("mild",500,5), ("severe",600,5)):
        peaks_off, peaks_on, ends_off, ends_on = [], [], [], []
        hit_count = 0
        for seed in SEEDS:
            off = simulate(kind, onset, seed, bias=bias, detector=AdaptiveMeanDetector())
            on = simulate(kind, onset, seed, bias=bias, safe=True, detector=AdaptiveMeanDetector())
            a = np.flatnonzero(on["alarm"])
            b = np.flatnonzero(off["alarm"])
            assert np.array_equal(a[:1], b[:1])
            if not len(a) or on["t"][a[0]] < onset:
                continue
            k = a[0]
            assert np.all(on["f_applied"][k:] == F_MIN)
            assert np.allclose(on["Td"][:k+1], off["Td"][:k+1])
            hit_count += 1
            peaks_off.append(float(np.max(off["Td"][k:])))
            peaks_on.append(float(np.max(on["Td"][k:])))
            ends_off.append(float(off["Td"][-1]))
            ends_on.append(float(on["Td"][-1]))
        if hit_count:
            emit(f"ROLE4_SAFE {kind} bias={bias} hits={hit_count} peak_off={max(peaks_off):.2f} peak_on={max(peaks_on):.2f} end_median_off={median(ends_off):.2f} end_median_on={median(ends_on):.2f}")
        else:
            emit(f"ROLE4_SAFE {kind} hits=0")
