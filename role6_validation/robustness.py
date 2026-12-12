"""Role 6 (Sami): does the controller ranking survive sensor noise?

Run from the repo root:   python -m role6_validation.robustness
Same fairness rules as benchmark.py, but the die sensor adds Gaussian noise
(simulator.sensor.Sensor, noise_std in K). Each (noise level, scenario, controller)
runs with SEEDS different seeds; the table reports mean and sample std (ddof = 1)
over the seeds, and for settling times the median over the seeds that settled plus
the count that settled.
The same seed list is used for every controller, so each one sees the same noise.

"PI+LPF" is a Role 6 what-if, not an owner's design: Role 2's PI, unchanged, behind a
first-order filter on T_meas (TAU_FILTER, an assumption). It shows what a filter fixes.

NOISE_STDS are ASSUMPTIONS chosen to span "small" to "large" relative to the 0.5 K
threshold band; they are not a datasheet value. All results are SIMULATED.
"""
import csv
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from role6_validation.benchmark import setups as owner_setups, scenarios, BAND, TIGHT_BAND, COLORS, OUT_DIR  # noqa: E402
from role6_validation.filtered import FilteredController  # noqa: E402
from role6_validation.metrics import compute_metrics  # noqa: E402
from simulator.loop import run_simulation  # noqa: E402
from simulator.sensor import Sensor  # noqa: E402

NOISE_STDS = (0.0, 0.1, 0.3, 0.5)   # [K], assumption
SEEDS = range(5)
TAU_FILTER = 2.0                    # [s], ASSUMPTION: what-if filter for "PI+LPF" (Emad's quick check)
SHOWN = ("f_travel_GHz", "ripple_K", "J_per_GHz_s", "ss_error_K", "work_GHz_s", "switches")
COLORS = {**COLORS, "PI+LPF": "#e63946"}   # clearly apart from PI's green


def setups():
    """Owners' four setups plus the Role 6 what-if: Role 2's PI behind a low-pass filter."""
    out = owner_setups()
    pi, _ = owner_setups()["PI"]
    out["PI+LPF"] = (FilteredController(pi, TAU_FILTER), None)
    return out


def summarize(values, key):
    """Settling times: median over the seeds that settled, plus how many settled
    (one late band exit would dominate a mean). Others: mean and sample std (ddof=1)."""
    v = np.asarray(values, dtype=float)
    if key.startswith("settling"):
        ok = v[~np.isnan(v)]
        return {key: float(np.median(ok)) if ok.size else float("nan"), key + "_settled": int(ok.size)}
    return {key: float(np.mean(v)), key + "_std": float(np.std(v, ddof=1)) if v.size > 1 else 0.0}


def run_all():
    rows = []
    for noise in NOISE_STDS:
        for scenario, t_start, _ in scenarios():
            per_ctrl = {}
            for seed in (SEEDS if noise > 0 else [0]):
                for name, (ctrl, obs) in setups().items():
                    log = run_simulation(ctrl, scenario, observer=obs,
                                         sensor=Sensor(noise_std=noise), seed=seed)
                    m = compute_metrics(log, t_start=t_start, band=BAND, tight_band=TIGHT_BAND)
                    per_ctrl.setdefault(name, []).append(m)
            for name, ms in per_ctrl.items():
                row = {"noise_std_K": noise, "scenario": scenario.name[:2], "controller": name, "runs": len(ms)}
                for k in ms[0]:
                    row.update(summarize([m[k] for m in ms], k))
                rows.append(row)
    return rows


def plot(rows, path):
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    s4 = [r for r in rows if r["scenario"] == "S4"]
    for ax, key in zip(axes.flat, SHOWN):
        for name, color in COLORS.items():
            rs = [r for r in s4 if r["controller"] == name]
            ax.errorbar([r["noise_std_K"] for r in rs], [r[key] for r in rs],
                        yerr=[r[key + "_std"] for r in rs], color=color, marker="o", capsize=3, label=name)
        ax.set_title(key, fontsize=10)
        ax.set_xlabel("sensor noise std [K]")
        ax.grid(alpha=0.3)
    axes.flat[0].legend(fontsize=8)
    fig.suptitle("Role 6 robustness, S4 (cooling fault): metrics vs sensor noise, mean ± std over seeds (simulated)")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = run_all()
    with open(os.path.join(OUT_DIR, "robustness_noise.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    plot(rows, os.path.join(OUT_DIR, "robustness_noise_S4.png"))
    for r in rows:
        print(f"{r['noise_std_K']:.1f} {r['scenario']} {r['controller']:9s} " +
              "  ".join(f"{k}={r[k]:.3g}" for k in SHOWN + ("peak_Td_C",)))


if __name__ == "__main__":
    main()
