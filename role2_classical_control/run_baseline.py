"""
Step 0 check + "why we need control" baseline.

Runs the GPU at constant F_MAX (no feedback) on S1 (cold start, W = 1)
with normal and weak cooling, and compares the final temperature with
the steady-state formula:

    T_d,ss = T_a + (R_dh + R_ha) * (P_idle + K * W * (f / f_ref)^2)

Run from this folder:  python run_baseline.py
Saves: results/baseline_open_loop.png
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from plant import F_MAX, TA, RDH, RHA, RHA_WEAK, P_IDLE, K, F_REF
from controllers import ConstantFrequency
from scenarios import s1_cold_start
from simulation import run_simulation, T_REF


def steady_state(f, W, rha):
    return TA + (RDH + rha) * (P_IDLE + K * W * (f / F_REF) ** 2)


def main():
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
    os.makedirs(out_dir, exist_ok=True)

    runs = []
    for rha, label, color, style in ((RHA, "Normal cooling", "#1f4fa8", "-"),
                                     (RHA_WEAK, "Weak cooling", "#b8560b", "--")):
        log = run_simulation(ConstantFrequency(F_MAX), s1_cold_start(rha=rha))
        expected = steady_state(F_MAX, 1.0, rha)
        final = log["Td"][-1]
        print(f"{label:15s} R_ha = {rha} K/W: simulated {final:6.2f} C, "
              f"formula {expected:6.2f} C, difference {abs(final - expected):.3f} K")
        runs.append((log, label, color, style, rha))

    fig, ax = plt.subplots(figsize=(8, 4.2))
    for log, label, color, style, rha in runs:
        ax.plot(log["t"], log["Td"], style, color=color, lw=2,
                label=f"{label} (R_ha = {rha} K/W)")
        ax.annotate(f"{log['Td'][-1]:.1f} °C", (log["t"][-1], log["Td"][-1]),
                    xytext=(-4, 6), textcoords="offset points", ha="right", fontsize=9)
    ax.axhline(T_REF, color="#1d2433", lw=1, ls=":", label=f"T_ref = {T_REF:.0f} °C")
    ax.set_xlabel("time [s]")
    ax.set_ylabel("die temperature T_d [°C]")
    ax.set_title(f"No control: constant f = F_MAX = {F_MAX} GHz, W = 1 (S1, simulated)")
    ax.grid(alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    path = os.path.join(out_dir, "baseline_open_loop.png")
    fig.savefig(path, dpi=150)
    print("saved", path)


if __name__ == "__main__":
    main()
