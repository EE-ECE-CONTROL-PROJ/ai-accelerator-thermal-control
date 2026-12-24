# Current PI and detector selection review

22 December 2026. Simulated results; AI-assisted code, execution and analysis.

## Decision

The retuned PI works with both frozen detectors on the five historical fault
cases: each detected 100/100 faults, with no early alarms, and neither alarmed
on the 20 corresponding healthy runs. Keep `validate_pi.py` and
`PI_VALIDATION.md` as the reproducible historical experiment. Use
`compare_pi_detectors.py` for current gains imported from Role 2, rather than
silently changing the historical table.

**Neither detector is ready to be selected as final if parameter-uncertainty
robustness is required.** Keep AdaptiveMeanDetector as the existing reference;
keep ModelAssistedHybrid as an experimental candidate, not a new default.
The candidate is substantially better for small bias and observer startup
offsets in this nominal-model comparison, but inherits the mean detector's
parameter-mismatch alarms and has a separately reproduced nominal false alarm.
Do not merge PR #23 as a validated robust detector on the strength of this report.
This is an engineering recommendation, not a recorded team acceptance decision.

## Reproduction and provenance

- Main source: `96c473761febb871571289d4d6cb1f252f9b1d3e` (D-014 retune).
- Candidate source: PR #23, `8bb60f59bf330bd112806e493c190bd19d2959a7`.
  Its two detector modules and four experiment/regression test modules are
  copied unchanged onto current main. Its stale TEAM_STATUS edit is omitted.
- Legacy PI: Kp=0.5, Ki=0.12, f0=1.146. Current PI: Kp=0.25, Ki=0.06,
  f0 from Role 2's operating_frequency(W0, RHA, T_REF). Anti-windup unchanged.
- Thresholds are frozen; no recalibration on any evaluation seeds.
- 28 cases, 20 seeds, 2 PI configurations = 1,120 simulated residual traces.
  Both detectors replay each identical trace, producing 2,240 detector outcomes.
- Historical cases use seeds 400–419. Extended cases use 13000–13019.
- Safety comparisons: 7 cases x 2 detectors x 10 seeds (14000–14009), each with
  safe mode off/on: 140 pairs, or 280 additional simulations.
- Supplemental healthy holdout: 200 current-PI traces, seeds 15000–15199.
  This was added after observing the false alarm below; thresholds stayed fixed.
- dt=0.1 s. Runs last 800 s, except startup cases (120 s). Noise std is 0.3 K,
  increasing to 1 K at 500 s, except `healthy_noise03` (constant 0.3 K).
- A first alarm before fault onset is a false alarm, never a successful hit.
  Fault cases with early alarms are not also counted as misses. Quiet healthy
  cases and misses are distinct. Safety never affects first-alarm metrics.

```sh
python -m role4_fault_detection.compare_pi_detectors --workers 4
python -m role4_fault_detection.compare_pi_detectors --workers 4 --healthy-holdout-only --seeds 200
python -m pytest -q
```

Outputs under `results/pi_detector_review/`: `runs.csv`, `summary.csv`,
`safe_mode.csv`, `manifest.json`, and three `healthy_holdout_*` files.
Manifests record parameters, source revisions, seeds and package versions.
Automated checks verify replay versus integrated first alarms, current PI
configuration, unchanged observer matrices under plant mismatch, restoration of
the test-local plant patch, classification and safe-mode behavior. Passing
software tests does not imply reliability acceptance.

## Effect of the PI retune

AdaptiveMeanDetector, 20 seeds per fault; median / maximum delay in seconds:

| Fault | Legacy PI | Current PI |
| --- | ---: | ---: |
| +5 K sensor bias, t=500 | 0.30 / 0.50 | 0.30 / 0.50 |
| Frozen sensor, t=500 | 1.20 / 17.50 | 1.55 / 10.40 |
| Mild cooling, t=500 | 17.40 / 20.40 | 17.40 / 20.40 |
| Mild cooling, t=600 | 15.80 / 20.10 | 15.80 / 20.10 |
| Severe cooling, t=600 | 9.35 / 10.60 | 9.35 / 10.60 |

Legacy rows reproduce the original published delays and peaks (to its rounding).
The retune reduces the worst frozen-sensor delay here but increases the median;
it is not uniformly faster. These counts do not establish performance outside
the specified scenarios. ModelAssistedHybrid detects all 100 faults too, with
slightly shorter typical cooling delays; see the machine-readable summary.

## Detector comparison with current PI

| Condition | AdaptiveMeanDetector | ModelAssistedHybrid |
| --- | --- | --- |
| Nominal healthy, noise step, 20 runs | 0 false alarms | 0 false alarms |
| Nominal healthy, constant 0.3 K noise, 20 runs | 0 false alarms | 0 false alarms |
| Bias +/-0.5 K at t=500/600, 80 runs | 1 hit, 79 misses | 80 hits, no early alarms |
| Healthy initial observer offsets +/-4 K, 40 runs | 40 false alarms | 0 false alarms |
| Early bias/stuck/severe faults at t=1/10, 120 runs | 120 hits | 120 hits |
| Healthy Rha +5%, 20 runs | 20 false alarms | 20 false alarms |
| Healthy Rha -5%, 20 runs | 20 false alarms | 20 false alarms |
| Healthy Cd +10%, 20 runs | 20 false alarms | 20 false alarms |
| Separate healthy safety seeds, 10 runs | 0 false alarms | 1 false alarm |
| Supplemental nominal healthy holdout, 200 runs | 0 false alarms | 0 false alarms |

For small signed biases the candidate's median delay is 25.70–30.20 s across
the four cases; the largest delay is 42.20 s. Do not compare the baseline's
single successful detection time against these medians without its 79 misses.
Early +5 K bias at t=1: median 18.9 s (baseline) versus 0.1 s (candidate).
Early frozen sensor at t=1: 18.9 s versus 0.6 s. Severe cooling at t=1 is
19.2 s for both: the candidate does not improve every early-fault case.

The uncertainty magnitudes are illustrative stress cases, not approved bounds.
Only the plant is changed; observer A and L remain nominal. All +/-0.5 K fault
runs under these mismatches also alarmed before injection, so no valid fault
detection claim can be made from them. Testing does not cover all combinations
of Rdh, Rha, Cd, Ch, workload, sensor effects or real GPU variability.

### Reproduced nominal false alarm

Healthy seed **14004** alarms at **500.9 s** in ModelAssistedHybrid, with both
legacy and current PI. This follows the scheduled noise increase, not a physical
or sensor-bias fault. The CUSUM score reaches 24.52052 > 24.36832; the mean
and reconstruction channels are below threshold. AdaptiveMeanDetector stays
quiet. This is not a regression caused by the PI retune. The supplemental
200-seed result does not erase this counterexample. No threshold was raised
to conceal it; a revised calibration would need a fresh independent evaluation.

## Safe-mode evidence with current PI

The paired runs verify identical states through first alarm and F_MIN=0.5 GHz
thereafter when protection is enabled. On 10 frozen-sensor pairs for either
detector, the worst post-alarm peak falls from 100.46 C to 75.65 C. For severe
cooling, the baseline's 10 valid pairs fall from 78.26 C to 75.56 C; the
candidate has only 9 valid pairs (one early false alarm) and their maxima are
78.26 C and 75.54 C. Report valid detections separately from early alarms.

The candidate detects 9/10 of each small-bias safety set after injection;
the remaining run is an early false alarm, not a miss. The baseline misses
all 10 of each sign. For healthy seed 14004 the candidate unnecessarily enters
safe mode. An alarm's thermal benefit does not justify a false alarm.
Finite-horizon temperature reduction is not a safety proof; T_max and the
response when minimum frequency is insufficient remain team decisions.

## Next engineering gate

1. Define allowed plant-parameter uncertainty with Role 1 and the minimum fault
   magnitude to distinguish from it; these ranges are not specified yet.
2. Design/calibrate against that healthy variability and the noise transition,
   then evaluate on disjoint seeds and parameter combinations.
3. Agree false-alarm and delay limits before accepting a detector. Prefer the
   model-assisted candidate for further development because of its nominal
   small-bias and startup gains; neither existing detector passes the required
   uncertainty behavior demonstrated here.

Student review: explain the residual, mean/CUSUM/reconstruction channels,
the PI retune, the distinction between healthy mismatch and injected faults,
and why a green test suite is not proof of zero false alarms.
