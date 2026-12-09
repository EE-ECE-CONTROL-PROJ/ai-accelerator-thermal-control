"""Role 6 (Sami): benchmark every controller on the same scenarios.

Run from the repo root:   python -m role6_validation.benchmark
Writes role6_validation/results/benchmark_metrics.csv and two figures.

Fairness rules (identical for every controller):
  same plant and params.py, same dt, same scenarios S1-S4, same initial
  temperatures, same ideal sensor, same metric window, no detector / safe mode.
Controllers are taken as their owners configured them:
  Threshold, P, PI  Role 2 (Wasem), gains from role2_classical_control/run_compare.py
  StateFB           Role 3 (Ewan), observer-based state feedback with his Observer
All numbers produced here are SIMULATED, not measured on a GPU.
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "role2_classical_control"))  # Role 2 modules import `plant` directly

from params import RHA, T_REF  # noqa: E402
from role2_classical_control.run_compare import controllers as role2_controllers, W0, scenarios  # noqa: E402
from role2_classical_control.controllers import operating_frequency  # noqa: E402
from role3_state_space.modern_control import Observer, StateFeedbackController  # noqa: E402
from simulator.loop import run_simulation  # noqa: E402
from role6_validation.metrics import compute_metrics  # noqa: E402

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
BAND = 1.0        # settling band [K], Role 6 choice: Threshold swings about ±0.65 K (≈1.3 K peak-to-peak),
                  # so with 0.5 K it would never "settle"
TIGHT_BAND = 0.5  # second band [K], catches steady offsets below 1 K (e.g. StateFB in S4)
COLORS = {"Threshold": "#f4a261", "P": "#257de0", "PI": "#00b894", "StateFB": "#9b5de5"}


def setups():
    """{name: (controller, observer or None)}; new objects every call."""
    out = {name: (c, None) for name, c in role2_controllers(operating_frequency(W0, RHA)).items()}
    out["StateFB"] = (StateFeedbackController(), Observer())
    return out


def run_all():
    rows, logs = [], {}
    for scenario, t_start, window in scenarios():
        for name, (ctrl, obs) in setups().items():
            log = run_simulation(ctrl, scenario, observer=obs)
            logs[(scenario.name, name)] = (log, window, t_start)
            rows.append({"scenario": scenario.name, "controller": name,
                         **compute_metrics(log, t_start=t_start, band=BAND, tight_band=TIGHT_BAND)})
    return rows, logs


def save_csv(rows, path):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def plot(logs, key, ylabel, path):
    names = list(dict.fromkeys(s for s, _ in logs))
    fig, axes = plt.subplots(2, 2, figsize=(12, 7))
    for ax, sc in zip(axes.flat, names):
        for (s, ctrl), (log, (a, b), _) in logs.items():
            if s != sc:
                continue
            m = (log["t"] >= a) & (log["t"] <= b)
            ax.plot(log["t"][m], log[key][m], color=COLORS[ctrl], label=ctrl,
                    lw=0.7 if ctrl == "Threshold" else 1.8)
        if key == "Td":
            ax.axhline(T_REF, color="k", ls=":", lw=1, label=f"T_ref = {T_REF:g} °C")
        ax.set_title(sc, fontsize=10)
        ax.set_xlabel("t [s]")
        ax.set_ylabel(ylabel)
        ax.grid(alpha=0.3)
    axes.flat[0].legend(fontsize=8)
    fig.suptitle(f"Role 6 benchmark: {ylabel} (simulated, ideal sensor)")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rows, logs = run_all()
    save_csv(rows, os.path.join(OUT_DIR, "benchmark_metrics.csv"))
    plot(logs, "Td", "die temperature T_d [°C]", os.path.join(OUT_DIR, "benchmark_temperature.png"))
    plot(logs, "f_applied", "applied frequency [GHz]", os.path.join(OUT_DIR, "benchmark_frequency.png"))
    for r in rows:
        print(f"{r['scenario'][:2]} {r['controller']:9s} " + "  ".join(
            f"{k}={v:.4g}" for k, v in r.items() if k not in ("scenario", "controller")))


if __name__ == "__main__":
    main()
