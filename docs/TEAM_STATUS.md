# TEAM_STATUS
Updated: 2026-11-25 | Spec version: TBD | Repository commit: initial

## Team
Six students: 3 EE, 3 ECE. Role definitions: ROLES.md (from AI_Accelerator_Team_Kickoff.pdf, 25 Nov 2026). Where the deck and the ai-accelerator-control skill differ, the deck wins.
Working agreement: each role has one owner, and everyone helps everyone.
Timeline target (team decision): finish the project before January 2027, because of exams.
Moodle group registration: done (as of 25 Nov 2026).

| # | Workstream | Owner | Status | First deliverable (per deck) | Dependencies |
|---|---|---|---|---|---|
| 1 | Semiconductor & thermal modeling | Sharbel (ECE) | In progress; plant model expected by end of week (~28–29 Nov 2026, per Sharbel) | Tested thermal/power model in Python | — |
| 2 | Classical control (threshold, P, PI) | Wasem (EE) | P is ready , next is PI | Three working controllers + comparison plots | Role 1 plant model; Role 5 interfaces |
| 3 | State-space & modern control (observer, state feedback) | Ewan (ECE) | Not started | State estimator + advanced controller | Role 1 model (A,B,C,D) |
| 4 | Fault detection & reliability | Rawi (EE) | Ready for review in [PR #14](https://github.com/EE-ECE-CONTROL-PROJ/ai-accelerator-thermal-control/pull/14). PI and observer validation detected 100/100 injected faults, with 0 false alarms in 20 healthy runs. [Results and reproduction steps](../role4_fault_detection/PI_VALIDATION.md) | Fault detector with verified test scenarios | Role 3 observer residuals |
| 5 | Software & simulation integration | Emad (ECE) | In progress: interfaces proposed (PROJECT_SPEC §4–6), CI and integration tests on branch role5/setup-and-contracts | Runnable simulator + integration tests | All modules |
| 6 | Hardware validation & performance | Sami (EE) | Not started | Benchmark plots + validation report | Roles 2–5 outputs |

## Open items
- The skill's project-context.md describes Role 6 as "adaptive control / gain scheduling". That is out of date: Role 6 is hardware validation & performance, per the deck. Gain scheduling is not in scope unless the team adds it later as an optional extension.
- Milestone dates before January: TBD at the kickoff meeting.
- PROJECT_SPEC.md and DECISIONS.md are still empty templates. Fill them in after the kickoff meeting.
- Repository: proposed as the team repo (D-006). Python 3.11+ and requirements.txt proposed (D-002).
- Workload scenarios: undefined, needs a team decision. See WORKLOAD_SCENARIOS.md.
- Ownership of the saturation block and the sensor module: see SYSTEM_ARCHITECTURE.md.

## Handoff entry
Date / owner / issue / branch / commit: TBD
What changed and why: TBD
Files / interface / units: TBD
Tests executed and actual results (or not run): TBD
Assumptions / limitations / blockers: TBD
Decisions requiring approval: TBD
Next owner and action: TBD
Student explanation / independent verification: TBD
