"""Rebuild every figure and the results table with one command (Role 5, PROJECT_SPEC §8).

    python run_all.py              # everything, ~2 min on 4 cores (the two Role 6 sweeps are the slow part)
    python run_all.py --quick      # skip the slow sweeps (robustness, reliability), ~10 s
    python run_all.py --only 04 08 # selected steps
    python run_all.py --list       # show the steps
    python run_all.py --check      # also fail if a committed results/*.csv is out of date

Output, all in figures/ (not committed, see .gitignore):
    figures/<step>_<name>.png      every figure, e.g. 08_benchmark_temperature.png
    figures/<step>_<name>.csv      every table the scripts write
    figures/results_table.md       the comparison table, built from the CSVs (never typed by hand)
    figures/manifest.json          git commit, dirty flag, versions, what each step produced
    figures/logs/<step>.log        stdout/stderr of each step

This file does not simulate anything itself. Each step runs an existing script exactly as its
owner wrote it, so a figure here is the same figure the owner gets. The scripts run in a temporary
copy of the repo, so the curated `results/` folders in the role directories are never rewritten.
"""

import argparse
import csv
import datetime as _dt
import glob
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(ROOT, "figures")


@dataclass(frozen=True)
class Step:
    """One script to run and the files it leaves behind.

    cwd and outputs are relative to the repo root. outputs are globs; each match is copied to
    figures/<id>_<prefix><basename>. prefix keeps names unique where a script uses generic names.
    """
    id: str
    name: str
    owner: str
    cmd: tuple
    cwd: str
    outputs: tuple
    prefix: str = ""
    slow: bool = False
    note: str = ""


STEPS = (
    Step("01", "open-loop baseline", "Role 2",
         ("run_baseline.py",), "role2_classical_control",
         ("role2_classical_control/results/baseline_open_loop.png",)),
    Step("02", "P controller on S2", "Role 2",
         ("run_p_s2.py",), "role2_classical_control",
         ("role2_classical_control/results/p_controller_s2.png",)),
    Step("03", "PI and anti-windup", "Role 2",
         ("run_pi.py",), "role2_classical_control",
         ("role2_classical_control/results/pi_*.png",)),
    Step("04", "classical controllers compared", "Role 2",
         ("run_compare.py",), "role2_classical_control",
         ("role2_classical_control/results/compare_*.png",
          "role2_classical_control/results/compare_metrics.csv")),
    Step("05", "threshold band sweep", "Role 2",
         ("sweep_h.py",), "role2_classical_control",
         ("role2_classical_control/results/sweep_h.csv",)),
    Step("06", "state feedback + observer", "Role 3",
         ("-m", "role3_state_space.evaluate", "--output", "role3_state_space/results"), ".",
         ("role3_state_space/results/*.png", "role3_state_space/results/metrics.csv"),
         prefix="statefb_"),
    Step("07", "fault detectors compared", "Role 4",
         ("-m", "role4_fault_detection.compare_detectors"), ".",
         ("role4_fault_detection/results/*.png",), prefix="detector_"),
    Step("08", "benchmark, all controllers", "Role 6",
         ("-m", "role6_validation.benchmark"), ".",
         ("role6_validation/results/benchmark_*",)),
    Step("09", "robustness to sensor noise", "Role 6",
         ("-m", "role6_validation.robustness"), ".",
         ("role6_validation/results/robustness_*",), slow=True),
    Step("10", "fault-detection reliability", "Role 6",
         ("-m", "role6_validation.reliability"), ".",
         ("role6_validation/results/reliability.csv",), slow=True,
         note="also reproduces role4_fault_detection/validate_pi.py (PI row)"),
    Step("11", "fan-failure demo scene", "Role 5",
         ("-m", "demo.fan_failure"), ".",
         ("demo/results/fan_failure.png", "demo/results/fan_failure.csv"),
         note="final-demo scene 5; uses Roles 2, 3, 4 and 6 code unchanged"),
)

# Files and folders that the scripts never need; left out of the temporary copy.
_COPY_IGNORE = shutil.ignore_patterns(".git", ".venv", "venv", "__pycache__", ".pytest_cache",
                                      "figures", "*.pdf", "course-materials")


# ---------------------------------------------------------------------------------------------
# Running the steps
# ---------------------------------------------------------------------------------------------

@dataclass
class StepResult:
    step: Step
    ok: bool
    seconds: float
    files: list = field(default_factory=list)
    sources: dict = field(default_factory=dict)   # output name -> path in the repo it came from
    error: str = ""


def _env(work):
    """Same import path as pytest.ini, so every script finds `plant`, `thermal_model` etc."""
    env = dict(os.environ)
    paths = [work, os.path.join(work, "role1_thermal_model"), os.path.join(work, "role2_classical_control")]
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(paths)
    env["MPLBACKEND"] = "Agg"          # no windows, works on CI
    env["PYTHONHASHSEED"] = "0"
    return env


def output_name(step, path):
    return f"{step.id}_{step.prefix}{os.path.basename(path)}"


def run_step(step, work, out_dir, log_dir):
    t0 = time.time()
    # Clear this step's outputs in the copy, so only files written now are collected.
    for pattern in step.outputs:
        for old in glob.glob(os.path.join(work, pattern)):
            os.remove(old)
    log_path = os.path.join(log_dir, f"{step.id}.log")
    with open(log_path, "w") as log:
        proc = subprocess.run([sys.executable, *step.cmd], cwd=os.path.join(work, step.cwd),
                              env=_env(work), stdout=log, stderr=subprocess.STDOUT)
    if proc.returncode != 0:
        return StepResult(step, False, time.time() - t0,
                          error=f"exit code {proc.returncode}, see {os.path.relpath(log_path, ROOT)}")
    files, sources = [], {}
    for pattern in step.outputs:
        matches = sorted(glob.glob(os.path.join(work, pattern)))
        if not matches:
            return StepResult(step, False, time.time() - t0, files,
                              error=f"no file matches {pattern}")
        for src in matches:
            name = output_name(step, src)
            shutil.copy2(src, os.path.join(out_dir, name))
            files.append(name)
            sources[name] = os.path.relpath(src, work)
    return StepResult(step, True, time.time() - t0, files, sources)


def _cells_match(a, b, rel_tol):
    if a == b:
        return True
    try:
        x, y = float(a), float(b)
    except ValueError:
        return False
    if math.isnan(x) and math.isnan(y):
        return True
    return math.isclose(x, y, rel_tol=rel_tol, abs_tol=1e-12)


def tables_match(path_a, path_b, rel_tol=1e-9):
    """Same header, same text cells, numbers equal within rel_tol.

    Bytes are not enough: another numpy/BLAS version changes the last digits (Wasem saw
    relative differences up to 2e-11), which is not a stale result.
    """
    a, b = _read_rows(path_a), _read_rows(path_b)
    return len(a) == len(b) and all(
        len(ra) == len(rb) and all(_cells_match(x, y, rel_tol) for x, y in zip(ra, rb))
        for ra, rb in zip(a, b))


def _read_rows(path):
    with open(path, newline="") as fh:
        return list(csv.reader(fh))


def stale_tables(results, out_dir):
    """CSV tables whose fresh copy differs from the one committed in the role's results/ folder.

    The scripts are deterministic (fixed seeds), so a difference beyond floating-point noise means
    someone changed code or parameters without re-running the script, and docs quoting those
    numbers may be outdated. PNGs are not compared: their bytes change with matplotlib and fonts.
    """
    stale = []
    for r in results:
        for name, rel in r.sources.items():
            committed = os.path.join(ROOT, rel)
            if not name.endswith(".csv") or not os.path.exists(committed):
                continue
            if not tables_match(committed, os.path.join(out_dir, name)):
                stale.append(rel)
    return stale


def select_steps(only=None, quick=False):
    if only:
        known = {s.id for s in STEPS}
        unknown = [i for i in only if i not in known]
        if unknown:
            raise SystemExit(f"unknown step(s) {unknown}; see python run_all.py --list")
        return [s for s in STEPS if s.id in only]
    return [s for s in STEPS if not (quick and s.slow)]


# ---------------------------------------------------------------------------------------------
# Results table, built only from the CSVs the steps wrote
# ---------------------------------------------------------------------------------------------

def _read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def _fmt(value, digits=2):
    try:
        x = float(value)
    except (TypeError, ValueError):
        return str(value)
    if math.isnan(x):
        return "–"
    text = f"{x:.{digits}f}"
    return text[1:] if text.startswith("-") and float(text) == 0 else text   # no "-0.00"


def _md_table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def build_results_table(benchmark_csv, reliability_csv, commit="unknown"):
    """Markdown comparison table (Role 5 plan, item 23).

    Columns asked for in the plan: overshoot, steady-state error, max hotspot, average power,
    detection time. The first four come from Role 6's benchmark (ideal sensor), detection time
    from Role 6's reliability run (noisy sensor, 20 seeds). Values are copied, not recomputed.
    """
    out = ["# Results table",
           "",
           f"Generated by `python run_all.py` from commit `{commit}`. Do not edit by hand.",
           "All numbers are SIMULATED (params.py plant, no real GPU logs).",
           ""]

    out += ["## Control performance (Role 6 benchmark, ideal sensor)", ""]
    if benchmark_csv and os.path.exists(benchmark_csv):
        rows = _read_csv(benchmark_csv)
        out.append(_md_table(
            ["Scenario", "Controller", "Overshoot [K]", "SS error [K]", "Max T_d [°C]",
             "Avg power [W]", "Settling 1 K [s]"],
            [[r["scenario"], r["controller"], _fmt(r["overshoot_K"]), _fmt(r["ss_error_K"]),
              _fmt(r["peak_Td_C"]), _fmt(r["mean_P_W"], 1), _fmt(r["settling_s"], 1)] for r in rows]))
        out += ["", "SS error = mean(T_ref − T_d) over the last 100 s; < 0 means hotter than T_ref. "
                    "Definitions: role6_validation/README.md.", ""]
    else:
        out += ["_Not run (step 08 skipped or failed)._", ""]

    out += ["## Fault detection (Role 6 reliability, Observer + AdaptiveMeanDetector, noisy sensor)", ""]
    if reliability_csv and os.path.exists(reliability_csv):
        rows = _read_csv(reliability_csv)
        out.append(_md_table(
            ["Fault", "Controller", "Hits / runs", "False alarms", "Median delay [s]", "Max delay [s]"],
            [[r["case"], r["controller"], f"{r['hits']} / {r['runs']}", r["false_alarms"],
              _fmt(r["median_delay_s"]), _fmt(r["max_delay_s"])] for r in rows]))
        out += ["", "Delay = alarm time − fault onset. The healthy case has no fault, so only "
                    "false alarms count there.", ""]
    else:
        out += ["_Not run (step 10 skipped or failed; `--quick` skips it)._", ""]
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------
# Provenance
# ---------------------------------------------------------------------------------------------

def _git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _version(module):
    try:
        return __import__(module).__version__
    except Exception:  # missing or no __version__: record that, don't fail the run
        return None


def manifest(results, started, stale):
    status = _git("status", "--porcelain", "--untracked-files=no")
    return {
        "command": "python run_all.py " + " ".join(sys.argv[1:]),
        "started_utc": started,
        "git_commit": _git("rev-parse", "HEAD"),
        "git_dirty": None if status is None else bool(status),
        "python": platform.python_version(),
        "packages": {m: _version(m) for m in ("numpy", "scipy", "matplotlib", "control")},
        "stale_committed_tables": stale,
        "steps": [{"id": r.step.id, "name": r.step.name, "owner": r.step.owner,
                   "command": "python " + " ".join(r.step.cmd), "cwd": r.step.cwd,
                   "ok": r.ok, "seconds": round(r.seconds, 1), "files": r.files,
                   **({"error": r.error} if r.error else {})} for r in results],
    }


# ---------------------------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--quick", action="store_true", help="skip the slow Role 6 sweeps (09, 10)")
    p.add_argument("--only", nargs="+", metavar="STEP", help="run only these step ids")
    p.add_argument("--list", action="store_true", help="list the steps and exit")
    p.add_argument("--out", default=DEFAULT_OUT, help="output folder (default: figures/)")
    p.add_argument("--check", action="store_true",
                   help="also fail if a committed results/*.csv differs from the fresh run")
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1, help="steps run in parallel")
    args = p.parse_args(argv)

    if args.list:
        for s in STEPS:
            print(f"{s.id}  {s.owner}  {s.name}{'  (slow)' if s.slow else ''}  ->  python {' '.join(s.cmd)}")
        return 0

    steps = select_steps(args.only, args.quick)
    out_dir = os.path.abspath(args.out)
    if os.path.isdir(out_dir) and os.listdir(out_dir):
        # A stale figure must never survive a rebuild, but only wipe a folder this script made.
        if not os.path.exists(os.path.join(out_dir, "manifest.json")):
            raise SystemExit(f"{out_dir} is not empty and was not made by run_all.py; "
                             "pick another --out")
        shutil.rmtree(out_dir)
    log_dir = os.path.join(out_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)

    started = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    with tempfile.TemporaryDirectory(prefix="run_all_") as tmp:
        work = os.path.join(tmp, "repo")
        shutil.copytree(ROOT, work, ignore=_COPY_IGNORE)
        # Longest first, so the slow sweeps start right away.
        order = sorted(steps, key=lambda s: not s.slow)
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            futures = {s.id: pool.submit(run_step, s, work, out_dir, log_dir) for s in order}
            results = []
            for s in steps:
                r = futures[s.id].result()
                results.append(r)
                mark = "ok  " if r.ok else "FAIL"
                print(f"[{mark}] {s.id} {s.name:34s} {r.seconds:6.1f} s  "
                      f"{len(r.files)} file(s){'  ' + r.error if r.error else ''}", flush=True)

    stale = stale_tables(results, out_dir)
    m = manifest(results, started, stale)
    commit = (m["git_commit"] or "unknown")[:7] + (" (uncommitted changes)" if m["git_dirty"] else "")
    bench = os.path.join(out_dir, "08_benchmark_metrics.csv")
    rel = os.path.join(out_dir, "10_reliability.csv")
    with open(os.path.join(out_dir, "results_table.md"), "w") as fh:
        fh.write(build_results_table(bench, rel, commit))
    with open(os.path.join(out_dir, "manifest.json"), "w") as fh:
        json.dump(m, fh, indent=2)

    failed = [r for r in results if not r.ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} steps ok. "
          f"Figures and results_table.md in {os.path.relpath(out_dir, os.getcwd())}/")
    for rel in stale:
        print(f"WARNING: committed {rel} differs from a fresh run (re-run its script and commit it)")
    return 1 if failed or (args.check and stale) else 0


if __name__ == "__main__":
    sys.exit(main())
