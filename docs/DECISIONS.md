# DECISIONS — template
Only mark Accepted when the team approves it. Never overwrite history; supersede old decisions with a new entry.

## D-001 — Actuator frequency limits f_min, f_max
- Status: Proposed (decided by Wasem; awaiting confirmation from Sharbel, Role 1)
- Date / owner / reviewers: 27 Nov 2026 / Wasem (Role 2) / Sharbel (Role 1), Emad (Role 5)
- Question and alternatives: The plant model had no frequency limits. Alternatives considered: f_max ∈ {1.0, 1.1, 1.2, 1.3, 1.5, 2.0} GHz, f_min ∈ {0.2, 0.3, 0.5, 0.7} GHz.
- Decision and rationale: f_min = 0.5 GHz, f_max = 1.3 GHz (illustrative assumption, not a real GPU spec). f_max is 27% above the frequency needed for 75 °C at W=1 with normal cooling (1.025 GHz), so the target is reachable and the chip throttles under heavy load (open loop at f_max would settle at 100.6 °C). f_min keeps 75 °C reachable for cooling faults up to R_ha ≈ 1.92 K/W. f_max ≤ 1.0 GHz would make the controller saturate permanently; f_max ≥ 1.5 GHz would make saturation rare.
- Evidence and source: steady-state formula T_d = T_a + (R_dh+R_ha)(P_idle + K·W·(f/f_ref)²) with Role 1 parameters; derivation and table in docs/STUDY_NOTES.md §9. Real-GPU sanity check only (boost/base ≈ 1.25 for H100 SXM5, TechPowerUp GPU database); absolute GHz values are not comparable to our normalized power model.
- Impact on APIs, model, experiments: saturation is implemented by Role 1 (Sharbel) as `saturate_frequency()` in role1_thermal_model/thermal_model.py, called by the shared loop (simulator/loop.py, step 5); controllers output f_req only. Units: GHz in code, see D-003. S4 at R_ha = 0.7 does not saturate at f_min in steady state; WORKLOAD_SCENARIOS needs an update or a severe-fault variant (R_ha > 1.92 K/W).
- Spec version / commit: not yet in PROJECT_SPEC.md

## D-002 — Shared Python environment
- Status: Proposed
- Date / owner / reviewers: 27 Nov 2026 / Emad (Role 5) / whole team
- Decision and rationale: Python 3.11+ with numpy, scipy, matplotlib, python-control and pytest, listed in `requirements.txt`. Wasem already uses 3.11; one environment means "works on my laptop" works for everyone and in CI.
- Impact: everyone runs `pip install -r requirements.txt`.

## D-003 — Frequency unit in code is GHz
- Status: Proposed
- Date / owner / reviewers: 27 Nov 2026 / Emad (Role 5) / Sharbel (Role 1), Wasem (Role 2)
- Question and alternatives: README proposed Hz in code; every module on main uses GHz.
- Decision and rationale: keep GHz in code, write the unit in every docstring and log key description. Changing to Hz now would touch every file for no control benefit.
- Review: Wasem (Role 2) confirmed GHz on 29 Nov 2026; README updated to GHz. Status left for the owner to change (Accepted needs team approval).

## D-004 — Controller interface
- Status: Proposed
- Date / owner / reviewers: 27 Nov 2026 / Emad (Role 5) / Wasem (Role 2), Ewan (Role 3)
- Decision and rationale: keep Wasem's `reset()`, `update(T_ref, T_meas, dt) -> f_req`, `applied(f_applied)`. Add an optional `x_hat=None` argument to `update` for Role 3's observer-based controller. Backward compatible, so Role 2 code does not change.
- Spec: PROJECT_SPEC §4.2.

## D-005 — Order inside one time step
- Status: Proposed
- Date / owner / reviewers: 27 Nov 2026 / Emad (Role 5) / whole team
- Decision and rationale: measure → estimate → detect → control → saturate → power → plant (PROJECT_SPEC §5). The order sets the effective delay in the loop, so it is a control decision, not just a coding one.

## D-006 — This repo is the team repo (DONE)
outdated since the move to EE-ECE-CONTROL-PROJ. Needs a superseding entry, plus CONTRIBUTING and PROJECT_SPEC links fixed.

## D-007 — Git workflow and CI
- Status: Proposed
- Date / owner / reviewers: 27 Nov 2026 / Emad (Role 5) / whole team
- Decision and rationale: one branch per change, merge to `main` by pull request with one teammate's review and green tests (GitHub Actions). `main` protected once the team agrees. Details: CONTRIBUTING.md.

## D-008 — Log schema is fixed
- Status: Proposed
- Date / owner / reviewers: 27 Nov 2026 / Emad (Role 5) / Sami (Role 6)
- Decision and rationale: the keys in PROJECT_SPEC §6 are never renamed or removed without a new decision; new keys may be added. Role 6's plots and tables read them.

## D-009 — Integration tests build controllers from explicit example arguments
- Status: Proposed: decided by Wasem, notified Emad on 27 Nov 2026 (PR mention)
- Date / owner / reviewers: 27 Nov 2026 / Wasem (Role 2) / Emad (Role 5)
- Question and alternatives: `all_controllers()` in `tests/test_integration.py` created every controller with `cls()`. `PController(Kp, f0)` needs arguments, so test collection failed. Alternatives: (a) an explicit dict of example constructor arguments in the test; (b) default values for Kp and f0 in `PController`.
- Decision and rationale: (a). The test values (Kp = 0.5 GHz/K, f0 = 1.146 GHz) are only for interface checks. No default gain in the controller, so a P controller can never run with a gain nobody chose. A new controller with required arguments must be added to the dict, otherwise the test fails loudly.

## D-010 — All shared numbers live in one file, `params.py`
- Status: Proposed (needs team approval at the next meeting)
- Date / owner / reviewers: 27 Nov 2026 / Emad (Role 5) / Sharbel (Role 1), Wasem (Role 2), whole team
- Question and alternatives: numbers were spread out (plant parameters and frequency limits in `thermal_model.py`, T_REF and DT in the simulator, 75 °C again in `controllers.py`). Alternatives: leave them where they are; or one shared file.
- Decision and rationale: one file, `params.py` at the repo root, holds every physical constant, the actuator limits, the target temperature and the time step. Values unchanged. `thermal_model.py` re-exports them, so every existing import keeps working. When Sharbel changes a parameter, every module picks it up from one place, and the PR shows exactly which number changed.
- Not included (on purpose): controller gains (design choices of Role 2/3, stay with the controller) and scenario numbers (workload levels, event times; stay in `scenarios.py` until WORKLOAD_SCENARIOS is agreed).
- Impact: new parameters (e.g. T_max, detector thresholds) are added to `params.py`. Changing a value needs a reviewed PR.

## D-011 — PI controller gains and anti-windup (Role 2)
- Status: Proposed: decided by Wasem, notified Emad on 29 Nov 2026
- Date / owner / reviewers: 29 Nov 2026 / Wasem (Role 2) / Emad (Role 5), Sami (Role 6)
- Question and alternatives: PI gains and windup handling. Kp kept at 0.5 GHz/K (one change at a time vs P). Ki candidates 0.01, 0.05, 0.12, 0.5, 1.2 GHz/(K·s). Anti-windup: none, freeze whenever saturated, or conditional clamping.
- Decision and rationale: f_req = f0 + Kp·e + Ki·∫e dt with f0 = 1.146 GHz, Kp = 0.5 GHz/K, Ki = 0.12 GHz/(K·s); conditional clamping (freeze only if f_try > F_MAX and e > 0, or f_try < F_MIN and e < 0). Routh: stable for every Ki > 0; final value theorem: e_ss = 0 for S2 and S4. Ki = 0.12 puts the PI zero at 0.24 rad/s ≈ ω_c/10: phase margin 94° → 88°, same 0.5 s sensor-delay tolerance as P, S2 error gone in 7 s. Ki = 0.5 is faster (1.9 s) but loses 15° of margin and degrades with noise plus delay. Without anti-windup every PI overshoots S1 by 11–18 K; with clamping 0.048 K.
- Evidence and source: docs/STUDY_NOTES.md §12 (derivation, margins, simulated comparison); role2_classical_control/run_pi.py. All results simulated with an ideal sensor (robustness runs with assumed 0.2 K noise and 0.3 s delay).
- Impact on APIs, model, experiments: new `PIController(Kp, Ki, f0, anti_windup=True)` in role2_classical_control/controllers.py, same interface (D-004). `"PIController": (0.5, 0.12, 1.146)` was added to `example_args` in tests/test_integration.py by Emad in #18 (D-009); with it the full suite passes. Recheck Kp and Ki when the sensor model (noise, delay) is agreed.
- Spec version / commit: not yet in PROJECT_SPEC.md

## D-012 — Threshold controller band h (Role 2)
- Status: Proposed: decided by Wasem, notified Emad on 5 Dec 2026
- Date / owner / reviewers: 5 Dec 2026 / Wasem (Role 2) / Emad (Role 5), Sami (Role 6)
- Question and alternatives: band h of the threshold (bang-bang) controller between F_MIN and F_MAX. Candidates 0.1, 0.25, 0.5, 0.75, 1.0 (untuned default), 1.5, 2.0, 3.0 K.
- Decision and rationale: h = 0.5 K. Overshoot ≈ h + 0.2 K and switching ∝ 1/h, while mean frequency and energy do not depend on h. h = 0.5 K gives 0.71 K worst-case overshoot (1.21 K at h = 1 K) at about 1.5 switches/s (period ≈ 0.66 s ≈ 7 samples). Smaller bands start switching on sensor noise.
- Evidence and source: role2_classical_control/sweep_h.py, results/sweep_h.csv, README "Choice of the threshold band h". Simulated; ideal sensor plus assumed 0.1 / 0.3 K noise.
- Impact on APIs, model, experiments: `H = 0.5` in role2_classical_control/run_compare.py (no interface change, D-004). Assumes sensor noise ≲ 0.2 K and no DVFS switching cost. Recheck when the sensor model is agreed (SYSTEM_ARCHITECTURE.md Q2): with noise ≈ 0.3 K or more, raise h to 0.75–1.0 K.
- Spec version / commit: not yet in PROJECT_SPEC.md

## D-013 — Working sensor-noise level for simulations: 0.3 K (interim)
- Status: Accepted: the whole team agreed on 0.3 K (confirmed by Wasem, 18 Dec 2026). First proposed by Wasem on 16 Dec 2026 as an interim value
- Date / owner / reviewers: 16 Dec 2026 / Wasem (Role 2) / Emad (Role 5, owns the sensor model), Rawi (Role 4), Sami (Role 6), Ewan (Role 3)
- Question and alternatives: which sensor noise to use by default until the sensor model is agreed (SYSTEM_ARCHITECTURE.md Q2). In use so far: 0.2 K (D-011 robustness runs), 0.1 / 0.3 K (D-012), 0.3 K (Role 4 PI_VALIDATION before its noise fault, Role 5 fan-failure demo PR #32), sweep 0 / 0.1 / 0.3 / 0.5 K (Role 6 REPORT).
- Decision and rationale: white Gaussian noise, std 0.3 K, on the die-temperature reading, as the default for simulations until the meeting decides. Chosen from the sensor side, not to suit a controller: a readout in whole °C (NVML returns the GPU temperature as an unsigned integer in °C) has quantization error of std 1/√12 ≈ 0.29 K. Gaussian and white is a simplification (quantization error is uniform and not white when the temperature changes slowly). 0.3 K is also what Roles 4 and 5 already use, so no one has to rerun.
- Evidence and source: NVML `nvmlDeviceGetTemperature` signature (unsigned int, °C), https://docs.nvidia.com/holoscan/archive/3.5.0/api/cpp/typedef_nvml__wrapper_8h_1a9341222f4ff133f5ecd35065269fea29.html . Simulated, PI (D-011) on S1, t = 200–800 s, seeds 400–404: noise 0.1 / 0.2 / 0.3 / 0.5 K gives f_applied std 0.05 / 0.11 / 0.16 / 0.23 GHz, time at a frequency limit 0 / 0.5 / 4 / 17 %, T_d std 0.04 / 0.08 / 0.11 / 0.17 K, mean T_d error within 0.11 K at every level.
- Impact on APIs, model, experiments: no code or interface change (Sensor(noise_std=...) already exists). Role 2: at 0.3 K, D-012 says raise h to 0.75–1.0 K, and the PI chatter (Role 6 REPORT, next steps) needs a measurement filter or retune; both are Role 2 follow-ups. Role 4 thresholds were validated at 0.3 K. Not a value in params.py until the team approves (D-010).
- Spec version / commit: not yet in PROJECT_SPEC.md

## D-014 — PI gains and threshold band retuned for 0.3 K sensor noise (Role 2)
- Status: Proposed: decided by Wasem on 18 Dec 2026; notified Sami, Rawi and Emad on 18 Dec 2026 (GitHub, in the PR for this change). Supersedes the gains in D-011 and the band in D-012
- Date / owner / reviewers: 18 Dec 2026 / Wasem (Role 2) / Sami (Role 6, most affected), Rawi (Role 4), Emad (Role 5)
- Question and alternatives: D-011 and D-012 asked for a recheck once the noise was agreed (D-013). PI candidates (Kp / Ki): 0.5 / 0.12, 0.35 / 0.084, 0.25 / 0.06, 0.25 / 0.12, 0.15 / 0.036. h: 0.5, 0.75, 1.0 K. Also considered: a measurement filter in the PI.
- Decision and rationale: Kp = 0.25 GHz/K, Ki = 0.06 GHz/(K·s), f0 and conditional clamping unchanged; h = 0.75 K. Clock jitter is about Kp·σ, so Kp is halved; Ki/Kp = 0.24 rad/s is kept, so the PI zero does not move. 0.25 / 0.12 was not chosen: it settles faster (5.2 vs 10.2 s) at the same jitter, but has less phase margin (77° vs 87°) and delay margin (1.00 vs 1.18 s), and the margin for a slow sensor was preferred. Jitter 156 → 78 MHz, time at a frequency limit 4.0 → 0.02%, delay margin 0.60 → 1.18 s, phase margin 88° → 87°, worst overshoot under noise 0.44 → 0.43 K. Cost: ideal-sensor S2 peak 0.20 → 0.35 K, and 7.0 → 10.2 s to return within 0.05 K. h = 0.75 K (2.5σ) gives 116 → 76 switches/min for 1.17 → 1.42 K overshoot; above the 1 K limit under noise, accepted because the threshold controller is only the reference. The P controller stays at Kp = 0.5 GHz/K, because at 0.25 its S4 error is 0.96 K.
- Filter: not included now. It would cut the remaining clock movement but costs phase margin and adds a state. Possible later extension.
- Evidence and source: role2_classical_control/retune_noise.py, results/retune_noise.csv (simulated, 20 seeds, S1–S4); README "Retune for the agreed sensor noise".
- Impact on APIs, model, experiments: no interface change. role6_validation imports these gains: test_reproduces_rawis_slow_frozen_sensor_case gave 10.4 s instead of 17.5 s, fixed in #35 by pinning Rawi's original gains, and the Role 6 tables and report need a rerun (Sami). Role 6's PI+LPF wraps this PI, so it changes too. role4_fault_detection/validate_pi.py has 0.5 / 0.12 hardcoded (Rawi). The fan-failure demo in PR #32 uses this PI (Emad).
- Spec version / commit: not yet in PROJECT_SPEC.md

## D-015 — Sensor timing the design must tolerate: 0.45 s refresh + at most 0.1 s delay (assumption)
- Status: Proposed: decided by Emad (Role 5, owns the sensor model) with Wasem (Role 2) on 20 Dec 2026, in PR #34. Assumption from one measured GPU, not a general value
- Date / owner / reviewers: 20 Dec 2026 / Emad (Role 5) / Wasem (Role 2), Ewan (Role 3), Rawi (Role 4), Sami (Role 6)
- Question and alternatives: what is the slowest die-temperature reading the controllers must still handle (SYSTEM_ARCHITECTURE.md Q2, sensor timing)? Considered: an ideal sensor (current simulator default), 0.3 s pure delay (Emad's first suggestion in PR #34, from the 0.3 s used in Wasem's robustness runs), and the measured timing below.
- Decision and rationale: design for a reading that refreshes every 0.45 s and is up to 0.1 s late, so the controller can see a value up to 0.55 s old. Measured by Wasem on 19 Dec 2026 on a GTX 1650 Max-Q laptop GPU (driver 511.65, Windows): a Python script read the temperature through NVML about every 10 ms for 20 min while a full OpenCL load was switched on and off at known times. Refresh: median 0.455 s between updates, and all 319 temperature changes fell on an update. Delay: 97 ms after one load stop the reading had already dropped 2 °C, so at most about 0.1 s; the other load steps alone only bound it to about 0.3 s, so the 0.1 s rests on one step. A real reading is a sample-and-hold, not a pure delay, so the refresh period matters as much as the latency. Only one GPU was measured, so controllers should keep margin beyond this value.
- Evidence and source: Wasem's measurement in PR #34; slow-sensor simulation in role2_classical_control/sensor_timing.py and results/sensor_timing.csv (PR #37) (0.3 K noise, 20 seeds, S1–S4): worst overshoot 0.77 K for PI 0.25 / 0.06 vs 0.84 K for 0.25 / 0.12. Independent check by Emad with a hold-and-delay sensor model: 0.83 vs 0.89 K. Same ordering, both below the 1 K limit. With an ideal sensor the order is reversed (0.43 vs 0.40 K). The D-014 PI's delay margin (1.18 s, linear model) is about 2× the 0.55 s worst-case age. All results simulated.
- Impact on APIs, model, experiments: supports Ki = 0.06 over 0.12 in D-014. No code change now: `simulator/sensor.py` has no refresh or delay option yet, so all current results use a sensor without delay. Adding a refresh period and latency to `Sensor` is a Role 5 follow-up after the 20 Dec freeze. Then Roles 2, 4 and 6 should rerun with the slow sensor (Role 4: detection delays grow by up to the refresh period). Not a value in params.py until the team approves (D-010).
- Spec version / commit: not yet in PROJECT_SPEC.md
