# Role 4 PI validation

This is the historical PI configuration (Kp=0.5, Ki=0.12). For the D-014
retuned PI and the detector-selection comparison, see
[PI_DETECTOR_REVIEW.md](PI_DETECTOR_REVIEW.md). The original runner and table
below are preserved for reproducibility.

The adaptive mean detector detected all 100 injected faults, with zero early alarms. Zero of 20 healthy runs raised an alarm. Each run lasted 800 simulated seconds. The counts describe these seeds and scenarios.

| Scenario | Fault onset (s) | Runs with false alarms | Detected | Median delay (s) | Longest delay (s) | Highest die temperature through alarm (°C) |
|---|---:|---:|---:|---:|---:|---:|
| Healthy | — | 0/20 | — | — | — | — |
| Sensor bias +5°C | 500 | 0/20 | 20/20 | 0.30 | 0.50 | 75.30 |
| Frozen sensor | 500 | 0/20 | 20/20 | 1.20 | 17.50 | 76.11 |
| Mild cooling failure | 500 | 0/20 | 20/20 | 17.40 | 20.40 | 75.96 |
| Mild cooling failure | 600 | 0/20 | 20/20 | 15.80 | 20.10 | 75.99 |
| Severe cooling failure | 600 | 0/20 | 20/20 | 9.35 | 10.60 | 76.09 |

The test uses full workload, cold start, seeds 400–419 and a 0.1 s time step. The sensor noise standard deviation steps from 0.3 to 1.0°C at 500 s. Cooling resistance steps from 0.5 to 0.7 or 2.2 K/W. PI gains are Kp=0.5, Ki=0.12, f0=1.146 with anti-windup. Safe mode is disabled to measure detection alone. The observer and detector run with their defaults.

The first latched alarm determines the outcome. An alarm during a healthy run or before fault onset counts as a false alarm. A fault run with no alarm counts as a miss. Delay is first alarm time minus injection time. Peak temperature uses the true simulated die temperature from injection through the first alarm, inclusive, and reports the maximum across detections. In seed 414 the sensor froze near the 75°C target and took 17.5 s to detect. The project spec leaves the maximum acceptable delay and die-temperature limit open.

## Reproduce

From an existing clone with the project Python dependencies installed, run the following commands. The disposable worktree combines the tested simulator and PI revision with the observer and detector revisions from their respective PRs.

```sh
git fetch origin
git worktree add --detach ../role4-pi-validation cb391e0fd4c162ba2087d2229ce61cc986ad3081
cd ../role4-pi-validation
git restore --source=d90c07b12e1be6aba2250a5bac69d97e08d0330f -- role3_state_space/modern_control.py
git restore --source=4b4546890805231d49bee96e216acb48c91ee138 -- role4_fault_detection/detector.py role4_fault_detection/validate_pi.py
python -m role4_fault_detection.validate_pi
```

The runner prints one CSV row per scenario. The observer uses SciPy.
