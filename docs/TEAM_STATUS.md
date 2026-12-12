# TEAM_STATUS
Updated: 2026-12-12 | Spec version: TBD | Repository commit: 61f8ada (main)

## Team
Six students: 3 EE, 3 ECE. Role definitions: ROLES.md (from AI_Accelerator_Team_Kickoff.pdf, 25 Nov 2026). Where the deck and the ai-accelerator-control skill differ, the deck wins.
Working agreement: each role has one owner, and everyone helps everyone.
Timeline target (team decision): finish the project before January 2027, because of exams.
Moodle group registration: done (as of 25 Nov 2026).

| # | Workstream | Owner | Status (checked against main at 61f8ada and open PRs, 12 Dec 2026) | First deliverable (per deck) | Dependencies |
|---|---|---|---|---|---|
| 1 | Semiconductor & thermal modeling | Sharbel (ECE) | Plant model merged ([PR #1](https://github.com/EE-ECE-CONTROL-PROJ/ai-accelerator-thermal-control/pull/1)): power model, 2-node RC thermal model, state-space A,B,C,D, F_MIN/F_MAX saturation (D-001, still Proposed). All numbers now live in `params.py` (D-010). Parameters are illustrative and have never been fitted to real data; no real GPU logs exist. | Tested thermal/power model in Python | — |
| 2 | Classical control (threshold, P, PI) | Wasem (EE) | Threshold, P and PI done (PI merged in #16, D-011). Comparison on S1–S4 with threshold band h = 0.5 K (D-012) and conclusions merged in [PR #19](https://github.com/EE-ECE-CONTROL-PROJ/ai-accelerator-thermal-control/pull/19). PI gains and h to be rechecked when the sensor model is agreed. | Three working controllers + comparison plots | Role 1 plant model; Role 5 interfaces |
| 3 | State-space & modern control (observer, state feedback) | Ewan (ECE) | Observer and observer-based state feedback merged in [PR #17](https://github.com/EE-ECE-CONTROL-PROJ/ai-accelerator-thermal-control/pull/17), with S1–S4 evaluation (`role3_state_space/evaluate.py`). README still marks it a draft for review. No integral action, so workload mismatch leaves a tracking offset; pole choices are illustrative, not approved. The README note that pytest.ini skips this folder is out of date: the folder is in testpaths now. | State estimator + advanced controller | Role 1 model (A,B,C,D) |
| 4 | Fault detection & reliability | Rawi (EE) | Residual-based detector and tests merged in [PR #14](https://github.com/EE-ECE-CONTROL-PROJ/ai-accelerator-thermal-control/pull/14), with PI validation (`PI_VALIDATION.md`). Still open as drafts: [PR #22](https://github.com/EE-ECE-CONTROL-PROJ/ai-accelerator-thermal-control/pull/22) (extended detector comparison and safe-mode validation) and [PR #23](https://github.com/EE-ECE-CONTROL-PROJ/ai-accelerator-thermal-control/pull/23) (final nominal-model detector). | Fault detector with verified test scenarios | Role 3 observer residuals |
| 5 | Software & simulation integration | Emad (ECE) | Merged: interfaces and CI (#8), shared simulator with sensor, observer and detector slots (#11), shared `params.py` (#12), test fixes (#18, #26). `pytest` from the repo root: 140 passed on main. Open: [PR #30](https://github.com/EE-ECE-CONTROL-PROJ/ai-accelerator-thermal-control/pull/30) `run_all.py` (one command rebuilds every figure and the results table), awaiting a teammate's review. Still to do: fan-failure demo scenario, code freeze and v1.0 tag (target 20 Dec 2026), a slide, mock Q&A. | Runnable simulator + integration tests | All modules |
| 6 | Hardware validation & performance | Sami (EE) | Benchmark metrics and fair S1–S4 comparison (#21), sensor-noise robustness (#25, #27), fault-detection reliability for every controller (#28) and the validation report `role6_validation/REPORT.md` (#29) all merged. All results are simulated; the "compare against real GPU logs" item is not done because no logs exist. | Benchmark plots + validation report | Roles 2–5 outputs |

## Open items
- No real GPU data: the Role 1 model is not calibrated and Role 6 results are simulated only. Say so in the report and the defense.
- Role 4: PRs #22 and #23 need review and a decision on which detector is final before the code freeze.
- Role 5: PR #30 needs a reviewer other than Emad.
- Fan-failure scenario (plan item 21): the fault time is still an open question for Role 5 and Role 6.
- Milestones: PROJECT_SPEC §9 still says TBD. Role 5 proposes a code freeze and v1.0 tag on 20 Dec 2026; this is not yet a recorded team decision.
- Decisions D-001 to D-012 (except D-006) are still Proposed in DECISIONS.md. They need team approval.
- Workload scenarios S1–S4 are Wasem's placeholders (`scenarios.py`, WORKLOAD_SCENARIOS.md), not yet a team decision. T_ref = 75 °C is a team assumption.
- Open questions in SYSTEM_ARCHITECTURE.md (T_max and the response above it, too hot even at f_min) are still unanswered there.
- The skill's project-context.md describes Role 6 as "adaptive control / gain scheduling". That is out of date: Role 6 is hardware validation & performance, per the deck. Gain scheduling is not in scope unless the team adds it later as an optional extension.

## Handoff entry
Date / owner / issue / branch / commit: TBD
What changed and why: TBD
Files / interface / units: TBD
Tests executed and actual results (or not run): TBD
Assumptions / limitations / blockers: TBD
Decisions requiring approval: TBD
Next owner and action: TBD
Student explanation / independent verification: TBD
