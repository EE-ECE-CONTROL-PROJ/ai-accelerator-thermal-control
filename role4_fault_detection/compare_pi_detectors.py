"""Compare frozen detectors with historical and current PI; no threshold tuning.

Run: python -m role4_fault_detection.compare_pi_detectors --workers 4
All results are simulated. Parameter stresses are illustrative, not tolerances.
Candidate modules are copied unchanged from PR #23 at 8bb60f59.
"""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from importlib import import_module, metadata
import json
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

# Reuse the historical runner's import setup and sensor, not its fixed PI gains.
from role4_fault_detection.validate_pi import NoiseStepSensor
from role2_classical_control.controllers import PIController, operating_frequency
from role2_classical_control.run_compare import KP_PI, KI, W0
from role2_classical_control.scenarios import s1_cold_start
from role3_state_space.modern_control import Observer
from role4_fault_detection.detector import AdaptiveMeanDetector
from role4_fault_detection.model_assisted_detector import ModelAssistedHybrid
from simulator import Sensor, run_simulation
from params import CD, CH, RDH, RHA, TA, DT, F_MIN, T_REF

BASE_SHA = "96c473761febb871571289d4d6cb1f252f9b1d3e"
CANDIDATE_SHA = "8bb60f59bf330bd112806e493c190bd19d2959a7"
DETECTORS = ("adaptive_mean", "model_assisted_hybrid")


@dataclass(frozen=True)
class Case:
    name: str
    kind: str = "healthy"
    onset: float | None = None
    bias: float = 0.0
    profile: str = "nominal"
    noise: str = "step"
    offset: float = 0.0
    duration: float = 800.0
    seed_start: int = 13000


class OffsetObserver(Observer):
    def __init__(self, offset=0.0):
        self.offset = offset
        super().__init__()

    def reset(self, Td0, Th0):
        super().reset(Td0 + self.offset, Th0)


def pi_config(version):
    if version == "legacy":
        return dict(Kp=0.5, Ki=0.12, f0=1.146)
    if version == "current":
        return dict(Kp=KP_PI, Ki=KI,
                    f0=operating_frequency(W0, RHA, T_REF))
    raise ValueError(f"Unknown PI version: {version}")


def detector_factory(name, observer):
    if name == "adaptive_mean":
        return AdaptiveMeanDetector()
    if name == "model_assisted_hybrid":
        return ModelAssistedHybrid(observer=observer)
    raise ValueError(name)


def cases():
    out = [Case("healthy", seed_start=400),
           Case("bias_5_500", "bias", 500, 5, seed_start=400),
           Case("stuck_500", "stuck", 500, seed_start=400),
           Case("weak_500", "weak", 500, seed_start=400),
           Case("weak_600", "weak", 600, seed_start=400),
           Case("severe_600", "severe", 600, seed_start=400),
           Case("healthy_noise03", noise="constant")]
    for onset in (500, 600):
        for bias in (-0.5, 0.5):
            out.append(Case(f"bias_{bias}_{onset}", "bias", onset, bias))
    for offset in (-4, 4):
        out.append(Case(f"startup_offset_{offset}", offset=offset, duration=120))
    for onset in (1, 10):
        for kind in ("bias", "stuck", "severe"):
            out.append(Case(f"early_{kind}_{onset}", kind, onset, 5, duration=120))
    # Same stress magnitudes as PR #23; no claim that these are accepted bounds.
    for profile in ("rha_plus5", "rha_minus5", "cd_plus10"):
        out.append(Case(f"healthy_{profile}", profile=profile))
        for bias in (-0.5, 0.5):
            out.append(Case(f"bias_{bias}_{profile}", "bias", 600, bias,
                            profile=profile))
    return out


def simulate(case, seed, version, detector_name=None, safe=False):
    scenario = s1_cold_start()
    scenario.t_end = case.duration
    sensor = NoiseStepSensor() if case.noise == "step" else Sensor(noise_std=0.3)
    initial_rha = {"nominal": RHA, "rha_plus5": RHA * 1.05,
                   "rha_minus5": RHA * 0.95, "cd_plus10": RHA}[case.profile]
    scenario.rha = lambda t: initial_rha
    if case.kind == "bias":
        sensor.bias, sensor.bias_start = case.bias, case.onset
    elif case.kind == "stuck":
        sensor.stuck_start = case.onset
    elif case.kind in ("weak", "severe"):
        after = 0.7 if case.kind == "weak" else 2.2
        scenario.rha = lambda t: initial_rha if t < case.onset else after
    elif case.kind != "healthy":
        raise ValueError(case.kind)

    observer = OffsetObserver(case.offset)
    detector = None if detector_name is None else detector_factory(detector_name, observer)
    # Perturb only the simulated plant. Observer matrices stay nominal.
    loop = import_module("simulator.loop")
    step = loop.thermal_step
    if case.profile == "cd_plus10":
        def step(Td, Th, power, dt, rha=None):
            resistance = RHA if rha is None else rha
            flow = (Td - Th) / RDH
            return (Td + dt * (power - flow) / (1.1 * CD),
                    Th + dt * (flow - (Th - TA) / resistance) / CH)
    with patch.object(loop, "thermal_step", step):
        log = run_simulation(PIController(**pi_config(version)), scenario,
                             dt=DT, sensor=sensor, observer=observer,
                             detector=detector, safe_mode=safe, seed=seed)
    return log, observer


def first_alarm(detector, residual):
    detector.reset()
    for k, value in enumerate(residual):
        if detector.update(float(value), DT):
            return k
    return None


def classify(case, log, k):
    if k is None:
        return dict(outcome="quiet" if case.onset is None else "miss",
                    first_alarm_s=None, delay_s=None, peak_to_alarm_C=None)
    t = float(log["t"][k])
    if case.onset is None or t < case.onset:
        return dict(outcome="false", first_alarm_s=t, delay_s=None, peak_to_alarm_C=None)
    start = np.searchsorted(log["t"], case.onset)
    return dict(outcome="hit", first_alarm_s=t, delay_s=t - case.onset,
                peak_to_alarm_C=float(np.max(log["Td"][start:k + 1])))


def evaluate(task):
    case, seed, version = task
    log, observer = simulate(case, seed, version)
    # Safe mode OFF: both detectors see exactly the same residual trace.
    return [dict(case=case.name, profile=case.profile, onset_s=case.onset,
                 noise=case.noise, seed=seed, pi=version, detector=name,
                 **classify(case, log, first_alarm(detector_factory(name, observer),
                                                  log["residual"])))
            for name in DETECTORS]


def summarize(rows):
    groups = {}
    for row in rows:
        groups.setdefault((row["case"], row["pi"], row["detector"]), []).append(row)
    out = []
    for (case, pi, detector), group in groups.items():
        hits = [r for r in group if r["outcome"] == "hit"]
        delays = [r["delay_s"] for r in hits]
        out.append(dict(case=case, pi=pi, detector=detector, runs=len(group),
                        false_alarms=sum(r["outcome"] == "false" for r in group),
                        hits=len(hits), misses=sum(r["outcome"] == "miss" for r in group),
                        quiet=sum(r["outcome"] == "quiet" for r in group),
                        median_delay_s=round(median(delays), 3) if delays else None,
                        max_delay_s=round(max(delays), 3) if delays else None,
                        peak_to_alarm_C=round(max(r["peak_to_alarm_C"] for r in hits), 3)
                        if hits else None))
    return out


def safety_pair(task):
    case, seed, name = task
    off, _ = simulate(case, seed, "current", name, False)
    on, _ = simulate(case, seed, "current", name, True)
    indices = [np.flatnonzero(log["alarm"]) for log in (off, on)]
    k, j = [int(a[0]) if len(a) else None for a in indices]
    assert k == j, "Safe mode must not affect first detection"
    if k is None:
        np.testing.assert_array_equal(off["Td"], on["Td"])
    else:
        np.testing.assert_array_equal(off["Td"][:k + 1], on["Td"][:k + 1])
        assert np.all(on["f_applied"][k:] == F_MIN)
    return dict(case=case.name, seed=seed, detector=name,
                **classify(case, off, k),
                peak_after_off_C=float(max(off["Td"][k:])) if k is not None else None,
                peak_after_on_C=float(max(on["Td"][k:])) if k is not None else None)


def write_csv(path, rows):
    with path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--seeds", type=int, default=20)
    parser.add_argument("--healthy-holdout-only", action="store_true",
                        help="Independent current-PI healthy seeds starting at 15000")
    parser.add_argument("--out", type=Path,
                        default=Path(__file__).parent / "results" / "pi_detector_review")
    args = parser.parse_args()
    if args.seeds < 1 or args.workers < 1:
        parser.error("seeds and workers must be positive")
    args.out.mkdir(parents=True, exist_ok=True)
    if args.healthy_holdout_only:
        case = Case("healthy_holdout", seed_start=15000)
        tasks = [(case, seed, "current") for seed in range(15000, 15000 + args.seeds)]
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            rows = [row for result in pool.map(evaluate, tasks) for row in result]
        write_csv(args.out / "healthy_holdout_runs.csv", rows)
        write_csv(args.out / "healthy_holdout_summary.csv", summarize(rows))
        info = dict(base_sha=BASE_SHA, candidate_sha=CANDIDATE_SHA,
                    pi=pi_config("current"), case=asdict(case), runs=args.seeds,
                    thresholds="frozen; supplemental validation after seed 14004 alarm",
                    packages={p: metadata.version(p) for p in ("numpy", "scipy")})
        (args.out / "healthy_holdout_manifest.json").write_text(json.dumps(info, indent=2) + "\n")
        print(summarize(rows), flush=True)
        return
    tasks = [(c, seed, pi) for c in cases() for pi in ("legacy", "current")
             for seed in range(c.seed_start, c.seed_start + args.seeds)]
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, result in enumerate(pool.map(evaluate, tasks)):
            rows.extend(result)
            if (i + 1) % (2 * args.seeds) == 0:
                print(f"Completed {i + 1}/{len(tasks)} traces: {result[0]['case']}", flush=True)
        safety_cases = [c for c in cases() if c.name in
                        ("healthy", "bias_5_500", "stuck_500", "weak_500",
                         "severe_600", "bias_0.5_600", "bias_-0.5_600")]
        safety = list(pool.map(safety_pair,
                      [(c, seed, name) for c in safety_cases for name in DETECTORS
                       for seed in range(14000, 14000 + min(10, args.seeds))]))
    write_csv(args.out / "runs.csv", rows)
    write_csv(args.out / "summary.csv", summarize(rows))
    write_csv(args.out / "safe_mode.csv", safety)
    manifest = dict(base_sha=BASE_SHA, candidate_sha=CANDIDATE_SHA,
                    pi={v: pi_config(v) for v in ("legacy", "current")},
                    seeds_per_case=args.seeds, cases=[asdict(c) for c in cases()],
                    dt=DT, thresholds="unchanged; no calibration on evaluation seeds",
                    parameter_stresses="illustrative, not approved tolerance bounds",
                    packages={p: metadata.version(p) for p in ("numpy", "scipy")})
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Saved {len(rows)} detector outcomes and {len(safety)} safety pairs to {args.out}")


if __name__ == "__main__":
    main()
