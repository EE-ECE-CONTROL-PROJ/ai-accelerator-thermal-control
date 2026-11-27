# DEFENSE_PREP — what staff are most likely to ask
Prepared by Wasem, 25 Nov 2026. Everyone can be asked about any block, not only their own role.

## By block (priority = how much control theory it holds × how likely it is to be asked)

### Top priority
1. **Controller** (Role 2 / Role 3)
   - Why P/PI? How did you choose Kp, Ki?
   - Why does P leave a steady-state error while PI doesn't?
   - What happens to the closed-loop poles as K increases? (root locus)
2. **Summing junction + feedback path**
   - Why negative feedback? What if the sign were flipped?
   - Closed-loop transfer function: T_cl(s) = C(s)G(s) / (1 + C(s)G(s)).
   - How did you prove the closed loop is stable?
3. **Plant** (Role 1)
   - Where does G(s) come from? Physical meaning of the poles (time constants RC) and of G(0) (thermal resistance, K/W).
   - What are the assumptions? Where did you linearize?

### High priority
4. **Workload (disturbance)**: how does the controller reject a load step it doesn't measure? Transfer function from workload to temperature?
5. **Observer** (Role 3): observability (Kalman/PBH); how and why observer poles are chosen faster than controller poles; separation principle.
6. **Saturation**: what happens at the frequency limits; why linear analysis stops being valid; windup and anti-windup.

### Medium priority
7. **Fault detector** (Role 4): why the residual is near zero without a fault (estimation error decays with the poles of A + HC); threshold, false alarms, detection delay.
8. **Sensor**: effect of noise and delay on stability (phase margin).

### Lower priority for control theory
9. **Simulator and validation** (Roles 5, 6): fair comparison method; choice of dt.

## By course topic

| # | Topic | Course week | Typical question |
|---|---|---|---|
| 1 | Model and transfer function | 1 | Where did G(s) come from? Meaning of poles and G(0)? |
| 2 | Feedback loop and disturbance | 2 | Where does the workload enter? TF from workload to temperature? |
| 3 | Stability | 1, 3 | How did you prove closed-loop stability? (Routh, poles) |
| 4 | Steady-state error | 3, 4 | Why P leaves error and PI doesn't (final value theorem, integrator) |
| 5 | Second-order behavior ζ, ωn | 4 | Why is there overshoot? How were gains chosen? |
| 6 | Root locus | 5 | What happens to the poles as K grows? |
| 7 | Gain and phase margins | 7 | How robust is the controller to model error or delay? |
| 8 | Saturation and anti-windup | 4 | What happens at the frequency limits? |
| 9 | State space | 8–9 | A, B, C, D; observability and controllability |
| 10 | Observer and separation principle | 10 | How were observer poles chosen? Why design separately? |
| 11 | Residual-based fault detection | 10 | Why is the residual near zero when healthy? |

## Always be ready for
"What are your assumptions, and where is your model not valid?" (linearization around an operating point, saturation, simulation not real hardware). An honest answer about limitations is worth more than any plot.
