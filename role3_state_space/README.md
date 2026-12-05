# Role 3 — State-space and modern control

Draft baseline for team review. AI assisted with implementation, tests and documentation; the role owner must independently verify and explain the derivations before submission.

## Run
From repository root: `pytest -q role3_state_space`.
The existing pytest.ini does not discover this folder by default; Role 5 must approve adding it to testpaths before merge. Do not alter shared configuration without approval.

## Model and interfaces
Uses Role 1's nominal A,B,C,D directly. x=[Td-Ta,Th-Ta] in K, input P in W, y=Td-Ta.
Observer.reset(Td0,Th0) and update(T_meas,f_applied,W,dt) return absolute temperatures in Celsius.
The first sample receives None for frequency; later calls use previous applied frequency and cached previous workload, matching the plant step. Workload availability is a proposed assumption (§4.4), not an accepted team decision.
The estimate returned is the current prior estimate; the residual remains available to Role 4. No true hidden temperature is used after reset. Shared simulator currently initializes the observer with true initial states; the standalone test deliberately uses a wrong guess.

## Theory
- Kalman matrices: Qc=[B,AB], Qo=[C;CA]. Both have rank 2.
- Observer: dxhat/dt=A*xhat+B*P+L*(y-C*xhat). Error dynamics A-L*C. Course tutorial 13 uses H=-L.
- State feedback: P_req=P_eq-Kx*(xhat-x_eq). Nominal poles of A-B*Kx; course tutorial 12 uses F=-Kx.
- P_eq=(Tref-Ta)/(Rdh+Rha), x_eq=-A^(-1)*B*P_eq. The requested power is mapped to frequency using the nominal workload, not live workload. Simulator applies frequency limits.
- Separation principle: nominal unsaturated linear closed-loop poles are the union of controller and observer poles; this is not a global proof for the nonlinear saturated system.
- Forward Euler maps a continuous pole p to 1+dt*p. Default dt=0.1 s.
- Illustrative design poles: controller (-0.08,-0.25), observer (-0.4,-0.6) per second. These are initial design choices, not optimized or approved.

## Limitations / next decisions
Nominal cooling model only; under cooling or sensor faults the estimates may be biased, which is relevant for Role 4. Observer assumes known workload; controller assumes W=1 when inverting the power map, so workload mismatch creates tracking offset. No integral action or global stability guarantee. Frequency saturation and unreachable setpoints are handled by the simulator, not eliminated by pole placement. Compare against Role 2 on identical scenarios before making performance claims.

Example:
```python
from role3_state_space.modern_control import Observer, StateFeedbackController
from role2_classical_control.scenarios import s1_cold_start
from simulator.loop import run_simulation
log = run_simulation(StateFeedbackController(), s1_cold_start(), observer=Observer())
```

## Reproducible baseline evaluation
Run `python -m role3_state_space.evaluate --output role3_results` from the repository root. This creates S1–S4 plots and metrics.csv locally using the shared simulator and proposed scenarios, with ideal sensor and no fault detector/safe mode. It does not claim superiority over classical controllers. Workload and fault intervals remain proposed; the last 60 s mean is not a guarantee of tracking throughout each scenario. Cooling mismatch may produce small persistent residuals due to observer correction; Role 4 must calibrate thresholds and test noise and fault variants before claiming fault detection.
