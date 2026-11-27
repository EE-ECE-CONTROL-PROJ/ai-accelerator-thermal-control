# Next meeting — open questions and clarifications
Prepared by Wasem, 25 Nov 2026. Record each answer in DECISIONS.md and PROJECT_SPEC.md.

## 1. Workload scenarios (needs a decision)
"Heavy AI workload" is our working assumption, but we haven't defined how the workload changes over time, and controllers are tested by changes. Proposed set (details in WORKLOAD_SCENARIOS.md):
- S2, heavy load + step burst: disturbance rejection, P vs PI steady-state error. Low effort, must-have, do first.
- S1, cold start under constant heavy load: warm-up, windup at f_max, overshoot. Must-have.
- S4, heavy load + cooling fault (R_ha increases): robustness and fault detection. Must-have, since fault detection is in our title.
- S3, heavy → light → heavy: optional, overlaps S1/S2.

→ Agree on the set and the priority. All controllers must be compared on the same scenarios.

## 2. Actuator
- Confirm one actuator: clock frequency f (the deck says "adjust frequency"). Is cooling/fan control out of scope?
- Define the limits f_min, f_max and their units (Hz in code, GHz only for display).

## 3. Temperature target
- The deck example uses 75 °C, and the skill's example uses 70 °C. Both are illustrative. Pick one T_ref and a max safe limit T_max.

## 4. Plant model (Sharbel, Role 1)
- Confirm the 2-node RC model (die → heatsink → ambient) and the power model P(f, workload).
- Parameters: placeholder values or sourced ones? Either is fine, but label them.
- The plant must support a custom initial state (needed for S1) and a parameter change mid-run (needed for S4).
- Sensors: is only die temperature measured, with heatsink temperature hidden? Role 3's observer depends on this.

## 5. Conventions
- Error: e = T_ref − T_meas. Positive error (chip too cool) → increase f.
- SI units everywhere; °C for temperature, K for temperature differences.

## 6. Environment and interfaces (Emad, Role 5)
- Python version (Wasem has 3.11), shared requirements.txt, private GitHub repo (use this one, or merge it into another).
- Function signatures for plant / controller / observer / detector, and the sample time dt.
- Continuous or discrete-time controllers?

## 7. Block ownership (see SYSTEM_ARCHITECTURE.md)
- Who owns the saturation block: Role 1 or Role 2?
- Is the sensor part of the plant, or a separate module so Role 4 can inject sensor faults?

## 8. Validation metrics (Sami, Role 6)
Agree now so everyone designs toward them: peak temperature, overshoot, settling time, steady-state error, time above T_max, energy (J), throughput proxy, time in saturation, fault-detection delay and false alarms.

## 9. Milestones before January
Set dates. Everything depends on the plant (Role 1), so that comes first.

## 10. Presentation and AI use
- Everyone must be able to explain every part, not just their own role. Staff will ask anyone.
- Agree that each of us records where AI tools helped, and that nobody submits code or results they can't explain.
