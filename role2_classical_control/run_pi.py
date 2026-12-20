"""
PI controller vs P on S1, S2 and S4 (simulated, ideal sensor).

Design (Wasem, 18 Dec 2026, D-014): Kp = 0.25 GHz/K, Ki = 0.06 GHz/(K*s),
f0 = 1.146 GHz, conditional-clamping anti-windup. Retuned from 0.5 / 0.12 (D-011)
for the agreed 0.3 K sensor noise. The P controller keeps Kp = 0.5 GHz/K.

Run from this folder:  python run_pi.py
Prints a metrics table and saves:
    results/pi_s1_antiwindup.png   cold start: P, PI without and with anti-windup
    results/pi_s2.png              burst: P vs PI
    results/pi_s4.png              cooling fault: P vs PI
"""

import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from plant import RHA
from controllers import PController, PIController, operating_frequency
from scenarios import s1_cold_start, s2_burst, s4_cooling_fault, T_EVENT
from simulation import run_simulation, T_REF
from run_compare import W0, KP_P, KP_PI, KI  # one place for the gains

# Categorical slots 1-3 of the dataviz reference palette (validated for colour-blind
# separation). Each line also has its own dash style and a direct label, so identity
# never depends on colour alone.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#1d2433", "#6b7280", "#e5e7eb"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def controllers(f0):
    return {
        "P": PController(KP_P, f0),
        "PI, no anti-windup": PIController(KP_PI, KI, f0, anti_windup=False),
        "PI": PIController(KP_PI, KI, f0),
    }


def settle_time(t, y, band):
    """Last time |y| > band, i.e. from then on y stays inside the band."""
    out = np.where(np.abs(y) > band)[0]
    if len(out) == 0:
        return 0.0
    return np.nan if out[-1] + 1 >= len(t) else t[out[-1] + 1]


def style_axes(ax, title, xlabel):
    ax.set_title(title, color=INK, fontsize=11, loc="left")
    ax.set_xlabel(xlabel, color=MUTED)
    ax.set_ylabel("die temperature T_d [°C]", color=MUTED)
    ax.grid(color=GRID, lw=0.8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED)
    ax.axhline(T_REF, color=INK, lw=1, ls=":", label="T_ref = 75 °C")


def plot(runs, t_shift, window, title, fname, ylim=None):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    styles = {"P": (BLUE, "-"), "PI, no anti-windup": (ORANGE, "--"), "PI": (AQUA, "-")}
    for name, log in runs.items():
        color, ls = styles[name]
        m = (log["t"] >= window[0]) & (log["t"] <= window[1])
        t = log["t"][m] - t_shift
        ax.plot(t, log["Td"][m], color=color, ls=ls, lw=2, label=name)
        if name == "PI, no anti-windup":      # label its peak: that is the point of the plot
            k = np.argmax(log["Td"][m])
            ax.annotate(f"{name}: peak {log['Td'][m][k]:.1f} °C", (t[k], log["Td"][m][k]),
                        xytext=(6, 0), textcoords="offset points", ha="left", va="center",
                        fontsize=8.5, color=INK)
        else:                                  # P above its line, PI below, so they never collide
            dy = 5 if name == "P" else -12
            ax.annotate(f"{name}: {log['Td'][m][-1]:.2f} °C", (t[-1], log["Td"][m][-1]),
                        xytext=(-4, dy), textcoords="offset points", ha="right",
                        fontsize=8.5, color=INK)
    style_axes(ax, title, "time since event [s]" if t_shift else "time [s]")
    if ylim:
        ax.set_ylim(*ylim)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, fname), dpi=150)
    plt.close(fig)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    f0 = operating_frequency(W0, RHA, T_REF)
    print(f"f0 = {f0:.4f} GHz, P: Kp = {KP_P} GHz/K, PI: Kp = {KP_PI} GHz/K, Ki = {KI} GHz/(K*s), PI zero at {KI / KP_PI:.2f} rad/s\n")

    s1 = {n: run_simulation(c, s1_cold_start()) for n, c in controllers(f0).items()}
    s2 = {n: run_simulation(c, s2_burst(w0=W0, dw=0.2)) for n, c in controllers(f0).items() if n != "PI, no anti-windup"}
    s4 = {n: run_simulation(c, s4_cooling_fault()) for n, c in controllers(f0).items() if n != "PI, no anti-windup"}

    print(f"{'S1 cold start':<22} {'overshoot [K]':>13} {'settle ±0.5 K':>14} {'settle ±0.05 K':>15} {'final e [K]':>12}")
    for n, log in s1.items():
        e = T_REF - log["Td"]
        ts1, ts2 = settle_time(log["t"], e, 0.5), settle_time(log["t"], e, 0.05)
        print(f"{n:<22} {max(0.0, log['Td'].max() - T_REF):13.3f} {ts1:13.0f}s "
              f"{('never' if np.isnan(ts2) else f'{ts2:.0f}s'):>15} {log['e'][-1]:12.4f}")

    for label, runs in (("S2 burst", s2), ("S4 cooling fault", s4)):
        print(f"\n{label:<22} {'peak rise [K]':>13} {'|e|<0.05 K after':>17} {'final e [K]':>12}")
        for n, log in runs.items():
            m = log["t"] >= T_EVENT
            t05 = settle_time(log["t"][m] - T_EVENT, log["e"][m], 0.05)
            print(f"{n:<22} {log['Td'][m].max() - T_REF:13.3f} "
                  f"{('never' if np.isnan(t05) else f'{t05:.1f}s'):>17} {log['e'][-1]:12.4f}")

    plot(s1, 0.0, (0, 300), "S1 cold start (W = 1): anti-windup removes the overshoot (simulated)",
         "pi_s1_antiwindup.png")
    plot(s2, T_EVENT, (T_EVENT - 20, T_EVENT + 200),
         f"S2 burst W {W0} → {W0 + 0.2}: PI removes the P error (simulated)", "pi_s2.png")
    plot(s4, T_EVENT, (T_EVENT - 20, T_EVENT + 400),
         "S4 cooling fault R_ha 0.5 → 0.7 K/W: PI removes the P error (simulated)", "pi_s4.png")
    print(f"\nPlots saved in {OUT_DIR}")


if __name__ == "__main__":
    main()
