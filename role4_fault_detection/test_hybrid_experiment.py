"""Exploratory experiment on the original simulator. AI-assisted; not acceptance criteria.

Run from root: python -m pytest -q role4_fault_detection/test_hybrid_experiment.py
Calibration seeds 1000-1099, held-out seeds 3000-3099.
The previous local exploratory study used different evaluation seeds.
"""
from math import inf
from statistics import median
from controllers import PIController
from scenarios import s1_cold_start
from simulator import Sensor, run_simulation
from role3_state_space.modern_control import Observer
from role4_fault_detection.detector import AdaptiveMeanDetector
from role4_fault_detection.hybrid_detector import HybridDetector

CAL = range(1000, 1100)
HOLDOUT = range(3000, 3100)
DT = 0.1

class NoiseStepSensor(Sensor):
    def read(self, Td, t):
        self.noise_std = 0.3 if t < 500 else 1.0
        return super().read(Td, t)

class OffsetObserver(Observer):
    def __init__(self, offset):
        self.offset = offset
        super().__init__()

    def reset(self, Td0, Th0):
        super().reset(Td0 + self.offset, Th0)

def trace(kind, onset, seed, bias=5.0, offset=0, duration=800):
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
        sensor=sensor, observer=OffsetObserver(offset), safe_mode=False, seed=seed
    )["residual"]

def calibrate():
    # Calibrate on healthy traces only; keep a 5% margin over observed maxima.
    h, hf, hs = 0.0, 0.0, 0.0
    for offset in (0, 4, -4, 10, -10):
        for seed in CAL:
            d = HybridDetector(inf, inf, inf)
            for r in trace("healthy", None, seed, offset=offset, duration=800 if offset == 0 else 120):
                d.update(float(r), DT)
                if offset == 0:
                    h = max(h, d.cusum_score)
                hf = max(hf, d.fast_score)
                hs = max(hs, d.slow_score)
    return tuple(1.05 * x for x in (h, hf, hs))

def first(detector, values):
    for k, r in enumerate(values):
        if detector.update(float(r), DT):
            return k * DT
    return None

def summary(alarms, onset):
    early = sum(a is not None and (onset is None or a < onset) for a in alarms)
    delays = [a-onset for a in alarms if a is not None and onset is not None and a >= onset]
    misses = sum(a is None for a in alarms) if onset is not None else 0
    return f"false={early} hits={len(delays)} misses={misses} median={median(delays):.2f} max={max(delays):.2f}" if delays else f"false={early} hits=0 misses={misses} median=NA max=NA"

def test_hybrid_experiment(request):
    reporter = request.config.pluginmanager.get_plugin("terminalreporter")
    emit = reporter.write_line if reporter else print
    limits = calibrate()
    emit(f"HYBRID_CAL cusum={limits[0]:.8f} fast={limits[1]:.8f} slow={limits[2]:.8f}")
    cases = [("healthy", None, 5, 0, 800)]
    cases += [("healthy", None, 5, offset, 120) for offset in (4,-4,10,-10)]
    cases += [("bias", 500, b, 0, 800) for b in (0.5,-0.5,1,-1,5)]
    cases += [("bias", 600, b, 0, 800) for b in (0.5,-0.5)]
    cases += [(k, t, 5, 0, 800) for k,t in (("stuck",500),("mild",500),("severe",600))]
    cases += [(k,t,5,0,120) for k in ("bias","stuck","severe") for t in (1,5,10,19)]
    for kind, onset, bias, offset, duration in cases:
        base, hybrid = [], []
        for seed in HOLDOUT:
            residual = trace(kind,onset,seed,bias,offset,duration)
            a = first(AdaptiveMeanDetector(), residual)
            b = first(HybridDetector(*limits), residual)
            # OR architecture cannot delay an existing alarm on the same trace.
            if a is not None:
                assert b is not None and b <= a
            base.append(a)
            hybrid.append(b)
        emit(f"HYBRID_RESULT {kind} t={onset} bias={bias} offset={offset} base [{summary(base,onset)}] hybrid [{summary(hybrid,onset)}]")

def test_hybrid_reset_and_guard():
    d = HybridDetector(24, 1.6, 1.1)
    for _ in range(5):
        assert not d.update(0.0, DT)
    assert d.ready
    assert not d.update(5.0, DT)
    assert d.update(5.0, DT)
    d.reset()
    assert not d.ready and d.n == 0 and d.cusum_score == 0
