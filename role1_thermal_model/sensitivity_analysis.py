
import matplotlib.pyplot as plt
from thermal_model import calculate_power, thermal_step, TA, RDH

# Simulation settings
dt = 0.1
total_time = 600

workload = 1.0
frequency = 1.0

power = calculate_power(workload, frequency)

# Different cooling conditions
rha_values = [0.4, 0.5, 0.6, 0.7, 0.8]

simulated = []
theoretical = []

for rha in rha_values:

    Td = TA
    Th = TA

    for step in range(int(total_time / dt)):
        Td, Th = thermal_step(
            Td, Th, power, dt, rha=rha
        )

    expected = TA + power * (RDH + rha)

    simulated.append(Td)
    theoretical.append(expected)

    print(
        f"Rha={rha:.1f}: "
        f"Simulated={Td:.2f} C, "
        f"Expected={expected:.2f} C"
    )

# Critical cooling resistance
T_target = 75
rha_critical = (T_target - TA) / power - RDH

print(f"\nCritical Rha: {rha_critical:.4f} K/W")

# Plot
plt.figure(figsize=(9, 6))

plt.plot(rha_values, simulated, 'bo-',
         label='Simulated Temperature')

plt.plot(rha_values, theoretical, 'r--',
         label='Theoretical Steady State')

plt.axhline(75, color='black',
            linestyle=':', label='Target: 75 C')

plt.axvline(rha_critical, color='green',
            linestyle='--', label='Critical Rha')

plt.xlabel('Thermal Resistance Rha [K/W]')
plt.ylabel('Die Temperature [C]')
plt.title('Thermal Sensitivity Analysis')

plt.legend()
plt.grid(True)
plt.tight_layout()

plt.savefig('sensitivity_analysis.png', dpi=300)
plt.show()
