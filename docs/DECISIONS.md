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
