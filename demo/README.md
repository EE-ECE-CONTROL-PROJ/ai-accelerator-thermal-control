# Final demo (Role 5, Emad)

Scenes for the 7–10 minute final presentation (Role 5 plan, "The final demo"). Status: draft for
team review. **All numbers are simulated** (`params.py` plant, no real GPU logs).

## Scene 5: the fan dies

    python -m demo.fan_failure            # demo/results/fan_failure.png + fan_failure.csv, prints the story
    python -m demo.fan_failure --live     # plays the runs back in a window (~25 s) for the talk
                                          # rehearse it on the presentation laptop; keep the GIF as backup
    python -m demo.fan_failure --gif      # also demo/results/fan_failure.gif (backup if live fails; not committed)

Also step 11 of `python run_all.py`.

![fan failure](results/fan_failure.png)

**Setup.** Role 2's S1 (cold start, W = 1), and the fan dies at 300 s: R_ha 0.5 → 2.2 K/W. The die
sensor has 0.3 K Gaussian noise (seed 400). Two runs, identical up to the alarm:

| Run | Controller | Observer + detector | Safe mode |
|---|---|---|---|
| PI | Role 2's PI as Role 6 benchmarks it | Role 3 `Observer` + Role 4 `AdaptiveMeanDetector` | off |
| PI + safe mode | same | same | on: alarm → F_MIN (simulator placeholder) |

Nothing in this folder models, controls or detects anything: it calls the owners' code unchanged and
picks the scenario numbers. The fault is injected the same way as in Rawi's `validate_pi.py` and
Sami's `reliability.py` (only R_ha(t) changes).

**What it shows** (from `results/fan_failure.csv`):

- The detector alarms **4.9 s** after the fan dies, with no alarm before it.
- PI is pushed to F_MIN but cannot hold 75 °C: even F_MIN makes more heat than a dead fan removes,
  so the die heads for **81.25 °C** (25 + (0.3 + 2.2)·22.5; 81.16 °C at 1500 s, still rising). From the
  controller's side this only looks like saturation. The residual alarm is what says "the plant changed".
- Safe mode reaches F_MIN at once instead of after PI's ~120 s noisy descent, so the die dips to
  ~68 °C first, but both end near the same temperature. Safe mode matters more for faults the controller
  cannot see, like a stuck sensor (Rawi's PR 23).
- Without any control (F_MAX) the die would head for ~261 °C.

**Assumptions to confirm** (constants at the top of `fan_failure.py`):

| Number | Value | Source | Who decides |
|---|---|---|---|
| Fan-failure time | 300 s | Role 5 plan PDF (starter code used 450 s), PROJECT_SPEC §10 Q3 | Role 6 (Sami) |
| R_ha with a dead fan | 2.2 K/W | Rawi's "severe cooling" case | Role 4 (Rawi) / Role 1 |
| Sensor noise | 0.3 K | team interim level (D-013), same as Rawi's level before 500 s | agreed (D-013) |
| "Hard limit" line | 90 °C | plan PDF; T_max is still TBD in PROJECT_SPEC §7 | team |

**Limits.** One seed; Role 6's `reliability.py` has the 20-seed statistics (severe cooling at 600 s).
Our plant has no leakage term, so there is no thermal runaway (the plan PDF's "wow moment" needs
Role 1's leakage model). PI uses Wasem's retune for the 0.3 K noise (Kp = 0.25, Ki = 0.06, D-014, PR 34),
read from Role 6's `benchmark.setups()`; the clock still jitters with the noise before the fault
(about 0.8–1.3 GHz), but less than with the old gains.
