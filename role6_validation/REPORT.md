# Role 6 validation report

19 Dec 2026 (rerun with the D-014 gains) · Sami (Role 6)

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
| Threshold | Role 2 (Wasem) | band h = 0.75 K, F\_MIN / F\_MAX (D-014) |
| P | Role 2 | Kp = 0.5 GHz/K, f0 = 1.146 GHz |
| PI | Role 2 | Kp = 0.25, Ki = 0.06 GHz/(K·s), f0, anti-windup (D-014; was 0.5 / 0.12) |
| StateFB | Role 3 (Ewan) | observer-based state feedback, own Observer, no integral action |
| PI+LPF | tested extension (Role 6) | Role 2's PI behind a first-order filter on T\_meas, tau = 2 s (Role 6 assumption); not the team baseline |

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

| Controller | ss\_error \[K\] | ripple \[K\] | overshoot \[K\] | work \[GHz·s\] | J/(GHz·s) | switches |
| --- | --- | --- | --- | --- | --- | --- |
| Threshold | −0.03 | 1.83 | 0.95 | 647 | 62.2 | 791 |
| P | −0.49 | 0 | 0.49 | 723 | 56.3 | 0 |
| PI | 0.00 | 0 | 0.07 | 718 | 56.0 | 0 |
| StateFB | +0.84 | 0 | 0.19 | 711 | 55.7 | 0 |

- P keeps a steady offset because it needs a nonzero error to hold a frequency below f0; the offset grows with the disturbance (−0.24 K in S1–S3, −0.49 K in S4).
- StateFB has no integral action, so it settles 0.84 K below T\_ref after the fault and loses some work. It also overshoots by 2.4 K (peak 77.4 °C) after the cold start in S1 and S3.
- Threshold, with the wider band h = 0.75 K, oscillates about ±0.9 K (1.6–1.8 K peak-to-peak) and still switches frequency about 800 times per run.
- The softer PI gains cost some overshoot in S2 (0.35 K, was 0.20 K) and nothing measurable elsewhere (0.07–0.10 K in S1, S3, S4).

All scenarios: `role6_validation/results/benchmark_metrics.csv`; figures `benchmark_temperature.png`, `benchmark_frequency.png`.

## Results 2: sensor noise

At the team's agreed noise level (0.3 K, D-013), the retuned PI holds 75 °C with 0.46 K ripple, but still moves the clock on almost every step; a filter or the observer-based StateFB cut that movement about 30-fold. Table: S4, noise std 0.3 K, mean of 5 seeds, simulated.

| Controller | f travel \[GHz\] | switches | ripple \[K\] | J/(GHz·s) | ss\_error \[K\] |
| --- | --- | --- | --- | --- | --- |
| Threshold | 784 | 981 | 2.35 | 62.2 | −0.06 |
| P | 1,496 | 7,743 | 0.68 | 57.1 | −0.52 |
| PI | 722 | 7,448 | 0.46 | 56.3 | 0.00 |
| PI+LPF (extension) | 24 | 62 | 0.41 | 56.1 | 0.00 |
| StateFB | 21 | 16 | 0.26 | 55.7 | +0.84 |

- 0.3 K is the team's agreed noise (D-013); the sweep 0, 0.1, 0.3, 0.5 K brackets it. Same 5 seeds for every controller.
- The D-014 retune halves PI's clock travel under noise (0.3 K: 722 GHz, was about 1,500; 0.5 K: 1,200, was 2,270), as Kp halved. P (unchanged, Kp = 0.5) still changes frequency on almost every step.
- The filter (tau = 2 s) cuts PI's travel by about 97 % at 0.3 K but barely changes the T\_d ripple (0.46 → 0.41 K): the slow part of the noise lies inside the loop bandwidth. Its costs: more overshoot with an ideal sensor (S2 0.35 → 0.72 K, S1 0.10 → 0.45 K) and less phase margin (Wasem, #34), so the team baseline stays PI without a filter.
- PI keeps its mean error within about 0.1 K at every noise level; StateFB keeps its +0.84 K offset.
- At 0.5 K, PI with the new gains no longer saturates noticeably (0.2 % of the time, was 14 %) and keeps 99 % of its work (711 vs 718 GHz·s).

Data: `robustness_noise.csv`; figure `robustness_noise_S4.png`.

## Results 3: fault-detection reliability

Rawi's detector found every injected fault with no false alarms for all five controllers; only the frozen-sensor case depends on the controller. Rawi's experiment was rerun unchanged (his fault cases, noise 0.3 → 1.0 K at 500 s, seeds 400–419, safe mode off) for every setup; Rawi's table used the old PI gains (0.5 / 0.12); the regression test `test_reproduces_rawis_slow_frozen_sensor_case` pins those gains on purpose and still gives his 17.5 s, while the table below uses the D-014 gains. Simulated, 20 runs per cell.

| Controller | Frozen sensor: median delay \[s\] | max delay \[s\] | seeds > 5 s |
| --- | --- | --- | --- |
| Threshold | 0.70 | 1.4 | 0 / 20 |
| P | 1.30 | 19.6 | 1 / 20 |
| PI | 1.55 | 10.4 | 1 / 20 |
| PI+LPF (extension) | 2.70 | 8.4 | 1 / 20 |
| StateFB | 4.25 | 11.0 | 6 / 20 |

- Bias (+5 K) and cooling faults: detection delay is the same for all controllers to within 0.1 s (bias 0.3 s, weak cooling about 16–17 s, severe cooling 9.35 s median). The residual comes from the observer, which sees the applied frequency and W, so the controller does not change it.
- Frozen sensor: Threshold keeps moving the true temperature, so a frozen reading drifts away from the prediction fast. Smooth controllers can hold T\_d close to the frozen value, and StateFB is slow on many seeds.
- The peak T\_d before the alarm is lowest with StateFB, but healthy runs reach almost the same peaks. It reflects StateFB's smaller ripple under noise, not what the fault adds.

Data: `reliability.csv`.

## Conclusions and recommendation

Drafted by Claude at Sami's request from the results above; Sami reviews and owns these conclusions.

**Recommendation: PI with the D-014 gains (the team baseline), without a filter; PI+LPF is a tested extension.** For this plant and these scenarios (simulated).

1. **Choice and cost.** PI is the only controller that returns exactly to 75 °C in all four scenarios, with no ripple and 6–10 % less energy per unit of work than Threshold. Its costs: two gains to tune, anti-windup is required (the clock saturates 6 % of the time in S1 and 35 % in S3), and a little more overshoot after the D-014 retune (0.35 K in S2). Against StateFB: PI has no steady offset (StateFB stays 0.84 K cool and does about 1 % less work) and much less cold-start overshoot (0.10 vs 2.4 K); StateFB has less ripple and clock movement under noise.
2. **Why PI reaches 75 °C.** P computes f = f0 + Kp·e, so it only moves away from f0 = 1.146 GHz while an error exists. After the cooling fault the chip needs about 0.90 GHz, so P must stay about 0.49 K too hot. The integral keeps accumulating until it holds that correction by itself, so e goes to zero. StateFB has no integral either, so it keeps a +0.84 K offset.
3. **Sensor noise.** At the agreed 0.3 K, the retuned PI moves the clock half as much as before (722 GHz of travel) but still on almost every step. A filter cuts that by about 97 % without improving the T\_d ripple, and it adds overshoot and costs phase margin. That is why it stays an extension: it helps the actuator, not the temperature. One gain in fault detection: its worst frozen-sensor delay is shorter than PI's (8.4 vs 10.4 s), though its median is slower (2.7 vs 1.55 s).
4. **Fault detection.** For bias and cooling faults the controller does not matter, because the residual comes from the observer. For a frozen sensor it does: smooth control keeps T\_d near the frozen value, so StateFB detects later (median 4.25 s, 6 of 20 seeds above 5 s) than Threshold (0.7 s). The retuned PI is slower in the median (1.55 vs 1.2 s) but its worst case improved (10.4 vs 17.5 s).
5. **Next steps.** Ewan (Role 3): add integral action to StateFB to remove the 0.84 K offset, and check its 2.4 K overshoot after a cold start. Wasem (Role 2): if the filter is revisited, check it against the phase-margin limit. Team: fix T\_max and test parameter uncertainty.

## Limitations

- Simulation only: a 2-node linear RC plant with illustrative parameters, not a validated GPU model and no real GPU logs.
- Scenario values, T\_ref = 75 °C and the frequency limits are proposals, not yet team decisions. T\_max is still open, so "time above T\_max" is not reported.
- Settling bands (1 K, 0.5 K), the 0, 0.1 and 0.5 K noise levels and the filter tau = 2 s are Role 6 assumptions (0.3 K is D-013); work\_GHz\_s is a proxy, not measured throughput.
- In S3 the light-load phase cannot reach 75 °C even at F\_MAX, so settling time there mostly measures the scenario length.
- In S1 and S3 the RMS error is dominated by the cold-start or light-load phase, which no controller can change.
- Not yet tested: parameter uncertainty (for example R\_ha or C\_d off-nominal) and safe-mode behaviour after an alarm.

## Reproduce

From the repo root on main after PR #34 (D-014) and this rerun, with `pip install -r requirements.txt`:

```
python -m role6_validation.benchmark     # Results 1, a few seconds
python -m role6_validation.robustness    # Results 2, about 1 min
python -m role6_validation.reliability   # Results 3, about 2-3 min
pytest role6_validation                  # 27 tests
```

Emad (Role 5) reran each script in review and got byte-identical CSVs (PRs #21, #24, #25, #27, #28, #29, #36); results before D-014 are in the git history.

AI use: the Role 6 code, tests and this report's draft were written with Claude (AI) at Sami's request. Metric choices were proposed by Claude and approved by Sami. The conclusions were also drafted by Claude at Sami's request; Sami reviews them and must be able to explain each one.
