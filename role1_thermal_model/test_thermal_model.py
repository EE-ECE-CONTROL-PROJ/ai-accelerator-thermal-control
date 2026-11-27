
import pytest

from thermal_model import calculate_power, thermal_step

dt = 0.1
total_time = 600


@pytest.mark.parametrize("rha", [0.5, 0.7])
def test_cooling(rha):
    Td = 25.0
    Th = 25.0

    for step in range(int(total_time / dt)):
        t = step * dt
        workload = 0.3 if t < 100 else 1.0

        power = calculate_power(workload, 1.0)
        Td, Th = thermal_step(Td, Th, power, dt, rha=rha)

    # Analytical steady-state temperature
    expected_Td = 25 + 60 * (0.3 + rha)

    error = abs(expected_Td - Td)

    print(f"Rha: {rha}")
    print(f"Expected: {expected_Td:.2f} C")
    print(f"Simulated: {Td:.2f} C")
    print(f"Error: {error:.3f} C")

    assert error < 0.2, "Thermal model test failed!"

    print("TEST PASSED\n")


if __name__ == "__main__":
    test_cooling(0.5)
    test_cooling(0.7)
    print("All thermal model tests passed!")
