# Role 4 — Hybrid detector validation

Status: experimental draft PR #23; not merged or accepted for deployment.
AI-assisted implementation and analysis; student must review and explain.
No change to shared interfaces, observer, controller or simulator.

## Design
The detector receives residual r = T_meas - Td_hat and dt = 0.1 s.
AdaptiveMeanDetector remains the baseline. HybridDetector combines it with
two-sided normalized CUSUM (nu=.005, h=24.36831743) and startup signed means
(5 and 40 samples, thresholds 1.57892167 and 1.07190578 respectively).
Thresholds were calibrated on healthy seeds 1000–1099 in the initial sweep.
If |r[0]| > 2 K, adaptive recovery suppresses normal alarms until after
at least 6 s and two consecutive 2 s windows each have absolute mean <=
0.2 K and RMS <= 0.55 K. At 20 s without settling, an unresolved-startup
alarm is latched. Clean detection histories begin after recovery.

## Verified historical results
Run #60: https://github.com/EE-ECE-CONTROL-PROJ/ai-accelerator-thermal-control/actions/runs/48304443254
115 passed in 340.11 s. Held-out seeds 3000–3099.
At t=500 (noise changes from .3 to 1 K), signed +/-.5 K bias detection:
baseline 3/100, 4/100; initial hybrid 52/100, 57/100.
At t=600: baseline 3/100, 0/100; initial hybrid 7/100, 4/100.
At t=500, +/-1 K: baseline 56/100, 55/100; hybrid 100/100 each.
Healthy nominal initialization: 0/100 false alarms; initial observer
mismatch +/-4 or +/-10 K: 100/100 false alarms per condition in both
detectors. These historical results predate adaptive recovery.

Run #64: https://github.com/EE-ECE-CONTROL-PROJ/ai-accelerator-thermal-control/actions/runs/48307263032
117 passed, 1 skipped in 10.00 s. Fresh seeds 5000–5019.
100 healthy runs across offsets 0,+/-4,+/-10 K: zero false alarms.
Median recovery +4/-4/+10/-10 K: 10.60/10.60/13.25/13.30 s;
maximum 11.8/12.0/14.5/14.3 s.
All 240 early fault runs with correct initialization detected; no early
alarms. Median bias +5 K delay .10 s at onset 1,5,10,19 s.
Stuck delays .60,1.30,4.40,1.30 s; severe cooling delays
18.95,15.10,11.10,8.30 s.
Concurrent +4 K observer mismatch and fault at 1 s: 20/20 detected each;
median delays bias 28.10, stuck 18.90, severe cooling 29.80 s.
Timeout indicates unresolved startup, not a classified fault.

## Model-assisted candidate (pending validation)
The nominal correction q satisfies q[k+1]=(I+dt*A)q[k]+dt*L*r[k].
Reconstructed measurement/model error is r[k]+C*q[k]. With exact nominal
plant, matched initial state, and identical applied power, this recovers
sensor bias plus noise; with model mismatch it also contains model error.
Use the absolute difference of two adjacent 60 s means. Threshold chosen
from 30 healthy calibration seeds 6100–6129 (max score times 1.10);
test on independent seeds 7100–7129. Disable this channel on initial
residual >2 K. It is coupled to the actual observer matrices; no claim
of general robustness. Candidate must not be selected solely by test pass.
The 60 s windows trade detection delay against sensitivity.

## Safe mode (pending validation)
Compare AdaptiveMeanDetector and HybridDetector, safe_mode on/off, same
seeds 8100–8109. Healthy, negative bias, stuck, mild and severe cooling.
Check identical first alarm and plant trajectory until alarm, then F_MIN
for every subsequent sample. Report worst post-alarm temperature and
median final temperature at 800 s. This is frequency throttling, not
shutdown or proof of thermal safety. Severe cooling may exceed a safe
temperature even at F_MIN. T_max and acceptable delay require team agreement.
Model-assisted candidate is not included in this safe-mode comparison.

## Reproduction
Run python -m pytest -q from repository root. Full historical hybrid sweep
is opt-in via ROLE4_FULL_EXPERIMENT=1. New focused tests report metrics in
CI logs. No merge until review and validation. Final candidate choice,
held-out results, robustness to model mismatch and acceptance limits remain
open. Zero observed false alarms is not proof of zero future false alarms.
