"""
Threshold vs P vs PI on S1-S4 (simulated, ideal sensor).

Same scenarios, same plant, same saturation and same dt for every controller,
so the comparison is fair (STUDY_NOTES / WORKLOAD_SCENARIOS: one baseline set).

Controllers (all Wasem's design choices, see DECISIONS.md):
    Threshold  h = 0.75 K, F_MIN / F_MAX          (D-014, 18 Dec 2026; was 0.5 K, D-012)
    P          Kp = 0.5 GHz/K, f0 = 1.146 GHz       (27 Nov 2026)
    PI         Kp = 0.25, Ki = 0.06 GHz/(K*s), f0,  (D-014, 18 Dec 2026; was 0.5 / 0.12, D-011)
               conditional-clamping anti-windup

PI and h were retuned for the agreed 0.3 K sensor noise (D-013), see retune_noise.py.
P keeps Kp = 0.5: at 0.25 its S4 error would grow from 0.49 to 0.96 K (limit 1 K).

Run from this folder:  python run_compare.py
Prints one metrics table per scenario, writes results/compare_metrics.csv and saves:
    results/compare_temperature.png   T_d(t), one panel per scenario
    results/compare_frequency.png     f_applied(t), one panel per scenario

Metrics (computed on the window after the event for S2-S4, the whole run for S1):
    peak T_d       highest die temperature [°C]
    max over       max(T_d - T_ref, 0) [K]
    RMS e          root-mean-square tracking error [K]
    final |e|      mean |e| over the last 100 s [K]
    switches       number of steps where f_applied changes by more than 0.01 GHz
    mean f         mean applied frequency [GHz]  (higher = more work done)
    energy         integral of P dt [kJ]
"""

import csv
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from plant import RHA
from controllers import ThresholdController, PController, PIController, operating_frequency
from scenarios import s1_cold_start, s2_burst, s3_heavy_light_heavy, s4_cooling_fault, T_EVENT
from simulation import run_simulation, T_REF

W0 = 0.8                    # design workload for f0
KP_P = 0.5                  # P controller [GHz/K]
KP_PI, KI = 0.25, 0.06      # PI controller [GHz/K], [GHz/(K*s)] (D-014)
H = 0.75                    # threshold band [K] (D-014)

# Same palette as run_pi.py. The threshold switches every ~1 s, so it is drawn thin,
# light and underneath; P is dashed and PI solid so the two stay distinct where they overlap.
STYLES = {"Threshold": ("#f47230", "-", 0.7, 0.55, 1),
          "P": ("#257de0", "--", 2.0, 1.0, 3),
          "PI": ("#00b894", "-", 2.0, 1.0, 2)}
INK, MUTED, GRID = "#1d2433", "#6b7280", "#e5e7eb"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def controllers(f0):
    return {
        "Threshold": ThresholdController(h=H),
        "P": PController(KP_P, f0),
        "PI": PIController(KP_PI, KI, f0),
    }


def scenarios():
    """(scenario, metrics window start, plot window) for S1-S4."""
    return [
        (s1_cold_start(), 0.0, (0, 300)),
        (s2_burst(w0=W0, dw=0.2), T_EVENT, (T_EVENT - 20, T_EVENT + 200)),
        (s3_heavy_light_heavy(), T_EVENT, (T_EVENT - 50, T_EVENT + 600)),
        (s4_cooling_fault(), T_EVENT, (T_EVENT - 20, T_EVENT + 400)),
    ]


def metrics(log, t_start):
    m = log["t"] >= t_start
    t, Td, e, f, P = log["t"][m], log["Td"][m], log["e"][m], log["f_applied"][m], log["P"][m]
    dt = t[1] - t[0]
    last = t >= t[-1] - 100.0
    return {
        "peak T_d [C]": Td.max(),
        "max over [K]": max(0.0, Td.max() - T_REF),
        "RMS e [K]": float(np.sqrt(np.mean(e ** 2))),
        "final |e| [K]": float(np.mean(np.abs(e[last]))),
        "switches": int(np.sum(np.abs(np.diff(f)) > 0.01)),
        "mean f [GHz]": float(f.mean()),
        "energy [kJ]": float(P.sum() * dt / 1000.0),
    }


def style(ax, title, ylabel):
    ax.set_title(title, color=INK, fontsize=10, loc="left")
    ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
    ax.grid(color=GRID, lw=0.8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)


def plot(results, key, ylabel, fname, ref=None):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    for ax, (sc, t0, window, runs) in zip(axes.flat, results):
        for name, log in runs.items():
            color, ls, lw, alpha, z = STYLES[name]
            m = (log["t"] >= window[0]) & (log["t"] <= window[1])
            ax.plot(log["t"][m] - t0, log[key][m], color=color, ls=ls, lw=lw, alpha=alpha,
                    zorder=z, label=name)
        if ref is not None:
            ax.axhline(ref, color=INK, lw=1, ls=":", label=f"T_ref = {ref:.0f} °C")
        style(ax, f"{sc.name}: {sc.description}", ylabel)
        ax.set_xlabel("time since event [s]" if t0 else "time [s]", color=MUTED, fontsize=9)
    leg = axes.flat[0].legend(fontsize=8.5, labelcolor=INK, loc="lower right", framealpha=0.95,
                              edgecolor=GRID)
    leg.set_zorder(10)
    fig.suptitle("Threshold vs P vs PI, same scenarios (simulated, ideal sensor)", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, fname), dpi=150)
    plt.close(fig)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    f0 = operating_frequency(W0, RHA, T_REF)
    print(f"f0 = {f0:.4f} GHz, P: Kp = {KP_P} GHz/K, PI: Kp = {KP_PI} GHz/K, Ki = {KI} GHz/(K*s), threshold band h = {H} K\n")

    results, rows = [], []
    for sc, t0, window in scenarios():
        runs = {name: run_simulation(c, sc) for name, c in controllers(f0).items()}
        results.append((sc, t0, window, runs))
        print(f"{sc.name}: {sc.description}   (metrics from t = {t0:.0f} s)")
        header = None
        for name, log in runs.items():
            mt = metrics(log, t0)
            if header is None:
                header = list(mt)
                print(f"  {'':<10}" + "".join(f"{h:>15}" for h in header))
            print(f"  {name:<10}" + "".join(
                f"{v:>15d}" if isinstance(v, int) else f"{v:>15.3f}" for v in mt.values()))
            rows.append({"scenario": sc.name, "controller": name, **mt})
        print()

    with open(os.path.join(OUT_DIR, "compare_metrics.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in r.items()})

    plot(results, "Td", "die temperature T_d [°C]", "compare_temperature.png", ref=T_REF)
    plot(results, "f_applied", "applied frequency [GHz]", "compare_frequency.png")
    print(f"Saved compare_metrics.csv, compare_temperature.png, compare_frequency.png in {OUT_DIR}")


if __name__ == "__main__":
    main()
