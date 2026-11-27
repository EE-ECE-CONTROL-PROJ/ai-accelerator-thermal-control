
# AI Accelerator - Thermal and Power Model
# Role 1: Semiconductor & Thermal Modeling

# Power model parameters
P_IDLE = 10.0   # Idle power [W]
K = 50.0        # Dynamic power coefficient [W]
F_REF = 1.0     # Reference frequency [GHz]

# Actuator (clock frequency) limits - D-001, Proposed by Wasem 27 Nov 2026.
# Illustrative values chosen for this model, not a real GPU specification.
F_MIN = 0.5     # Minimum clock frequency [GHz]
F_MAX = 1.3     # Maximum clock frequency [GHz]


def saturate_frequency(f_requested):
    """
    Clip the requested frequency to the hardware range [F_MIN, F_MAX].

    f_requested: frequency asked for by the controller [GHz]
    returns: frequency actually applied to the GPU [GHz]

    Controllers and observers should use the returned (applied)
    frequency, not the requested one.
    """

    return min(max(f_requested, F_MIN), F_MAX)


def calculate_power(workload, frequency):
    """
    Calculate GPU power consumption.

    workload: value between 0 and 1
    frequency: GPU frequency in GHz
    returns: power in Watts
    """

    if not 0 <= workload <= 1:
        raise ValueError("Workload must be between 0 and 1")

    if frequency < 0:
        raise ValueError("Frequency cannot be negative")

    f_normalized = frequency / F_REF

    power = P_IDLE + K * workload * f_normalized**2

    return power


# Thermal model parameters
CD = 20.0       # Die thermal capacitance [J/K]
CH = 100.0      # Heatsink thermal capacitance [J/K]
RDH = 0.3       # Die-to-heatsink resistance [K/W]
RHA = 0.5        # Normal cooling [K/W]
RHA_WEAK = 0.7   # Weak cooling [K/W]
TA = 25.0       # Ambient temperature [C]



def thermal_step(Td, Th, power, dt, rha=None):
    """
    Simulate one thermal time step.

    Td: Die temperature [C]
    Th: Heatsink temperature [C]
    power: GPU power [W]
    dt: Time step [s]
    rha: Heatsink-to-air resistance [K/W]
    """

    if rha is None:
        rha = RHA

    if rha <= 0:
        raise ValueError("Thermal resistance must be positive")

    dTd = (power - (Td - Th) / RDH) / CD

    dTh = ((Td - Th) / RDH - (Th - TA) / rha) / CH

    Td_next = Td + dt * dTd
    Th_next = Th + dt * dTh

    return Td_next, Th_next


# Step 14 - State-Space Model

def state_space_matrices(rha=None):

    if rha is None:
        rha = RHA

    if rha <= 0:
        raise ValueError("Rha must be positive")

    A = [
        [-1 / (CD * RDH), 1 / (CD * RDH)],
        [1 / (CH * RDH),
         -(1 / RDH + 1 / rha) / CH]
    ]

    B = [
        [1 / CD],
        [0.0]
    ]

    return A, B

# Step 15 - State-Space Output Matrices

def output_matrices():
    """
    Output: Die temperature relative to ambient.

    y = C*x + D*u
    Actual die temperature = y + TA
    """

    C = [[1.0, 0.0]]
    D = [[0.0]]

    return C, D




if __name__ == "__main__":

    # Test 1: 30% workload
    P1 = calculate_power(0.3, 1.0)

    # Test 2: 100% workload
    P2 = calculate_power(1.0, 1.0)

    # Test 3: Reduced frequency
    P3 = calculate_power(1.0, 0.894)

    print("30% Workload:", round(P1, 2), "W")
    print("100% Workload:", round(P2, 2), "W")
    print("Reduced Frequency:", round(P3, 2), "W")

    # Test thermal model
    Td = 25.0
    Th = 25.0
    dt = 0.1

    power = calculate_power(0.3, 1.0)

    Td, Th = thermal_step(Td, Th, power, dt)

    print("Die Temperature:", round(Td, 3), "C")
    print("Heatsink Temperature:", round(Th, 3), "C")


    # Step 9 - Full Thermal Simulation

    Td = 25.0
    Th = 25.0

    dt = 0.1
    total_time = 600.0

    for step in range(int(total_time / dt)):

        t = step * dt

        # Workload change at 100 seconds
        if t < 100:
            workload = 0.3
        else:
            workload = 1.0

        frequency = 1.0

        # Calculate power
        power = calculate_power(workload, frequency)

        # Update temperatures
        Td, Th = thermal_step(Td, Th, power, dt)

    print("\n--- Full Simulation Results ---")
    print(f"Final Die Temperature: {Td:.2f} C")
    print(f"Final Heatsink Temperature: {Th:.2f} C")

    A, B = state_space_matrices()

    print("\n--- State-Space Matrices ---")
    print("A =", A)
    print("B =", B)

    C, D = output_matrices()

    print("\n--- Output Matrices ---")
    print("C =", C)
    print("D =", D)


