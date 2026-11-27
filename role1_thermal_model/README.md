
# AI Accelerator - Thermal and Power Model

## Role 1: Semiconductor & Thermal Modeling

### 1. Objective

Develop a simplified physical model of an AI accelerator
that describes electrical power consumption and heat transfer.

The model provides the physical system (plant) for the
control, state estimation, and fault detection modules.

### 2. Power Model

P = P_idle + K * W * (f / f_ref)^2

Parameters:
- P_idle = 10 W
- K = 50 W
- W = workload (0 to 1)
- f = operating frequency [GHz]
- f_ref = 1 GHz

This is a simplified educational power model.

Actuator limits (D-001, Proposed 27 Nov 2026, illustrative):
- F_MIN = 0.5 GHz
- F_MAX = 1.3 GHz

saturate_frequency(f_requested) clips the controller's requested
frequency to [F_MIN, F_MAX]. Controllers and observers use the
returned (applied) frequency.

### 3. Thermal Model

The model contains two thermal states:

- Td: Die temperature [C]
- Th: Heatsink temperature [C]

Die equation:

Cd * dTd/dt = P - (Td - Th)/Rdh

Heatsink equation:

Ch * dTh/dt = (Td - Th)/Rdh - (Th - Ta)/Rha

### 4. Model Parameters

| Parameter | Value | Unit |
|---|---|---|
| Cd | 20 | J/K |
| Ch | 100 | J/K |
| Rdh | 0.3 | K/W |
| Rha (normal) | 0.5 | K/W |
| Rha (weak) | 0.7 | K/W |
| Ta | 25 | Celsius |

All parameters are illustrative, not calibrated
to a particular physical GPU.

### 5. State-Space Representation

Define:

x1 = Td - Ta
x2 = Th - Ta

State equation:

dx/dt = A*x + B*P

Output equation:

y = C*x + D*P

The measured output is the die temperature
relative to ambient.

Actual die temperature = y + Ta

### 6. Validation

Tests performed:
- Power consumption calculations
- Steady-state thermal verification
- MATLAB vs Python comparison
- Normal vs weak cooling comparison
- State-space consistency test
- Sensor output test

All implemented tests passed.

### 7. Python Interface

thermal_model.py provides:

calculate_power(workload, frequency)
    Returns electrical power in Watts.

saturate_frequency(f_requested)
    Returns the applied frequency, clipped to [F_MIN, F_MAX] [GHz].

thermal_step(Td, Th, power, dt, rha=None)
    Returns updated die and heatsink temperatures.

state_space_matrices(rha=None)
    Returns matrices A and B.

output_matrices()
    Returns matrices C and D.

The default Rha is 0.5 K/W (normal cooling).
Weak cooling can be simulated using rha=0.7 K/W.

### 8. Model Assumptions and Limitations

- Two lumped thermal components.
- Constant ambient temperature.
- Electrical power is treated as heat generation.
- Constant thermal resistances and capacitances.
- Simplified frequency-power relationship.
- No spatial temperature distribution.
- No real GPU calibration.

### 9. Conclusion

The developed model reproduces the expected thermal
behavior of a simplified AI accelerator.

It can serve as the plant for classical controllers,
state observers, and cooling fault simulations.
