
from thermal_model import (
    thermal_step,
    state_space_matrices,
    output_matrices,
    TA
)


def test_state_space_matches_thermal_step():
    # Test conditions
    Td = 50.0
    Th = 40.0
    power = 60.0
    dt = 0.1
    rha = 0.5

    # Method 1: Original thermal model
    Td_next, Th_next = thermal_step(
        Td, Th, power, dt, rha=rha
    )

    # Method 2: State-space model
    A, B = state_space_matrices(rha=rha)
    C, D = output_matrices()

    x = [Td - TA, Th - TA]

    dx1 = A[0][0]*x[0] + A[0][1]*x[1] + B[0][0]*power
    dx2 = A[1][0]*x[0] + A[1][1]*x[1] + B[1][0]*power

    Td_state = TA + x[0] + dt*dx1
    Th_state = TA + x[1] + dt*dx2

    # Compare both models
    assert abs(Td_next - Td_state) < 1e-9
    assert abs(Th_next - Th_state) < 1e-9

    print("State-space consistency: PASS")

    # Check output equation
    y = C[0][0]*x[0] + C[0][1]*x[1] + D[0][0]*power

    assert abs((y + TA) - Td) < 1e-9

    print("Sensor output: PASS")


if __name__ == "__main__":
    test_state_space_matches_thermal_step()
    print("All integration tests passed!")
