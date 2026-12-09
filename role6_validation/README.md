# Role 6: Hardware Validation & Performance (owner: Sami)

Fair comparison of every controller on identical workloads (ROLES.md, Role 6).
**All numbers here are simulated** (ideal sensor, `params.py` values). No real GPU logs exist,
so the "compare against real GPU logs" item is not done.

## Run
    python -m role6_validation.benchmark      # from the repo root
    pytest role6_validation                   # metric tests

Outputs in `role6_validation/results/`: `benchmark_metrics.csv`, `benchmark_temperature.png`,
`benchmark_frequency.png`.

## Fairness rules
Same plant and `params.py`, same dt = 0.1 s, same scenarios S1–S4 and initial temperatures
(Role 2's `scenarios.py`), same ideal sensor, same metric window, no detector or safe mode.
Each controller is used exactly as its owner configured it (Role 2 gains from `run_compare.py`,
Role 3 `StateFeedbackController` + `Observer` defaults).

## Metrics (`metrics.py`), computed on t ≥ t_start (S1: from 0 s; S2–S4: from the event at 1000 s)
Status: proposed by Sami (Role 6), not yet a team decision.

| Group | Key | Unit | Definition | Why |
|---|---|---|---|---|
| Temperature | `peak_Td_C` | °C | max T_d | the chip is hurt by a high peak, even a short one |
| | `overshoot_K` | K | max(0, max T_d − T_ref) | same, relative to the target |
| | `ss_error_K` | K | mean e over the last 100 s, signed (< 0: hotter than T_ref) | does the loop reach the target? (P vs PI: integral action) |
| | `ripple_K` | K | peak-to-peak T_d over the last 100 s | a mean can hide oscillation (Threshold: mean ≈ 75 °C, ripple ≈ 1.3 K) |
| | `rms_e_K` | K | RMS of e | one number for the whole tracking error |
| | `settling_s` | s | time until \|e\| ≤ 1 K for good (NaN: never) | how fast the loop recovers after a change |
| Power | `energy_J` | J | Σ P·dt | what the result costs in energy |
| | `mean_P_W` | W | mean P | same, independent of run length |
| Performance | `mean_f_GHz` | GHz | mean f_applied | a cooler chip is often just a slower chip |
| | `work_GHz_s` | GHz·s | Σ W·f_applied·dt, throughput proxy | work done; the main trade-off against temperature |
| | `sat_pct` | % | share of steps where f_req is outside [F_MIN, F_MAX] | while saturated the loop is effectively open |
| Actuator | `switches` | – | steps with \|Δf_applied\| > 0.01 GHz | each DVFS change costs time and energy on real hardware |

Assumptions (Role 6): settling band 1 K (Threshold ripple ≈ 1.3 K peak-to-peak, so a 0.5 K
band would never settle); throughput ∝ W·f; 100 s final window.

## Known limitations of these metrics
- The 1 K settling band is a Role 6 choice, not a requirement.
- `work_GHz_s` is a proxy, not measured GPU throughput.
- In S3 the light-load phase cannot reach 75 °C even at F_MAX, so `settling_s` there mostly measures
  the scenario length (≈ 420 s), not controller quality.

## Not yet covered
- Time above T_max: T_max is still TBD in PROJECT_SPEC §7.
- Reliability (detection delay, false alarms): waits for Role 4's detector (PR #14).
- Sensor noise and parameter uncertainty runs (several seeds).
- CI: `pytest.ini` (shared, Emad) does not list `role6_validation` in `testpaths` yet.
