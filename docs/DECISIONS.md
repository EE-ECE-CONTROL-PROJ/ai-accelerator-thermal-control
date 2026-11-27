# DECISIONS — template
Only mark Accepted when the team approves it. Never overwrite history; supersede old decisions with a new entry.

## D-001 — Actuator frequency limits f_min, f_max
- Status: Proposed (decided by Wasem; awaiting confirmation from Sharbel, Role 1)
- Date / owner / reviewers: 27 Nov 2026 / Wasem (Role 2) / Sharbel (Role 1), Emad (Role 5)
- Question and alternatives: The plant model had no frequency limits. Alternatives considered: f_max ∈ {1.0, 1.1, 1.2, 1.3, 1.5, 2.0} GHz, f_min ∈ {0.2, 0.3, 0.5, 0.7} GHz.
- Decision and rationale: f_min = 0.5 GHz, f_max = 1.3 GHz (illustrative assumption, not a real GPU spec). f_max is 27% above the frequency needed for 75 °C at W=1 with normal cooling (1.025 GHz), so the target is reachable and the chip throttles under heavy load (open loop at f_max would settle at 100.6 °C). f_min keeps 75 °C reachable for cooling faults up to R_ha ≈ 1.92 K/W. f_max ≤ 1.0 GHz would make the controller saturate permanently; f_max ≥ 1.5 GHz would make saturation rare.
- Evidence and source: steady-state formula T_d = T_a + (R_dh+R_ha)(P_idle + K·W·(f/f_ref)²) with Role 1 parameters; derivation and table in docs/STUDY_NOTES.md §8. Real-GPU sanity check only (boost/base ≈ 1.25 for H100 SXM5, TechPowerUp GPU database); absolute GHz values are not comparable to our normalized power model.
- Impact on APIs, model, experiments: needs a saturation block f_applied = clip(f_req, f_min, f_max) (owner still open, SYSTEM_ARCHITECTURE Q1). Units still open (code currently uses GHz; README proposes Hz). S4 at R_ha = 0.7 does not saturate at f_min in steady state; WORKLOAD_SCENARIOS needs an update or a severe-fault variant (R_ha > 1.92 K/W).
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

## D-004 — Controller interface
- Status: Proposed
- Date / owner / reviewers: 27 Nov 2026 / Emad (Role 5) / Wasem (Role 2), Ewan (Role 3)
- Decision and rationale: keep Wasem's `reset()`, `update(T_ref, T_meas, dt) -> f_req`, `applied(f_applied)`. Add an optional `x_hat=None` argument to `update` for Role 3's observer-based controller. Backward compatible, so Role 2 code does not change.
- Spec: PROJECT_SPEC §4.2.

## D-005 — Order inside one time step
- Status: Proposed
- Date / owner / reviewers: 27 Nov 2026 / Emad (Role 5) / whole team
- Decision and rationale: measure → estimate → detect → control → saturate → power → plant (PROJECT_SPEC §5). The order sets the effective delay in the loop, so it is a control decision, not just a coding one.

## D-006 — This repo is the team repo
- Status: Proposed
- Date / owner / reviewers: 27 Nov 2026 / Emad (Role 5) / whole team
- Decision and rationale: keep working in wasembkriya/ai-accelerator-thermal-control (resolves the TEAM_STATUS open item). It already holds the docs and Role 1–2 code.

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

## D-009 — All shared numbers live in one file, `params.py`
- Status: Proposed (needs team approval at the next meeting)
- Date / owner / reviewers: 27 Nov 2026 / Emad (Role 5) / Sharbel (Role 1), Wasem (Role 2), whole team
- Question and alternatives: numbers were spread out (plant parameters and frequency limits in `thermal_model.py`, T_REF and DT in the simulator, 75 °C again in `controllers.py`). Alternatives: leave them where they are; or one shared file.
- Decision and rationale: one file, `params.py` at the repo root, holds every physical constant, the actuator limits, the target temperature and the time step. Values unchanged. `thermal_model.py` re-exports them, so every existing import keeps working. When Sharbel changes a parameter, every module picks it up from one place, and the PR shows exactly which number changed.
- Not included (on purpose): controller gains (design choices of Role 2/3, stay with the controller) and scenario numbers (workload levels, event times; stay in `scenarios.py` until WORKLOAD_SCENARIOS is agreed).
- Impact: new parameters (e.g. T_max, detector thresholds) are added to `params.py`. Changing a value needs a reviewed PR.
