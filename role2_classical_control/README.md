# Role 2: classical control (threshold, P, PI)

Owner: Wasem. Code written with AI assistance (Claude); design decisions and gain choices are Wasem's. Every line must be explainable in the defense.

## Files

| File | What it does |
|---|---|
| `plant.py` | The only place that imports Sharbel's plant (`role1_thermal_model/`) |
| `controllers.py` | Common interface (`reset`, `update`, `applied`) + `ConstantFrequency`, `ThresholdController`, `PController`, `PIController` (conditional-clamping anti-windup), `operating_frequency()` |
| `scenarios.py` | S1–S4 as W(t), R_ha(t) and initial temperatures |
| `simulation.py` | The loop: measure → control → saturate → power → plant |
| `run_baseline.py` | Open loop at F_MAX: the "why we need control" plot |
| `run_p_s2.py` | P controller on S2: predicted vs simulated steady-state error |
| `run_pi.py` | PI vs P on S1 (with and without anti-windup), S2 and S4; saves `results/pi_*.png` |
| `run_compare.py` | Threshold vs P vs PI on S1–S4, same scenarios; saves `results/compare_temperature.png`, `results/compare_frequency.png`, `results/compare_metrics.csv` |
| `sweep_h.py` | Threshold band h from 0.1 to 3 K on S1–S4, ideal sensor and assumed noise 0.1 / 0.3 K; saves `results/sweep_h.csv` (evidence for D-012) |
| `retune_noise.py` | PI gains and band h retuned for the agreed 0.3 K sensor noise, 20 seeds on S1–S4; saves `results/retune_noise.csv` (evidence for D-014) |
| `sensor_timing.py` | Robustness of PI and threshold to a slowly refreshed sensor (0.45 s, measured on a real GPU) plus 0–0.5 s delay, 20 seeds on S1–S4; saves `results/sensor_timing.csv` |
| `test_role2.py` | Checks: formula steady state, saturation, threshold direction, fault injection, P error, PI zero error, clamping logic, anti-windup on S1, comparison (threshold band and chatter, PI smallest final error) |

Run from this folder: `python run_baseline.py` and `python -m pytest`.

## Assumptions (not team-approved yet)

- T_ref = 75 °C, dt = 0.1 s (Sharbel's message).
- f_min = 0.5 GHz, f_max = 1.3 GHz (D-001, Proposed).
- Sensor: white Gaussian noise, std 0.3 K (agreed by the team, D-013), no bias or delay. The comparison plots use an ideal sensor; `retune_noise.py` uses the noise.
- Scenario numbers (workload levels, event at t = 1000 s, durations) are placeholders in `scenarios.py`.

## Results so far (simulated)

| Run | Final T_d | Formula |
|---|---|---|
| Open loop, f = 1.3 GHz, W = 1, normal cooling | 100.60 °C | 100.60 °C |
| Open loop, f = 1.3 GHz, W = 1, weak cooling | 119.49 °C | 119.50 °C |

### P controller on S2 (W 0.8 → 1.0, normal cooling, f0 = 1.146 GHz)

Prediction: Wasem's linear analysis, $e_{ss} = -\Delta W\,P_T(0)\,d/(1+K_p g P_T(0))$ (STUDY_NOTES §11).

| Kp [GHz/K] | Predicted e_ss [K] | Simulated e_ss [K] |
|---|---|---|
| 0.05 | −2.25 | −1.95 |
| 0.13 | −1.00 | −0.85 |
| 0.5 | −0.28 | −0.24 |
| 2.0 | −0.071 | −0.060 |

- Prediction ≈ 15% larger than simulation for every Kp: linearization error. ΔW = 0.2 is a 25% change, and f drops from 1.146 to ≈1.03 GHz, so the burst's extra heat K·ΔW·f² is smaller than the linear d·ΔW.
- Routh (continuous time): stable for Kp > −0.0136. In the simulation (sampled every 0.1 s), Kp ≳ 4 GHz/K oscillates between F_MIN and F_MAX. Estimate: 2·C_d/(g·dt) ≈ 3.9 GHz/K at the post-burst point (g = 102.5 W/GHz).

**Chosen gain (Wasem, 27 Nov 2026): Kp = 0.5 GHz/K**, f0 = 1.146 GHz (design point W0 = 0.8, normal cooling). Meets |e_ss| ≤ 1 K for S2 (−0.24 K) and S4 (−0.49 K), settles in ≈13 s, ≈6–8× below the sampling limit. Full reasoning: STUDY_NOTES §11, step 5.

### PI controller, first design (D-011, superseded by the retune below)

**First gains (Wasem, 29 Nov 2026): Kp = 0.5 GHz/K (unchanged), Ki = 0.12 GHz/(K·s)**, f0 = 1.146 GHz, conditional-clamping anti-windup (freeze the integrator only if f_try > F_MAX and e > 0, or f_try < F_MIN and e < 0). D-011 (Proposed). Full design (Routh, final value theorem, margins, candidates, robustness): STUDY_NOTES §12.

| Scenario | P | PI |
|---|---|---|
| S2 burst: peak rise / final error | 0.236 K / −0.236 K | 0.197 K / 0 (within 0.05 K after 7 s) |
| S4 cooling fault: peak / final error | 0.491 K / −0.491 K | 0.034 K / 0 |
| S1 cold start: overshoot | 0.236 K (offset) | 0.048 K (17.2 K without anti-windup) |
| Phase margin / delay margin after burst (linear) | 93.7° / 0.64 s | 88.4° / 0.60 s |

Simulated, ideal sensor.

AI use: the PI code, tests, comparison script and robustness runs were written with Claude. The derivations (loop gain, characteristic polynomial, Routh, final value theorem), the Ki candidates, the clamping rule and the gain choice are Wasem's.

### Retune for the agreed sensor noise (D-014)

`python retune_noise.py`. Noise 0.3 K (D-013), 20 seeds, S1–S4, simulated. "Ideal" = no noise. Margins: linear model after the burst (W = 1).

| Kp / Ki | f jitter (std) | Time at a limit | Worst overshoot, noise | S2 peak, ideal | S2 within 0.05 K, ideal | Phase / delay margin |
|---|---|---|---|---|---|---|
| 0.5 / 0.12 (D-011) | 156 MHz | 4.0% | 0.44 K | 0.20 K | 7.0 s | 88° / 0.60 s |
| 0.35 / 0.084 | 111 MHz | 0.5% | 0.40 K | 0.27 K | 8.6 s | 88° / 0.85 s |
| **0.25 / 0.06** | **78 MHz** | **0.02%** | **0.43 K** | **0.35 K** | **10.2 s** | **87° / 1.18 s** |
| 0.25 / 0.12 | 80 MHz | 0.02% | 0.40 K | 0.31 K | 5.2 s | 77° / 1.00 s |
| 0.15 / 0.036 | 46 MHz | 0% | 0.56 K | 0.51 K | 12.6 s | 85° / 1.90 s |

| h [K] | Worst overshoot, noise | Switches/min, noise (worst) |
|---|---|---|
| 0.5 (D-012) | 1.17 K | 116 |
| **0.75** | **1.42 K** | **76** |
| 1.0 | 1.63 K | 56 |

**Chosen (Wasem, 18 Dec 2026): PI Kp = 0.25 GHz/K, Ki = 0.06 GHz/(K·s); threshold h = 0.75 K.** P stays at 0.5 GHz/K.

- Jitter is about Kp·σ, so Kp is the gain to lower; Ki barely changes it. Halving Kp halves the jitter.
- Ki/Kp = 0.24 rad/s is unchanged, so the PI zero does not move and the phase margin stays at about 87°.
- Why Ki = 0.06 and not 0.12 (same Kp, so the same jitter): 0.12 recovers faster (5.2 vs 10.2 s, ideal sensor), but that saves only about 0.1 K for a few seconds. 0.06 adds less phase lag and keeps more margin for a slow sensor (phase margin 87° vs 77°, delay margin 1.18 vs 1.00 s). The sensor timing is not yet a team decision, so the margin was preferred. Both gains are stable and meet the 1 K limit here; with bursts every few seconds, 0.12 would be worth reconsidering.
- Cost: a higher and slower burst response with an ideal sensor. Under noise the worst overshoot is the same.
- h = 0.75 K is 2.5σ. It gives 34% fewer switches than 0.5 K for 0.25 K more overshoot. Under noise the threshold controller goes past the 1 K limit (1.42 K; it was already 1.17 K at h = 0.5 K). This is accepted because it is only the simple reference, not the recommended controller.
- P keeps Kp = 0.5: at 0.25 its S4 error would be 0.96 K, right at the 1 K limit. So P and PI no longer share the same Kp.
- Not solved: the clock still moves at almost every sample. A measurement filter (Role 6's PI+LPF idea) would cut that further, at the price of phase margin. Left as a possible extension.

### Robustness to a slowly refreshed sensor

`python sensor_timing.py`. On Wasem's laptop GPU (GTX 1650 Max-Q, read through NVML, 19 Dec 2026) the temperature reading refreshes only every 0.455 s, with at most about 0.1 s of extra delay *(measured)*. The table simulates that timing with 0.3 K noise drawn at each refresh (20 seeds, S1–S4). It is a robustness check: the shared `Sensor` has no refresh or delay, and the team has not agreed on a sensor timing yet.

Worst overshoot [K] (simulated):

| Controller | New reading every 0.1 s | 0.45 s refresh | + 0.1 s delay | + 0.3 s delay | + 0.4 s delay |
|---|---|---|---|---|---|
| PI 0.5 / 0.12 (D-011) | 0.44 | 1.14 | 1.18 | 1.50 | 1.63 |
| **PI 0.25 / 0.06 (D-014)** | **0.43** | **0.74** | **0.77** | **0.89** | **0.98** |
| PI 0.25 / 0.12 | 0.40 | 0.80 | 0.84 | 1.00 | 1.08 |
| Threshold h = 0.75 K | 1.42 | 2.28 | 2.48 | 2.73 | 2.91 |

- A wrong reading is held for 0.45 s instead of 0.1 s, so the controller pushes the wrong way for longer. The push is about Kp·σ, so the lower Kp helps here too: the D-011 gains pass the 1 K limit, the D-014 gains do not.
- Ki = 0.12 also works at the measured timing and settles faster (4.5 vs 9.7 s without noise). 0.06 keeps more distance from the 1 K limit.
- Limits: one laptop GPU read through driver software; other GPUs, or a controller inside the chip, may differ. The measurement does not validate the thermal model.

### Comparison: threshold vs P vs PI on S1–S4

`python run_compare.py`. Same plant, saturation, dt = 0.1 s and scenarios for all three. Threshold: h = 0.75 K between F_MIN and F_MAX. P: Kp = 0.5. PI: Kp = 0.25, Ki = 0.06 (D-014). Ideal sensor. Metrics from the event onward (S2–S4) or over the whole run (S1). Full numbers: `results/compare_metrics.csv`.

| Scenario | Controller | Max over T_ref [K] | Final \|e\| [K] | f switches | Mean f [GHz] | Energy [kJ] |
|---|---|---|---|---|---|---|
| S1 cold start | Threshold | 0.894 | 0.405 | 824 | 0.972 | 52.01 |
|  | P | 0.236 | 0.236 | 3 | 1.049 | 52.23 |
|  | PI | 0.102 | 0.000 | 0 | 1.047 | 52.01 |
| S2 burst | Threshold | 0.800 | 0.406 | 889 | 0.945 | 50.02 |
|  | P | 0.236 | 0.236 | 4 | 1.028 | 50.25 |
|  | PI | 0.347 | 0.000 | 4 | 1.025 | 50.00 |
| S3 heavy-light-heavy | Threshold | 0.893 | 0.406 | 855 | 1.073 | 65.21 |
|  | P | 0.236 | 0.236 | 7 | 1.126 | 65.46 |
|  | PI | 0.092 | 0.000 | 7 | 1.125 | 65.23 |
| S4 cooling fault | Threshold | 0.953 | 0.442 | 791 | 0.809 | 40.26 |
|  | P | 0.491 | 0.491 | 0 | 0.904 | 40.67 |
|  | PI | 0.068 | 0.000 | 0 | 0.898 | 40.26 |

Measured facts (simulated, ideal sensor):
- The threshold controller keeps T_d within about 0.8–1.0 K above T_ref but switches between 0.5 and 1.3 GHz about once per second (790–890 switches per run).
- With about the same energy, the threshold controller's mean frequency is 5–11% lower than P and PI (5% in S3, where the light phase at F_MAX dilutes it).
- In the S3 light phase (W = 0.3) all three sit at F_MAX and T_d falls to ≈53 °C: no controller can heat the chip, so the error there is not a control failure. That is also why RMS error is large for S3 (in the CSV, not used to rank).
- PI removes the steady-state error in every scenario. With its lower Kp its S2 burst peak (0.35 K) is higher than P's (0.24 K) for a few seconds, then goes to zero while P's error stays.

### First choice of the threshold band h (D-012, superseded by D-014)

`python sweep_h.py`. Threshold controller only, h = 0.1 … 3 K, same S1–S4 as above. Worst case over S1–S4 (simulated; one noise seed; the 20-seed numbers are in the retune section). Full numbers: `results/sweep_h.csv`.

| h [K] | Max over T_ref, ideal [K] | Switches/min, ideal | Max over T_ref, noise 0.3 K [K] | Switches/min, noise 0.3 K |
|---|---|---|---|---|
| 0.10 | 0.32 | 267 | 0.88 | 296 |
| 0.25 | 0.45 | 153 | 0.92 | 205 |
| **0.50** | **0.71** | **91** | **1.22** | **115** |
| 0.75 | 0.95 | 67 | 1.34 | 77 |
| 1.00 | 1.21 | 50 | 1.65 | 57 |
| 1.50 | 1.69 | 33 | 2.03 | 37 |
| 2.00 | 2.18 | 25 | 2.50 | 28 |
| 3.00 | 3.17 | 17 | 3.56 | 18 |

- The overshoot is about h + 0.2 K and the number of switches falls roughly as 1/h. Mean frequency (0.950 GHz) and energy (≈51.9 kJ) do not depend on h, so h only trades overshoot against switching.
- First choice: **h = 0.5 K**. It cuts the overshoot from 1.2 to 0.7 K compared with h = 1 K, while switching stays at about 1.5 per second (period ≈ 0.66 s ≈ 7 samples at dt = 0.1 s), so the controller does not chatter every sample. Below h ≈ 0.25 K, sensor noise starts to cause extra switches by itself (+33% at h = 0.25 K with 0.3 K noise).
- Assumptions: sensor noise ≲ 0.2 K (rule of thumb h ≥ 2–3 σ); the model has no cost for a frequency change, while a real DVFS transition costs time and energy, which would push h up. With the agreed 0.3 K noise this no longer holds, so h was raised to 0.75 K (D-014).

### Conclusions and recommendation

All results below are simulated (ideal sensor, the same S1–S4, plant, saturation and dt = 0.1 s for every controller).

1. **Threshold (h = 0.75 K) holds the temperature but chatters.** T_d stays within 0.80–0.95 K above T_ref (1.42 K under noise), but the frequency jumps between 0.5 and 1.3 GHz about once per second, and the error keeps oscillating (mean 0.4 K). Because power grows with f², switching between the two limits costs more power per unit of work than holding one frequency: at the same energy its mean frequency is 5–11% lower than P and PI. Its advantages are that it needs no model and no gain tuning.
2. **P is smooth without noise but leaves a steady-state error.** It must keep an error to hold f away from f0: 0.24 K in S1–S3, and 0.49 K in S4, where the cooling fault moves the operating point further from f0.
3. **PI gives the best tracking.** The final error is zero in all four scenarios and the overshoot is at most 0.35 K (S2, ideal sensor) or 0.43 K (0.3 K noise). Energy is the same as the other two (within about 1%), and its mean frequency is within 1% of P's. The integrator needs the conditional-clamping anti-windup: without it the S1 cold start overshoots by 17.1 K.
4. **Noise sets Kp.** At 0.3 K the first gains moved the clock by 156 MHz (std); the retune halves that to 78 MHz. The clock still moves at almost every sample; a filter could reduce that at the cost of phase margin.
5. **S3 light phase:** all three controllers sit at F_MAX and T_d falls to about 53 °C. The large error there is a limit of the actuator (no controller can heat the chip), not a control failure.

**Role 2 recommendation (for the team to confirm):** use the retuned PI controller with conditional clamping (D-014) as the Role 2 baseline for integration and validation, and keep the threshold controller as the simplest reference in the comparison plots.

**Limits of this conclusion:** the model has no cost for a frequency change and the sensor has no delay; stability was checked with a linear model at one operating point, which does not prove stability of the saturated, switched system.

AI use: `run_compare.py`, `sweep_h.py`, `retune_noise.py`, `sensor_timing.py` (and the GPU measurement script behind it), the comparison and noise tests and these tables were produced with Claude from real runs of the code, and the conclusions were drafted with Claude from these tables and reviewed by Wasem. The retune candidates and the recommendation were proposed by Claude; Wasem reviewed them and made the choice. The controllers, scenarios, the choice of h and the recommendation are Wasem's.

## Be able to explain

1. Why the measurement is taken *before* `thermal_step` in each step, and what changes if it's taken after.
2. Why the controller is told `f_applied` after saturation (`applied()`), and which controller needs it.
3. Why the threshold controller has a band `h` instead of switching exactly at T_ref.
4. Why S2 uses w0 = 0.8 and not 0.5 (hint: below W ≈ 0.62 the chip never needs throttling with f_max = 1.3 GHz).
5. Why the P controller has the f0 term, and how f0 is computed.
6. Why the prediction and the simulation differ by ~15%.
7. Why Routh says "stable for any Kp > 0" but the simulation oscillates above Kp ≈ 4 GHz/K.
8. Why P uses Kp = 0.5 and not 2 (margin, noise, P is only the baseline), and why PI uses 0.25 (noise, and the integrator removes the error anyway).
9. Why PI removes the error (pole at s = 0, final value theorem) and why that needs Routh first.
10. The clamping rule in `PIController.update()`, and why it checks the sign of e.
11. Why `f_try` > F_MAX gives the same information as `f_applied` < `f_req`.
12. Why Ki = 0.06 (same zero Ki/Kp = 0.24 rad/s), and why noise is a reason to lower Kp and not Ki.
13. Why the threshold controller switches about once per second with h = 0.75 K, and what sets that period (thermal time constant of the die, band width, F_MAX − F_MIN).
14. Why, at about the same energy, bang-bang switching between 0.5 and 1.3 GHz gives a lower mean frequency than holding ≈1.03 GHz (hint: P ∝ f²).
15. Why all three controllers are identical in the S3 light phase, and what that says about the actuator range.
16. Why h was raised from 0.5 to 0.75 K, what it trades (band width vs number of switches), and when you would change it (sensor noise, DVFS transition cost).
17. Why a 0.45 s refresh is not the same as a 0.45 s delay, and why it raises the overshoot under noise.
