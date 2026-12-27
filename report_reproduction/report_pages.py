# 01 - Title, students, research question and abstract
start('Adaptive AI-Accelerator Power &amp; Thermal Management with Fault Detection','Research project report  |  Semester A 2026-27')
p('Computer Engineering and Electrical Engineering • Tel Aviv University',size=11,color=GRAY,gap=12)
note('Research question.','Does incorporating an observer-estimated heatsink temperature into clock-frequency feedback improve thermal regulation and useful-work efficiency compared with classical die-temperature controllers, and can the same observer support detection of abnormal cooling and sensor behavior?')
sub('Team')
table(['Student','Student ID'],TEAM_ROWS,[BW*.65,BW*.35],font=9.5)
sub('Abstract')
p('This project models a virtual accelerator as a two-node thermal resistance-capacitance network. The clock frequency is the manipulated variable, workload is a disturbance, and only die temperature is measured. We compare hysteresis, P, PI and observer-based state feedback in a shared nonlinear, sampled simulation with actuator limits. A Luenberger observer reconstructs the hidden heatsink state and also provides the innovation for an adaptive fault detector.',size=10.3,gap=6)
p('In the tested operating conditions, the retuned PI provides the most consistent feasible temperature tracking. Under a weak cooling loss, PI returns to 75°C while state feedback settles 0.837 K below it; however, state feedback exhibits much less clock movement under sensor noise. An exploratory ablation removing only the estimated-heatsink term produces a 4.009 K hot offset in the same weak-cooling case, supporting the value of hidden-state information in that particular controller. The adaptive PI-based detector identifies all 100 injected faults in 120 simulations, with no false alarms in the 20 healthy runs.',size=10.3,gap=6)
p('Results are simulations, not hardware safety claims. The recommended configuration is the retuned PI with conditional anti-windup and observer-based supervision; state feedback is a promising alternative for smooth actuation and further design work.',size=10.3,gap=4)
p('Evidence snapshot: main 80ccd47 (D-014 retuned controller); independent selected verification and explicitly identified exploratory experiments.',size=8.6,color=GRAY,font='AI',gap=0)
end()

# 02 - introduction and architecture
start('Engineering problem and system architecture','1  |  Project objectives')
p('An accelerator converts electrical power into heat. A rise in clock frequency or computational workload increases power in our model. Without feedback, the die may become hotter than the design target; permanent conservative throttling, on the other hand, reduces useful computation. This motivates a closed loop that adapts the clock frequency to the operating condition instead of holding it constant.')
p('Our design objective is to regulate die temperature near 75°C whenever this is physically feasible, while limiting oscillation, excessive frequency movement and energy per unit of work. The additional reliability objective is to detect discrepancies between expected and measured thermal behavior. The temperature reference is an assumed target, not a specified maximum safe temperature.')
sub('Signal flow and alternative control paths')
# Main diagram: forward control and subsidiary observer loop.
top=Y; main_y=top-71
box(ML,main_y,96,42,'Controller','Choose one design',TEAL)
box(ML+116,main_y,96,42,'Select & limit','0.5-1.3 GHz',TEAL)
box(ML+232,main_y,127,42,'Power + thermal plant','True die & heatsink',TEAL)
box(ML+379,main_y,132,42,'Die sensor','T_meas',TEAL)
for xx1,xx2 in [(ML+96,ML+116),(ML+212,ML+232),(ML+359,ML+379)]:arrow(xx1,main_y+21,xx2,main_y+21)
tx(c,ML+48,top-22,'T_ref = 75°C','AB',9.0,NAVY,True);arrow(ML+48,top-25,ML+48,main_y+42)
tx(c,ML+298,top-22,'Workload W; cooling R_ha','A',8.1,GRAY,True);arrow(ML+298,top-25,ML+298,main_y+42)
# Measurement feedback via line above boxes.
c.setStrokeColor(GRAY);c.setLineWidth(.8);c.setDash(3,2)
c.line(ML+445,main_y+42,ML+445,top-10);c.line(ML+445,top-10,ML+79,top-10);c.line(ML+79,top-10,ML+79,main_y+44);c.setDash()
arrow(ML+79,main_y+50,ML+79,main_y+42,GRAY)
# Observer branch, less clutter with labeled signals.
low=main_y-91
box(ML+10,low,210,46,'Luenberger observer','Uses measured die + prior applied power',HexColor('#2464ad'),HexColor('#edf3fb'))
box(ML+266,low,235,46,'Residual detector','r = T_meas − predicted die',HexColor('#c65634'),HexColor('#fff4e9'))
arrow(ML+220,low+23,ML+266,low+23,HexColor('#2464ad'))
tx(c,ML+243,low+31,'prior T_d','AB',7.2,NAVY,True)
c.setStrokeColor(HexColor('#2464ad'));c.setLineWidth(.95);c.line(ML+163,main_y,ML+163,low+46);arrow(ML+163,low+56,ML+163,low+46,HexColor('#2464ad'))
tx(c,ML+172,main_y-14,'f_applied, W','A',7.5,GRAY)
c.setStrokeColor(HexColor('#2464ad'));c.line(ML+445,main_y,ML+445,low+61);c.line(ML+445,low+61,ML+209,low+61);arrow(ML+209,low+61,ML+209,low+46,HexColor('#2464ad'))
arrow(ML+445,low+61,ML+445,low+46,HexColor('#2464ad'))
tx(c,ML+333,low+66,'T_meas','A',7.8,GRAY,True)
arrow(ML+39,low+46,ML+39,main_y,HexColor('#2464ad'));tx(c,ML+45,low+65,'estimates to StateFB','A',7.8,GRAY)
# Optional alarm path labelled below
c.setStrokeColor(HexColor('#c65634'));arrow(ML+384,low,ML+384,low-13,HexColor('#c65634'))
tx(c,ML+258,low-27,'Latched alarm → optional Select & Limit minimum-frequency override','A',8.0,AMBER,True)
Y=low-37
caption('Figure 1. Shared functional architecture, adapted from Roles 3-5. The classical controller uses the measured die temperature; only StateFB consumes both estimated states. The observer uses the actual previous applied input, never the unsaturated request.')
sub('Questions to evaluate')
p('<b>Tracking:</b> can the four controllers reject a workload step and a cooling change? <b>Hidden state:</b> does the heatsink term improve the configured state-feedback design? <b>Reliability:</b> can the residual detector identify faults without confusing normal noise with a fault?',size=10.3)
note('Scope.','The project is a software model of an accelerator, not a physical GPU, an AI training model, or a hardware-calibrated protection product. All parameters and results must be interpreted within that scope.')
end()

# 03 - thermal and power model
start('Physical thermal and power model','2  |  Role 1')
p('We model heat conduction using the compact RC approach used in thermal-management research [1]. Thermal resistance relates a temperature difference to heat flow; thermal capacitance describes the energy stored per unit temperature rise. The model has two lumped temperature states and assumes constant ambient temperature.')
# Thermal schematic
top=Y;yy=top-65
box(ML+5,yy,128,46,'Silicon die','T_d, C_d = 20 J/K',HexColor('#c65634'),HexColor('#fff1e9'))
box(ML+191,yy,128,46,'Heatsink','T_h, C_h = 100 J/K',HexColor('#ce8f34'),HexColor('#fff8e7'))
box(ML+377,yy,128,46,'Ambient','T_a = 25°C',HexColor('#2464ad'),HexColor('#edf3fb'))
arrow(ML+133,yy+23,ML+191,yy+23,AMBER);arrow(ML+319,yy+23,ML+377,yy+23,AMBER)
tx(c,ML+162,yy+35,'R_dh','AB',8.5,NAVY,True);tx(c,ML+348,yy+35,'R_ha','AB',8.5,NAVY,True)
tx(c,ML+69,top-8,'Generated power P','AB',9,NAVY,True);arrow(ML+69,top-11,ML+69,yy+46)
Y=yy-8
caption('Figure 2. Heat enters the die, flows into the heatsink, then to ambient. No direct die-to-ambient branch is included in this project.')
sub('Heat balance and power map')
eq('C<sub>d</sub> dT<sub>d</sub>/dt = P − (T<sub>d</sub> − T<sub>h</sub>)/R<sub>dh</sub>')
eq('C<sub>h</sub> dT<sub>h</sub>/dt = (T<sub>d</sub> − T<sub>h</sub>)/R<sub>dh</sub> − (T<sub>h</sub> − T<sub>a</sub>)/R<sub>ha</sub>')
eq('P = P<sub>idle</sub> + K W (f/f<sub>ref</sub>)<super>2</super> ,   0 ≤ W ≤ 1')
p('The two energy balances follow conservation of energy: heat entering a node minus heat leaving equals the rate of stored thermal energy. Power is chosen as a simplified monotonic function of normalized workload W and positive clock frequency; voltage and detailed switching activity are not modeled.')
table(['Parameter','Value','Parameter','Value'],[
 ('C<sub>d</sub>','20 J/K','C<sub>h</sub>','100 J/K'),
 ('R<sub>dh</sub>','0.3 K/W','R<sub>ha</sub>','0.5 K/W nominal'),
 ('T<sub>a</sub>','25°C','T<sub>ref</sub>','75°C'),
 ('P<sub>idle</sub>','10 W','K, f<sub>ref</sub>','50 W; 1 GHz'),
 ('f<sub>min</sub>, f<sub>max</sub>','0.5, 1.3 GHz','Δt','0.1 s')],[100,150,100,BW-350],font=9.3)
caption('Table 1. Implemented project parameters from params.py [4]. They are illustrative choices, not values fitted to a real accelerator.')
p('Cooling faults are modeled by raising R<sub>ha</sub>; the observer retains its nominal value. Sensor faults modify the measurement independently of the actual plant.')
end()

# 04 - equilibrium, transfer function, linearization
start('Equilibrium and local plant dynamics','3  |  Operating point and feasibility')
sub('Steady state and limits')
p('At thermal equilibrium both derivatives vanish. The same steady heat flow P crosses each resistance, so:')
eq('T<sub>d,eq</sub> = T<sub>a</sub> + (R<sub>dh</sub> + R<sub>ha</sub>)P<sub>eq</sub> ,   T<sub>h,eq</sub> = T<sub>a</sub> + R<sub>ha</sub>P<sub>eq</sub>')
eq('P<sub>eq</sub> = (T<sub>ref</sub> − T<sub>a</sub>)/(R<sub>dh</sub> + R<sub>ha</sub>) = 62.5 W  (nominal)')
eq('f<sub>eq</sub> = f<sub>ref</sub> √[(P<sub>eq</sub> − P<sub>idle</sub>)/(KW)] ,   W &gt; 0')
p('At nominal cooling T<sub>h,eq</sub> = 56.25°C. Frequency must satisfy the actuator limits. The 75°C target is not reachable under all disturbances.')
table(['Operating condition','Calculation','Implication'],[
 ('Full load, nominal','f<sub>eq</sub> = 1.02470 GHz','Feasible'),
 ('W = 0.8, nominal','f<sub>eq</sub> = 1.14564 GHz','P/PI operating point'),
 ('Full load, f = 1.3 GHz','P = 94.5 W; T<sub>d,eq</sub> = 100.6°C','Open loop too hot'),
 ('W = 0.3, f = 1.3 GHz','T<sub>d,eq</sub> = 53.28°C','Cannot heat to target'),
 ('Weak cooling, full load','R<sub>ha</sub> = 0.7; f<sub>eq</sub> = 0.8944 GHz','Feasible'),
 ('Severe cooling, f = 0.5','R<sub>ha</sub> = 2.2; T<sub>d,eq</sub> = 81.25°C','Cannot cool to target')],[160,223,BW-383],font=9.0)
sub('Laplace representation')
p('Linearize the thermal balances in temperature and power deviations with constant nominal resistances. Eliminating the heatsink state gives the transfer function from a power increment to die temperature:')
frac('G<sub>T</sub>(s) =','15s + 0.8','300s<super>2</super> + 66s + 1',' K/W',size=13.5)
p('Poles: −0.20363 and −0.01637 s<super>−1</super> (time constants 4.91 and 61.09 s); zero: −0.05333 s<super>−1</super>. The DC gain 0.8 K/W equals the total nominal thermal resistance. These poles express heat storage and heat transfer; the slow mode is mainly associated with cooling the combined thermal mass.',size=10.1)
sub('Linearized actuator and disturbance')
eq('ΔP ≈ g Δf + d ΔW ,   g = 2KW<sub>0</sub>f<sub>0</sub>/f<sub>ref</sub><super>2</super> ,   d = K(f<sub>0</sub>/f<sub>ref</sub>)<super>2</super>',size=11.7)
p('At W<sub>0</sub> = 0.8 and f<sub>0</sub> = 1.14564 GHz, g = 91.65 W/GHz and d = 65.625 W. Thus ΔT<sub>d</sub> = G<sub>T</sub>(s)[gΔf + dΔW]. Linearization applies near a fixed unsaturated operating point; simulations use the nonlinear power law.',size=10.1,gap=0)
end()

# 05 - classical controllers
start('Classical feedback controllers','4  |  Role 2')
p('The classical controllers use one measured signal. We define the feedback error e = T<sub>ref</sub> − T<sub>meas</sub>. A positive error corresponds to a cool die, so a higher frequency is requested. A negative error produces throttling. The negative-feedback sign is essential: reversing it would reinforce rather than oppose temperature deviations.')
# threshold and equations
sub('Threshold with hysteresis')
eq('T<sub>L</sub> = T<sub>ref</sub> − h = 74.25°C ,    T<sub>H</sub> = T<sub>ref</sub> + h = 75.75°C')
p('Below T<sub>L</sub>, request 1.3 GHz; above T<sub>H</sub>, request 0.5 GHz. Inside the band, retain the previous command. Hysteresis avoids switching on every small crossing but naturally causes cycling around the target.')
sub('Proportional control')
eq('f<sub>req</sub> = f<sub>0</sub> + K<sub>p</sub>e ,    C<sub>P</sub>(s) = K<sub>p</sub>')
p('A nominal frequency f<sub>0</sub> is required even at zero error. When a changed load or cooling condition requires a different frequency, P control generally needs a nonzero error to hold that correction.')
sub('Proportional-integral control')
eq('f<sub>req</sub> = f<sub>0</sub> + K<sub>p</sub>e + K<sub>i</sub>∫ e(t)dt ,    C<sub>PI</sub>(s) = K<sub>p</sub> + K<sub>i</sub>/s')
p('The integral stores the required steady correction. Once the target is reached, the integral can remain nonzero while e = 0. Zero steady-state error is expected for feasible constant disturbances if the nominal unsaturated loop is stable.')
table(['Controller','Implemented setting','Principal limitation'],[
 ('Threshold','h = 0.75 K','Cycling and switching'),
 ('P','K<sub>p</sub> = 0.50 GHz/K','Finite DC gain / offset'),
 ('PI','K<sub>p</sub> = 0.25 GHz/K; K<sub>i</sub> = 0.06 GHz/(K·s)','Windup unless limited')],[100,234,BW-334],font=9.3)
caption('Table 2. Current D-014 configuration [4]. For P and PI f₀ = 1.14564 GHz; the three alternatives are benchmarks, not simultaneous control paths.')
sub('Closed-loop response and disturbance rejection')
frac('T<sub>cl</sub>(s) =','C<sub>c</sub>(s) gG<sub>T</sub>(s)','1 + C<sub>c</sub>(s) gG<sub>T</sub>(s)',size=11.9)
frac('ΔT<sub>d</sub>/ΔW =','dG<sub>T</sub>(s)','1 + C<sub>c</sub>(s) gG<sub>T</sub>(s)',size=11.9)
p('The denominator expresses negative feedback. At DC, PI raises loop gain without bound, so the ideal stable loop rejects a constant workload disturbance. P leaves a finite error. At ΔW = 0.2 about W<sub>0</sub> = 0.8, the linear final-value estimate for P is −0.279 K; nonlinear simulation gives −0.236 K.',size=9.9,gap=0)
end()

# 06 - stability and design rationale
start('Stability, pole motion and gain tuning','5  |  Classical control theory')
p('Write G<sub>T</sub>(s) = N(s)/D(s), with N(s) = 15s + 0.8 and D(s) = 300s² + 66s + 1. For positive local power slope g, the P characteristic polynomial is D + K<sub>p</sub>gN. Its coefficients are positive for K<sub>p</sub> &gt; 0, which guarantees second-order continuous-time stability.')
# numerical root locus branches
g=2*50*.8*D['model']['f0'];kp=np.linspace(0,.5,201)
roots=np.array([np.sort(np.real(np.roots([300,66+15*g*k,1+.8*g*k]))) for k in kp])
plot('P pole branches versus gain (nominal W = 0.8)',[('Fast',kp,roots[:,0],'#2464ad',1.7),('Slow',kp,roots[:,1],'#087f70',1.7)],h=147,xlim=(0,.5),ylim=(-2.6,0),xlabel='Kp (GHz/K)',ylabel='Re(pole) (1/s)',xticks=[0,.1,.2,.3,.4,.5],yticks=[-2.5,-2,-1.5,-1,-.5,0])
caption('Figure 3. Analytically computed P root branches. At Kp = 0.5, poles are −2.4603 and −0.05103 s⁻¹; one approaches the plant zero and the other moves left.')
sub('PI characteristic polynomial and Routh test')
eq('300s<super>3</super> + (66 + 15gK<sub>p</sub>)s<super>2</super> + [1 + g(0.8K<sub>p</sub> + 15K<sub>i</sub>)]s + 0.8gK<sub>i</sub> = 0',size=11.6)
p('For a cubic a<sub>3</sub>s³ + a<sub>2</sub>s² + a<sub>1</sub>s + a<sub>0</sub>, positive coefficients and a<sub>2</sub>a<sub>1</sub> &gt; a<sub>3</sub>a<sub>0</sub> imply Hurwitz stability. At W = 1, g = 102.47 W/GHz, the PI coefficients are (300, 450.26, 113.72, 4.9185): 51,202 &gt; 1,476. Poles are −1.1952, −0.2510 and −0.05465 s<super>−1</super>. The sampled nominal eigenvalues are approximately 0.8766, 0.9757 and 0.9945 at Δt = 0.1 s.')
sub('Why the D-014 gains were selected')
table(['PI configuration','Old 0.50 / 0.12','Retuned 0.25 / 0.06'],[
 ('Clock jitter (σ = 0.3 K)','156.5 MHz','78.3 MHz'),
 ('Time at frequency limits','3.98%','0.017%'),
 ('S2 ideal overshoot','0.197 K','0.347 K'),
 ('S2 ±0.05 K settling','7.0 s','10.2 s'),
 ('Phase / delay margin at W=1','88.4° / 0.60 s','86.8° / 1.18 s')],[190,160,BW-350],font=9.1)
caption('Table 3. D-014 tuning sweep, 20 matched noise seeds and ideal model analysis [4].')
p('Lowering K<sub>p</sub> reduces direct noise-to-frequency gain; keeping K<sub>i</sub>/K<sub>p</sub> = 0.24 s<super>−1</super> preserves the PI zero. The alternative Kp/Ki = 0.25/0.12 settles faster but reduces phase and delay margins (77.4°, 1.00 s). P retains 0.50 because halving it would raise the S4 error to about 0.96 K. Continuous margin and pole analysis is local, not a proof in saturation or under arbitrary sensor delay.',size=9.9,gap=0)
end()

# 07 - anti-windup
start('Actuator saturation and anti-windup','6  |  Role 2 practical implementation')
p('Physical frequency constraints impose a static nonlinearity: the plant never receives a command outside the allowed range.')
eq('f<sub>applied</sub> = min(max(f<sub>req</sub>, 0.5), 1.3) GHz')
p('At a cold start, the large positive error requests a high frequency. If the PI integrates error while the actuator is unable to increase frequency, excessive integral action is stored and produces overshoot once the die approaches the target.')
sub('Implemented conditional clamping')
eq('f<sub>try</sub> = f<sub>0</sub> + K<sub>p</sub>e[k] + K<sub>i</sub>I[k−1]')
p('Freeze the integrator only when f<sub>try</sub> &gt; 1.3 and e &gt; 0, or f<sub>try</sub> &lt; 0.5 and e &lt; 0. Otherwise, update the integral by the rectangle rule:')
eq('I[k] = I[k−1] + e[k]Δt')
p('This allows the integral to unwind when the error pulls the command back toward the feasible range. The illustrative course slide also discusses back-calculation; the current code uses conditional clamping, not back-calculation.')
plot('Cold start: fixed clock, PI without and with clamping',[
 trace('S1_fixed','Td','Fixed 1.3 GHz','#89969b',1.2,(4,2)),
 trace('S1_noaw','Td','PI without anti-windup','#c65634',1.7),
 trace('S1_PI','Td','PI with anti-windup',COL['PI'],1.8)],h=216,xlim=(0,300),ylim=(20,106),ref=75,ylabel='Die temperature (°C)',yticks=[25,50,75,100])
legend_block([('Fixed max','#89969b'),('No clamping','#c65634'),('Clamped PI',COL['PI'])])
caption('Figure 4. Independently replayed S1 with the same full workload, ideal sensor and retuned PI gains. Peak temperature falls from 92.14°C to 75.10°C with clamping; the fixed maximum clock approaches 100.6°C.')
note('Engineering consequence.','A stable linearized controller does not remove actuator limits. When insufficient cooling or insufficient load makes the target infeasible, even an ideal controller cannot enforce 75°C. The anti-windup logic also does not implement a separate bumpless recovery from a latched safe-mode override.')
end()

# 08 - model in state space
start('State-space model and rank tests','7  |  Role 1 and Role 3')
p('The thermal equations are linear in the state variables at fixed resistance when input is electrical power. Use temperatures relative to ambient, so that the nominal state model has no constant offset.')
eq('x = [T<sub>d</sub> − T<sub>a</sub>, T<sub>h</sub> − T<sub>a</sub>]<super>T</super> ,   u = P ,   y = T<sub>d</sub> − T<sub>a</sub>')
eq('dx/dt = Ax + Bu ,    y = Cx + Du')
p('Dividing each heat balance by its thermal capacitance gives the general nominal matrices:')
top=Y
matrix([['−1/(C<sub>d</sub>R<sub>dh</sub>)','1/(C<sub>d</sub>R<sub>dh</sub>)'],['1/(C<sub>h</sub>R<sub>dh</sub>)','−(1/R<sub>dh</sub>+1/R<sub>ha</sub>)/C<sub>h</sub>']],'A =',ML+28,top-3,col_w=140,row_h=19) if False else None
# Symbolic equations in true mathematical subscript typography.
eq('A<sub>11</sub> = −1/(C<sub>d</sub>R<sub>dh</sub>) ,  A<sub>12</sub> = 1/(C<sub>d</sub>R<sub>dh</sub>)',size=12)
eq('A<sub>21</sub> = 1/(C<sub>h</sub>R<sub>dh</sub>) ,  A<sub>22</sub> = −(1/R<sub>dh</sub> + 1/R<sub>ha</sub>)/C<sub>h</sub>',size=12)
top=Y
matrix([['−0.166667','0.166667'],['0.033333','−0.053333']],'A =',ML+48,top-5,col_w=79,row_h=19)
matrix([['0.05'],['0']],'B =',ML+270,top-5,col_w=43,row_h=19)
matrix([['1','0']],'C =',ML+348,top-12,col_w=36,row_h=19)
tx(c,ML+437,top-24,'D = 0','M',13,NAVY)
Y=top-53
caption('A units: s⁻¹; B: K/J; C dimensionless; D: K/W. D = 0 because temperature cannot jump immediately when power changes.')
sub('Controllability: can power influence both states?')
eq('M<sub>c</sub> = [B   AB] ,   det(M<sub>c</sub>) = 8.3333 × 10<super>−5</super> ≠ 0 ⇒ rank(M<sub>c</sub>) = 2')
p('Power enters the die directly and the heatsink through thermal coupling. The PBH rank condition rank[λI − A, B] = 2 also holds at each plant eigenvalue because the off-diagonal coupling and the die input are nonzero.')
sub('Observability: can die measurements reconstruct the heatsink?')
eq('M<sub>o</sub> = [C; CA] ,   det(M<sub>o</sub>) = 0.166667 ≠ 0 ⇒ rank(M<sub>o</sub>) = 2')
p('The heatsink affects the derivative of die temperature through A<sub>12</sub> ≠ 0. The PBH test rank[λI − A; C] = 2 holds at both eigenvalues. For the nominal two-node network, full observability implies detectability, and full controllability implies stabilizability.')
note('Important distinction.','Observability means that the hidden state can be reconstructed from known inputs and output history in the model. It does not mean the heatsink is directly measured or that estimates are exact in the presence of noise or model mismatch.')
end()
# 09 - observer
start('Luenberger observer: reconstructing the hidden state','8  |  Role 3')
p('We do not add a physical heatsink sensor. Instead, the observer predicts both state variables from the nominal thermal model, previous actual power and the die measurement. The correction is driven by the difference between predicted and measured output [2].')
eq('d x̂/dt = A x̂ + BP + H(C x̂ − y) ,    H = −L')
p('The course convention uses H multiplying predicted minus measured output. Implementation uses L(y − Cx̂), so L = −H. With estimation error e<sub>x</sub> = x̂ − x and a matched noise-free model:')
eq('d e<sub>x</sub>/dt = (A + HC)e<sub>x</sub> = (A − LC)e<sub>x</sub>')
p('The known input cancels because the observer and plant receive the same power. By duality and full observability, we assign observer eigenvalues at −0.4 and −0.6 s<super>−1</super>. Matching trace and determinant (equivalently Ackermann on the dual pair) yields:')
eq('L = [0.7800, 1.1704]<super>T</super> s<super>−1</super> ,    H = [−0.7800, −1.1704]<super>T</super> s<super>−1</super>')
p('The two negative real poles guarantee convergence in the nominal model; forward-Euler eigenvalues of 0.96 and 0.94 are inside the unit circle. Faster observer poles can improve convergence but also transmit sensor noise; the selected dominant observer decay rate is five times the selected state-feedback dominant rate (0.4 versus 0.08 s<super>−1</super>).')
two_plots(dict(title='Die: actual and estimated',series=[trace('observer','Td','True',COL['True'],1.6),trace('observer','Td_hat','Estimated',COL['Estimated'],1.5,(5,2))],xlim=(0,50),ylim=(25,78),ylabel='Temperature (°C)',yticks=[30,45,60,75],events=[25]),
          dict(title='Heatsink: actual and estimated',series=[trace('observer','Th','True',COL['True'],1.6),trace('observer','Th_hat','Estimated',COL['Estimated'],1.5,(5,2))],xlim=(0,50),ylim=(30,63),ylabel='Temperature (°C)',yticks=[30,40,50,60],events=[25]),h=170)
legend_block([('True state',COL['True']),('Observer estimate',COL['Estimated'])])
caption('Figure 5. Independent observer check: true initial temperatures 55°C and 48°C versus estimates 30°C and 35°C; fixed f = 1.05 GHz and workload step 0.8→1 at 25 s. The observer does not receive ground truth after initialization.')
note('Result.','The Euclidean estimation error falls from 28.18 K to 0.1 K in 17.2 s, and to 1.59 × 10<super>−7</super> K by 49.9 s. A warm-up initialized with true states in the standard benchmark alone would not demonstrate this convergence.')
end()

# 10 - State feedback and separation
start('Using the estimated heatsink in feedback','9  |  Role 3')
p('State feedback differs from the three classical designs because it uses the internal thermal structure, not only the measured error. Define a nominal equilibrium at the reference temperature and nominal workload W = 1.')
eq('x<sub>eq</sub> = −A<super>−1</super>BP<sub>eq</sub> = [50, 31.25]<super>T</super> K')
eq('P<sub>req</sub> = P<sub>eq</sub> − K<sub>x</sub>(x̂ − x<sub>eq</sub>)')
p('Choose moderate real poles at −0.08 and −0.25 s<super>−1</super>. Pole placement on (A,B) gives K<sub>x</sub> = [2.20, 6.48] W/K. Thus the law adjusts requested power using both the estimated die and estimated heatsink deviations:')
eq('P<sub>req</sub> = 62.5 − 2.20(T̂<sub>d</sub> − 75) − 6.48(T̂<sub>h</sub> − 56.25) W',size=12)
p('For the same die estimate, a hotter heatsink requests lower power, reflecting its reduced ability to absorb die heat. The required power is converted to a clock command using the nominal workload W<sub>nom</sub> = 1 and the inverse map:')
eq('f<sub>req</sub> = f<sub>ref</sub> √[max(0, P<sub>req</sub> − P<sub>idle</sub>)/(K W<sub>nom</sub>)]')
p('The limiter then enforces the actuator range. The observer knows actual workload for power reconstruction; the controller itself uses the nominal workload in its inverse power map. This is a key distinction when interpreting mismatch.')
sub('Separation principle')
p('In the exact nominal unsaturated linear power-actuated model, express the augmented dynamics in coordinates (δx, e<sub>x</sub>), where δx = x − x<sub>eq</sub> and e<sub>x</sub> = x̂ − x. Substituting the feedback law and estimator error equation gives:')
# block matrix properly typeset
top=Y
tx(c,ML+30,top-30,'d/dt','M',12,NAVY)
matrix([['δx'],['e_x']],'',ML+65,top-4,col_w=47,row_h=21)
tx(c,ML+121,top-30,'=','M',13,NAVY)
matrix([['A − BKx','−BKx'],['0','A + HC']],'',ML+144,top-4,col_w=94,row_h=21)
matrix([['δx'],['e_x']],'',ML+346,top-4,col_w=49,row_h=21)
Y=top-58
eq('det(sI − A<sub>aug</sub>) = det(sI − (A − BK<sub>x</sub>)) det(sI − (A + HC))',size=12)
p('The block-triangular structure proves that nominal closed-loop poles consist of the two controller poles and the two observer poles. Both designs can be selected independently under these assumptions. No integral action is included in the state-feedback controller; cooling and workload mismatch may therefore produce an offset.')
note('Scope of the stability proof.','The proof applies only to the nominal linear loop. We simulated saturation, cooling changes and sensor faults. The observer knew the workload in every run. We did not simulate actuator delay or an unknown workload.')
end()

# 11 - fault detection
start('Observer-based residual and adaptive detection','10  |  Role 4')
p('The same state observer supplies a second, independent purpose: monitoring model consistency. A cooling fault changes heat dissipation, whereas a sensor fault alters the measured temperature without directly altering the physical plant. The detector uses the current prior estimate, before correcting with the current reading [3].')
eq('T<sub>meas</sub> = T<sub>a</sub> + Cx + v + f<sub>s</sub> ,    T̂<sub>d</sub> = T<sub>a</sub> + C x̂')
eq('r[k] = T<sub>meas</sub>[k] − T̂<sub>d</sub>[k] = −Ce<sub>x</sub>[k] + v[k] + f<sub>s</sub>[k]')
p('Here v is measurement noise, f<sub>s</sub> a sensor fault and e<sub>x</sub> = x̂ − x. For a matched noise-free model with stable observer poles, e<sub>x</sub> tends to zero and r tends to zero. A cooling fault can drive the error through model mismatch even when the sensor is healthy. A single residual cannot identify the fault uniquely.')
sub('Adaptive mean detector')
p('The detector tests for sustained model inconsistency rather than reacting to every noisy sample. With Δt = 0.1 s, a 20 s rolling window contains N = 200 samples:')
eq('r̄[k] = (1/N) Σ<sub>i=0</sub><super>N−1</super> r[k−i]')
eq('q[k] = (r[k] − r[k−1])<super>2</super>/2')
p('For independent equal-variance noise samples, Var(v[k] − v[k−1]) = 2σ². This motivates q as an approximate noise-variance estimator. Residuals can be correlated, so this is not a rigorous probability model.')
eq('v<sub>max</sub>[k] = max(mean<sub>2s</sub>(q), mean<sub>20s</sub>(q), mean<sub>40s</sub>(q))',size=12.5)
eq('θ[k] = α max(0.1 K, √v<sub>max</sub>[k]) ,   α = 0.0909478')
note('Alarm rule.','Once the window is full, an alarm is raised if |r̄[k]| &gt; θ[k]. The absolute value is applied after averaging so approximately zero-mean positive and negative noise can cancel. The multiplier was calibrated empirically; the threshold increases as the estimated noise grows.')
p('The simulator latches the alarm. Safe mode can force the minimum frequency, but the detection experiment disables it to separate detection from corrective action. A small persistent residual can be detected before 20 s have elapsed after injection because the rolling window is already full. Alternating or masked discrepancies may be missed.')
end()

# 12 - methods
start('Integrated simulation and evaluation protocol','11  |  Role 5 and Role 6')
p('A single simulator integrates the thermal model, sensor, selected controller, observer and optional detector. Each controller sees the same plant, references, limits, sample time, initial temperatures and scenario windows. The power map is evaluated with the saturated frequency, not the requested command.')
sub('Sampling order at each 0.1 s step')
# compact process row
top=Y;yy=top-48;gap=7;bw=(BW-6*gap)/7
for i,(a,b) in enumerate([('Measure','T_meas'),('Estimate','prior input'),('Detect','residual'),('Control','f_req'),('Limit','f_applied'),('Power','P(W,f)'),('Advance','Euler plant')]):
    x=ML+i*(bw+gap);box(x,yy,bw,38,a,b,TEAL)
    if i<6:arrow(x+bw,yy+19,x+bw+gap,yy+19)
Y=yy-9
p('Sensor readings precede the plant step. The observer advances its state using the preceding workload, actual applied frequency and previous residual. The current measurement produces the new innovation. The plant then advances both temperatures with forward Euler. The consistent timing prevents false residuals caused by using a future input.',size=10.1)
sub('Reference test scenarios')
table(['Scenario','Workload / cooling event','Scored interval'],[
 ('S1: cold start','W = 1 from t = 0; T<sub>d</sub> = T<sub>h</sub> = 25°C','0-800 s'),
 ('S2: burst','W = 0.8 → 1 at 1,000 s; nominal cooling','1,000-1,800 s'),
 ('S3: light-load phase','W = 1 → 0.3 at 1,000 s → 1 at 1,400 s','1,000-2,200 s'),
 ('S4: weak cooling','W = 1; R<sub>ha</sub> = 0.5 → 0.7 K/W at 1,000 s','1,000-1,800 s')],[127,270,BW-397],font=9.1)
caption('Table 4. Common test scenarios from Role 2 and Role 6 [4]. Runs start at ambient; the scored post-event windows in S2-S4 remove the initial warm-up.')
sub('Metrics and fairness')
p('<b>Thermal:</b> peak overshoot max(0, max(T<sub>d</sub> − T<sub>ref</sub>)), signed final error mean(T<sub>ref</sub> − T<sub>d</sub>) over the last 100 s, final peak-to-peak ripple, and settling within 1 K (100 s minimum hold). Metrics use true die temperature, not noisy measurements.')
p('<b>Energy and actuator:</b> E = Σ PΔt; work proxy J<sub>work</sub> = Σ W f<sub>applied</sub>Δt (GHz·s); energy per work = E/J<sub>work</sub>. Clock travel = Σ|Δf|, a switch counts |Δf| &gt; 0.01 GHz. Saturation is the fraction with a request outside the frequency range.')
p('<b>Reliability:</b> hits, misses, false alarms and time from fault injection to first latched alarm. Nominal benchmarks use an ideal sensor and no detector. Robustness uses matched noise seeds with σ = 0, 0.1, 0.3, 0.5 K. The agreed 0.3 K is a simplified assumption, not measured noise.')
note('Comparison caveat.','P/PI are designed about W = 0.8, while StateFB uses W = 1; their gains are the owners’ choices, not an identical-cost optimal tuning. Throughput and actuator metrics are proxies.')
end()

# 13 - curves of all scenarios
start('Thermal responses across all four scenarios','12  |  Nominal benchmark results')
p('Each panel is an independently reproduced ideal-sensor simulation. The reference (dashed gray) is 75°C. The four controllers run separately with the same applied-clock bounds and identical scenario conditions.')
def all_curves(sc):
    return [trace(sc+'_'+name,'Td',name,COL[name],.75 if name=='Threshold' else 1.5,(4,2) if name=='P' else None) for name in ['Threshold','P','PI','StateFB']]
two_plots(dict(title='S1 · cold start',series=all_curves('S1'),xlim=(0,180),ylim=(22,81),ref=75,ylabel='Die temperature (°C)',yticks=[25,40,55,70,80]),
          dict(title='S2 · workload 0.8 → 1 at 1,000 s',series=all_curves('S2'),xlim=(985,1100),ylim=(70,77),ref=75,ylabel='Die temperature (°C)',yticks=[70,72,74,76],events=[1000]),h=174)
two_plots(dict(title='S3 · heavy → light → heavy',series=all_curves('S3'),xlim=(950,1700),ylim=(50,81),ref=75,ylabel='Die temperature (°C)',yticks=[50,60,70,80],events=[1000,1400]),
          dict(title='S4 · cooling resistance increase',series=all_curves('S4'),xlim=(980,1300),ylim=(73.5,76.5),ref=75,ylabel='Die temperature (°C)',yticks=[74,75,76],events=[1000]),h=174)
legend_block([(name,COL[name]) for name in ['Threshold','P','PI','StateFB']])
caption('Figure 6. Four-scenario benchmark, plots from the current model and owner configurations. In S2/S4, the short transients are shown near the event; numerical metrics use the full specified score windows. Threshold oscillations are genuine switching responses.')
p('<b>S1:</b> saturation dominates early warm-up; PI clamping limits the peak. <b>S2:</b> PI eliminates the workload-induced offset while P remains hot. StateFB reaches target because the final workload matches its nominal design point. <b>S3:</b> the light-load section makes the target physically unreachable at maximum frequency. <b>S4:</b> PI returns to the reference; the state-feedback design becomes slightly cooler because the observer and inverse actuation remain nominal.')
note('Interpretation.','Improving the model or feedback does not bypass thermodynamic or actuator constraints. Therefore the unreachable S3 light-load interval is not evidence of instability, and the steady offset in S4 is not automatically a failure of state observability.')
end()

# 14 - table of all results and performance
start('Quantitative benchmark and energy trade-off','13  |  Role 6')
header=['Case','Controller','Peak above 75°C (K)','Final e (K)','Ripple (K)','Mean P (W)','Mean f (GHz)','E/work']
rows=[]
for r in B:
    rows.append([r['scenario'],r['controller'],tfmt(r['overshoot_K'],3),tfmt(r['ss_error_K'],3),tfmt(r['ripple_K'],3),
                 tfmt(r['mean_P_W'],1),tfmt(r['mean_f_GHz'],3),tfmt(r['J_per_GHz_s'],2)])
table(header,rows,[35,77,76,60,56,69,70,BW-443],font=8.15)
caption('Table 5. Full 16-row nominal benchmark. E/work in J/(GHz·s); e is signed (positive = too cool). All rows independently replayed and matched the current Role 6 committed metrics within numerical tolerance.')
# compact S4 frequency and power graphs to show tradeoff
two_plots(dict(title='S4 · applied frequency',series=[trace('S4_'+name,'f_applied',name,COL[name],.7 if name=='Threshold' else 1.4) for name in ['Threshold','P','PI','StateFB']],xlim=(995,1035),ylim=(.45,1.38),ylabel='Clock (GHz)',events=[1000],yticks=[.5,.9,1.3]),
          dict(title='S4 · electrical power',series=[trace('S4_'+name,'P',name,COL[name],.7 if name=='Threshold' else 1.4) for name in ['Threshold','P','PI','StateFB']],xlim=(995,1035),ylim=(20,99),ylabel='Power (W)',events=[1000],yticks=[25,50,75,95]),h=157)
legend_block([(name,COL[name]) for name in ['Threshold','P','PI','StateFB']])
caption('Figure 7. S4 event close-up. Threshold swings between the actuator extremes, while P, PI and StateFB change the clock continuously.')
p('In S4, PI delivers 718.4 GHz·s of useful-work proxy at 40.26 kJ, versus 647.3 GHz·s and 40.26 kJ for threshold: 9.9% lower energy per work (56.05 versus 62.19). StateFB has 55.68 J/(GHz·s), but lower work (710.5 GHz·s) and a cool offset of 0.837 K. Efficiency alone does not decide the best thermal controller.',size=9.9,gap=0)
end()

# 15 - ablation direct question
start('Does the heatsink estimate improve the controller?','14  |  Exploratory hidden-state ablation')
p('To address the research question directly, a supplementary simulation removes only the heatsink-deviation term from the implemented state-feedback controller. Both configurations use the same nominal power map, observer, die gain, actuators and scenarios. The full configuration uses K<sub>x</sub> = [2.20, 6.48], while the die-only ablation uses [2.20, 0] W/K. This is an explanatory test, not a separately optimized controller or a new team baseline.')
p('The nominal poles change from −0.08, −0.25 to approximately −0.03074, −0.29926 s<super>−1</super> when the heatsink term is removed. This also changes transient response, so the ablation does not claim a universal benefit over every possible die-only design.')
table(['Scenario','Full-state peak (K)','Die-only peak (K)','Full-state final e (K)','Die-only final e (K)'],[
 [s,tfmt(by(s,'StateFB')['overshoot_K']),tfmt(ab(s)['overshoot_K']),tfmt(by(s,'StateFB')['ss_error_K']),tfmt(ab(s)['ss_error_K'])] for s in ['S1','S2','S3','S4']],[60,111,111,113,BW-395],font=9.1)
caption('Table 6. Independently executed ideal-sensor ablation. Full-state results match the repository; die-only results are additional experiments, not committed team benchmarks.')
two_plots(dict(title='S1: cold-start trade-off',series=[trace('S1_StateFB','Td','Full',COL['StateFB'],1.6),trace('S1_DieOnly','Td','Die-only',COL['Die-only ablation'],1.6)],xlim=(0,200),ylim=(24,80),ref=75,ylabel='Die temperature (°C)',yticks=[25,40,55,70,80]),
          dict(title='S4: cooling-loss rejection',series=[trace('S4_StateFB','Td','Full',COL['StateFB'],1.6),trace('S4_DieOnly','Td','Die-only',COL['Die-only ablation'],1.6),trace('S4_PI','Td','PI',COL['PI'],1.5,(4,2))],xlim=(990,1400),ylim=(73.5,80),ref=75,ylabel='Die temperature (°C)',events=[1000],yticks=[74,75,77,79]),h=184)
legend_block([('Full StateFB',COL['StateFB']),('Die-only ablation',COL['Die-only ablation']),('PI',COL['PI'])])
caption('Figure 8. Supplementary ablation using the same source model; the role of the estimated heatsink is isolated by zeroing its feedback weight while leaving Kd unchanged.')
p('For S4, the full-state design improves the magnitude of the final error relative to its die-only ablation (0.837 K versus 4.009 K). For S1, die-only has no overshoot but takes 106.6 s to settle within 1 K, versus 72.5 s for full-state; adding the heatsink term accelerates this design at the cost of 2.381 K overshoot.')
note('Answer to the central question.','Hidden thermal information is useful in the configured state-feedback design, especially under cooling loss. It has measurable trade-offs and does not beat the current PI on steady tracking. This motivates an integral-augmented state-feedback design as future work, not a claim that our observer automatically improves every controller.')
end()
# 16 - robustness
start('Robustness: temperature, noise and actuator effort','15  |  Role 6')
p('Model-based feedback can reduce actuator sensitivity to noisy measurements. In the integrated S4 test, we compare Gaussian noise with standard deviation σ = 0.3 K using equal seeds 0-4. The retuned PI is the team baseline; a 2 s first-order measurement filter is a tested extension, not part of that baseline.')
rows=[]
for name in ['Threshold','P','PI','StateFB','PI+LPF']:
    n=next(x for x in NS if x['controller']==name)
    rows.append([name,tfmt(n['ss_error_K'],3),tfmt(n['ripple_K'],3),tfmt(n['f_travel_GHz'],1),tfmt(n['switches'],1),tfmt(n['J_per_GHz_s'],2)])
table(['Controller','Final e (K)','Ripple (K)','Clock travel (GHz)','Switches','E/work'],rows,[104,76,78,104,76,BW-438],font=9.0)
caption('Table 7. S4 at the agreed 0.3 K noise level: mean of five matched seeds. All five reproduced metrics rows agree with the updated Role 6 data. E/work in J/(GHz·s).')
levels=[0,.1,.3,.5]
series=[]
for name in ['Threshold','P','PI','StateFB','PI+LPF']:
    series.append((name,levels,[max(.08,float(noise('S4',lv,name)['f_travel_GHz'])) for lv in levels],COL[name],1.6,None))
two_plots(dict(title='Clock travel vs noise',series=series,xlim=(0,.5),ylim=(.08,3500),log_y=True,xlabel='Sensor noise σ (K)',ylabel='Clock travel (GHz)',xticks=levels,yticks=[.1,1,10,100,1000]),
          dict(title='S4 frequency under 0.3 K noise',series=[trace('noise_PI','f_applied','PI',COL['PI'],.9),trace('noise_StateFB','f_applied','StateFB',COL['StateFB'],1.8),trace('noise_PI+LPF','f_applied','PI+LPF',COL['PI+LPF'],1.3)],xlim=(1080,1090),ylim=(.55,1.2),xlabel='Time (s)',ylabel='Clock (GHz)',yticks=[.6,.8,1.0,1.2]),h=149)
legend_block([(name,COL[name]) for name in ['Threshold','P','PI','StateFB','PI+LPF']])
caption('Figure 9. Left: committed current Role 6 noise sweep at S4 (log-scale vertical axis; plotted clock travel). Right: independently replayed seed 0; all three trajectories use the same noise realization.')
p('At 0.3 K, StateFB travels 20.5 GHz compared with 722.1 GHz for PI (about 35-fold lower). It also reduces die ripple to 0.260 K versus 0.462 K, but retains the 0.837 K cooling mismatch. The filter cuts PI travel to 24.0 GHz and maintains near-zero offset, yet adds overshoot and phase lag. The PI+LPF extension therefore illustrates a trade-off rather than an automatic improvement.')
plot('S4, StateFB: true (dark) and estimated (blue dashed) heatsink', [trace('noise_StateFB','Th','True',COL['True'],1.6),trace('noise_StateFB','Th_hat','Estimated',COL['Estimated'],1.5,(4,2))],h=119,xlim=(975,1300),ylim=(52,63),events=[1000],ylabel='Heatsink (°C)',yticks=[53,56,59,62])
caption('Figure 10. Under cooling mismatch, estimates can be biased despite nominal observer stability (seed 0).')
end()

# 17 - reliability statistics
start('Fault reliability across all controller setups','16  |  Role 4 and Role 6')
p('The reliability experiment uses full workload for 800 s, Δt = 0.1 s, 20 matched seeds (400-419) per scenario and a noise increase from 0.3 K to 1.0 K at 500 s. Each controller is paired with the same nominal observer and AdaptiveMeanDetector; safe mode is disabled to isolate detection performance.')
p('A bias adds +5 K to measurement; a frozen sensor holds its last reading; weak and severe cooling change R<sub>ha</sub> from 0.5 to 0.7 or 2.2 K/W. A false alarm is any alarm in a healthy run or before injection. Delay is the first latched alarm time minus injection time.')
sub('Retuned PI: independently reproduced 120 runs')
rows=[]
for r in D['pi_fault']:
    ch=r['case'].capitalize()+(' at '+str(r['onset_s'])+' s' if r['onset_s'] is not None else '')
    rows.append([ch,'—' if r['onset_s'] is None else str(r['hits'])+'/20',str(r['false_alarms']),tfmt(r['median_delay_s'],2),tfmt(r['max_delay_s'],2),tfmt(r['peak_Td_C'],2)])
table(['Fault case','Hits','False alarms','Median delay (s)','Max delay (s)','Peak to alarm (°C)'],rows,[146,60,65,79,76,BW-426],font=8.9)
caption('Table 8. PI using D-014 gains; all 100 faults detected, no early alarms and 0/20 healthy alarms. Peak is the maximum true die temperature from injection through alarm, over detected trials.')
sub('How the selected controller affects detectability')
rows=[]
for name in ['Threshold','P','PI','StateFB','PI+LPF']:
    fr=next(r for r in R if r['controller']==name and r['case']=='stuck')
    rows.append([name,fr['median_delay_s'],fr['max_delay_s'],fr['delays_over_5s']+'/20'])
table(['Controller','Frozen median (s)','Frozen max (s)','Delays > 5 s'],rows,[132,126,124,BW-382],font=9.25)
caption('Table 9. Current repository reliability data, 20 frozen-sensor trials per setup. PI+LPF is the tested extension. All five setups together comprise 600 runs: 500 injected faults detected, 100 healthy runs without alarms, and no early alarms [4]. Only the 120-run PI subset was independently replayed for this report.')
p('Bias and cooling delays are nearly identical across these tested configurations. Frozen sensor detection differs: if true temperature changes little, the fixed reading may remain plausible. StateFB has the slowest typical frozen detection here, while threshold has the quickest because it cycles the die temperature. This is a limitation of a mean-residual detector, not a contradiction of the observed 20/20 counts.')
note('Statistical interpretation.','The counts describe a particular plant, fault sizes, model consistency, controller settings and seeded noise. They do not establish a population-level 100% detection rate or prove the true false-alarm probability is zero. A held-out calibration/validation split and broader fault sizes are desirable.')
end()

# 18 - fault signatures visual
start('Understanding the residual signatures','17  |  Measured-versus-predicted consistency')
p('Representative independently replayed traces below illustrate why fault mechanisms have different delays. In both tests the same retuned PI and observer operate at full workload; the seed is 400. The detector acts on the signed rolling mean rather than on the raw residual. The vertical dashed lines mark fault onset and first latched alarm.')
def faultline(key,field,name,col,lw=1.3,dash=None):
    a=TR['fault_'+key];v=np.asarray(a[field],float)
    return (name,a['t'],v,col,lw,dash)
def thresh(key,sign):
    a=TR['fault_'+key];return ('threshold' if sign>0 else '-threshold',a['t'],sign*np.asarray(a['theta'],float),'#b26529',1.2,(4,2))
bias=TR['fault_bias'];weak=TR['fault_weak cooling']
two_plots(dict(title='Bias: raw innovation',series=[faultline('bias','residual','Residual','#48677c',.95)],xlim=(497,508),ylim=(-4,8),ylabel='Residual (K)',yticks=[-4,0,4,8],events=[500,bias['alarm_time']],ref=0),
          dict(title='Bias: signed mean and adaptive bounds',series=[faultline('bias','mean','Mean',COL['PI'],1.7),thresh('bias',1),thresh('bias',-1)],xlim=(498,504),ylabel='Mean / threshold (K)',events=[500,bias['alarm_time']],ref=0),h=172)
two_plots(dict(title='Weak cooling: raw innovation',series=[faultline('weak cooling','residual','Residual','#48677c',.8)],xlim=(495,540),ylim=(-4,4),ylabel='Residual (K)',yticks=[-4,-2,0,2,4],events=[500,weak['alarm_time']],ref=0),
          dict(title='Weak cooling: signed mean and bounds',series=[faultline('weak cooling','mean','Mean',COL['PI'],1.7),thresh('weak cooling',1),thresh('weak cooling',-1)],xlim=(495,540),ylabel='Mean / threshold (K)',events=[500,weak['alarm_time']],ref=0),h=172)
legend_block([('Raw residual','#48677c'),('Signed mean',COL['PI']),('± adaptive threshold','#b26529')])
caption('Figure 11. Representative traces from the actual simulator. Bias alarm t = 500.3 s (0.3 s delay). Weak cooling alarm t = 513.8 s (13.8 s delay for seed 400), not the 20-seed median of 17.4 s. A 20 s rolling window can alarm early when already populated.')
p('<b>Bias:</b> the additive +5 K term enters measured output directly, so residual jumps before the true thermal state can respond. <b>Cooling:</b> the resistance change affects heatsink heat dissipation; thermal capacitance and observer correction cause discrepancy to develop gradually. The adaptive threshold helps avoid interpreting an increase in measurement variance as a fault.')
p('<b>Frozen sensor:</b> a reading that no longer updates may initially remain plausible. A frozen value near the predicted equilibrium can be difficult to detect. A nonzero residual indicates model inconsistency, which can also arise from an unmodeled power change or incorrect initial estimate. Isolation requires additional information or independent residual signatures.',size=10.05,gap=0)
end()

# 19 - safety and conclusion
start('Safe-mode response and physical feasibility','18  |  Protective action is separate from detection')
p('The detector raises and latches an alarm. In the optional safe mode, the shared limiter overrides the controller to f<sub>min</sub> = 0.5 GHz for the rest of the run. Reducing clock frequency reduces modeled power, but an alarm does not by itself guarantee thermal safety.')
eq('T<sub>d,eq</sub>(f<sub>min</sub>) = 25 + (R<sub>dh</sub> + R<sub>ha</sub>)(10 + 50 × 1 × 0.5<super>2</super>)')
p('For severe cooling R<sub>ha</sub> = 2.2 K/W, this gives 81.25°C, above the design target. At full workload, the largest cooling resistance for which the target remains reachable at f<sub>min</sub> is:')
eq('R<sub>ha,max</sub> = (75 − 25)/22.5 − 0.3 = 1.922 K/W')
p('The standard detector trials terminate at 800 s. To expose the much slower severe-cooling thermal transient, an additional experiment extends the severe fault to 2,000 s, keeping the same model, noise schedule, seed 400 and fault at 600 s.')
plot('Severe cooling, long-duration run: safe mode off versus on',[
 trace('severe_long_False','Td','Safe off','#c65634',1.5),
 trace('severe_long_True','Td','Safe on',COL['PI'],1.7)],h=232,xlim=(570,2000),ylim=(65,85),events=[600,608.3],ref=75,ylabel='Die temperature (°C)',yticks=[65,70,75,80,85],xticks=[600,950,1300,1650,2000])
legend_block([('Safe mode off','#c65634'),('Latched minimum-frequency override',COL['PI'])])
caption('Figure 12. Supplementary 2,000 s severe-cooling trial. Both alarms appear 8.3 s after injection. The override reduces the initial heating transient; both trajectories ultimately reach the minimum clock and approach the same 81.25°C physical equilibrium. Dashed horizontal line: 75°C target.')
table(['Configuration','Alarm delay','Peak after fault','Final 100 s mean','Final clock'],[
 ['Safe mode off','8.30 s','81.22°C','81.21°C','0.500 GHz'],
 ['Safe mode on','8.30 s','81.18°C','81.16°C','0.500 GHz']],[132,89,104,110,BW-435],font=9.2)
caption('Table 10. Actual additional severe-cooling simulations. Safe mode intervention is not the same as a guarantee of target recovery.')
note('Safety limitation.','The 75°C reference is not a validated T_max. A real protection policy needs a calibrated device model, hardware-specified trip threshold, validated latency, and possibly shutdown or workload reduction if clock throttling is insufficient.')
end()

# 20 - final interpretation and reproducibility
start('Conclusions, limitations and reproducibility','19  |  Answering the research question')
sub('Conclusions')
p('<b>1. Classical regulation.</b> PI with conditional clamping tracks the feasible target most consistently in S1-S4. Its integral removes the persistent offset that P and the configured state-feedback design exhibit under mismatch; retuning trades a small amount of speed for reduced noise-driven clock movement.')
p('<b>2. Hidden-state information.</b> The nominal plant is observable and controllable. The Luenberger observer reconstructs the hidden heatsink, and the configured state feedback uses that estimate to choose power/frequency. The direct heatsink-term ablation shows why this information matters under weaker cooling: error reduces from 4.009 K hot to 0.837 K cool, while the full controller is smoother under sensor noise than unfiltered PI. It is not universally superior: PI tracks exactly when feasible and the full state feedback overshoots more on cold start.')
p('<b>3. Fault supervision.</b> The same observer provides a meaningful innovation. Adaptive mean detection successfully identifies all injected faults in the tested scenarios; weak cooling and frozen sensors remain challenging. Detection is not fault isolation, and minimum-frequency protection alone cannot recover the design target under severe cooling loss.')
sub('Limitations and proposed next steps')
p('The model is lumped, parameters are assumed, the power map omits voltage/leakage and spatial hotspots, and the work metric is a proxy. No physical hardware measurements establish power, sensor accuracy or a thermal safety limit. Parameter uncertainty, actuator delay, independent fault calibration and additional fault sizes remain open. Suggested extensions: integral-augmented state feedback, explicit power/actuation penalties, calibrated observer gains, a verified protection policy, and real GPU measurements.',size=10.1)
sub('Reproducibility and verification')
p('Repository snapshot: <b>80ccd47832a9f608e6e0da2d7d643dc25c949554</b> (main; current Role 6 result rerun with D-014). The team repository contains all six modules, benchmark and reliability scripts, tests and automated figure generation. A standard full run uses:',size=10.0)
p('python -m pip install -r requirements.txt<br/>python run_all.py --check<br/>python -m role6_validation.benchmark<br/>python -m role6_validation.robustness<br/>python -m role6_validation.reliability<br/>python -m pytest<br/>python -m pytest role6_validation',size=9.2,leading=12.3,font='Con',gap=7)
p('Independent verification executed the retrieved plant, controller, observer, detector, loop and metrics; 16/16 nominal rows, 5/5 S4 robustness rows at σ = 0.3 K (25 runs), and all 120 retuned PI reliability trials matched the current committed tables. In the verification environment SciPy and Matplotlib were unavailable, so only two-state SISO pole placement used an equivalent NumPy Ackermann calculation with eigenvalue checks; figures are created directly from logs. The full repository test suite and full noise/reliability sweeps were not independently rerun here. Additional ablation, convergence, residual-trace and long-protection experiments are described in this report and accompanying reproduction package.',size=9.6,gap=6)
note('Recommended baseline.','Retuned PI + conditional anti-windup, with the nominal observer running for supervisory residual-based detection. Use the state-feedback controller as the modern-control comparison and investigate integral augmentation in future work.')
end()

# 21 - references and project contributions / disclosure
start('References and evidence provenance','20  |  Sources')
p('The literature references support the modeling and control principles. They do not establish the numerical parameters or verify a physical accelerator. Project-specific results are tied to the current source revision and the experiments described throughout the report.')
sub('References')
for item in [
'[1] K. Skadron et al., “Temperature-Aware Microarchitecture,” Proceedings of the 30th International Symposium on Computer Architecture (ISCA), pp. 2-13, 2003. Thermal RC modeling. <link href="https://www.cs.virginia.edu/~skadron/Papers/hotspot_isca03.abstract.html" color="#008585">Publisher/author abstract</link>.',
'[2] K. J. Åström and R. M. Murray, <i>Feedback Systems: An Introduction for Scientists and Engineers</i>, 2nd ed., Princeton University Press, 2021. Feedback, stability, state estimation and state feedback. <link href="https://press.princeton.edu/books/hardcover/9780691193984/feedback-systems" color="#008585">Book information</link>.',
'[3] R. Isermann, “Model-based fault-detection and diagnosis - status and applications,” <i>Annual Reviews in Control</i>, vol. 29, no. 1, pp. 71-85, 2005. <link href="https://doi.org/10.1016/j.arcontrol.2004.12.002" color="#008585">https://doi.org/10.1016/j.arcontrol.2004.12.002</link>.',
'[4] EE-ECE-CONTROL-PROJ, <i>ai-accelerator-thermal-control</i>, commit 80ccd47832a9f608e6e0da2d7d643dc25c949554. <link href="https://github.com/EE-ECE-CONTROL-PROJ/ai-accelerator-thermal-control/tree/80ccd47832a9f608e6e0da2d7d643dc25c949554" color="#008585">Repository snapshot</link>. Includes params.py, docs/DECISIONS.md (D-013, D-014), role1_thermal_model, role2_classical_control, role3_state_space, role4_fault_detection, simulator, role6_validation, and run_all.py.',
'[5] Team presentation, <i>Role 3 - State-Space &amp; Modern Control</i>, 36 slides, December 2026. Symbolic plant, observer, baseline controllers, state feedback and separation principle. Numerical gain selections are taken from [4], not conceptual sketches.',
'[6] Team presentation, <i>Role 4 - Fault Detection &amp; Reliability</i>, 10 slides, December 2026. Residual generation, adaptive threshold, fault injection and reliability results.',
'[7] Tel Aviv University, Introduction to Control Theory, course lectures/recitations on Laplace, feedback, root locus, state-space systems, pole placement and observers. Semester A 2026-27.'
]:p(item,size=9.6,leading=13.2,gap=7)
sub('Source-to-result map')
table(['Evidence','Report use'],[
 ['params.py; thermal_model.py','Plant matrices, physical parameters, equilibrium'],
 ['controllers.py; run_compare.py; retune_noise.csv','Implemented gains and tuning evidence'],
 ['modern_control.py','Observer, state-feedback and nominal pole placement'],
 ['detector.py; validate_pi.py; loop.py','Residual timing, calibrated adaptive detector, safe mode'],
 ['role6_validation/results/ (current CSVs)','Nominal performance, robustness and reliability'],
 ['Independent report reproduction package','Replayed metrics; new observer, ablation and protection tests']],[221,BW-221],font=8.6)
sub('AI assistance and team review')
p('AI tools assisted with implementation, mathematical checking, report preparation, data visualization and reproduction scripts. The numerical evidence comes from the stated repository snapshot and actual simulations, with analytical and supplementary experiments clearly identified.',size=9.4,gap=0)
end()
