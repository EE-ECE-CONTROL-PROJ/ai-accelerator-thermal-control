# Role 6: Hardware Validation & Performance (owner: Sami)

Fair comparison of every controller on identical workloads (ROLES.md, Role 6).
**All numbers here are simulated** (ideal sensor, `params.py` values). No real GPU logs exist,
so the "compare against real GPU logs" item is not done.

**Report:** [REPORT.md](REPORT.md) (validation report: setup, metrics, results, conclusions, limitations).

## Run
    python -m role6_validation.benchmark      # from the repo root
    pytest role6_validation                   # metric tests

Outputs in `role6_validation/results/`: `benchmark_metrics.csv`, `benchmark_temperature.png`,
`benchmark_frequency.png`.

Robustness to sensor noise:

    python -m role6_validation.robustness     # ~1 min; robustness_noise.csv + robustness_noise_S4.png

Same rules as below, but the die sensor adds Gaussian noise with std 0, 0.1, 0.3, 0.5 K
(0.3 K is the agreed level, D-013; 0, 0.1 and 0.5 K are a Role 6 sweep, ASSUMPTION), 5 seeds per level, same seeds for every controller.
Table: mean and sample std (ddof = 1) over seeds; settling times as the median over the seeds that
settled, plus `*_settled` = how many of the 5 did.
Extra row `PI+LPF` (tested extension by Role 6, not the team baseline): Role 2's PI unchanged, behind a first-order
filter on T_meas with tau = 2 s (ASSUMPTION). With noise, `switches` saturates near one per step for
P/PI, so read `f_travel_GHz` for actuator activity.
Temperature metrics always score the true T_d (e = T_ref − T_d), never the noisy T_meas.

Reliability (fault detection) with every controller:

    python -m role6_validation.reliability    # ~3 min; reliability.csv

Rawi's (Role 4) experiment from `role4_fault_detection/PI_VALIDATION.md`, unchanged (his fault cases,
onsets, noisy sensor, seeds 400–419, `Observer` + `AdaptiveMeanDetector`, safe mode off), run for all
five setups instead of PI only. With Rawi's gains (0.5 / 0.12) the PI row reproduces his table exactly
(pinned in `test_reliability.py`); with the D-014 gains it differs (frozen sensor 1.55 / 10.4 s). Metrics: false-alarm runs,
hits, misses, median and max detection delay [s], `delays_over_5s` (how many seeds were slow, Role 6
choice), peak true T_d from onset through the alarm [°C]. The peak mostly reflects each controller's ripple
under noise (healthy runs reach almost the same peaks), not what the fault adds.

## Fairness rules
Same plant and `params.py`, same dt = 0.1 s, same scenarios S1–S4 and initial temperatures
(Role 2's `scenarios.py`), same ideal sensor, same metric window, no detector or safe mode.
Each controller is used exactly as its owner configured it (Role 2 gains from `run_compare.py`,
Role 3 `StateFeedbackController` + `Observer` defaults).

Not identical between controllers (owners' setup choices, kept as they are):
P and PI use the feed-forward f0 for W = 0.8, StateFB assumes W = 1.0. All four scenarios end at
W = 1.0 (S2 after the burst), so the final 100 s window is at W = 1.0 everywhere, and part of P's offset (−0.24 K, −0.49 K in S4) comes from that choice, not only
from the lack of integral action.

## Metrics (`metrics.py`), computed on t ≥ t_start (S1: from 0 s; S2–S4: from the event at 1000 s)
Status: proposed by Sami (Role 6), not yet a team decision.

| Group | Key | Unit | Definition | Why |
|---|---|---|---|---|
| Temperature | `peak_Td_C` | °C | max T_d | the chip is hurt by a high peak, even a short one |
| | `overshoot_K` | K | max(0, max T_d − T_ref) | same, relative to the target |
| | `ss_error_K` | K | mean e over the last 100 s, signed (< 0: hotter than T_ref) | does the loop reach the target? (P vs PI: integral action) |
| | `ripple_K` | K | peak-to-peak T_d over the last 100 s | a mean can hide oscillation (Threshold: mean ≈ 75 °C, ripple ≈ 1.3 K) |
| | `rms_e_K` | K | RMS of e | one number for the whole tracking error |
| | `settling_s` | s | time until \|e\| ≤ 1 K for good, held ≥ 100 s (NaN: never) | how fast the loop recovers after a change |
| | `settling_tight_s` | s | same with a 0.5 K band | catches steady offsets the 1 K band accepts (StateFB in S4) |
| Power | `energy_J` | J | Σ P·dt | what the result costs in energy |
| | `mean_P_W` | W | mean P | same, independent of run length |
| Performance | `mean_f_GHz` | GHz | mean f_applied | a cooler chip is often just a slower chip |
| | `work_GHz_s` | GHz·s | Σ W·f_applied·dt, throughput proxy | work done; the main trade-off against temperature |
| | `J_per_GHz_s` | J/(GHz·s) | energy_J / work_GHz_s | low energy alone can just mean little work was done |
| | `sat_pct` | % | share of steps where f_req is outside [F_MIN, F_MAX] | while saturated the loop is effectively open |
| Actuator | `switches` | – | steps with \|Δf_applied\| > 0.01 GHz | each DVFS change costs time and energy on real hardware |
| | `f_travel_GHz` | GHz | Σ \|Δf_applied\| | total actuator movement, also counts smooth changes that `switches` misses |

Assumptions (Role 6): settling band 1 K (Threshold ripple ≈ 1.3 K peak-to-peak, so it shows NaN
for the 0.5 K band, `settling_tight_s`); throughput ∝ W·f; 100 s final window.

## Known limitations of these metrics
- The 1 K and 0.5 K settling bands are Role 6 choices, not requirements. P in S4 sits at −0.49 K,
  just inside the 0.5 K band.
- In S1 and S3, `rms_e_K` is dominated by the cold-start or light-load phase, which no controller can
  change; all four land within 1 % of each other there.
- `work_GHz_s` is a proxy, not measured GPU throughput.
- In S3 the light-load phase cannot reach 75 °C even at F_MAX, so `settling_s` there mostly measures
  the scenario length (≈ 420 s), not controller quality.

## Not yet covered
- Time above T_max: T_max is still TBD in PROJECT_SPEC §7.
- Parameter uncertainty runs (e.g. R_ha, C_d off-nominal). Sensor noise: see robustness.py.
- CI: `pytest.ini` (shared, Emad) does not list `role6_validation` in `testpaths` yet.
