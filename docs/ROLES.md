# ROLES — official role definitions
Source: AI_Accelerator_Team_Kickoff.pdf (team kickoff deck, 25 Nov 2026), slides 5–10. Where these definitions differ from the ai-accelerator-control skill's project-context.md, these win.
Team: 6 students (3 EE, 3 ECE). Owners and progress are tracked in TEAM_STATUS.md.
Each role has one owner, and everyone helps everyone.

## Role 1: Semiconductor & Thermal Modeling (owner: Sharbel)
Builds the physical behavior of the virtual GPU, not its controller.
Chain: Workload + frequency (input to the virtual chip) → Power → silicon die (heat generation) → Heatsink → ambient (heat dissipation).
- Model workload, frequency and power.
- Simulate die and heatsink temperatures.
- Derive the physical equations.
First deliverable: a tested thermal/power model in Python.
Skills: electronics, differential equations, Python. Career fit: semiconductor / hardware modeling.

## Role 2: Classical Control Engineering (owner: Wasem)
Designs algorithms that regulate GPU temperature using measured feedback.
Controllers: Threshold (changes speed at limits); P (uses current error); PI (uses current + accumulated error).
- Implement threshold, P and PI control.
- Compare their responses and stability.
- Study performance versus temperature.
First deliverable: three working controllers and comparison plots.
Skills: feedback, stability, Bode, Python. Career fit: control systems / embedded algorithms.

## Role 3: State-Space & Modern Control (owner: Ewan)
Estimates temperatures that can't be measured directly, and improves control.
Die temperature is measured; heatsink temperature is not. A state observer uses the model + power + measurement to estimate the hidden temperature, and both states are used for control.
- Build an observer for thermal states.
- Check observability and controllability.
- Design observer-based state feedback.
First deliverable: a state estimator and advanced controller.
Skills: state space, observers, pole placement. Career fit: advanced control / estimation.

## Role 4: Fault Detection & Reliability (owner: Rawi)
Detects abnormal behavior and investigates possible causes.
Residual = measured − predicted (e.g. predicted 75 °C, sensor reports 90 °C → residual 15 °C). A persistent difference can indicate a fault; it does not prove its source.
- Inject cooling failure and sensor faults.
- Use observer predictions to detect anomalies.
- Measure false alarms and detection delay.
First deliverable: a fault detector with verified test scenarios.
Skills: statistics, signals, observers, Python. Career fit: reliability / equipment monitoring.

## Role 5: Software & Simulation Engineering (owner: Emad)
Connects the engineering modules (Plant, Controllers, Observer, Fault detection) into one integrated simulator, a single runnable application.
- Define shared Python interfaces.
- Integrate modules and manage GitHub.
- Build automated software tests.
First deliverable: a runnable simulator with integration tests.
Skills: Python, Git, software testing. Career fit: software / embedded systems integration.

## Role 6: Hardware Validation & Performance (owner: Sami)
Checks whether the engineering solution works well and represents reality.
Compares controllers on: temperature (°C); power / energy (W / J); frequency / work (GHz / throughput proxy); reliability (fault response).
- Run fair comparisons under identical workloads.
- Quantify temperature, power and performance.
- Compare against real GPU logs if available.
First deliverable: benchmark plots and a validation report.
Skills: statistics, hardware, experiments, Python. Career fit: hardware / performance validation.

## How the roles connect (deck slide 11)
1 (physical model) supplies the shared plant → 2 (baseline algorithms) and 3 (state estimates) → 4 (residuals and alerts). 5 integrates all modules into the complete simulator; 6 runs comparative experiments, and its findings feed improvements back to the whole team.
