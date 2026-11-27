# WORKLOAD_SCENARIOS — proposal (not yet agreed)
Proposed by Wasem (Role 2), 25 Nov 2026. Status: Proposed. Once agreed, move the final set into PROJECT_SPEC.md ("Workloads") and record it in DECISIONS.md.

## Why we need this
Our working assumption is a "heavy AI workload", but no file defines how the workload changes over time. Controllers are tested by changes, not by a constant load at steady state. The workload w(t) enters the plant as a disturbance:

T_d(s) = G_f(s)·F(s) + G_w(s)·W(s)

The kickoff deck's first milestone is already "a simple virtual GPU with a workload change". The skill's engineering contract asks for nominal and varying workloads, and identical workloads for every controller comparison.

Effort levels below are rough relative estimates, not measured hours. Once the simulator exists, defining a scenario is cheap (a w(t) profile + an optional fault flag). The real cost is the features each scenario needs, plus the analysis.

## S2 — Heavy load + step burst (do first)
- What: settle at T_ref under heavy load, then w(t) = w0 + Δw·u(t − t0).
- Effort: Low. No new features; all three controllers (threshold, P, PI) run on it.
- Project relevance: High. AI jobs arrive in bursts.
- Control relevance: Very high. Textbook disturbance rejection (course topics 2–4). Predict analytically, then confirm in simulation: P leaves e_ss = −G_w(0)Δw / (1 + Kp·G_f(0)) ≠ 0; PI gives e_ss = 0 (no saturation).

## S1 — Cold start, constant heavy load
- What: start at T_d(0) = T_amb with heavy load from t = 0.
- Effort: Medium. Needs actuator limits + anti-windup (Role 2), a custom initial state (Role 1), and peak/overshoot/settling metrics (Role 6).
- Project relevance: High. Every real chip powers up.
- Control relevance: High. The controller saturates at f_max during warm-up, so the integrator winds up and causes overshoot. Compare PI with and without anti-windup. Shows the limits of linear analysis.

## S4 — Heavy load + cooling fault (R_ha increases)
- What: at t_f, R_ha → R_ha + ΔR (fan failure or blocked airflow).
- Effort: Medium–High, shared. Plant must support a parameter change mid-run (Role 1); core test case for Role 4; observer residual (Role 3); PI behavior near f_min (Role 2).
- Project relevance: Very high. Fault detection is in the project title.
- Control relevance: High. A plant change tests robustness (margins, topic 7) and observers/residuals (topics 8–10). Windup at f_min.

## S3 — Heavy → light → heavy (optional)
- What: workload drops for a while, then returns.
- Effort: Medium. Everything from S1 + a 3-level profile; saturation in both directions.
- Project relevance: Medium. Largely overlaps S1 and S2.
- Control relevance: Medium. Adds recovery time from saturation, no new theory. First to cut if time is short.

## Summary

| Scenario | Effort | Project relevance | Control relevance | Recommendation |
|---|---|---|---|---|
| S2 burst | Low | High | Very high | Must, do first |
| S1 cold start | Medium | High | High | Must |
| S4 cooling fault | Medium–High (shared) | Very high | High | Must, it's in the title |
| S3 heavy-light-heavy | Medium | Medium | Medium | Optional |

Suggested order: S2 → S1 → S4, with S3 only if time allows before January.
