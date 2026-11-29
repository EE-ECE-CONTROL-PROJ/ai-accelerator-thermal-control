# Keeping an AI Chip Cool: Feedback Control of a Virtual GPU

Study notes for the team project "Adaptive AI-Accelerator Power & Thermal Management with Fault Detection" · Introduction to Control Theory · Tel Aviv University, semester A 2026–27. Written and maintained by Wasem Bkriya (Role 2, classical control) · Version of 29 Nov 2026 · Work in progress. A formatted version with figures exists as STUDY_NOTES.pdf (last rebuilt 27 Nov; it does not yet include §12).

**About this booklet.** For anyone who wants to understand the project without access to the team's code or files. It assumes only basic control theory (transfer functions, poles, block diagrams, steady-state error); every other term is defined where it first appears and in Appendix A. These are learning notes, not the project report, and they are unfinished: the P and PI controllers are complete, the observer and later parts are still to come. Part I explains the problem, Part II builds the model, Part III designs the controllers, Part IV lists assumptions and next steps. In ten minutes: read sections 1, 2 and the summaries at the end of sections 11 and 12.

**Status labels:** *[official]* course requirement or material · *[team]* decided by the team · *[proposal]* suggested, not agreed · *[assumption]* illustrative value, not a real GPU · *[simulated]* output of our simulation, not a measurement.

**Contents.** Part I: 1 What this project is about · 2 The control loop. Part II: 3 Electrical analogy · 4 The plant · 5 Transfer function · 6 Nonlinear actuator. Part III: 7 P control intuition · 8 Saturation and windup · 9 Frequency limits · 10 Test scenarios · 11 Designing the P controller · 12 Designing the PI controller. Part IV: 13 Assumptions and open decisions · 14 What comes next. Appendices: A Terms · B Self-check · C Sources.

---

# Part I · The problem

## 1. What this project is about

**The problem.** An AI accelerator (e.g. a GPU) runs neural-network computations and turns almost all its electrical power into heat. Too hot means faster aging and possible failure, so real chips **throttle**: they lower the clock frequency when hot. Lower frequency → less power and heat, but less computation. That is a feedback-control problem: measure the temperature, compare with a target, adjust the frequency, staying close to the target without wasting performance, reacting fast to workload changes, and coping with degraded cooling.

**What we do.**
- Build a **virtual GPU**: a Python simulation of a chip's power and temperature. No physical chip, no real AI model; numbers are illustrative.
- Regulate the **die temperature** (the silicon itself) to **75 °C** *[team assumption]* by adjusting the **clock frequency** (DVFS: dynamic voltage and frequency scaling).
- Compare **classical controllers** (threshold, P, PI) with **state-space** designs (state feedback with an observer that estimates unmeasured temperatures).
- Later, **detect faults**: a degraded cooler or a faulty sensor.

**Course context** *[official]*: the optional team bonus project of TAU "Introduction to Control Theory". Teams of 5–6 choose a topic, present for 7–10 minutes and answer staff questions on the reasoning behind model, analysis and simulations. Projects mostly produced by language models that the team cannot defend get zero, which is why these notes explain the *why* of every step.

| Role | Workstream | Owner |
|---|---|---|
| 1 | Semiconductor and thermal modeling (the virtual GPU) | Sharbel |
| 2 | Classical control: threshold, P, PI | Wasem |
| 3 | State-space control: observer, state feedback | Ewan |
| 4 | Fault detection and reliability | Rawi |
| 5 | Software and simulation integration | Emad |
| 6 | Validation and performance | Sami |

---

## 2. The control loop at a glance

$$T_{ref} \;\to\; \text{controller} \;\to\; f_{req} \;\to\; \text{saturation} \;\to\; f_{applied} \;\to\; \text{power model} \;\to\; P_{heat} \;\to\; \text{thermal RC} \;\to\; T_d \;\to\; \text{sensor} \;\to\; T_{meas}$$

- The **workload** $W\in[0,1]$ is an outside input that we don't control (a disturbance).
- The **frequency** $f$ is our actuator.
- Error convention *[proposal]*: $e = T_{ref} - T_{meas}$. If $e > 0$ the chip is too cool, so increase $f$.
- Units *[proposal]*: SI in code. Temperature in °C, temperature *differences* in K.

*Intuition:* the controller compares target and measured temperature, picks a frequency, the hardware clips it to its range, the chip turns it into heat, and heat raises the temperature. The workload enters from outside. Each block belongs to one team role (section 1).

---

# Part II · The model

## 3. Electrical analogy (the main way to think about the plant)

| Thermal | Electrical |
|---|---|
| Temperature $T$ [°C] | Voltage |
| Heat flow / power $P$ [W] | Current |
| Thermal resistance $R_{th}$ [K/W] | Resistor |
| Thermal capacitance $C_{th}$ [J/K] | Capacitor |
| Ambient $T_a$ | Ground |
| Heat source (the chip) | Current source |

In steady state the capacitors are "open", so only the resistors set the temperature: $T = T_a + P\cdot R_{total}$.

*Intuition:* this is Ohm's law with K/W instead of Ω. A bigger thermal resistance means a bigger temperature rise for the same power. A capacitor slows the change but does not change the final value.

---

## 4. The plant: power and heat (model by Role 1)

All values are *[assumption]*: illustrative, not a real GPU.

**Power:**
$$P_{heat} = P_{idle} + K\,W\,(f/f_{ref})^2,\qquad P_{idle}=10\text{ W},\;K=50\text{ W},\;f_{ref}=1\text{ GHz}$$

**Where the power model comes from.** CMOS dynamic power is $P_{dyn}=\alpha C_{eff}V^2f$ (α = fraction of the chip switching per cycle, $C_{eff}$ switched capacitance, $V$ supply voltage, $f$ clock). The workload $W$ plays the role of α; $P_{idle}$ is leakage and always-on power. Why $f^2$: with fixed voltage $P\propto f$; real DVFS lowers $V$ with $f$ (roughly $V\propto f$), giving $P\propto f^3$. The $f^2$ is a simplifying assumption in between; what matters for control is that power grows faster than linearly with $f$.

**Two thermal nodes** (die → heatsink → ambient):
$$C_d\dot T_d = P_{heat} - \frac{T_d-T_h}{R_{dh}},\qquad C_h\dot T_h = \frac{T_d-T_h}{R_{dh}} - \frac{T_h-T_a}{R_{ha}}$$

| Parameter | Value |
|---|---|
| $C_d$ | 20 J/K |
| $C_h$ | 100 J/K |
| $R_{dh}$ | 0.3 K/W |
| $R_{ha}$ | 0.5 K/W normal, 0.7 K/W weak (cooling fault) |
| $T_a$ | 25 °C |

Each equation is Kirchhoff's current law at one node: heat in − heat out = heat stored in the capacitor.

**Circuit picture:** a current source $P$ feeds node $T_d$. That node has $C_d$ to ground and $R_{dh}$ to node $T_h$. Node $T_h$ has $C_h$ to ground and $R_{ha}$ to ground.

**State space:** $x = [T_d-T_a,\;T_h-T_a]^T$ (deviations from ambient, in K), $u = P_{heat}$, $y = x_1$ (the die only).
$$A=\begin{bmatrix}-\frac{1}{R_{dh}C_d} & \frac{1}{R_{dh}C_d}\\ \frac{1}{R_{dh}C_h} & -\frac{1}{C_h}\left(\frac{1}{R_{dh}}+\frac{1}{R_{ha}}\right)\end{bmatrix},\quad B=\begin{bmatrix}\frac{1}{C_d}\\0\end{bmatrix},\quad C_y=[1\;\;0],\quad D=0$$

⚠️ The simulation reports **absolute °C**, but the state-space output $y$ is **K above ambient**. Never compare $y$ directly to 75 °C.

**Steady state:** $T_d = T_a + P(R_{dh}+R_{ha})$. At $W=1$, $f=1$ GHz ($P=60$ W): 73 °C with normal cooling and 85 °C with weak cooling *[simulated, matches the formula]*.

---

## 5. Transfer function: power → die temperature

Use zero initial conditions, which is why we work in deviation variables. Laplace both equations, eliminate $X_2$ (it's a voltage divider: $R_{dh}$ against $R_{ha}\parallel\frac{1}{sC_h}$), then solve for $X_1/P$:

$$P_T(s)=\frac{X_1(s)}{P_{heat}(s)}=\frac{R_{dh}R_{ha}C_h\,s + (R_{dh}+R_{ha})}{R_{dh}R_{ha}C_dC_h\,s^2 + \big(C_d(R_{dh}+R_{ha}) + R_{ha}C_h\big)s + 1}$$

| | Normal ($R_{ha}=0.5$) | Weak ($R_{ha}=0.7$) |
|---|---|---|
| $P_T(s)$ [K/W] | $\frac{15s+0.8}{300s^2+66s+1}$ | $\frac{21s+1}{420s^2+90s+1}$ |
| Poles (time constants) | −0.204 (4.9 s), −0.0164 (61 s) | −0.203 (4.9 s), −0.0118 (85 s) |
| Zero | −0.0533 | −0.0476 |

**Meaning:**
- The **fast pole** is the die heating against the heatsink.
- The **slow pole** is the whole heatsink heating against ambient. Weak cooling moves only the slow pole.
- The **zero** is at $-1/\big(C_h\,(R_{dh}\parallel R_{ha})\big)$: the heatsink capacitor as seen from the die. It sits between the poles, so the response often looks close to first order.

**Checks (do them yourself):**
1. $P_T(0) = R_{dh}+R_{ha}$, the resistors in series.
2. As $s\to\infty$, $P_T(s)\approx \frac{1}{C_d s}$: at high frequency only the die capacitor matters.
3. The denominator roots equal `eig(A)`.

Notation *[official, formula sheet]*: the course uses $P(s)$ for the plant and $G(s)=P(s)C(s)$ or $L(s)$ for the loop gain. We call the thermal plant $P_T(s)$ so it doesn't clash with power $P$.

---

## 6. The actuator: frequency → power (nonlinear)

$P$ depends on $f^2$ and is multiplied by $W$. Linearize around an operating point $(W_0, f_0)$:
$$\Delta P \approx \frac{2KW_0f_0}{f_{ref}^2}\,\Delta f \quad\Rightarrow\quad \frac{\Delta T_d}{\Delta f}(s) \approx \frac{2KW_0f_0}{f_{ref}^2}\,P_T(s)$$

- At $W_0=f_0=1$ the actuator gain is 100 W/GHz, so the DC gain from $f$ to $T_d$ is 80 K/GHz under normal cooling.
- The gain **changes with the workload and the operating frequency**, and it is zero at $W=0$. A fixed P/PI gain therefore behaves differently at different loads. This is the motivation for **gain scheduling**.
- Linear tools (transfer functions, final value theorem, root locus, Bode) are valid only near the operating point and only while the actuator is not saturated.

---

# Part III · Control

## 7. P control, one-node intuition

One node: $C\dot T = P - (T-T_a)/R$, with the controller $P = K_p(T_{ref}-T)$, $K_p$ in W/K.

- **Circuit view:** the controller acts like a **resistor $1/K_p$ connected to a voltage source $T_{ref}$**.
- **Steady-state error:** a voltage divider between $R$ (to ambient) and $1/K_p$ (to $T_{ref}$):
$$e_{ss} = \frac{T_{ref}-T_a}{1+K_pR}$$
  It is never zero for finite $K_p$. Higher gain gives a smaller error.
- *Intuition:* for finite $K_p$ the node can never reach $T_{ref}$; it always sits between $T_a$ and $T_{ref}$. A higher gain means a smaller "resistor" to $T_{ref}$, which gives a smaller error and a faster loop.
- **Faster loop:** the closed-loop time constant is $\tau_{cl} = \frac{RC}{1+K_pR}$. Two resistors in parallel discharge the capacitor faster.
- **General form:** $e_{ss} = \frac{r}{1+K_pP(0)}$ for a step reference with unity feedback (type-0 plant). For the two-node plant, $P(0)=R_{dh}+R_{ha}$.
- **Cooling fault:** if $R_{ha}$ rises, $P(0)$ rises and the P error *shrinks*. But the operating point and the actuator gain also move.

**Which element integrates? (answered, Wasem)** A **capacitor**: $v_C=\frac1C\int i_C\,dt$, just as the integral part of the controller is $K_i\int e\,dt$ (the error plays the current, the frequency correction plays the voltage). In steady state a capacitor carries no current but can hold *any* voltage, so the integrator forces $e=0$ while holding whatever $\Delta f$ the new operating point needs. A resistor ($1/K_p$, the P part) gives a voltage only while current flows, so P needs a nonzero error. *Trap:* the plant's own capacitors $C_d, C_h$ each have a resistor to ground, so they leak and don't integrate; the plant stays type 0 ($P_T(0)$ finite). The integrator must sit in the controller. *Op-amp picture:* $R_1$ at the input, $R_2$ in series with $C$ in feedback gives $K_p=R_2/R_1$, $K_i=1/(R_1C)$.

---

## 8. Saturation, windup, anti-windup

- **Saturation:** $f_{applied} = \min(\max(f_{req}, f_{min}), f_{max})$. It is nonlinear: $\text{sat}(2a)\neq 2\,\text{sat}(a)$ when clipped.
- **Who implements it** *[team]*: Role 1 (Sharbel), as `saturate_frequency()`, called by the shared simulation loop. The Role 2 controllers output only $f_{req}$; they don't clip.
- **Windup:** while the actuator is saturated, the error doesn't go away, so the PI integrator keeps growing. When the error finally changes sign, the large stored integral holds the output at the limit too long. The result is overshoot and slow recovery.
- **If the limit is too tight** (for example $f_{max}$ below what the target needs), the actuator saturates *forever*, $e$ never reaches 0, and the integral grows without bound.
- **Conditional clamping anti-windup** *[Role 2 decision, implemented in `PIController`]*: freeze the integrator only when integrating would push further into saturation:
  - $f_{try} > f_{max}$ and $e > 0$, or
  - $f_{try} < f_{min}$ and $e < 0$,

  where $f_{try}=f_0+K_pe+K_iI$ uses the integral from the previous step. $f_{try}>f_{max}$ is the same information as "$f_{applied}<f_{req}$" after saturation, known before the call (no one-step lag). Freezing regardless of the sign of $e$ would block unwinding: when the chip overheats, $e<0$ must be allowed to pull the integral back down at once.
- The observer must use **$f_{applied}$**, not $f_{req}$.

---

## 9. Frequency limits $f_{min}$, $f_{max}$ *[proposal]*

Frequency that holds the die exactly at $T_{ref}$ in steady state:
$$f^* = f_{ref}\sqrt{\frac{\frac{T_{ref}-T_a}{R_{dh}+R_{ha}} - P_{idle}}{K\,W}}$$

At $W=1$, $T_{ref}=75$ °C: $f^*\approx1.025$ GHz (normal cooling), $\approx0.894$ GHz (weak cooling).

**Proposal: $f_{min}=0.5$ GHz, $f_{max}=1.3$ GHz.** Reasoning *[simulated: steady-state formula]*:

| Check | Result |
|---|---|
| Can we reach 75 °C under normal cooling? | Yes: $f_{max}$ is 27% above $f^*=1.025$ GHz |
| Is control needed? | Running open loop at $f_{max}$, $W=1$ settles at 100.6 °C (normal) and 119.5 °C (weak), so the chip must throttle |
| Light load | For $W<0.62$, even $f_{max}$ stays below 75 °C, so the chip runs at full speed (saturated at $f_{max}$). Throttling only starts above $W\approx0.62$ |
| Weak cooling (S4) | $f^*=0.894$ GHz is inside the range, so 75 °C is still achievable |
| How severe a cooling fault can we hold? | At $f_{min}$, $W=1$, 75 °C is held up to $R_{ha}\approx1.92$ K/W. A fault beyond that can't be fixed by frequency alone, which is a candidate "severe fault" scenario |
| Real-world sense | Real GPUs boost above the clock they can sustain under full load and then throttle. For example, the H100 SXM5 is listed with a 1590 MHz base and 1980 MHz boost, a ratio of ≈1.25 (TechPowerUp GPU database). Our $f_{max}/f^*\approx1.27$ mimics that behaviour. Absolute GHz values are **not** comparable, because our power model is normalized to $f_{ref}$ = 1 GHz |

**Why not other values:**
- $f_{max}\le1.0$ GHz: never reaches 75 °C, so the controller saturates forever.
- $f_{max}\ge1.5$ GHz: saturation is rarer and the open-loop temperatures are unrealistic (123 °C or more).
- $f_{min}$ too high (0.7 GHz): only $R_{ha}<1.15$ K/W faults can be handled.
- $f_{min}$ near 0: lower saturation would almost never happen.

**Note:** with these limits, S4 at $R_{ha}=0.7$ does *not* hold the frequency at $f_{min}$ in steady state, because $f^*=0.894$ GHz. Saturation at $f_{min}$ happens only during transients or for a fault with $R_{ha}>1.92$ K/W. The scenario list (section 10) needs a severe-fault variant to show that.

---

## 10. Test scenarios *[proposal]*

A controller is judged by how it reacts to **changes**. These four cases are used for every controller, with the same initial conditions and limits. Numbers are placeholders *[assumption]*: S2 is $W$ 0.8 → 1.0 at t = 1000 s; S4 is $R_{ha}$ 0.5 → 0.7 K/W at t = 1000 s with $W=1$.

| Scenario | What happens | What it shows |
|---|---|---|
| S2 heavy + burst | Step in $W$ | Disturbance rejection; P leaves an error, PI removes it |
| S1 cold start | Start at $T_a$, full load | Saturation at $f_{max}$ during warm-up; windup and overshoot; anti-windup |
| S4 cooling fault | $R_{ha}$ steps up mid-run | Robustness, plant change, observer residual, fault detection |
| S3 heavy → light → heavy | Workload drops, then returns | Recovery from saturation; optional |

A fair comparison means identical scenarios, initial conditions and limits for every controller.

---

## 11. Designing the P controller (scenario S2)

Operating point *[assumption]*: $W_0=0.8$ (S2 placeholder), normal cooling, $T_{ref}=75$ °C.

**Symbols and terms used in this section**

| Symbol / term | Meaning | Unit |
|---|---|---|
| $W$ | **Workload**: how busy the GPU is (0 idle, 1 full load). Outside input we don't control → a **disturbance**. Plays the role of the CMOS activity factor α in the power model | – |
| $W_0$, $\Delta W$ | Workload at the operating point (S2: 0.8); its change (S2 burst: +0.2) | – |
| $f$, $f_0$, $\Delta f$ | Clock frequency (our **actuator**); at the operating point; deviation | GHz |
| $P$, $P_0$, $\Delta P$ | Heat power; at the operating point; deviation | W |
| $T_d$, $\Delta T_d$ | Die temperature; deviation from 75 °C | °C; K |
| Operating point | Steady state we design around: $(W_0,f_0)$ gives exactly $T_d=T_{ref}$; all deviations are 0 there | |
| Deviation variable (Δ) | Signal minus its operating-point value; makes initial conditions zero and the model linear | |
| Linearization | First-order Taylor approximation around the operating point (small-signal model); valid for small deviations | |
| $g=\partial P/\partial f$ | **Actuator gain**: extra heat per extra GHz at the operating point ("how hard the controller can push") | W/GHz |
| $d=\partial P/\partial W$ | **Disturbance gain**: extra heat per unit extra workload at the operating point ("how hard the workload pushes") | W |
| $P_T(s)$, $P_T(0)$ | Thermal plant, power → die temperature (§5); its DC gain $R_{dh}+R_{ha}=0.8$ K/W | K/W |
| $K_p$ | Proportional gain, $\Delta f=K_p e$ | GHz/K |
| $e$, $e_{ss}$ | Error $T_{ref}-T_{meas}$; its steady-state value ($t\to\infty$) | K |
| $L(s)$ | **Loop gain**: product of all blocks around the loop | – |
| Characteristic polynomial | Numerator of $1+L(s)$; its roots are the **closed-loop poles** | |
| Routh criterion | Counts right-half-plane roots from sign changes in the first column, without solving | |
| Final value theorem | $\lim_{t\to\infty}e(t)=\lim_{s\to0}sE(s)$; valid only if the closed loop is stable | |

**Step 1.1: operating frequency.** Steady state (§4): $T_d=T_a+(R_{dh}+R_{ha})P$. Set $T_d=T_{ref}$, then solve the power model for $f$:
$$P_0=\frac{T_{ref}-T_a}{R_{dh}+R_{ha}}=62.5\text{ W},\qquad f_0=f_{ref}\sqrt{\frac{P_0-P_{idle}}{K\,W_0}}=\sqrt{\frac{52.5}{40}}\approx1.146\text{ GHz}$$
$f_0$ is inside [0.5, 1.3] GHz. In $f_{req}=f_0+K_p e$, $f_0$ holds 75 °C at $W_0$ by itself; the P term corrects deviations.

**Step 1.2: linearize the power model.** First-order Taylor expansion around $(W_0,f_0)$ (like a small-signal model):
$$\Delta P\approx g\,\Delta f+d\,\Delta W,\qquad g=\frac{\partial P}{\partial f}=\frac{2KW_0f_0}{f_{ref}^2}\approx91.65\ \tfrac{\text{W}}{\text{GHz}},\qquad d=\frac{\partial P}{\partial W}=K\Big(\frac{f_0}{f_{ref}}\Big)^2\approx65.6\text{ W}$$
- $g$: actuator gain (near this point only). $d$: disturbance gain; the S2 burst $\Delta W=0.2$ adds ≈13.1 W.
- ⚠️ $g$ depends on the operating point: 102.5 W/GHz at $W_0=1$, 91.65 W/GHz at $W_0=0.8$.

**Step 1.3: block diagram in deviations.** Every signal = operating value + deviation; at the operating point all deviations are 0. Holding 75 °C means $\Delta T_{ref}=0$, so with an ideal sensor $e=-\Delta T_d$.

```
ΔT_ref=0 →(+)Σ── e ──[K_p]── Δf ──[g]──(+)Σ── ΔP ──[P_T(s)]──┬── ΔT_d
           (−)↑                         (+)↑                    │
             │                    ΔW ──[d]                      │
             └──────────────────────────────────────────────────┘
```
$$\Delta T_d=P_T(s)\,[g\,\Delta f+d\,\Delta W],\qquad \Delta f=K_p\,e,\qquad e=-\Delta T_d$$

**Step 2.1: loop gain** *[official, formula sheet: $G=PC$ / $L$]*: the product of the blocks around the loop, with controller $C=K_p$ and plant $g\,P_T(s)$:
$$L(s)=K_p\,g\,P_T(s)=91.65\,K_p\,\frac{15s+0.8}{300s^2+66s+1}$$

**Step 2.2: characteristic polynomial.** Closing the loop gives $\Delta T_d\,(1+L)=P_T\,d\,\Delta W$, so the closed-loop poles are the roots of $1+L(s)=0$. Multiply by the denominator of $P_T$:
$$300s^2+(66+1374.8\,K_p)\,s+(1+73.3\,K_p)=0$$

**Step 2.3: Routh table** *[Wasem, checked]*

| | col 1 | col 2 |
|---|---|---|
| $s^2$ | $300$ | $1+73.3K_p$ |
| $s^1$ | $66+1374.8K_p$ | $0$ |
| $s^0$ | $1+73.3K_p$ | $0$ |

Row 1 = even-power coefficients, row 2 = odd, last row computed recursively (תרגול 1). For 2nd order: stable ⇔ all coefficients the same sign.

**Step 2.4: stability.** $K_p>-0.048$ and $K_p>-0.0136$ → $K_p>-1/73.3\approx-0.0136$ GHz/K. A small negative $K_p$ is still stable because the plant is stable in open loop; we choose $K_p>0$ anyway (sign convention).

**Step 3: steady-state error for the burst.** From step 2.2 with $e=-\Delta T_d$ (same shape as $H_d=P/(1+D_cP)$, תרגול 4):
$$\frac{E(s)}{\Delta W(s)}=-\frac{d\,P_T(s)}{1+K_p g P_T(s)},\qquad e_{ss}=\lim_{s\to0}sE(s)=-\frac{0.2\,P_T(0)\,d}{1+K_pgP_T(0)}=-\frac{10.5\text{ K}}{1+73.3K_p}$$
The final value theorem is valid because the closed loop is stable (step 2.4). Checks: $K_p=0$ gives −10.5 K = open-loop rise $0.8\cdot13.1$; negative sign = hotter after the burst ✓; $K_pgP_T(0)$ is dimensionless ✓.

**Step 4: prediction vs simulation** *[simulated]* ($f_{req}=f_0+K_pe$, $f_0=1.146$ GHz; error before burst 0.000):

| $K_p$ [GHz/K] | Predicted $e_{ss}$ [K] | Simulated [K] |
|---|---|---|
| 0.05 | −2.25 | −1.95 |
| 0.13 | −1.00 | −0.85 |
| 0.5 | −0.28 | −0.24 |
| 2.0 | −0.071 | −0.060 |

Simulation ~15% smaller = linearization error: ΔW = 0.2 is a 25% change; $f$ drops 1.146 → ≈1.03 GHz, so the real extra heat $K\Delta Wf^2$ is less than the linear $d\Delta W$.

**What limits $K_p$:** Routh (continuous time) says any $K_p>0$; the sampled loop ($dt$ = 0.1 s) oscillates for $K_p\gtrsim4$. Estimate $K_p<2C_d/(g\,dt)\approx2\cdot20/(102.5\cdot0.1)\approx3.9$ GHz/K at the post-burst point. Also: saturation, sensor noise, and **delay**: at $K_p=0.5$ the crossover is $\omega_c\approx2.3$ rad/s (near crossover $P_T\approx\frac{1}{C_ds}$, so $\omega_c\approx K_pg/C_d$) and the phase margin ≈94°, so the delay margin $PM/\omega_c$ is ≈0.72 s at $W_0=0.8$ but only ≈0.64 s after the burst, where $g$ is larger *[linear analysis]*. The sampled loop with a delayed sensor is stable at 0.5 s and oscillates at 0.6 s *[simulated]*. A larger $K_p$ raises $\omega_c$ and shrinks this margin.

**Step 5: choosing $K_p$** *[Wasem's decision]*. Analysis gives the allowed range; simulation compares candidates on the same scenarios *[simulated, ideal sensor]*:

| $K_p$ [GHz/K] | S2 $e_{ss}$ [K] | S2 peak rise [K] | S2 time to 63% [s] | S4 $e_{ss}$ [K] | Margin to 3.9 |
|---|---|---|---|---|---|
| 0.05 | −1.95 | 1.95 | 3.9 | −4.13 | ×78 |
| 0.13 | −0.85 | 0.85 | 1.4 | −1.78 | ×30 |
| 0.25 | −0.46 | 0.46 | 0.7 | −0.96 | ×16 |
| **0.5** | **−0.24** | **0.24** | **0.4** | **−0.49** | **×7.8** |
| 1.0 | −0.12 | 0.12 | 0.2 | −0.25 | ×3.9 |
| 2.0 | −0.06 | 0.07 | 0.1 | −0.13 | ×1.9 |

S1 is the same for every gain: no overshoot, ≈45 s at $f_{max}$ (no integrator → no windup).

⚠️ **"Settling time" can mislead here.** A 2% criterion gives ≈13 s for $K_p=0.5$, but 2% of a 0.24 K change is 0.005 K. Most of the correction happens via the fast die pole (≈5 s) within 0.2–0.4 s; the tiny tail is the slow heatsink pole (≈61 s). For a thermal problem the questions are *how hot* and *for how long*, hence peak rise and time to 63%. Time scales: clock/DVFS act very fast, but temperature changes only as fast as heat flows into the thermal masses (seconds for the die, ~a minute for the heatsink; assumed values). Without control the burst heats the die by 10.5 K over about a minute; with $K_p=0.5$ the rise stops at 0.24 K in under a second.

$$K_p=0.5\ \tfrac{\text{GHz}}{\text{K}},\qquad f_{req}=1.146\text{ GHz}+0.5\,(T_{ref}-T_{meas})$$

Why 0.5: meets $|e_{ss}|\le1$ K for S2 and S4 (0.13 fails S4); caps the burst at 0.24 K, 63% of the response within 0.4 s; ≈6× below the sampling limit even where $g\approx130$ W/GHz ($f=1.3$ GHz, limit ≈3.1); limits noise ($\Delta f=K_p\cdot$noise: with ~0.2 K noise *[assumption]*, ±0.1 GHz at 0.5 vs ±0.4 GHz at 2); P is only the baseline, since PI removes $e_{ss}$. Trade-off: higher $K_p$ = smaller error and faster, but less margin and more noise. If the sensor is noisy, rerun with 0.25.

*In the defense:* "We chose $K_p=0.5$ GHz/K: it meets $|e_{ss}|\le1$ K for the burst and the cooling fault, caps the burst at 0.24 K within half a second, and stays 6–8× below the gain at which the sampled loop starts to oscillate, which leaves room for sensor noise."

**Summary, P controller:**

| Can | Can't |
|---|---|
| Hold 75 °C exactly at the design point $(W_0,f_0)$ | Remove the error when workload or cooling changes: $e_{ss}=-10.5/(1+73.3K_p)$ K, never 0 |
| Reduce a disturbance by $1+K_pgP_T(0)$ (≈37× at $K_p=0.5$) | Use an arbitrarily high gain (sampling, saturation, noise, delay) |
| React within seconds, no windup | Adapt $f_0$ by itself; that's what the integrator in PI does (§12) |

Sources: Routh, תרגול 1; closed-loop Routh example, תרגול 2 p. 3; $H_d=P/(1+D_cP)$, תרגול 4; final value theorem, תרגול 3 and the formula sheet.

---

## 12. Designing the PI controller (S2, S1, S4)

Same operating point and plant as §11. Design steps 1–4 and the final choice are Wasem's; the comparisons are *[simulated]* on the shared loop (`simulator/loop.py`) and Role 1's plant, ideal sensor unless stated. Code: `role2_classical_control/controllers.py` (`PIController`), `run_pi.py`, plots in `role2_classical_control/results/pi_*.png`.

**Step 1: controller form and two decisions** *[Wasem's decisions]*
$$f_{req}=f_0+K_p\,e+K_i\int_0^t e\,d\tau,\qquad C(s)=K_p+\frac{K_i}{s}=\frac{K_ps+K_i}{s}$$
$K_i$ in GHz/(K·s). The PI zero is at $s=-K_i/K_p$.
- **Keep $f_0=1.146$ GHz** as feedforward. The integrator starts at 0 and only supplies the *change* (≈ −0.12 GHz after the burst), so it converges faster and winds up less. $e_{ss}=0$ either way; that depends only on the pole at $s=0$.
- **Keep $K_p=0.5$ GHz/K.** One change at a time (P → P+I), and $K_p$ is already limited by sampling (≈3.9), delay margin (≈0.6 s), noise ($\Delta f=K_p\cdot$noise) and saturation.

**Step 2: loop gain and characteristic polynomial** *[Wasem, checked]*
$$L(s)=\Big(K_p+\frac{K_i}{s}\Big)\,g\,P_T(s)=\frac{(K_ps+K_i)(1374.75s+73.32)}{s\,(300s^2+66s+1)}$$
$$300s^3+(66+1374.75K_p)s^2+(1+73.32K_p+1374.75K_i)s+73.32K_i=0$$
Third order: the integrator adds one state (a pole at $s=0$), so the order rises from 2 to 3.

**Step 3: Routh** *[Wasem, checked]*, with $K_p=0.5$: $300s^3+753.4s^2+(37.66+1374.75K_i)s+73.32K_i$

| | col 1 | col 2 |
|---|---|---|
| $s^3$ | $300$ | $37.66+1374.75K_i$ |
| $s^2$ | $753.4$ | $73.32K_i$ |
| $s^1$ | $\frac{28373+1\,013\,740\,K_i}{753.4}$ | $0$ |
| $s^0$ | $73.32K_i$ | $0$ |

$s^1$ row: $K_i>-0.0280$; $s^0$ row: $K_i>0$. **The continuous loop is stable for every $K_i>0$**: Routh gives no upper limit. What does limit $K_i$: phase margin (integrator lag), delay and sampling (Routh assumes neither), windup in saturation, and, on the low side, convergence that becomes too slow.

**Step 4: steady-state error** *[Wasem]*
$$E(s)=-\frac{d\,P_T(s)}{1+C(s)gP_T(s)}\cdot\frac{0.2}{s}=-\frac{0.2\,d\,P_T(s)}{s+(K_ps+K_i)\,gP_T(s)}$$
$$e_{ss}=\lim_{s\to0}sE(s)=-\frac{0.2\cdot0\cdot d\cdot P_T(0)}{0+K_i\,gP_T(0)}=0$$
Valid because all poles of $sE(s)$ are the closed-loop poles, which are in the left half-plane for $K_i>0$ (step 3). Same for the cooling fault: any constant disturbance gives $e_{ss}=0$.

**Step 5: candidates and margins.** Wasem's candidates place the zero $K_i/K_p$ from two decades below $\omega_c\approx2.3$ rad/s up to $\omega_c$. Predicted extra phase lag at $\omega_c$: $\arctan(\omega_z/\omega_c)$. Computed margins *[linear analysis, continuous]*:

| $K_i$ [GHz/(K·s)] | Zero [rad/s] | PM at $W_0=0.8$ | Delay margin | PM after burst | Delay margin |
|---|---|---|---|---|---|
| 0 (P) | – | 94.2° | 0.72 s | 93.7° | 0.64 s |
| 0.01 | 0.02 | 93.7° | 0.72 s | 93.3° | 0.64 s |
| 0.05 | 0.10 | 91.7° | 0.70 s | 91.5° | 0.62 s |
| **0.12** | **0.24** | **88.2°** | **0.67 s** | **88.4°** | **0.60 s** |
| 0.5 | 1.00 | 71.8° | 0.51 s | 73.3° | 0.47 s |
| 1.2 | 2.40 | 54.1° | 0.32 s | 56.1° | 0.31 s |

Predictions held: ≈6° lost at 0.12 (predicted 6.0°), 22° at 0.5 (23.5°). At 1.2 the loss is 40°, not 46°, because the extra low-frequency gain moves $\omega_c$ up to 2.95 rad/s.

*[simulated, no anti-windup]*:

| Controller | S2 peak rise | S2: $\lvert e\rvert<0.05$ K for good after | Largest sensor delay still stable | S1 overshoot |
|---|---|---|---|---|
| P | 0.236 K | never (−0.236 K) | 0.5 s | 0.24 K (offset) |
| PI 0.01 | 0.222 K | 80.6 s | 0.5 s | 10.9 K |
| PI 0.05 | 0.210 K | 16.5 s | 0.5 s | 16.3 K |
| PI 0.12 | 0.197 K | 7.0 s | 0.5 s | 17.2 K |
| PI 0.5 | 0.164 K | 1.9 s | 0.4 s | 17.6 K |
| PI 1.2 | 0.138 K | 1.1 s | 0.2 s | 17.7 K |

Every PI removes the S2 and S4 error. But without anti-windup **every** PI overshoots the cold start by 11–18 K (up to ≈92 °C): during ≈45 s at $f_{max}$ the error is up to 50 K and the integral collects it. Windup is not a tuning problem.

**Step 6: anti-windup** (conditional clamping, §8) *[simulated]*:

| $K_i$ | S1 overshoot, no clamping | **S1 overshoot, clamping** | S1 settles to ±0.05 K | Leaves $f_{max}$ at |
|---|---|---|---|---|
| P | – | 0.236 K (offset) | never | 48.2 s |
| 0.01 | 10.9 K | **0.141 K** | 165 s | 48.2 s |
| 0.05 | 16.3 K | **0.077 K** | 88 s | 48.2 s |
| **0.12** | 17.2 K | **0.048 K** | **51 s** | 48.2 s |
| 0.5 | 17.6 K | **0.018 K** | 49 s | 48.2 s |
| 1.2 | 17.7 K | **0.041 K** | 49 s | 48.7 s |

- The integrator stays frozen through the whole warm-up ($f_{try}>f_{max}$ and $e>0$ from $t=0$), so every PI leaves $f_{max}$ exactly when P does, and the overshoot drops ≈100×. It unfreezes only in the last ≈0.31 K before the target ($e=(1.3-1.146)/0.5$).
- What overshoot remains is **not windup**: $f_0$ was designed for $W_0=0.8$ but S1 runs at $W=1$, so after warm-up the P term alone would settle 0.24 K too hot. A small $K_i$ removes that offset slowly, which is why the overshoot *shrinks* as $K_i$ grows up to 0.5; at 1.2 the lower phase margin takes over.
- S2 and S4 are identical with and without clamping: the burst and the fault never saturate, so clamping never acts there.

**Step 7: robustness to the (not yet agreed) sensor** *[simulated; noise 0.2 K and delay 0.3 s are assumptions]*. Last 300 s of S2, true die temperature:

| Sensor | Controller | S2 peak | $T_d$ jitter (std) | $f$ jitter (std) | S4 peak |
|---|---|---|---|---|---|
| Noise 0.2 K | P | 0.52 K | 0.072 K | 106 MHz | 0.75 K |
| | PI 0.05 | 0.37 K | 0.073 K | 107 MHz | 0.31 K |
| | **PI 0.12** | **0.36 K** | **0.076 K** | **108 MHz** | **0.28 K** |
| | PI 0.5 | 0.33 K | 0.086 K | 114 MHz | 0.31 K |
| Noise 0.2 K + delay 0.3 s | P | 0.67 K | 0.109 K | 112 MHz | 0.89 K |
| | PI 0.05 | 0.44 K | 0.112 K | 113 MHz | 0.39 K |
| | **PI 0.12** | **0.47 K** | **0.118 K** | **115 MHz** | **0.41 K** |
| | PI 0.5 | 0.63 K | 0.161 K | 135 MHz | 0.57 K |

0.05 and 0.12 behave almost the same in every case; 0.5 degrades once noise and delay combine (little phase margin left). The ≈106 MHz frequency jitter comes from $K_p$, not $K_i$: it matches $K_p\sigma=0.5\cdot0.2=0.1$ GHz, and the integrator averages noise out. So a noisy sensor is a reason to revisit $K_p$ (fallback 0.25, keeping $K_i/K_p$), not $K_i$.

**Choice** *[Wasem's decision, 29 Nov 2026; to be rechecked when the sensor model is agreed]*:
$$K_p=0.5\ \tfrac{\text{GHz}}{\text{K}},\quad K_i=0.12\ \tfrac{\text{GHz}}{\text{K·s}},\qquad f_{req}=1.146+0.5\,e+0.12\!\int e\,dt\quad\text{(conditional clamping)}$$

Why 0.12: keeps P's robustness (same 0.5 s delay tolerance, PM 94° → 88°) while the sensor model is still open; fast enough for a thermal system (S2 error gone in 7 s against the heatsink's 61 s; S1 settles to ±0.05 K in 51 s with 0.048 K overshoot); the zero at $K_i/K_p=0.24$ rad/s ≈ $\omega_c/10$ follows the textbook rule. Why not 0.5: 7 s → 1.9 s is thermally negligible (peak 0.20 vs 0.16 K) but costs 15° of phase margin, drops the delay tolerance to 0.4 s, and degrades with noise plus delay. Recheck only if the agreed sensor has ≥0.4 s delay or noise well above 0.2 K.

*In the defense:* "We kept $K_p=0.5$ and added $K_i=0.12$, which puts the PI zero a decade below crossover. The error goes to zero within seconds, the phase margin drops by only 6°, and the loop tolerates the same 0.5 s sensor delay as P. Conditional clamping cut the cold-start overshoot from 17 K to 0.05 K."

**Summary, P vs PI** *[simulated, ideal sensor, chosen gains]*:

| | P ($K_p=0.5$) | PI ($K_p=0.5$, $K_i=0.12$, clamping) |
|---|---|---|
| S2 burst: peak rise / final error | 0.236 K / −0.236 K | 0.197 K / 0 (within 0.05 K after 7 s) |
| S4 cooling fault: peak / final error | 0.491 K / −0.491 K | 0.034 K / 0 |
| S1 cold start: overshoot / ±0.05 K | 0.236 K offset / never | 0.048 K / 51 s |
| Phase margin / delay margin (after burst) | 93.7° / 0.64 s | 88.4° / 0.60 s |
| Needs anti-windup? | No | Yes (17 K overshoot without it) |
| Order of closed loop | 2 | 3 |

Sources: Routh, תרגול 1; final value theorem, תרגול 3 and the formula sheet; gain and phase margins, תרגול 7.

---

# Part IV · Status

## 13. Assumptions and open decisions

| Item | Value used | Status |
|---|---|---|
| Target $T_{ref}$ | 75 °C | *[team assumption]* |
| Ambient $T_a$ | 25 °C, constant | *[team assumption]* |
| $C_d, C_h, R_{dh}, R_{ha}$ | 20 J/K, 100 J/K, 0.3 K/W, 0.5 / 0.7 K/W | *[assumption]* (Role 1) |
| Power model | $P=10+50Wf^2$ W, $f$ in GHz | *[assumption]* (Role 1); $f^2$ is a simplification (§4) |
| Time step $dt$ | 0.1 s (simulation and controller) | *[team assumption]* |
| Frequency limits | 0.5 … 1.3 GHz | *[proposal]* (§9; DECISIONS.md D-001, Wasem's decision, awaiting Sharbel's confirmation) |
| Saturation block | Role 1 (Sharbel): `saturate_frequency()`, called by the shared loop | *[team]* (§8) |
| Frequency units in code | GHz | *[proposal]* (D-003) |
| Sensor | Ideal (no noise, bias, delay) | *[assumption]*; sensor model to be agreed |
| Scenario numbers | Workload levels, event at 1000 s, fault size | *[placeholders]* (§10) |
| P controller | $K_p=0.5$ GHz/K, $f_0=1.146$ GHz | *[Role 2 decision]* (§11) |
| PI controller | $K_p=0.5$ GHz/K, $K_i=0.12$ GHz/(K·s), $f_0=1.146$ GHz, conditional clamping | *[Role 2 decision]* (§12; DECISIONS.md D-010); recheck with the agreed sensor model |

**Still to be decided:** a safety limit $T_{max}$ and the response above it (over-temperature protection is a separate layer from regulation); what happens when the chip is too hot even at $f_{min}$ (cooling fault $R_{ha}>1.92$ K/W: frequency alone can't fix it, fault detection must alarm); a sensor model (noise, delay), which also decides whether $K_p$, $K_i$ need a recheck.

## 14. What comes next

| Step | What it adds | Status |
|---|---|---|
| Open-loop baseline | Why control is needed: at $f_{max}$ the chip settles at 100.6 °C | Done *[simulated]* |
| Threshold (on/off) | Simplest feedback; oscillates around the target | Done |
| P controller | Smooth control; small remaining error | Done (§11) |
| PI controller | Integral action removes the steady-state error | Done (§12) |
| Anti-windup | PI behaves well when $f$ hits its limits (§8) | Done (§12, step 6) |
| Observer + state feedback (Role 3) | Estimates the unmeasured heatsink temperature | Planned |
| Fault detection (Role 4) | Cooling and sensor faults from the observer residual | Planned |
| Comparison (Role 6) | All controllers, same scenarios and metrics | Planned |

---

# Appendices

## Appendix A. Terms and abbreviations

| Abbreviation | Meaning |
|---|---|
| GPU | Graphics processing unit; here any AI accelerator chip |
| DVFS | Dynamic voltage and frequency scaling: changing clock (and voltage) to control power |
| CMOS | Transistor technology of modern chips; switching power $\alpha CV^2f$ |
| P, PI | Proportional, proportional-integral controller |
| FVT | Final value theorem |
| PM | Phase margin: $180°+\angle L(j\omega_c)$, where $\lvert L(j\omega_c)\rvert=1$ |
| Delay margin | Largest pure delay the loop tolerates: $PM\,[\text{rad}]/\omega_c$ (a delay $e^{-s\tau}$ keeps $\lvert L\rvert$ and subtracts phase $\omega\tau$) |
| S1–S4 | Our four test scenarios (section 10) |
| TAU | Tel Aviv University |

**Hebrew ↔ English (course terms)**

| English | עברית |
|---|---|
| Transfer function | תמסורת / פונקציית תמסורת |
| Steady-state error | שגיאה במצב מתמיד |
| Pole / zero | קוטב / אפס |
| Disturbance | הפרעה |
| Root locus | דיאגרמת Root Locus (מקום השורשים) |
| Gain / phase margin | שולי הגבר / שולי פאזה |
| State space | מרחב המצב |
| Observability / controllability | אובסרבביליות / קונטרולביליות |
| Detectability / stabilizability | דטקטביליות / סטבלזבליות |
| Observer / estimator | משערך |

---

## Appendix B. Self-check questions (answer out loud, without notes)

1. Why does a P controller leave a steady-state error? Draw the circuit.
2. What happens to that error when cooling weakens? Why isn't that the full story?
3. What do the two poles of $P_T(s)$ represent physically? Why does weak cooling move only one of them?
4. Why is the f → T gain not constant? What does that mean for a fixed-gain PI?
5. What is windup? Why does it need saturation to happen? When exactly does the integrator freeze?
6. Why does the observer get $f_{applied}$ and not $f_{req}$?
7. Why are 0.5 and 1.3 GHz reasonable limits? What breaks if $f_{max}=1.0$ GHz?
8. When are the final value theorem and Bode margins *not* valid in our project?
9. What do $g$ and $d$ mean physically? Why do they change with the operating point?
10. Why must you check stability (Routh) before using the final value theorem?
11. Your S2 prediction is ~15% larger than the simulation. Why? Is that a problem?
12. Why did we choose $K_p=0.5$ GHz/K and not 2? What would change with a noisy sensor?
13. A 2% settling time of 13 s sounds slow. Why is it not, in this problem?
14. Which circuit element integrates? Why don't the plant's own capacitors remove the error?
15. Routh says PI is stable for any $K_i>0$. What actually limits $K_i$?
16. Why does a PD controller *not* remove the steady-state error?
17. Why does freezing the integrator whenever $f$ is saturated (ignoring the sign of $e$) work worse than conditional clamping?
18. After clamping, the S1 overshoot *shrinks* as $K_i$ grows (up to 0.5). Why? Is that windup?
19. A delay leaves $\lvert L(j\omega)\rvert$ unchanged. Why does it still destabilize the loop? Why is the delay margin smaller after the burst?
20. Why $K_i=0.12$ and not 0.5? If the sensor turns out noisy, which gain do you change, and why?

---

## Appendix C. Sources

- **Course materials** *[official]*: TAU Introduction to Control Theory, semester A 2026–27. Tutorial 1 (transfer functions, Routh), Tutorial 2 (block diagrams; closed-loop Routh example p. 3), Tutorial 3 (stability, steady-state error, final value theorem), Tutorial 4 (second-order systems, disturbances), Tutorial 7 (gain and phase margins), the course formula sheet, and the course notice on the bonus project (16 Nov 2026).
- **Plant model and parameters:** developed by Role 1 for this project; illustrative, not calibrated to a real GPU.
- **CMOS dynamic power** $P=\alpha CV^2f$: standard relation in any digital VLSI textbook.
- **Real GPU clock example:** NVIDIA H100 SXM5, base 1590 MHz, boost 1980 MHz. TechPowerUp GPU database, techpowerup.com/gpu-specs/h100-sxm5.c3900.
- **All simulation results** come from the team's own Python simulation, with the assumptions in §13. Scripts: `role2_classical_control/run_p_s2.py`, `run_pi.py`.
