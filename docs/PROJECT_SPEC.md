# PROJECT_SPEC
Version: 0.1 (proposal) | Date: 27 Nov 2026 | Approved by: not yet

Sections 3 to 8 are a **proposal by Emad (Role 5)**, written to match the code already on `main`
(Role 1 `thermal_model.py`, Role 2 `simulation.py` and `controllers.py`). Nothing here is frozen
until the team approves it and the matching entry in DECISIONS.md is marked Accepted.
Sections marked TBD belong to other roles and are left for them.

## 1. Objective and scope
- Project objective and scope: see README and ROLES.md.
- Course requirements / latest notice: TBD
- Research question and baseline hypotheses: TBD

## 2. Plant (Role 1, Sharbel)
- Model: 2-node RC network, die → heatsink → ambient. Code: `role1_thermal_model/thermal_model.py`.
  - `C_d dT_d/dt = P − (T_d − T_h)/R_dh`
  - `C_h dT_h/dt = (T_d − T_h)/R_dh − (T_h − T_a)/R_ha`
  - Power: `P = P_idle + K · W · (f / f_ref)²`, workload W in [0, 1].
- Parameters and sources: values in `params.py` at the repo root (proposal D-009), re-exported by `thermal_model.py`; sources and uncertainty TBD (Role 1).
- State-space form: `state_space_matrices(rha)` and `output_matrices()`, states `x = [T_d − T_a, T_h − T_a]`.

## 3. Inputs, outputs, actuator and constraints
| Signal | Symbol in code | Unit | Notes |
|---|---|---|---|
| Actuator: clock frequency (requested) | `f_req` | GHz | controller output, any real value |
| Actuator: clock frequency (applied) | `f_applied` | GHz | `saturate_frequency(f_req)`, in [F_MIN, F_MAX] |
| Workload (disturbance) | `W` | – (0..1) | not measured by the controller |
| Cooling resistance | `rha` | K/W | changes mid-run in cooling-fault scenarios |
| Die temperature (true) | `Td` | °C | |
| Heatsink temperature (true, hidden) | `Th` | °C | not measured; Role 3 estimates it |
| Die temperature (measured) | `T_meas` | °C | today an ideal sensor: `T_meas = Td` |
| Power | `P` | W | computed from W and `f_applied` |

- Limits: F_MIN = 0.5 GHz, F_MAX = 1.3 GHz (D-001, Proposed).
- Units in code: GHz for frequency, because every module already uses it (D-003, Proposed).
  Everything else SI; temperature in °C, temperature differences in K.

## 4. Module interfaces
Rule: each role writes its module to these signatures, so the simulator can run any combination
without anyone editing anyone else's code.

### 4.1 Plant (Role 1, Sharbel), already on main
```python
calculate_power(workload, frequency) -> power_W
thermal_step(Td, Th, power, dt, rha=None) -> (Td_next, Th_next)
saturate_frequency(f_requested) -> f_applied
state_space_matrices(rha=None) -> (A, B)
output_matrices() -> (C, D)
```
Other modules import the plant only through `role2_classical_control/plant.py` today. Once the
layout in section 8 is agreed, that single import point moves to the shared simulator.

### 4.2 Controller (Role 2, Wasem; Role 3, Ewan), already on main
```python
class Controller:
    name: str
    def reset(self) -> None                         # before every run: clear integrators, memory
    def update(self, T_ref, T_meas, dt) -> f_req    # every sample; returns requested f [GHz]
    def applied(self, f_applied) -> None            # told the frequency the GPU actually got
```
- Sign: `e = T_ref − T_meas`; e > 0 (too cool) → raise f.
- Return the requested value; the simulator saturates it.
- Same inputs after `reset()` must give the same outputs (no hidden randomness or globals).
- **Proposed extension for Role 3 (Ewan)** (D-004): `update(self, T_ref, T_meas, dt, x_hat=None)`.
  `x_hat = [Td_hat, Th_hat]` in °C, or None when no observer runs. Role 2 controllers ignore it,
  so adding it breaks nothing.

### 4.3 Sensor (to write; owner TBD, see SYSTEM_ARCHITECTURE Q2)
Proposal: a separate module, so Role 4 can inject sensor faults without touching the plant.
```python
class Sensor:
    def reset(self, seed=0) -> None
    def read(self, Td, t) -> T_meas                 # °C; noise, bias, stuck value live here
```
Until it exists, the simulator uses the ideal sensor `T_meas = Td`.

### 4.4 Observer (Role 3, Ewan, to write)
```python
class Observer:
    def reset(self, Td0, Th0) -> None               # initial guess, °C
    def update(self, T_meas, f_applied, W, dt) -> x_hat   # [Td_hat, Th_hat] in °C
```
- Uses the **applied** frequency, never `f_req` (SYSTEM_ARCHITECTURE).
- Open question: may the observer use W? A real GPU knows its own power draw, so giving it
  W (or the power P) is defensible. Without it the observer cannot tell a load change from a
  fault. Decide with Roles 3 and 4.

### 4.5 Fault detector (Role 4, Rawi, to write)
```python
class Detector:
    def reset(self) -> None
    def update(self, residual, dt) -> alarm         # bool
```
- `residual = T_meas − Td_hat` (measured minus predicted), computed by the simulator.
- Thresholds and persistence counts are tuned on fault-free scenarios and recorded here.

### 4.6 Scenarios (team; code in `role2_classical_control/scenarios.py` today)
A `Scenario` has `name, description, t_end, workload(t), rha(t), Td0, Th0`.
Proposed addition for Role 4: `sensor_fault(t) -> None | ("bias", K) | ("stuck",)`.

## 5. Order inside one time step
dt = 0.1 s (team assumption). The plant uses forward Euler with the same dt.

Code: `simulator/loop.py` (shared simulator, Role 5, built from Wasem's loop; `role2_classical_control/simulation.py` now re-exports it).

Without an observer or detector it runs exactly these steps, as Wasem's original loop did:
```
1. measure    T_meas = Td                         (sampled BEFORE the plant moves)
2. control    f_req = controller.update(T_ref, T_meas, dt)
3. saturate   f_applied = saturate_frequency(f_req); controller.applied(f_applied)
4. power      P = calculate_power(W(t), f_applied)
5. plant      (Td, Th) = thermal_step(Td, Th, P, dt, rha(t))
```
With an observer and detector plugged in (D-005; implemented, slots tested with fake modules):
```
1. measure    T_meas = sensor.read(Td, t)
2. estimate   x_hat = observer.update(T_meas, f_applied_prev, W(t), dt)
3. detect     residual = T_meas − x_hat[0];  alarm = detector.update(residual, dt) or alarm
4. control    f_req = controller.update(T_ref, T_meas, dt, x_hat)
5. saturate   f_applied = saturate_frequency(f_req);  if alarm: safe-mode response (TBD, Role 4)
              controller.applied(f_applied)
6. power      P = calculate_power(W(t), f_applied)
7. plant      (Td, Th) = thermal_step(Td, Th, P, dt, rha(t))
```
Why this order: the controller uses the newest estimate and alarm; the observer and anti-windup
use what the chip actually got; the plant only ever sees the saturated frequency.

## 6. Log schema
`run_simulation(...)` returns a dict of numpy arrays, one value per time step, same keys for
every run (Sami's (Role 6) plots and tables depend on these names):

| Key | Unit | Meaning |
|---|---|---|
| `t` | s | time |
| `Td`, `Th` | °C | true temperatures (before the plant step) |
| `T_meas` | °C | measured die temperature |
| `e` | K | `T_ref − T_meas` |
| `f_req`, `f_applied` | GHz | requested and applied frequency |
| `P` | W | power |
| `W` | – | workload |
| `rha` | K/W | cooling resistance |

Also logged by the shared simulator: `Td_hat`, `Th_hat` (°C, NaN without an observer), `residual` (K, 0 without an observer), `alarm` (bool, latched).
New keys may be added; existing keys are never renamed or removed without a decision.

## 7. Targets and evaluation (other roles)
- Temperature target/limit: T_ref = 75 °C (team assumption); T_max TBD.
- Fault schema and detection criteria: TBD (Role 4).
- Workloads / seeds: S1–S4 proposal in WORKLOAD_SCENARIOS.md. Any random draw uses an explicit seed.
- Baselines and metrics: TBD (Role 6, see MEETING_AGENDA §8).

## 8. Repository and environment
- Repo: https://github.com/wasembkriya/ai-accelerator-thermal-control (team repo, D-006 Proposed).
- Python 3.11+, `pip install -r requirements.txt`, then `pytest` from the repo root runs every test.
- CI: GitHub Actions runs `pytest` on every pull request (`.github/workflows/tests.yml`).
- Layout: one folder per role (`role1_thermal_model/`, `role2_classical_control/`, …), `simulator/`
  for the shared loop and sensor (Role 5), and `tests/` for Role 5 integration tests.
- Git rules: CONTRIBUTING.md.

## 9. Milestones
TBD at the next meeting (team target: finish before January 2027).
