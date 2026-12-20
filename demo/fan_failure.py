"""Final-demo scene 5: the fan dies (Role 5, Emad). Status: draft for the team to review.

Run from the repo root:
    python -m demo.fan_failure                # figure + table in demo/results/, prints the story
    python -m demo.fan_failure --live         # same runs, played back in a window for the talk
    python -m demo.fan_failure --gif          # also demo/results/fan_failure.gif (offline backup)

The chip warms up from cold under full load (Role 2's S1), the fan dies at FAN_FAIL_S, and two
runs show what happens next, on the same noisy sensor and the same noise seed:

  1. PI             Role 2's PI exactly as Role 6 benchmarks it; detector on, safe mode off
  2. PI + safe mode same, but the alarm forces F_MIN (simulator safe_mode, Role 4 placeholder)

Every run uses Role 3's Observer and Role 4's AdaptiveMeanDetector unchanged, so the residual
and the alarm are the ones the owners validated. This file adds no model, controller or detector;
it only picks the scenario numbers below and draws the result. All numbers are SIMULATED.

What the scene shows (with the default numbers):
  * without control (F_MAX) the die would head for ~261 °C (printed, not plotted: at F_MAX the chip
    is already above 90 °C before the fault, which is Role 2's baseline story, not this one);
  * PI chatters down to F_MIN (it stays there from ~420 s) but the die keeps heading above T_ref,
    towards 81.25 °C (81.16 °C at 1500 s), because even
    F_MIN makes more heat than a dead fan removes. From the controller's side this only looks
    like saturation; the residual alarm is what says "the plant changed";
  * safe mode reaches F_MIN at once instead of after PI's ~120 s of noisy descent, so the die dips
    first, but both end near the same ~81 °C; its bigger value is for faults the controller
    cannot see, e.g. a stuck sensor (Rawi's PR 23).
  * our params.py plant has no leakage term, so there is no thermal runaway (the plan PDF's
    "wow moment" needs Role 1's leakage model).
"""
import argparse
import csv
import os
import sys

import numpy as np
import matplotlib

# The interactive default for --live, read before Role 2/6 modules switch matplotlib to Agg on import.
_DEFAULT_BACKEND = matplotlib.get_backend()

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "role2_classical_control"))  # Role 2 modules import `plant` directly

from params import F_MAX, RHA, RDH, TA, P_IDLE, K, F_REF, F_MIN, T_REF  # noqa: E402
from role2_classical_control.scenarios import s1_cold_start  # noqa: E402
from role3_state_space.modern_control import Observer  # noqa: E402
from role4_fault_detection.detector import AdaptiveMeanDetector  # noqa: E402
from role6_validation.benchmark import setups  # noqa: E402
from simulator import Sensor, run_simulation  # noqa: E402

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")

# ---- Scenario numbers (ASSUMPTIONS, to be confirmed by Role 6, see PROJECT_SPEC §10 Q3) ----
FAN_FAIL_S = 300.0   # [s] fan dies; Role 5 plan PDF. The old starter scenarios.py used 450 s.
RHA_DEAD = 2.2       # [K/W] heatsink-to-air with a dead fan; Rawi's "severe cooling" case
NOISE_STD = 0.3      # [K] sensor noise; team interim level (D-013), same as Rawi's level before 500 s.
SEED = 400           # first of Rawi's seeds (role4_fault_detection/PI_VALIDATION.md)
T_END = 1500.0       # [s] long enough to see the die approach its new steady state (S1 alone stops at 800 s)
T_LIMIT = 90.0       # [°C] "real chips have a hard limit around 90 °C" (plan PDF); T_max still TBD
WINDOW_S = 20.0      # [s] AdaptiveMeanDetector compares a 20 s mean of the residual to its threshold

RUNS = (("PI", "#00b894"), ("PI + safe mode", "#257de0"))


def scenario(fan_fail_s=FAN_FAIL_S, rha_dead=RHA_DEAD, t_end=T_END):
    """Role 2's S1 (cold start, W = 1), with the fan dying at fan_fail_s.

    Same way Rawi and Sami inject cooling faults (validate_pi.py, reliability.py): only R_ha(t) changes.
    """
    s = s1_cold_start()
    s.name = "fan failure"
    s.description = (f"Cold start, W = 1, fan dies at t = {fan_fail_s:g} s "
                     f"(R_ha {RHA} → {rha_dead} K/W)")
    s.t_end = t_end
    s.rha = lambda t: RHA if t < fan_fail_s else rha_dead
    return s


def steady_state_Td(f, rha, W=1.0):
    """Where the die ends up at constant f (same formula as Role 2's run_baseline.py)."""
    return TA + (RDH + rha) * (P_IDLE + K * W * (f / F_REF) ** 2)


class RecordingDetector:
    """Passes every call to Role 4's detector unchanged and remembers its threshold, for the plot."""

    def __init__(self, detector):
        self.detector = detector
        self.thresholds = []

    def reset(self):
        self.detector.reset()
        self.thresholds = []

    def update(self, residual, dt):
        alarm = self.detector.update(residual, dt)
        self.thresholds.append(self.detector.threshold)
        return alarm


def make_run(name):
    """(controller, observer, safe_mode) for one of RUNS."""
    pi, _ = setups()["PI"]
    return pi, Observer(), name.endswith("safe mode")


def run_demo(fan_fail_s=FAN_FAIL_S, rha_dead=RHA_DEAD, noise_std=NOISE_STD, seed=SEED, t_end=T_END):
    """{run name: log}. Each log also has 'threshold' (detector threshold per step)."""
    logs = {}
    for name, _ in RUNS:
        ctrl, obs, safe = make_run(name)
        det = RecordingDetector(AdaptiveMeanDetector())
        log = run_simulation(ctrl, scenario(fan_fail_s, rha_dead, t_end), sensor=Sensor(noise_std=noise_std),
                             observer=obs, detector=det, safe_mode=safe, seed=seed)
        log["threshold"] = np.asarray(det.thresholds)
        log["residual_mean"] = residual_mean(log)
        logs[name] = log
    return logs


def residual_mean(log, window_s=WINDOW_S):
    """Trailing mean of the residual over window_s, the quantity the detector tests (NaN until full)."""
    r, dt = log["residual"], log["t"][1] - log["t"][0]
    n = max(1, int(round(window_s / dt)))
    out = np.full(r.shape, np.nan)
    c = np.cumsum(np.insert(r, 0, 0.0))
    out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def summarize(logs, fan_fail_s=FAN_FAIL_S):
    """One row per run: alarm time and delay, temperatures before and after the fault."""
    rows = []
    for name, log in logs.items():
        t, Td, alarm = log["t"], log["Td"], log["alarm"]
        after = t >= fan_fail_s
        first = np.flatnonzero(alarm)
        t_alarm = float(t[first[0]]) if first.size else float("nan")
        hot = np.flatnonzero(after & (Td > T_LIMIT))
        rows.append({
            "run": name,
            "alarm_s": round(t_alarm, 2),
            "false_alarm": bool(first.size and t_alarm < fan_fail_s),
            "delay_s": round(t_alarm - fan_fail_s, 2) if first.size else float("nan"),
            "Td_at_fault_C": round(float(np.interp(fan_fail_s, t, Td)), 2),
            "final_Td_C": round(float(Td[-1]), 2),
            "final_f_GHz": round(float(log["f_applied"][-1]), 3),
            "t_over_limit_s": round(float(t[hot[0]] - fan_fail_s), 1) if hot.size else float("nan"),
        })
    return rows


def save_csv(rows, path):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------------------------------------
# Drawing (one function for the static figure, the live playback and the GIF)
# ---------------------------------------------------------------------------------------------

def _setup_axes(fig, logs, fan_fail_s, rha_dead):
    import matplotlib.pyplot as plt  # noqa: F401  (backend chosen by the caller)
    axes = fig.subplots(3, 1, sharex=True, gridspec_kw={"height_ratios": [2.2, 1, 1.4]})
    t_end = next(iter(logs.values()))["t"][-1]
    for ax in axes:
        ax.axvline(fan_fail_s, color="k", lw=1.2, ls="--")
        ax.grid(alpha=0.3)
        ax.set_xlim(0, t_end)
    ax_T, ax_f, ax_r = axes
    ax_T.axhline(T_REF, color="k", ls=":", lw=1, label=f"T_ref = {T_REF:g} °C")
    ax_T.axhline(T_LIMIT, color="#b00020", ls="-.", lw=1, label=f"~{T_LIMIT:g} °C hard limit (T_max TBD)")
    ax_T.set_ylim(20, 95)
    ax_T.set_ylabel("true die temp T_d [°C]")
    ax_T.text(fan_fail_s, 88.5, f"  fan dies (R_ha {RHA} → {rha_dead} K/W)", va="top", fontsize=9)
    ax_T.axhline(steady_state_Td(F_MIN, rha_dead), color="#555", ls=(0, (1, 3)), lw=1,
                 label=f"best possible with a dead fan (F_MIN): {steady_state_Td(F_MIN, rha_dead):.1f} °C")
    ax_T.text(t_end, 23, f"no control (F_MAX) would head for {steady_state_Td(F_MAX, rha_dead):.0f} °C  ",
              ha="right", fontsize=8, color="#b00020")
    ax_f.set_ylabel("f_applied [GHz]")
    ax_f.set_ylim(F_MIN - 0.1, F_MAX + 0.1)
    ax_r.set_ylabel("residual [K]")
    ax_r.set_xlabel("t [s]")
    return axes


def _lines(axes, logs):
    """Create empty line objects; returns {name: dict of lines} for draw_until()."""
    ax_T, ax_f, ax_r = axes
    out = {}
    for name, color in RUNS:
        lw = 2.2 if name == "PI" else 1.6
        ls = "--" if name.endswith("safe mode") else "-"
        out[name] = {
            "Td": ax_T.plot([], [], color=color, lw=lw, ls=ls, label=name)[0],
            "f": ax_f.plot([], [], color=color, lw=lw, ls=ls)[0],
            "alarm_T": ax_T.axvline(np.nan, color=color, lw=0.8, alpha=0.7),
        }
    pi = "PI"
    out[pi]["r"] = ax_r.plot([], [], color="#b8b8b8", lw=0.5, label="residual T_meas − T̂_d (PI run)")[0]
    out[pi]["rm"] = ax_r.plot([], [], color=RUNS[0][1], lw=1.8, label=f"{WINDOW_S:g} s mean (what is tested)")[0]
    out[pi]["thr+"] = ax_r.plot([], [], color="#b00020", lw=1, ls=":", label="± detector threshold")[0]
    out[pi]["thr-"] = ax_r.plot([], [], color="#b00020", lw=1, ls=":")[0]
    out[pi]["alarm_txt"] = ax_T.text(0, 0, "", fontsize=9, color="#b00020", fontweight="bold")
    ax_T.legend(loc="lower center", fontsize=8, ncol=2)
    ax_r.legend(loc="lower right", fontsize=8, ncol=3)
    return out


def draw_until(lines, logs, k, fan_fail_s, step=1):
    """Show the first k samples of every run (every `step`-th sample, to keep playback fast)."""
    sl = slice(0, k, step)
    for name, _ in RUNS:
        log, ln = logs[name], lines[name]
        ln["Td"].set_data(log["t"][sl], log["Td"][sl])
        ln["f"].set_data(log["t"][sl], log["f_applied"][sl])
        hit = np.flatnonzero(log["alarm"][:k])
        if hit.size:
            ln["alarm_T"].set_xdata([log["t"][hit[0]]] * 2)
    log, ln = logs["PI"], lines["PI"]
    t = log["t"][sl]
    ln["r"].set_data(t, log["residual"][sl])
    ln["rm"].set_data(t, log["residual_mean"][sl])
    ln["thr+"].set_data(t, log["threshold"][sl])
    ln["thr-"].set_data(t, -log["threshold"][sl])
    hit = np.flatnonzero(log["alarm"][:k])
    if hit.size:
        ta = log["t"][hit[0]]
        ln["alarm_txt"].set_position((ta, 50))
        ln["alarm_txt"].set_text(f"  ALARM at {ta:.1f} s\n  ({ta - fan_fail_s:.1f} s after the fan died)")
    return [a for d in lines.values() for a in d.values()]


def _residual_ylim(ax, logs):
    r = logs["PI"]["residual"]
    lim = max(1.0, float(np.nanpercentile(np.abs(r), 99.5)) * 1.1)
    ax.set_ylim(-lim, lim)


def make_figure(logs, fan_fail_s=FAN_FAIL_S, rha_dead=RHA_DEAD, title=None):
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(11, 8))
    axes = _setup_axes(fig, logs, fan_fail_s, rha_dead)
    lines = _lines(axes, logs)
    _residual_ylim(axes[2], logs)
    n = len(next(iter(logs.values()))["t"])
    fig.suptitle(title or "Fan failure: controller and fault detection (SIMULATED)", fontsize=12)
    fig.tight_layout()
    return fig, axes, lines, n


def animate(logs, fan_fail_s, rha_dead, seconds=25.0, fps=15, gif_path=None, step=5):
    """Play the runs back in `seconds` of wall time (live window, or a GIF if gif_path is given)."""
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter
    fig, axes, lines, n = make_figure(logs, fan_fail_s, rha_dead)
    frames = np.unique(np.linspace(2, n, int(seconds * fps)).astype(int))
    anim = FuncAnimation(fig, lambda k: draw_until(lines, logs, k, fan_fail_s, step), frames=frames,
                         interval=1000 / fps, blit=False, repeat=False)
    if gif_path:
        anim.save(gif_path, writer=PillowWriter(fps=fps), dpi=70)
        plt.close(fig)
    else:
        plt.show()
    return anim


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--live", action="store_true", help="play the runs back in a window (needs a display)")
    p.add_argument("--gif", action="store_true", help="also write demo/results/fan_failure.gif")
    p.add_argument("--seconds", type=float, default=25.0, help="playback length for --live/--gif [s]")
    p.add_argument("--fan-fail", type=float, default=FAN_FAIL_S, help="time the fan dies [s]")
    p.add_argument("--rha-dead", type=float, default=RHA_DEAD, help="R_ha with a dead fan [K/W]")
    p.add_argument("--noise", type=float, default=NOISE_STD, help="sensor noise std [K]")
    p.add_argument("--seed", type=int, default=SEED)
    p.add_argument("--out", default=OUT_DIR, help="output folder")
    args = p.parse_args(argv)

    import matplotlib.pyplot as plt
    if args.live:
        # Role 2/6 modules pick the Agg backend on import; ask matplotlib for the interactive default.
        plt.switch_backend(_DEFAULT_BACKEND)

    logs = run_demo(args.fan_fail, args.rha_dead, args.noise, args.seed)
    rows = summarize(logs, args.fan_fail)
    os.makedirs(args.out, exist_ok=True)
    save_csv(rows, os.path.join(args.out, "fan_failure.csv"))

    fig, _, lines, n = make_figure(logs, args.fan_fail, args.rha_dead)
    draw_until(lines, logs, n, args.fan_fail)
    fig.savefig(os.path.join(args.out, "fan_failure.png"), dpi=130)
    plt.close(fig)

    print(f"Fan dies at {args.fan_fail:g} s: R_ha {RHA} → {args.rha_dead} K/W. "
          f"Sensor noise {args.noise:g} K, seed {args.seed}. SIMULATED.")
    print(f"  steady state with a dead fan at F_MAX: {steady_state_Td(F_MAX, args.rha_dead):.1f} °C, "
          f"at F_MIN: {steady_state_Td(F_MIN, args.rha_dead):.1f} °C (T_ref {T_REF:g} °C)")
    for r in rows:
        print(f"  {r['run']:20s} alarm {r['alarm_s']:7.1f} s (+{r['delay_s']:.1f} s)  "
              f"at {T_END:g} s {r['final_Td_C']:6.1f} °C  "
              f"f {r['final_f_GHz']:.2f} GHz" + ("  FALSE ALARM before the fault" if r["false_alarm"] else ""))

    if args.gif:
        animate(logs, args.fan_fail, args.rha_dead, args.seconds,
                gif_path=os.path.join(args.out, "fan_failure.gif"))
    if args.live:
        animate(logs, args.fan_fail, args.rha_dead, args.seconds)
    return 0


if __name__ == "__main__":
    sys.exit(main())
