"""Focused small-bias and safe-mode comparison; AI-assisted experiment."""
import os
import pytest
import numpy as np
from statistics import median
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
from simulator import run_simulation
from simulator.plant_link import F_MIN

@pytest.mark.skipif(os.getenv('ROLE4_FULL_EXPERIMENT') != '1', reason='opt-in research sweep')
def test_reconstruction_small_bias(request):
    emit = request.config.pluginmanager.get_plugin("terminalreporter").write_line
    # Healthy calibration only; fixed 60s window, 10% margin, separate holdout.
    observer = OffsetObserver(0)
    maximum = 0.0
    for seed in range(6100, 6130):
        score = ReconstructedBiasScore(observer)
        for r in trace("healthy", None, seed):
            maximum = max(maximum, score.update(float(r), DT))
    threshold = 1.10 * maximum
    emit(f"RECON_CAL threshold={threshold:.6f}")
    for onset, bias in [(None,0), (500,.5),(500,-.5),(600,.5),(600,-.5),(600,1),(600,-1)]:
        baseline, hybrid, candidate = [], [], []
        for seed in range(7100, 7130):
            residual = trace("healthy" if onset is None else "bias", onset, seed, bias=bias)
            baseline.append(first(AdaptiveMeanDetector(), residual))
            hybrid.append(first(HybridDetector(*LIMITS), residual))
            candidate.append(first(ModelAssistedHybrid(threshold, observer), residual))
        emit(f"RECON_RESULT t={onset} bias={bias} base [{summary(baseline,onset)}] hybrid [{summary(hybrid,onset)}] candidate [{summary(candidate,onset)}]")
        # Metrics are observational; do not use test success as proof of reliability.
        assert all(a is None or (b is not None and b <= a) for a,b in zip(hybrid,candidate))

def simulate(kind, seed, factory, safe):
    scenario = s1_cold_start()
    scenario.t_end = 800
    sensor = NoiseStepSensor()
    onset = 600 if kind == "severe" else 500
    if kind == "bias":
        sensor.bias, sensor.bias_start = -5, onset
    elif kind == "stuck":
        sensor.stuck_start = onset
    elif kind in ("mild","severe"):
        r = .7 if kind == "mild" else 2.2
        scenario.rha = lambda t: .5 if t < onset else r
    return run_simulation(PIController(Kp=.5, Ki=.12, f0=1.146),
        scenario, dt=DT, sensor=sensor, observer=OffsetObserver(0),
        detector=factory(), safe_mode=safe, seed=seed)

@pytest.mark.skipif(os.getenv('ROLE4_FULL_EXPERIMENT') != '1', reason='opt-in research sweep')
def test_hybrid_safe_mode(request):
    emit = request.config.pluginmanager.get_plugin("terminalreporter").write_line
    for name, factory in (("base", AdaptiveMeanDetector), ("hybrid", lambda: HybridDetector(*LIMITS))):
        for kind in ("healthy","bias","stuck","mild","severe"):
            delays, peaks_off, peaks_on, end_off, end_on = [],[],[],[],[]
            for seed in range(8100,8110):
                off, on = (simulate(kind,seed,factory,safe) for safe in (False,True))
                a,b = (np.flatnonzero(log["alarm"]) for log in (off,on))
                if kind == "healthy":
                    assert len(a) == len(b) == 0
                    np.testing.assert_allclose(off["Td"],on["Td"])
                    continue
                onset = 600 if kind == "severe" else 500
                assert len(a) and len(b) and a[0] == b[0]
                k = int(a[0])
                assert k*DT >= onset
                np.testing.assert_allclose(off["Td"][:k+1],on["Td"][:k+1])
                np.testing.assert_allclose(on["f_applied"][k:],F_MIN)
                delays.append(k*DT-onset)
                peaks_off.append(float(max(off["Td"][k:])))
                peaks_on.append(float(max(on["Td"][k:])))
                end_off.append(float(off["Td"][-1]))
                end_on.append(float(on["Td"][-1]))
            if delays:
                emit(f"SAFE_HYBRID {name} {kind} hits={len(delays)} delay_median={median(delays):.2f} worst_peak_off={max(peaks_off):.2f} worst_peak_on={max(peaks_on):.2f} end_median_off={median(end_off):.2f} end_median_on={median(end_on):.2f}")
            else:
                emit(f"SAFE_HYBRID {name} healthy false=0/10")
