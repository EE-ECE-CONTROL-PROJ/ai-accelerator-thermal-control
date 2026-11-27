# Role 2: classical control (threshold, P, PI)

Owner: Wasem. Code written with AI assistance (Claude); design decisions and gain choices are Wasem's. Every line must be explainable in the defense.

## Files

| File | What it does |
|---|---|
| `plant.py` | The only place that imports Sharbel's plant (`role1_thermal_model/`) |
| `controllers.py` | Common interface (`reset`, `update`, `applied`) + `ConstantFrequency`, `ThresholdController`. P and PI come next |
| `scenarios.py` | S1–S4 as W(t), R_ha(t) and initial temperatures |
| `simulation.py` | The loop: measure → control → saturate → power → plant |
| `run_baseline.py` | Open loop at F_MAX: the "why we need control" plot |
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

## Be able to explain

1. Why the measurement is taken *before* `thermal_step` in each step, and what changes if it's taken after.
2. Why the controller is told `f_applied` after saturation (`applied()`), and which controller needs it.
3. Why the threshold controller has a band `h` instead of switching exactly at T_ref.
4. Why S2 uses w0 = 0.8 and not 0.5 (hint: below W ≈ 0.62 the chip never needs throttling with f_max = 1.3 GHz).
