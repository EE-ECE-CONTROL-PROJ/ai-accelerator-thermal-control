"""Reproducible Role 3 baseline evaluation; run from repository root.

python -m role3_state_space.evaluate --output role3_results

Only the Role 3 controller is evaluated here. Scenarios are the team's
proposed S1-S4, with an ideal sensor and no detector/safe-mode intervention.
The observer starts at the simulator's true initial state and knows W.
Generated files are local outputs, not committed artifacts.
"""
import argparse
import csv
from pathlib import Path

import numpy as np
from matplotlib import pyplot as plt

from role2_classical_control.scenarios import (
    s1_cold_start, s2_burst, s3_heavy_light_heavy, s4_cooling_fault,
)
from role3_state_space.modern_control import Observer, StateFeedbackController
from simulator.loop import run_simulation

SCENARIOS = (s1_cold_start, s2_burst, s3_heavy_light_heavy, s4_cooling_fault)


def evaluate(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for factory in SCENARIOS:
        scenario = factory()
        log = run_simulation(StateFeedbackController(), scenario, observer=Observer())
        t, td = log["t"], log["Td"]
        late = t >= scenario.t_end - 60
        row = {
            "scenario": scenario.name,
            "peak_die_C": float(np.max(td)),
            "final_60s_mean_die_C": float(np.mean(td[late])),
            "final_60s_signed_error_K": float(np.mean(75 - td[late])),
            "mean_frequency_GHz": float(np.mean(log["f_applied"])),
            "max_abs_residual_K": float(np.max(np.abs(log["residual"]))),
            "heatsink_estimation_rmse_K": float(np.sqrt(np.mean((log["Th"] - log["Th_hat"])**2))),
        }
        rows.append(row)
        fig, axes = plt.subplots(3, 1, figsize=(9, 7), sharex=True)
        axes[0].plot(t, td, label="Die")
        axes[0].plot(t, log["Th"], label="Heatsink")
        axes[0].plot(t, log["Th_hat"], "--", label="Estimated heatsink")
        axes[0].axhline(75, color="gray", linestyle=":", label="Target")
        axes[0].set_ylabel("Temperature [C]")
        axes[0].legend(loc="best", ncol=2)
        axes[1].plot(t, log["f_applied"])
        axes[1].set_ylabel("Applied f [GHz]")
        axes[2].plot(t, log["residual"])
        axes[2].set_ylabel("Residual [K]")
        axes[2].set_xlabel("Time [s]")
        for ax in axes:
            ax.grid(alpha=.2)
        fig.suptitle(f"{scenario.name}: Role 3 nominal observer-based feedback")
        fig.tight_layout()
        fig.savefig(output / f"{scenario.name}.png", dpi=160)
        plt.close(fig)
    with (output / "metrics.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="role3_results")
    args = parser.parse_args()
    for row in evaluate(args.output):
        print(row)
