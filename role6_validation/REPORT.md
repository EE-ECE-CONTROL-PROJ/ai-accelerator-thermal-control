# Role 6 validation report

12 Dec 2026 · Sami (Role 6)

## Goal and scope

Role 6 compares every controller in the project under identical conditions on four axes: temperature (°C, K), power and energy (W, J), performance (GHz, throughput proxy) and reliability (fault response). This is the Role 6 deliverable in docs/ROLES.md: benchmark plots and a validation report.

Every number here is **simulated** on the team's 2-node RC plant (`params.py`). No real GPU logs exist, so the "compare against real GPU logs" item is not done. Labels used below: *official requirement*, *team decision*, *Role 6 assumption*, *simulated*.

## Setup and fairness rules

All controllers run on the same plant, the same `params.py`, dt = 0.1 s, the same scenarios and initial temperatures, the same sensor and the same metric window. Each controller is used exactly as its owner configured it.

| Scenario | What happens | Metric window |
| --- | --- | --- |
| S1 | Cold start at 25 °C, full load W = 1 | whole run |
| S2 | W = 0.8, burst to 1.0 at t = 1000 s | t ≥ 1000 s |
| S3 | W = 1.0 → 0.3 at 1000 s → 1.0 at 1400 s | t ≥ 1000 s |
| S4 | W = 1, cooling fault R\_ha 0.5 → 0.7 K/W at 1000 s | t ≥ 1000 s |

Scenario numbers are Wasem's placeholders (`scenarios.py`), not yet a team decision. T\_ref = 75 °C is a team assumption.

| Setup | Owner | Configuration |
| --- | --- | --- |
| Threshold | Role 2 (Wasem) | band h = 0.5 K, F\_MIN / F\_MAX (D-012) |
| P | Role 2 | Kp = 0.5 GHz/K, f0 = 1.146 GHz |
| PI | Role 2 | Kp = 0.5, Ki = 0.12 GHz/(K·s), f0, anti-windup (D-011) |
| StateFB | Role 3 (Ewan) | observer-based state feedback, own Observer, no integral action |
| PI+LPF | Role 6 what-if | Role 2's PI behind a first-order filter on T\_meas, tau = 2 s (Role 6 assumption) |

Where the setups differ: P and PI use f0 tuned for W = 0.8, StateFB assumes W = 1.0. All four scenarios end at W = 1.0, so part of P's steady offset comes from that choice, not only from the missing integral.

## Metrics

Temperature metrics score the true die temperature (e = T\_ref − T\_d), never the sensor reading, so sensor noise is not counted as temperature error. Metric choices are Sami's (Role 6), not yet a team decision.

| Group | Metric | Unit | Definition | Why |
| --- | --- | --- | --- | --- |
| Temperature | peak\_Td\_C | °C | max T\_d | the chip is hurt by a high peak, even a short one |
|  | ss\_error\_K | K | mean e over the last 100 s, signed (< 0: too hot) | does the loop reach the target |
|  | ripple\_K | K | peak-to-peak T\_d over the last 100 s | a mean can hide oscillation |
|  | settling\_s, settling\_tight\_s | s | time until \|e\| ≤ 1 K (0.5 K) and held ≥ 100 s | how fast the loop recovers |
| Energy | energy\_J, mean\_P\_W | J, W | Σ P·dt, mean P | what the result costs |
| Performance | mean\_f\_GHz, work\_GHz\_s | GHz, GHz·s | mean f\_applied, Σ W·f\_applied·dt | work done (proxy) |
|  | J\_per\_GHz\_s | J/(GHz·s) | energy / work | low energy can just mean little work |
|  | sat\_pct | % | steps with f\_req outside \[F\_MIN, F\_MAX\] | while saturated the loop is open |
| Actuator | switches, f\_travel\_GHz | –, GHz | steps with \|Δf\| > 0.01 GHz; Σ\|Δf\| | DVFS changes cost time and energy |
| Reliability | false alarms, misses, delay, peak T\_d to alarm | runs, s, °C | Rawi's rules (Role 4) | does the detector work with this controller |

## Results 1: nominal benchmark (ideal sensor)

With a perfect sensor, only PI returns exactly to 75 °C after the cooling fault; Threshold costs about 11 % more energy per unit of work. Table: S4 (cooling fault), window t ≥ 1000 s, simulated.

| Controller | ss\_error \[K\] | ripple \[K\] | work \[GHz·s\] | J/(GHz·s) | switches |
| --- | --- | --- | --- | --- | --- |
| Threshold | −0.02 | 1.34 | 647 | 62.2 | 1,209 |
| P | −0.49 | 0 | 723 | 56.3 | 0 |
| PI | 0.00 | 0 | 718 | 56.0 | 0 |
| StateFB | +0.84 | 0 | 711 | 55.7 | 0 |

- P keeps a steady offset because it needs a nonzero error to hold a frequency below f0; the offset grows with the disturbance (−0.24 K in S1–S3, −0.49 K in S4).
- StateFB has no integral action, so it settles 0.84 K below T\_ref after the fault and loses some work. It also overshoots by 2.4 K (peak 77.4 °C) after the cold start in S1 and S3.
- Threshold oscillates about ±0.65 K and switches frequency more than 1,000 times per run in every scenario.

All scenarios: `role6_validation/results/benchmark_metrics.csv`; figures `benchmark_temperature.png`, `benchmark_frequency.png`.

## Results 2: sensor noise

Under sensor noise, unfiltered P and PI pass the noise straight to the clock; the observer-based StateFB moves the frequency about 65 times less than PI. Table: S4, noise std 0.5 K, mean of 5 seeds, simulated.

| Controller | f travel \[GHz\] | ripple \[K\] | J/(GHz·s) | ss\_error \[K\] |
| --- | --- | --- | --- | --- |
| Threshold | 1,600 | 2.06 | 62.2 | −0.10 |
| P | 2,250 | 1.00 | 58.2 | −0.56 |
| PI | 2,270 | 1.05 | 58.1 | −0.04 |
| PI+LPF | 82 | 1.02 | 56.1 | 0.00 |
| StateFB | 34 | 0.43 | 55.7 | +0.84 |

- Noise levels 0, 0.1, 0.3, 0.5 K are a Role 6 assumption (a sweep, not a datasheet value). Same 5 seeds for every controller.
- With noise, P and PI change frequency on almost every step (about 7,200 to 7,800 switches in 8,000 steps). At 0.1 K their total travel (about 500 GHz) is still below Threshold's (about 950 GHz); it passes Threshold from 0.3 K.
- A first-order filter (tau = 2 s) cuts PI's travel by about 96 % and recovers the efficiency loss, but does not reduce the T\_d ripple: the slow part of the noise lies inside the loop bandwidth. Switching is reduced, not removed (3,526 switches at 0.5 K).
- PI keeps its mean error within about 0.1 K at every noise level; StateFB keeps its +0.84 K offset.

Data: `robustness_noise.csv`; figure `robustness_noise_S4.png`.

## Results 3: fault-detection reliability

Rawi's detector found every injected fault with no false alarms for all five controllers; only the frozen-sensor case depends on the controller. Rawi's experiment was rerun unchanged (his fault cases, noise 0.3 → 1.0 K at 500 s, seeds 400–419, safe mode off) for every setup; the PI row reproduces his PI\_VALIDATION.md table exactly. Simulated, 20 runs per cell.

| Controller | Frozen sensor: median delay \[s\] | max delay \[s\] | seeds > 5 s |
| --- | --- | --- | --- |
| Threshold | 0.70 | 1.2 | 0 / 20 |
| P | 1.30 | 19.6 | 1 / 20 |
| PI | 1.20 | 17.5 | 1 / 20 |
| PI+LPF | 1.75 | 22.0 | 2 / 20 |
| StateFB | 4.25 | 11.0 | 6 / 20 |

- Bias (+5 K) and cooling faults: detection delay is the same for all controllers to within 0.1 s (bias 0.3 s, weak cooling about 16–17 s, severe cooling 9.35 s median). The residual comes from the observer, which sees the applied frequency and W, so the controller does not change it.
- Frozen sensor: Threshold keeps moving the true temperature, so a frozen reading drifts away from the prediction fast. Smooth controllers can hold T\_d close to the frozen value, and StateFB is slow on many seeds.
- The peak T\_d before the alarm is lowest with StateFB, but healthy runs reach almost the same peaks. It reflects StateFB's smaller ripple under noise, not what the fault adds.

Data: `reliability.csv`.

## Conclusions and recommendation

Drafted by Claude at Sami's request from the results above; Sami reviews and owns these conclusions.

**Recommendation: PI with a filter on the measurement (PI+LPF)**, for this plant and these scenarios (simulated).

1. **Choice and cost.** PI is the only controller that returns exactly to 75 °C in all four scenarios, with no ripple and 6–10 % less energy per unit of work than Threshold. Its costs: two gains to tune, and anti-windup is required (the clock saturates 6 % of the time in S1, 35 % in S3 and 14 % in S4 under 0.5 K noise). Unfiltered under noise, PI moves the clock on almost every step and loses about 3 % of its work (694 vs 718 GHz·s in S4 at 0.5 K); with the filter it keeps 718. The filter has costs too: overshoot rises from about 0.05 to 0.6 K in S1 and S3, and the slowest frozen-sensor detection grows to 22 s. StateFB beats PI+LPF under noise on ripple, actuator travel and energy per unit of work, but it keeps a 0.84 K offset, does about 1 % less work and overshoots 2.4 K after a cold start. PI+LPF is chosen for its zero offset, smaller overshoot and faster typical frozen-sensor detection.
2. **Why PI reaches 75 °C.** P computes f = f0 + Kp·e, so it only moves away from f0 = 1.146 GHz while an error exists. After the cooling fault the chip needs about 0.90 GHz, so P must stay about 0.49 K too hot. The integral keeps accumulating until it holds that correction by itself, so e goes to zero. StateFB has no integral either, so it keeps a +0.84 K offset.
3. **Sensor noise.** Unfiltered P and PI pass the noise to the clock (2,270 GHz of travel at 0.5 K, against 34 GHz for StateFB). A filter cuts that travel by about 96 % and restores efficiency, but the T\_d ripple stays about 1 K: the slow part of the noise lies inside the loop bandwidth. The model-based observer of StateFB gives the lowest ripple (0.43 K).
4. **Fault detection.** For bias and cooling faults the controller does not matter, because the residual comes from the observer. For a frozen sensor it does: smooth control keeps T\_d near the frozen value, so StateFB detects later (median 4.25 s, 6 of 20 seeds above 5 s) than Threshold (0.7 s). Smoothness makes a frozen sensor harder to see.
5. **Next steps.** Wasem (Role 2): add a measurement filter to PI and retune Kp, Ki under noise. Ewan (Role 3): add integral action to StateFB to remove the 0.84 K offset, and check its 2.4 K overshoot after a cold start. Team: fix T\_max and test parameter uncertainty.

## Limitations

- Simulation only: a 2-node linear RC plant with illustrative parameters, not a validated GPU model and no real GPU logs.
- Scenario values, T\_ref = 75 °C and the frequency limits are proposals, not yet team decisions. T\_max is still open, so "time above T\_max" is not reported.
- Settling bands (1 K, 0.5 K), the noise levels and the filter tau = 2 s are Role 6 assumptions; work\_GHz\_s is a proxy, not measured throughput.
- In S3 the light-load phase cannot reach 75 °C even at F\_MAX, so settling time there mostly measures the scenario length.
- In S1 and S3 the RMS error is dominated by the cold-start or light-load phase, which no controller can change.
- Not yet tested: parameter uncertainty (for example R\_ha or C\_d off-nominal) and safe-mode behaviour after an alarm.

## Reproduce

From the repo root on main after PR #29, with `pip install -r requirements.txt`:

```
python -m role6_validation.benchmark     # Results 1, a few seconds
python -m role6_validation.robustness    # Results 2, about 1 min
python -m role6_validation.reliability   # Results 3, about 2-3 min
pytest role6_validation                  # 27 tests
```

Emad (Role 5) reran each script in review and got byte-identical CSVs (PRs #21, #24, #25, #27, #28).

AI use: the Role 6 code, tests and this report's draft were written with Claude (AI) at Sami's request. Metric choices were proposed by Claude and approved by Sami. The conclusions were also drafted by Claude at Sami's request; Sami reviews them and must be able to explain each one.
