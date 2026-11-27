# SYSTEM_ARCHITECTURE: block diagram and role ownership
Draft by Wasem (Role 2), 25 Nov 2026. Proposal only, not yet team-approved. Role definitions: ROLES.md.

## Block diagram

```mermaid
flowchart LR
    Tref([T_ref]) --> SUM((Σ))
    SUM -- "e = T_ref − T_meas" --> CTRL["Controller<br/>Role 2 (threshold/P/PI)<br/>Role 3 (state feedback)"]
    CTRL -- f_req --> SAT["Saturation<br/>f_min ≤ f ≤ f_max"]
    SAT -- "f (applied)" --> PLANT["Plant: virtual GPU<br/>Role 1"]
    WL["Workload w(t)<br/>disturbance"] --> PLANT
    FI["Fault injection<br/>Role 4"] --> PLANT
    PLANT -- T_die --> SENS["Sensor<br/>Role 1"]
    SENS -- T_meas --> SUM
    SENS -- T_meas --> OBS["Observer<br/>Role 3"]
    SAT -- "f (applied)" --> OBS
    OBS -- "estimate (T_h hat)" --> CTRL
    OBS -- residual --> FD["Fault detector<br/>Role 4"]
    subgraph SIM["Integrated simulator: Role 5"]
      SUM
      CTRL
      SAT
      PLANT
      WL
      FI
      SENS
      OBS
      FD
    end
    SIM -. logs .-> VAL["Validation & benchmarks<br/>Role 6"]
```

## Blocks, owners and signals

| Block | Owner | Inputs | Outputs | Notes |
|---|---|---|---|---|
| Summing junction | Role 2 | T_ref, T_meas | e = T_ref − T_meas | Sign convention: e > 0 → chip too cool → raise f; e < 0 → chip too hot → lower f. Requires K_p > 0 (positive thermal gain: more f → more heat). Over-temperature protection above T_max (TBD) is a separate safety layer, not part of regulation |
| Controller | Role 2 (threshold, P, PI); Role 3 (observer-based state feedback) | e (Role 3 also uses the estimate) | f_req | Role 2 controllers use T_meas only |
| Saturation | TBD (Role 1 or Role 2) | f_req | f = min(max(f_req, f_min), f_max) | Static nonlinearity. f_min and f_max are hardware properties and belong in the shared config |
| Plant: virtual GPU | Role 1 | f, w(t), faults | T_die (and T_heatsink internally) | 2-node RC thermal model + power model P(f, w) |
| Workload w(t) | Scenario set (team) | — | w(t) | Disturbance: the controller does not measure it. See WORKLOAD_SCENARIOS.md |
| Fault injection | Role 4 | scenario | plant and sensor faults | e.g. R_ha increase (cooling fault), sensor bias or stuck sensor |
| Sensor | TBD (Role 1, or a separate module) | T_die | T_meas | Only die temperature is measured; heatsink temperature is hidden |
| Observer | Role 3 | T_meas, applied f | estimate, residual | Must use the APPLIED f (after saturation), not f_req |
| Fault detector | Role 4 | residual | alarm | Measure false alarms and detection delay |
| Integrated simulator | Role 5 | all modules | runnable app + logs | Shared interfaces, units, dt, repo |
| Validation | Role 6 | logs | benchmark plots + report | Identical workloads for every controller |

## Saturation block (why it matters)
- The controller is a formula and can request any value of f. The real chip only runs within [f_min, f_max]. The saturation block clips f_req to that range.
- It is not linear: sat(2a) ≠ 2·sat(a) whenever the second value is clipped. Linear tools (transfer functions, final value theorem, root locus, Bode) are valid only while the loop stays in the linear region.
- PI anti-windup needs to know when the actuator is saturated. Freeze the integrator only when integration would push further into saturation: (f_req > f_max and e > 0) or (f_req < f_min and e < 0).
- The observer must receive the applied f, otherwise its estimate is wrong during saturation.

## Open questions for the team
1. Who owns the saturation block: Role 1 (hardware limit) or Role 2 (controller output)?
2. Is the sensor part of the Role 1 plant, or a separate module so that Role 4 can inject sensor faults cleanly?
3. Values and sources for f_min, f_max (Role 1 → PROJECT_SPEC). Proposed: 0.5 / 1.3 GHz, see D-001.
4. What is T_max, and what happens above it (emergency throttle to f_min, alarm, shutdown)? Who owns that safety layer?
5. Too hot even at f_min (with D-001 limits: cooling fault R_ha > 1.92 K/W): the controller is saturated and can do nothing more. Should Role 4 raise an alarm, and what is the response?
