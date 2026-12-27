# Adaptive AI-Accelerator Power & Thermal Management with Fault Detection

Team bonus project, Introduction to Control Theory, Tel Aviv University (semester A 2026–27).

A virtual AI accelerator (GPU) simulated in Python, not a physical chip or a trained AI model. We regulate the chip temperature by adjusting the clock frequency, compare classical and state-space controllers, and detect cooling and sensor faults.

> Status: simulation implementation and validation are complete for the submitted D-014 experiments. See the committed result tables and report reproduction instructions. Items marked "proposal" in `docs/` still need team approval.

## Team

| Role | Workstream | Owner |
|---|---|---|
| 1 | Semiconductor & thermal modeling | Sharbel |
| 2 | Classical control (threshold, P, PI) | Wasem |
| 3 | State-space & modern control (observer, state feedback) | Ewan |
| 4 | Fault detection & reliability | Rawi |
| 5 | Software & simulation integration | Emad |
| 6 | Hardware validation & performance | Sami |

Each role has one owner, and everyone helps everyone. Full definitions: [docs/ROLES.md](docs/ROLES.md).

## Documents

| File | What it is | Status |
|---|---|---|
| [docs/TEAM_STATUS.md](docs/TEAM_STATUS.md) | Owners, progress, dependencies, open items | Live |
| [docs/ROLES.md](docs/ROLES.md) | Official role definitions (from the kickoff deck) | Agreed |
| [docs/SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) | Block diagram, signals, who owns which block | Proposal |
| [docs/WORKLOAD_SCENARIOS.md](docs/WORKLOAD_SCENARIOS.md) | Test scenarios S1–S4 with effort and relevance | Proposal |
| [docs/MEETING_AGENDA.md](docs/MEETING_AGENDA.md) | Open questions for the next meeting | For discussion |
| [docs/DEFENSE_PREP.md](docs/DEFENSE_PREP.md) | Likely presentation questions, by block and topic | Draft |
| [docs/STUDY_NOTES.pdf](docs/STUDY_NOTES.pdf) | Concepts, model, derivations, figures and self-check questions, for learning and defense prep (plain text: [STUDY_NOTES.md](docs/STUDY_NOTES.md)) | Living |
| [docs/PROJECT_SPEC.md](docs/PROJECT_SPEC.md) | The single technical spec: model, units, targets, interfaces | Proposal (interfaces by Role 5) |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Log of team decisions | D-001 to D-008 proposed |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Branches, pull requests, reviews | Proposal |
| [docs/EXPERIMENT.md](docs/EXPERIMENT.md) | Template for each simulation experiment | Template |

## Source of truth
Official course notices > `DECISIONS.md` > `PROJECT_SPEC.md` > `TEAM_STATUS.md` > the AI skill's proposed defaults. Change the spec and decisions first, then code.

## Conventions (proposed)
- Error: `e = T_ref − T_meas`. Positive error (chip too cool) → increase frequency.
- SI units in code: s, W, J, GHz. Temperature in °C, temperature differences in K.
- The observer and anti-windup use the applied frequency (after saturation), not the requested one.

## AI assistant setup (optional)
The team's AI skill is in `.claude/skills/ai-accelerator-control/`.
- **Claude Code:** picks it up automatically from this folder. Use `/ai-accelerator-control` or ask for the skill by name.
- **Claude web/desktop:** zip the `ai-accelerator-control` folder and upload it on the Skills page (Plugins section in the desktop app).
- Course rule: projects mostly produced by AI that the team can't explain get zero. Use AI to learn and check, record where it helped, and make sure you can explain everything you commit.

## Course materials
TAU course PDFs (tutorials, formula sheet, syllabus) are not in this repo and are git-ignored. Share them only inside the team.

## Setup and tests
    python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    pytest                                                # runs every role's tests from the repo root

## Rebuild every figure and the results table
    python run_all.py              # ~2 min; everything lands in figures/ (not committed)
    python run_all.py --quick      # ~10 s; skips Role 6's noise and reliability sweeps
    python run_all.py --list       # which script makes which figure

`figures/results_table.md` is the comparison table (overshoot, steady-state error, max T_d,
average power, detection delay), generated from the CSVs, never typed by hand.
`figures/manifest.json` records the git commit and package versions. CI runs the full command on
every PR and attaches `figures/` to the run.

## Reproduce the research report

The [report reproduction package](report_reproduction/README.md) replays the supplementary experiments and generates the 21-page report, including its exact vector figure definitions. It uses the D-014 controller configuration and validates the regenerated data against the report reference. The report-specific dependencies are optional for the standard simulator.

    python -m pip install -r report_reproduction/requirements.txt
    python -m report_reproduction.finalize --rebuild

The output PDF, full simulation logs and ZIP stay under `report_reproduction/results/`. No student IDs or large raw result files are tracked. The historical `role4_fault_detection/validate_pi.py` preserves the original PI gains; use Role 6 reliability for the retuned report.

## Code layout
| Folder / file | Owner | What |
|---|---|---|
| `role1_thermal_model/` | Role 1, Sharbel | plant: power model, thermal step, saturation, state-space matrices |
| `role2_classical_control/` | Role 2, Wasem | controllers (threshold, P, PI), scenarios S1–S4, simulation loop |
| `role3_state_space/` | Role 3, Ewan | observer, observer-based state feedback |
| `role4_fault_detection/` | Role 4, Rawi | fault injection, residual detector |
| `role6_validation/` | Role 6, Sami | benchmarks, comparison plots, validation report |
| `params.py` | whole team (proposal D-010) | every shared number: plant parameters, frequency limits, T_ref, dt |
| `simulator/` | Role 5, Emad | shared simulation loop (from Wasem's), sensor, observer and detector slots |
| `run_all.py`, `tests/`, `requirements.txt`, `pytest.ini`, `.github/workflows/`, `CONTRIBUTING.md` | Role 5, Emad | integration tests, environment, CI, Git rules |
| `docs/PROJECT_SPEC.md`, `docs/DECISIONS.md` | whole team (Role 5, Emad, keeps them up to date) | spec and decisions; changes need team approval |

Interfaces every module follows: [PROJECT_SPEC.md §4–6](docs/PROJECT_SPEC.md).
