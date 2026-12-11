"""Independent validation of the model-assisted candidate (AI-assisted).

Calibration: 100 nominal healthy seeds, disjoint 200-seed holdout.
Stress cases are illustrative assumptions, not approved plant tolerances.
No shared production files are changed. Only test-local plant perturbations.
"""
from statistics import median
from importlib import import_module
import os
import pytest
import numpy as np
from scipy.signal import ss2tf, lfilter
from role4_fault_detection.test_hybrid_experiment import (
    trace, first, summary, NoiseStepSensor, OffsetObserver, DT,
)
from role4_fault_detection.model_assisted_detector import (
    ReconstructedBiasScore, ModelAssistedHybrid, LIMITS,
)
from role4_fault_detection.hybrid_detector import HybridDetector
from role4_fault_detection.detector import AdaptiveMeanDetector
from controllers import PIController
from scenarios import s1_cold_start
from simulator import Sensor, run_simulation
from simulator.plant_link import F_MIN
from params import CD, CH, RDH, TA

CAL = range(9200, 9300)
HOLDOUT = range(10200, 10400)
OLD_THRESHOLD = .210253
N = 600

class StrongNoiseSensor(NoiseStepSensor):
    def read(self, Td, t):
        self.noise_std = .3 if t < 500 else 1.3
        return Sensor.read(self, Td, t)

def simulate(kind, seed, bias=0., onset=600., profile="nominal",
             factory=None, safe=False):
    scenario = s1_cold_start()
    scenario.t_end = 800.
    sensor = StrongNoiseSensor() if profile == "noise_1.3" else NoiseStepSensor()
    if profile == "rha_plus5":
        scenario.rha = lambda t: .525
    elif profile == "rha_minus5":
        scenario.rha = lambda t: .475
    elif profile == "workload":
        scenario.workload = lambda t: .7 if 350 <= t < 550 else 1.
    if kind == "bias":
        sensor.bias, sensor.bias_start = bias, onset
    elif kind == "stuck":
        sensor.stuck_start = onset
    elif kind in ("mild", "severe"):
        r = .7 if kind == "mild" else 2.2
        scenario.rha = lambda t: .5 if t < onset else r
    observer = OffsetObserver(4 if profile == "offset4" else 0)
    return run_simulation(PIController(Kp=.5, Ki=.12, f0=1.146), scenario,
        dt=DT, sensor=sensor, observer=observer,
        detector=None if factory is None else factory(observer),
        safe_mode=safe, seed=seed)

def score_series(residual):
    """Batch equivalent of the online reconstruction; verified below."""
    r = np.asarray(residual, dtype=float)
    scores = np.zeros(len(r))
    if not len(r) or abs(r[0]) > 2. or len(r) < 2*N:
        return scores
    obs = OffsetObserver(0)
    A = np.eye(2) + DT * np.asarray(obs.A)
    B = DT * np.asarray(obs.L).reshape(2, 1)
    C = np.asarray(obs.C).reshape(1, 2)
    b, a = ss2tf(A, B, C, np.ones((1, 1)))
    reconstructed = lfilter(b[0], a, r)
    total = np.r_[0., np.cumsum(reconstructed)]
    scores[2*N-1:] = np.abs(total[2*N:] - 2*total[N:-N] + total[:-2*N])/N
    return scores

def test_batch_equivalence():
    # Validate optimized offline calculation against actual streaming implementation.
    rng = np.random.default_rng(47)
    residual = rng.normal(0, .3, 8000)
    d = ReconstructedBiasScore()
    online = [d.update(float(r), DT) for r in residual]
    np.testing.assert_allclose(score_series(residual), online, atol=1e-7, rtol=1e-6)
    residual[0] = 4.
    assert not np.any(score_series(residual))

def first_crossing(scores, threshold):
    hits = np.flatnonzero(scores > threshold)
    return float(hits[0]*DT) if len(hits) else None

def combine(a, b):
    return min(a,b) if a is not None and b is not None else (a if b is None else b)

def calibrate_threshold():
    maximum = max(float(np.max(score_series(trace("healthy",None,seed)))) for seed in CAL)
    return max(OLD_THRESHOLD, 1.10*maximum), maximum

def report(emit, tag, onset, traces, threshold):
    original, hybrid, prior, revised = [], [], [], []
    for residual in traces:
        original.append(first(AdaptiveMeanDetector(), residual))
        h = first(HybridDetector(*LIMITS), residual)
        s = score_series(residual)
        hybrid.append(h)
        prior.append(combine(h,first_crossing(s,OLD_THRESHOLD)))
        revised.append(combine(h,first_crossing(s,threshold)))
    emit(f"FINAL_RESULT {tag} n={len(revised)} baseline [{summary(original,onset)}] hybrid [{summary(hybrid,onset)}] prior [{summary(prior,onset)}] revised [{summary(revised,onset)}]")
    assert all(b is None or (a is not None and a <= b) for a,b in zip(prior,revised))

def check_safe_mode(emit, threshold):
    factory = lambda obs: ModelAssistedHybrid(threshold, obs)
    for kind,bias,onset in [("healthy",0.,600.),("bias",.5,600.),("bias",-.5,600.),
                             ("bias",-5.,500.),("stuck",0.,500.),
                             ("mild",0.,500.),("severe",0.,600.)]:
        alarms, peaks_off, peaks_on, ends_on = [],[],[],[]
        for seed in range(12000,12010):
            off,on = (simulate(kind,seed,bias,onset,factory=factory,safe=safe)
                      for safe in (False,True))
            a,b = (np.flatnonzero(log["alarm"]) for log in (off,on))
            assert bool(len(a)) == bool(len(b))
            if not len(a):
                alarms.append(None)
                np.testing.assert_allclose(off["Td"],on["Td"])
                continue
            k = int(a[0])
            assert k == b[0]
            np.testing.assert_allclose(off["Td"][:k+1],on["Td"][:k+1])
            np.testing.assert_allclose(on["f_applied"][k:],F_MIN)
            alarms.append(k*DT)
            peaks_off.append(float(max(off["Td"][k:])))
            peaks_on.append(float(max(on["Td"][k:])))
            ends_on.append(float(on["Td"][-1]))
        stats = summary(alarms,None if kind=="healthy" else onset)
        thermal = (f"worst_peak_off={max(peaks_off):.2f} worst_peak_on={max(peaks_on):.2f} end_median_on={median(ends_on):.2f}" if peaks_on else "no_alarm")
        emit(f"FINAL_SAFE {kind} bias={bias} {stats} {thermal}")

@pytest.mark.skipif(os.getenv('ROLE4_FULL_EXPERIMENT') != '1', reason='opt-in research sweep')
def test_final_validation(request, monkeypatch):
    emit = request.config.pluginmanager.get_plugin("terminalreporter").write_line
    threshold, maximum = calibrate_threshold()
    emit(f"FINAL_CAL n=100 old={OLD_THRESHOLD:.8f} max={maximum:.8f} revised={threshold:.8f}")
    for onset,bias in [(None,0.),(600,.5),(600,-.5)]:
        kind = "healthy" if onset is None else "bias"
        report(emit,f"nominal t={onset} bias={bias}",onset,
               (trace(kind,onset,seed,bias=bias) for seed in HOLDOUT),threshold)
    # Additional conditions on separate seeds; no recalibration on results.
    for profile in ("rha_plus5","rha_minus5","workload","noise_1.3","offset4","cd_plus10"):
        with monkeypatch.context() as patch:
            if profile == "cd_plus10":
                def perturbed_step(Td,Th,power,dt,rha=None):
                    rha = .5 if rha is None else rha
                    flow = (Td-Th)/RDH
                    return (Td+dt*(power-flow)/(1.1*CD),
                            Th+dt*(flow-(Th-TA)/rha)/CH)
                patch.setattr(import_module("simulator.loop"),"thermal_step",perturbed_step)
            for onset,bias in [(None,0.),(600,.5),(600,-.5)]:
                kind = "healthy" if onset is None else "bias"
                report(emit,f"{profile} t={onset} bias={bias}",onset,
                    (simulate(kind,seed,bias,600.,profile)["residual"]
                     for seed in range(11000,11020)),threshold)
    check_safe_mode(emit,threshold)
    # False alarm / miss counts are reported, not acceptance assertions.
    # A green test verifies implementation invariants, not readiness to merge.
