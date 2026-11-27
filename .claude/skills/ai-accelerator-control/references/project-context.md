# Project context | v1.0.0 | 2026-11-25

## Established context
- Title: Adaptive AI-Accelerator Power & Thermal Management with Fault Detection.
- University course: Introduction to Control Theory, Tel Aviv University. Team is planning for six Computer Engineering students.
- Project is in progress; Python simulation of accelerator power and thermal behavior, controller comparisons, cooling and sensor faults are the intended focus. No completed implementation, hardware measurements or professor approval is established by the supplied material.

## Official course notice (16 November 2026; screenshot supplied)
Optional bonus; final exam still mandatory. Teams of 5–6; up to 15 bonus points per student; top marks require a high-level engineering idea and convincing execution. Oral presentation 7–10 minutes; staff can ask questions during/after and assess creativity and understanding. Students should explain what was done and why modeling, analysis and simulations were chosen. Self-directed topic selection and execution; no hardware required; demonstrate the engineering process from idea, modeling, controller design, analysis and simulation to alternative control comparisons. Projects predominantly produced by language models whose group members cannot answer the staff's questions receive automatic zero. Registration closes 29 November 2026 at 23:59 Israel time (per notice); presentation schedule to be announced. The example GPS PLL/FLL project is motivational, not a required assignment structure.

## Proposed technical architecture (NOT locked or validated)
Software-only digital twin of a generic AI accelerator, not a proprietary Intel/NVIDIA/Apple model. Workload → power model → die/heatsink RC thermal plant → sensors → feedback/observer → actuator commands. DVFS or bounded effective compute-power/frequency and/or cooling effort are potential actuators; pick one primary controlled input first. Compare no-feedback/fixed operating policy, threshold or P/PI baseline, then gain-scheduled PI and observer-based fault detection. PID, multi-input control or performance optimization are optional only if motivated. Suggested initial temperature target of 70 °C is illustrative, not a hardware specification or team-approved requirement. Confirm with team.

## Proposed six workstreams (assign names in TEAM_STATUS)
| Role | Scope | Handoff |
|---|---|---|
| 1 | Thermal/power model | Equations, units, parameters, plant interface, validation |
| 2 | Classical control | Baseline P/PI, stability, tracking, saturation/anti-windup |
| 3 | State-space & observer | A,B,C,D, rank/PBH tests, observer gains and residual interface |
| 4 | Fault detection | Fault injection, residual features, thresholds, false alarms, detection delay |
| 5 | Simulation & integration | Shared config, orchestration, experiment logging, reproducible plots and tests |
| 6 | Adaptive control & optimization | Gain scheduling, trade-offs, robust comparative evaluation |

Roles are proposals from earlier project planning, not named assignments. Each student should understand the integrated system. Start with simplest viable model; add complexity only with a defensible benefit. Use Python/NumPy/SciPy/Matplotlib, optional python-control and pytest; actual versions and dependency list to be recorded by the team. GitHub private repository recommended for the single source of truth.
