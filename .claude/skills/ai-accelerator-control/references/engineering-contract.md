# Engineering contract — proposed starting point, not a validated design

## Plant and signals
One-node teaching model: C_th dT/dt = P_heat - (T-T_amb)/R_th. R_th [K/W], C_th [J/K], time constant R_th*C_th [s]. For fixed ambient and parameters, transfer from power to temperature deviation is R_th/(R_th*C_th*s+1). Equilibrium T = T_amb+R_th*P_heat.

Proposed two-node extension:
- C_d dT_d/dt = P_heat - (T_d-T_h)/R_dh.
- C_h dT_h/dt = (T_d-T_h)/R_dh - (T_h-T_amb)/R_ha.
- C_d,C_h > 0; R_dh,R_ha > 0. Cooling may change conductance G_ha=1/R_ha, making dynamics bilinear in state and cooling command. Linearize about an equilibrium when using LTI tools; retain nonlinear model for stress tests if relevant.
- For fixed ambient, resistances and capacitances, deviations x=[ΔT_d,ΔT_h]^T, input ΔP_heat, A=[[-1/(R_dh*C_d),1/(R_dh*C_d)],[1/(R_dh*C_h),-(1/R_dh+1/R_ha)/C_h]], B=[1/C_d,0]^T, C_y=[1,0] for die-only sensing (proposal), D=0. Ambient disturbance input [0,1/(R_ha*C_h)]^T. Re-derive for different actuators or sensors.
- Illustrative dynamic power P_dyn=alpha*C_eff*V^2*f; add justified leakage and other power as needed. Workload/activity alpha may be external. Clarify P_heat vs electrical input power, cooling energy and performance proxy; no vendor-accurate model claims. DVFS mapping, bounds and units must be defined.

## Course conventions
Course uses P(s) for plant and C(s) for controller, loop gain G(s)=P(s)C(s) (also L(s) in tutorials); use P_heat for power and C_d/C_h for thermal capacitance; use C_y or explicitly defined C for state-space output matrix. S=1/(1+L), T_cl=L/(1+L) under standard unity negative feedback. Course formula sheet uses 5% settling band and t_s≈3/(ζω_n) for its canonical second-order case; do not apply this blindly to systems with zeros or higher-order dynamics. State feedback convention in tutorial 12: u=r+Fx, closed-loop A+BF. Standard library convention u=r-Kx implies F=-K. Tutorial 13: e=x_hat-x, observer x_hat_dot=A*x_hat+B*u+H*(C*x_hat+D*u-y), error matrix A+HC. With standard innovation L_o*(y-C*x_hat-D*u), H=-L_o. Avoid using L for both loop gain and observer gain without clarification. Check signs, matrix dimensions and actual eigenvalues. Use PBH at nonnegative-real-part eigenvalues for continuous-time stabilizability/detectability; all eigenvalues for full controllability/observability. For discrete time use unit-circle criteria.

## Proposed interface — agree before implementation
Record definitive signatures in PROJECT_SPEC.md; the following are conceptual, not frozen:
- plant.step(state, applied_actuation, workload, ambient, fault, dt) -> next_state, power
- sensor.read(state, fault, rng) -> measurement
- controller.step(reference, measurement, estimate, dt) -> requested_actuation
- observer.step(measurement, applied_actuation, known_inputs, dt) -> estimate, residual
- detector.step(residual, dt) -> alarm, score
- simulator orchestrates all modules; define sample timing (measure, estimate, control, apply, propagate) and log whether each value is sampled before/after propagation. Use applied actuation in observer. Define reset, bounds, data shapes and fault schema. No uncontrolled global state or hidden random draws.

## Verification and experiments
- Unit checks, equilibrium, energy balance, positive R/C, analytical first-order step vs numerical, sample-time convergence, state-space poles/ranks, and actuator direction tests.
- Healthy nominal and varying workload; parameter uncertainty, noise, delay, saturation, and ambient changes; simulated cooling degradation (e.g. increased R_ha), sensor bias/stuck sensor, isolated and combined if justified. Fault detection thresholds tuned on healthy/training scenarios; evaluate on separate scenarios. Record onset, magnitude, duration, labels and random seed. Include no-fault trials and benign transients. No assumption that cooling and sensor faults are uniquely distinguishable.
- Compare all baselines using identical workload, constraints, initial conditions, and documented performance targets. Thermal: peak T_d, time above approved limit, RMSE tracking, recovery/settling with declared band. Energy: integral of relevant power over equal horizon (include cooling separately if modeled). Performance: defined throughput proxy and completed work; energy per unit work if work differs. Control: saturation fraction and margins if valid. FD: false alarm rate (define denominator), missed detections, detection rate, detection delay relative to onset (include misses separately). Do not fabricate numeric targets or outcomes.
- Separate local LTI stability, nonlinear saturation behavior and fault recovery; do not extrapolate beyond tested range. Log evidence and limitations. Simulation never establishes hardware safety.
