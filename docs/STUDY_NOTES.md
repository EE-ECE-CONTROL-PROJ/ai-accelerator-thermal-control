# STUDY_NOTES — concepts we use, in one place

Living study sheet for the whole team. Formatted version with figures: [STUDY_NOTES.pdf](STUDY_NOTES.pdf). This file is the plain-text copy. Read it before meetings and before the presentation. Add to it whenever you learn something new.
Maintained by Wasem (Role 2). Last updated: 27 Nov 2026.

**Labels used:** *[official]* course requirement · *[team]* agreed by the team · *[proposal]* not yet agreed · *[assumption]* illustrative value, not a real GPU · *[simulated]* output of our code.

> These are learning notes, not report text. In the defense, staff can ask anyone about any block. If you can't explain a line here in your own words, ask before the presentation.

---

## 1. The system in one line

$$T_{ref} \;\to\; \text{controller} \;\to\; f_{req} \;\to\; \text{saturation} \;\to\; f_{applied} \;\to\; \text{power model} \;\to\; P_{heat} \;\to\; \text{thermal RC} \;\to\; T_d \;\to\; \text{sensor} \;\to\; T_{meas}$$

- The **workload** $W\in[0,1]$ is an outside input that we don't control (a disturbance).
- The **frequency** $f$ is our actuator.
- Error convention *[proposal]*: $e = T_{ref} - T_{meas}$. If $e > 0$ the chip is too cool, so increase $f$.
- Units *[proposal]*: SI in code. Temperature in °C, temperature *differences* in K.

*Intuition:* every block has one owner, but everyone must be able to explain every block. The arrows are the interfaces between roles; the saturation block's owner is still an open question.

---

## 2. Electrical analogy (the main way to think about the plant)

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

## 3. The plant model (Role 1, Sharbel)

Code: `role1_thermal_model/thermal_model.py`. All values are *[assumption]*.

**Power:**
$$P_{heat} = P_{idle} + K\,W\,(f/f_{ref})^2,\qquad P_{idle}=10\text{ W},\;K=50\text{ W},\;f_{ref}=1\text{ GHz}$$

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

⚠️ `thermal_step` returns **absolute °C**, but the state-space output $y$ is **K above ambient**. Never compare $y$ directly to 75 °C.

**Steady state:** $T_d = T_a + P(R_{dh}+R_{ha})$. At $W=1$, $f=1$ GHz ($P=60$ W): 73 °C with normal cooling and 85 °C with weak cooling *[simulated, matches the formula]*.

---

## 4. Transfer function: power → die temperature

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

## 5. The actuator: frequency → power (nonlinear)

$P$ depends on $f^2$ and is multiplied by $W$. Linearize around an operating point $(W_0, f_0)$:
$$\Delta P \approx \frac{2KW_0f_0}{f_{ref}^2}\,\Delta f \quad\Rightarrow\quad \frac{\Delta T_d}{\Delta f}(s) \approx \frac{2KW_0f_0}{f_{ref}^2}\,P_T(s)$$

- At $W_0=f_0=1$ the actuator gain is 100 W/GHz, so the DC gain from $f$ to $T_d$ is 80 K/GHz under normal cooling.
- The gain **changes with the workload and the operating frequency**, and it is zero at $W=0$. A fixed P/PI gain therefore behaves differently at different loads. This is the motivation for **gain scheduling**.
- Linear tools (transfer functions, final value theorem, root locus, Bode) are valid only near the operating point and only while the actuator is not saturated.

---

## 6. P controller (one-node intuition)

One node: $C\dot T = P - (T-T_a)/R$, with the controller $P = K_p(T_{ref}-T)$, $K_p$ in W/K.

- **Circuit view:** the controller acts like a **resistor $1/K_p$ connected to a voltage source $T_{ref}$**.
- **Steady-state error:** a voltage divider between $R$ (to ambient) and $1/K_p$ (to $T_{ref}$):
$$e_{ss} = \frac{T_{ref}-T_a}{1+K_pR}$$
  It is never zero for finite $K_p$. Higher gain gives a smaller error.
- *Intuition:* for finite $K_p$ the node can never reach $T_{ref}$; it always sits between $T_a$ and $T_{ref}$. A higher gain means a smaller "resistor" to $T_{ref}$, which gives a smaller error and a faster loop.
- **Faster loop:** the closed-loop time constant is $\tau_{cl} = \frac{RC}{1+K_pR}$. Two resistors in parallel discharge the capacitor faster.
- **General form:** $e_{ss} = \frac{r}{1+K_pP(0)}$ for a step reference with unity feedback (type-0 plant). For the two-node plant, $P(0)=R_{dh}+R_{ha}$.
- **Cooling fault:** if $R_{ha}$ rises, $P(0)$ rises and the P error *shrinks*. But the operating point and the actuator gain also move.

**Open question:** which circuit element acts as an integrator, so that PI can drive $e_{ss}\to0$? *(To answer and add here.)*

---

## 7. Saturation, windup, anti-windup

- **Saturation:** $f_{applied} = \min(\max(f_{req}, f_{min}), f_{max})$. It is nonlinear: $\text{sat}(2a)\neq 2\,\text{sat}(a)$ when clipped.
- **Windup:** while the actuator is saturated, the error doesn't go away, so the PI integrator keeps growing. When the error finally changes sign, the large stored integral holds the output at the limit too long. The result is overshoot and slow recovery.
- **If the limit is too tight** (for example $f_{max}$ below what the target needs), the actuator saturates *forever*, $e$ never reaches 0, and the integral grows without bound.
- **Conditional clamping anti-windup** *[proposal]*: freeze the integrator only when integrating would push further into saturation:
  - $f_{req} > f_{max}$ and $e > 0$, or
  - $f_{req} < f_{min}$ and $e < 0$.
- The anti-windup logic and the observer must use **$f_{applied}$**, not $f_{req}$.

---

## 8. Actuator limits $f_{min}$, $f_{max}$ *[proposal, D-001]*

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

**Note:** with these limits, S4 at $R_{ha}=0.7$ does *not* hold the frequency at $f_{min}$ in steady state, because $f^*=0.894$ GHz. Saturation at $f_{min}$ happens only during transients or for a fault with $R_{ha}>1.92$ K/W. WORKLOAD_SCENARIOS.md currently says "windup at f_min" for S4; that needs an update or a severe-fault variant.

---

## 9. Worked: linear model for the P controller (S2)

Operating point *[assumption]*: $W_0=0.8$ (S2 placeholder), normal cooling, $T_{ref}=75$ °C.

**Step 1.1: operating frequency.** Steady state (§3): $T_d=T_a+(R_{dh}+R_{ha})P$. Set $T_d=T_{ref}$, then solve the power model for $f$:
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

**Next (Wasem):** 2.3 Routh table; 2.4 the condition on $K_p$; step 3: $E(s)/\Delta W(s)$ and $e_{ss}$ for $\Delta W=0.2/s$.

Sources: Routh, תרגול 1; closed-loop Routh example, תרגול 2 p. 3; $H_d=P/(1+D_cP)$, תרגול 4; final value theorem, תרגול 3 and the formula sheet.

---

## 10. Scenarios and what each one shows *[proposal]*

| Scenario | What happens | What it shows |
|---|---|---|
| S2 heavy + burst | Step in $W$ | Disturbance rejection; P leaves an error, PI removes it |
| S1 cold start | Start at $T_a$, full load | Saturation at $f_{max}$ during warm-up; windup and overshoot; anti-windup |
| S4 cooling fault | $R_{ha}$ steps up mid-run | Robustness, plant change, observer residual, fault detection |
| S3 heavy → light → heavy | Workload drops, then returns | Recovery from saturation; optional |

A fair comparison means identical scenarios, initial conditions and limits for every controller.

---

## 11. Hebrew ↔ English terms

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

## 12. Self-check questions (answer out loud, without notes)

1. Why does a P controller leave a steady-state error? Draw the circuit.
2. What happens to that error when cooling weakens? Why isn't that the full story?
3. What do the two poles of $P_T(s)$ represent physically? Why does weak cooling move only one of them?
4. Why is the f → T gain not constant? What does that mean for a fixed-gain PI?
5. What is windup? Why does it need saturation to happen? When exactly does the integrator freeze?
6. Why does the observer get $f_{applied}$ and not $f_{req}$?
7. Why are 0.5 and 1.3 GHz reasonable limits? What breaks if $f_{max}=1.0$ GHz?
8. When are the final value theorem and Bode margins *not* valid in our project?
