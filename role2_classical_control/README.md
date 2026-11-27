# Role 2: classical control (threshold, P, PI)

Owner: Wasem. Code written with AI assistance (Claude); design decisions and gain choices are Wasem's. Every line must be explainable in the defense.

## Files

| File | What it does |
|---|---|
| `plant.py` | The only place that imports Sharbel's plant (`role1_thermal_model/`) |
| `controllers.py` | Common interface (`reset`, `update`, `applied`) + `ConstantFrequency`, `ThresholdController`, `PController`, `operating_frequency()`. PI comes next |
| `scenarios.py` | S1–S4 as W(t), R_ha(t) and initial temperatures |
| `simulation.py` | The loop: measure → control → saturate → power → plant |
| `run_baseline.py` | Open loop at F_MAX: the "why we need control" plot |
| `run_p_s2.py` | P controller on S2: predicted vs simulated steady-state error |
| `test_role2.py` | Checks: formula steady state, saturation, threshold direction, fault injection |

Run from this folder: `python run_baseline.py` and `python -m pytest`.

## Assumptions (not team-approved yet)

- T_ref = 75 °C, dt = 0.1 s (Sharbel's message).
- f_min = 0.5 GHz, f_max = 1.3 GHz (D-001, Proposed).
- Ideal sensor: T_meas = T_d (no noise, bias, delay).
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

## Be able to explain

1. Why the measurement is taken *before* `thermal_step` in each step, and what changes if it's taken after.
2. Why the controller is told `f_applied` after saturation (`applied()`), and which controller needs it.
3. Why the threshold controller has a band `h` instead of switching exactly at T_ref.
4. Why S2 uses w0 = 0.8 and not 0.5 (hint: below W ≈ 0.62 the chip never needs throttling with f_max = 1.3 GHz).
5. Why the P controller has the f0 term, and how f0 is computed.
6. Why the prediction and the simulation differ by ~15%.
7. Why Routh says "stable for any Kp > 0" but the simulation oscillates above Kp ≈ 4 GHz/K.
8. Why Kp = 0.5 and not 2 (margin, noise, P is only the baseline).
