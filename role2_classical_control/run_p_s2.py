"""
P controller on S2: compare Wasem's predicted steady-state error with the simulation.

Prediction (linear model around W0 = 0.8, normal cooling, see STUDY_NOTES §11):
    e_ss = - dW * P_T(0) * d / (1 + Kp * g * P_T(0))
    with P_T(0) = 0.8 K/W, g = 91.65 W/GHz, d = 65.6 W, dW = 0.2

Run from this folder:  python run_p_s2.py
Saves: results/p_controller_s2.png
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from plant import RHA, RDH, K, F_REF
from controllers import PController, operating_frequency
from scenarios import s2_burst, T_EVENT
from simulation import run_simulation, T_REF

W0, DW = 0.8, 0.2
KP_VALUES = [0.05, 0.13, 0.5, 2.0]   # GHz/K, for comparison only


def predicted_ess(Kp, f0):
    PT0 = RDH + RHA
    g = 2 * K * W0 * f0 / F_REF ** 2
    d = K * (f0 / F_REF) ** 2
    return -DW * PT0 * d / (1 + Kp * g * PT0)


def main():
    f0 = operating_frequency(W0, RHA, T_REF)
    print(f"f0 = {f0:.4f} GHz (W0 = {W0}, R_ha = {RHA})")
    print(f"{'Kp [GHz/K]':>11} {'e before burst':>15} {'predicted e_ss':>15} {'simulated e_ss':>15} {'f after [GHz]':>14} {'saturated?':>10}")

    runs = []
    for Kp in KP_VALUES:
        log = run_simulation(PController(Kp, f0), s2_burst(w0=W0, dw=DW))
        before = log["e"][log["t"] < T_EVENT][-1]
        after = log["e"][-1]
        sat = (log["f_req"] != log["f_applied"])[log["t"] > T_EVENT].any()
        print(f"{Kp:>11} {before:>15.3f} {predicted_ess(Kp, f0):>15.3f} {after:>15.3f} {log['f_applied'][-1]:>14.3f} {str(sat):>10}")
        runs.append((Kp, log))

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
    os.makedirs(out_dir, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    colors = ["#9db8e8", "#5b86d6", "#1f4fa8", "#0f2a5c"]
    for (Kp, log), c in zip(runs, colors):
        m = log["t"] >= T_EVENT - 50
        ax.plot(log["t"][m] - T_EVENT, log["Td"][m], color=c, lw=2, label=f"Kp = {Kp} GHz/K")
        ax.annotate(f"{log['Td'][-1]:.2f} °C", (log["t"][-1] - T_EVENT, log["Td"][-1]),
                    xytext=(-4, 4), textcoords="offset points", ha="right", fontsize=8.5)
    ax.axhline(T_REF, color="#1d2433", lw=1, ls=":", label="T_ref = 75 °C")
    ax.set_xlabel("time since burst [s]")
    ax.set_ylabel("die temperature T_d [°C]")
    ax.set_title(f"P controller, S2 burst W {W0} → {W0 + DW} (simulated)")
    ax.grid(alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right", ncol=2, fontsize=9)
    fig.tight_layout()
    path = os.path.join(out_dir, "p_controller_s2.png")
    fig.savefig(path, dpi=150)
    print("saved", path)


if __name__ == "__main__":
    main()
