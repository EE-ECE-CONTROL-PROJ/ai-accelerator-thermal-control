"""Builds study_notes_src.html (math still as \\( \\) / \\[ \\]); render.js turns math into KaTeX."""
import math, html

# ---------- SVG helpers ----------
INK = "#1d2433"; BLUE = "#1f4fa8"; ORG = "#b8560b"; GREY = "#6b7280"

def resistor_h(x1, y, x2, label, lx=None, ly=None):
    # horizontal zigzag between x1..x2 with leads
    L = x2 - x1; z0 = x1 + L*0.25; z1 = x2 - L*0.25; n = 6; w = (z1-z0)/n
    pts = [f"{x1},{y}", f"{z0},{y}"]
    for i in range(n):
        pts.append(f"{z0+w*(i+0.5)},{y + (-7 if i%2==0 else 7)}")
    pts += [f"{z1},{y}", f"{x2},{y}"]
    s = f'<polyline points="{" ".join(pts)}" fill="none" stroke="{INK}" stroke-width="1.6"/>'
    s += lab((x1+x2)/2 if lx is None else lx, y-14 if ly is None else ly, label)
    return s

def resistor_v(x, y1, y2, label, side=1):
    L = y2 - y1; z0 = y1 + L*0.25; z1 = y2 - L*0.25; n = 6; w = (z1-z0)/n
    pts = [f"{x},{y1}", f"{x},{z0}"]
    for i in range(n):
        pts.append(f"{x + (-7 if i%2==0 else 7)},{z0+w*(i+0.5)}")
    pts += [f"{x},{z1}", f"{x},{y2}"]
    s = f'<polyline points="{" ".join(pts)}" fill="none" stroke="{INK}" stroke-width="1.6"/>'
    s += lab(x + 14*side, (y1+y2)/2 + 5, label, anchor="start" if side > 0 else "end")
    return s

def cap_v(x, y1, y2, label, side=1):
    m = (y1+y2)/2
    s = (f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{m-5}" stroke="{INK}" stroke-width="1.6"/>'
         f'<line x1="{x-14}" y1="{m-5}" x2="{x+14}" y2="{m-5}" stroke="{INK}" stroke-width="2.2"/>'
         f'<line x1="{x-14}" y1="{m+5}" x2="{x+14}" y2="{m+5}" stroke="{INK}" stroke-width="2.2"/>'
         f'<line x1="{x}" y1="{m+5}" x2="{x}" y2="{y2}" stroke="{INK}" stroke-width="1.6"/>')
    s += lab(x + 20*side, m + 5, label, anchor="start" if side > 0 else "end")
    return s

def ground(x, y):
    return (f'<line x1="{x-12}" y1="{y}" x2="{x+12}" y2="{y}" stroke="{INK}" stroke-width="1.6"/>'
            f'<line x1="{x-7}" y1="{y+4}" x2="{x+7}" y2="{y+4}" stroke="{INK}" stroke-width="1.4"/>'
            f'<line x1="{x-3}" y1="{y+8}" x2="{x+3}" y2="{y+8}" stroke="{INK}" stroke-width="1.2"/>')

def wire(*pts):
    return f'<polyline points="{" ".join(f"{a},{b}" for a,b in pts)}" fill="none" stroke="{INK}" stroke-width="1.6"/>'

def dot(x, y, r=3.2, c=INK):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'

def lab(x, y, t, anchor="middle", cls="sm", fill=None):
    # t may contain _{..} for subscript
    out = ""; i = 0
    while i < len(t):
        if t.startswith("_{", i):
            j = t.index("}", i)
            out += f'<tspan baseline-shift="sub" font-size="11">{html.escape(t[i+2:j])}</tspan>'
            i = j + 1
        else:
            k = t.find("_{", i); k = len(t) if k < 0 else k
            out += html.escape(t[i:k]); i = k
    f = f' fill="{fill}"' if fill else ""
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="{cls}"{f}>{out}</text>'

def hlab(x, y, t, anchor="middle"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="sh">{html.escape(t)}</text>'

def isrc(x, y1, y2, label):
    m = (y1+y2)/2
    s = wire((x, y1), (x, m-16)) + wire((x, m+16), (x, y2))
    s += f'<circle cx="{x}" cy="{m}" r="16" fill="#fff" stroke="{INK}" stroke-width="1.6"/>'
    s += f'<line x1="{x}" y1="{m+9}" x2="{x}" y2="{m-7}" stroke="{INK}" stroke-width="1.6"/>'
    s += f'<path d="M{x-4},{m-4} L{x},{m-10} L{x+4},{m-4}" fill="none" stroke="{INK}" stroke-width="1.6"/>'
    s += lab(x - 24, m + 5, label, anchor="end")
    return s

def arrow_defs():
    return (f'<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker></defs>')

# ---------- Figure 1: closed loop ----------
def fig_loop():
    W, H = 760, 210
    s = [f'<svg class="svgfig" viewBox="0 0 {W} {H}" width="{W}" role="img" aria-label="Closed-loop block diagram">', arrow_defs()]
    y = 80
    def box(x, w, t, sub):
        r = f'<rect x="{x}" y="{y-22}" width="{w}" height="44" rx="4" fill="#fff" stroke="{INK}" stroke-width="2"/>'
        r += hlab(x + w/2, y + 5, t) if not t.startswith("$") else ""
        r += f'<text x="{x+w/2}" y="{y+40}" text-anchor="middle" class="sh small">{html.escape(sub)}</text>'
        return r
    def arr(x1, x2, t=None, tx=None):
        r = f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{INK}" stroke-width="1.6" marker-end="url(#ah)"/>'
        if t: r += lab((x1+x2)/2 if tx is None else tx, y - 10, t)
        return r
    s.append(lab(14, y + 5, "T_{ref}", anchor="start"))
    s.append(arr(52, 84))
    s.append(f'<circle cx="96" cy="{y}" r="12" fill="#fff" stroke="{INK}" stroke-width="1.6"/>')
    s.append(f'<text x="96" y="{y+5}" text-anchor="middle" class="st">Σ</text>')
    s.append(f'<text x="84" y="{y-16}" class="st" font-size="13">+</text>')
    s.append(f'<text x="100" y="{y+30}" class="st" font-size="15">−</text>')
    s.append(arr(108, 140, "e"))
    s.append(box(140, 90, "Controller", "Role 2: P / PI"))
    s.append(arr(230, 272, "f_{req}"))
    s.append(box(272, 90, "Saturation", "f_min … f_max"))
    s.append(arr(362, 436, "f_{applied}", tx=397))
    s.append(box(436, 88, "Power", "P(W, f)"))
    s.append(arr(524, 568, "P"))
    s.append(box(568, 98, "Thermal RC", "Role 1: plant"))
    s.append(arr(666, 740, "T_{d}", tx=700))
    # workload input
    s.append(f'<line x1="480" y1="10" x2="480" y2="{y-23}" stroke="{INK}" stroke-width="1.6" marker-end="url(#ah)"/>')
    s.append(lab(490, 24, "W", anchor="start")); s.append(hlab(508, 24, "workload (disturbance)", anchor="start"))
    # feedback
    s.append(wire((712, y), (712, 170), (560, 170)))
    s.append(dot(712, y))
    s.append(f'<rect x="460" y="152" width="100" height="36" rx="4" fill="#fff" stroke="{INK}" stroke-width="2"/>')
    s.append(hlab(510, 175, "Sensor"))
    s.append(f'<polyline points="460,170 96,170 96,{y+13}" fill="none" stroke="{INK}" stroke-width="1.6" marker-end="url(#ah)"/>')
    s.append(lab(300, 162, "T_{meas}"))
    s.append("</svg>")
    return "".join(s)

# ---------- Figure 2: two-node RC circuit ----------
def fig_two_node():
    W, H = 560, 230
    s = [f'<svg class="svgfig" viewBox="0 0 {W} {H}" width="{W}" role="img" aria-label="Two-node thermal RC circuit">']
    top, bot = 40, 190
    xs, xd, xh, xa = 70, 210, 380, 500
    s.append(isrc(xs, top, bot, "P"))
    s.append(wire((xs, top), (xd, top)))
    s.append(cap_v(xd, top, bot, "C_{d}", side=1))
    s.append(resistor_h(xd, top, xh, "R_{dh}"))
    s.append(cap_v(xh, top, bot, "C_{h}", side=1))
    s.append(wire((xh, top), (xa, top)))
    s.append(resistor_v(xa, top, bot, "R_{ha}", side=1))
    s.append(wire((xs, bot), (xa, bot)))
    s.append(dot(xd, top)); s.append(dot(xh, top))
    s.append(lab(xd, top - 14, "T_{d}", fill=BLUE)); s.append(hlab(xd, top - 30, "die"))
    s.append(lab(xh, top - 14, "T_{h}", fill=BLUE)); s.append(hlab(xh, top - 30, "heatsink"))
    s.append(ground(285, bot)); s.append(lab(285, bot + 30, "T_{a}")); s.append(hlab(320, bot + 30, "= ground", anchor="start"))
    s.append("</svg>")
    return "".join(s)

# ---------- Figure 3: P controller as a resistor ----------
def fig_p_resistor():
    W, H = 480, 220
    s = [f'<svg class="svgfig" viewBox="0 0 {W} {H}" width="{W}" role="img" aria-label="P controller drawn as a resistor to T_ref">']
    top, bot = 50, 180
    xv, xn, xr = 60, 250, 380
    # voltage source T_ref
    m = (top+bot)/2
    s.append(wire((xv, top), (xv, m-16))); s.append(wire((xv, m+16), (xv, bot)))
    s.append(f'<circle cx="{xv}" cy="{m}" r="16" fill="#fff" stroke="{INK}" stroke-width="1.6"/>')
    s.append(f'<text x="{xv}" y="{m-3}" text-anchor="middle" class="st" font-size="13">+</text>')
    s.append(f'<text x="{xv}" y="{m+11}" text-anchor="middle" class="st" font-size="13">−</text>')
    s.append(lab(xv - 24, m + 5, "T_{ref}", anchor="end"))
    s.append(resistor_h(xv, top, xn, "1/K_{p}"))
    s.append(hlab((xv+xn)/2, top - 30, "the controller", anchor="middle"))
    s.append(dot(xn, top)); s.append(lab(xn, top - 14, "T", fill=BLUE))
    s.append(cap_v(xn, top, bot, "C", side=1))
    s.append(wire((xn, top), (xr, top)))
    s.append(resistor_v(xr, top, bot, "R", side=1))
    s.append(wire((xv, bot), (xr, bot)))
    s.append(ground(xn - 60, bot)); s.append(lab(xn - 60, bot + 30, "T_{a}"))
    s.append("</svg>")
    return "".join(s)

# ---------- Figure 4: saturation characteristic ----------
def fig_sat():
    W, H = 330, 220
    x0, y0, x1, y1 = 50, 185, 310, 20
    fmn, fmx = 0.5, 1.3
    def X(f): return x0 + (f - 0.0) / 1.8 * (x1 - x0)
    def Y(f): return y0 - (f - 0.0) / 1.6 * (y0 - y1)
    s = [f'<svg class="svgfig" viewBox="0 0 {W} {H}" width="{W}" role="img" aria-label="Saturation characteristic">', arrow_defs()]
    s.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y0}" stroke="{GREY}" stroke-width="1.2" marker-end="url(#ah)"/>')
    s.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y1-6}" stroke="{GREY}" stroke-width="1.2" marker-end="url(#ah)"/>')
    s.append(f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(1.6)}" y2="{Y(1.6)}" stroke="{GREY}" stroke-width="1" stroke-dasharray="4 4"/>')
    s.append(f'<polyline points="{X(0.05)},{Y(fmn)} {X(fmn)},{Y(fmn)} {X(fmx)},{Y(fmx)} {X(1.75)},{Y(fmx)}" fill="none" stroke="{BLUE}" stroke-width="2.4"/>')
    for f, t in ((fmn, "f_{min}"), (fmx, "f_{max}")):
        s.append(f'<line x1="{x0}" y1="{Y(f)}" x2="{X(f)}" y2="{Y(f)}" stroke="{GREY}" stroke-width="0.8" stroke-dasharray="2 3"/>')
        s.append(lab(x0 - 6, Y(f) + 4, t, anchor="end"))
    s.append(lab(x1, y0 + 22, "f_{req}", anchor="end"))
    s.append(lab(x0 + 8, y1 + 4, "f_{applied}", anchor="start"))
    s.append(hlab(X(1.55), Y(1.3) - 10, "clipped"))
    s.append(hlab(X(0.25), Y(0.5) + 18, "clipped"))
    s.append(hlab(X(0.95) + 34, Y(0.95) + 8, "linear region", anchor="start"))
    s.append("</svg>")
    return "".join(s)

# ---------- Figure 5: steady-state T_d vs f (computed) ----------
TA, RDH, PI, K = 25.0, 0.3, 10.0, 50.0
def Tss(f, rha, W=1.0): return TA + (RDH + rha) * (PI + K * W * f * f)

def fig_tss():
    W, H = 640, 330
    x0, x1, yb, yt = 62, 600, 285, 40
    fa, fb, Ta_, Tb_ = 0.3, 1.5, 25.0, 130.0
    def X(f): return x0 + (f - fa) / (fb - fa) * (x1 - x0)
    def Y(T): return yb - (T - Ta_) / (Tb_ - Ta_) * (yb - yt)
    s = [f'<svg class="svgfig chart" viewBox="0 0 {W} {H}" width="{W}" role="img" aria-label="Steady-state die temperature versus frequency at full workload">']
    # outside-limits shading
    s.append(f'<rect x="{x0}" y="{yt}" width="{X(0.5)-x0}" height="{yb-yt}" fill="#f1f0ec"/>')
    s.append(f'<rect x="{X(1.3)}" y="{yt}" width="{x1-X(1.3)}" height="{yb-yt}" fill="#f1f0ec"/>')
    s.append(hlab((x0+X(0.5))/2, yt + 30, "below f_min"))
    s.append(hlab((X(1.3)+x1)/2, yt + 30, "above f_max"))
    # grid + axes
    for T in range(25, 131, 25):
        s.append(f'<line x1="{x0}" y1="{Y(T)}" x2="{x1}" y2="{Y(T)}" stroke="#e6e3dc" stroke-width="1"/>')
        s.append(f'<text x="{x0-8}" y="{Y(T)+4}" text-anchor="end" class="ax">{T}</text>')
    for f in (0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5):
        s.append(f'<text x="{X(f)}" y="{yb+18}" text-anchor="middle" class="ax">{f:.1f}</text>')
    s.append(f'<line x1="{x0}" y1="{yb}" x2="{x1}" y2="{yb}" stroke="{GREY}" stroke-width="1"/>')
    s.append(f'<text x="{(x0+x1)/2}" y="{yb+38}" text-anchor="middle" class="axt">frequency f [GHz]</text>')
    s.append(f'<text x="16" y="{(yt+yb)/2}" text-anchor="middle" class="axt" transform="rotate(-90 16 {(yt+yb)/2})">steady-state die temperature [°C]</text>')
    # target line
    s.append(f'<line x1="{x0}" y1="{Y(75)}" x2="{x1}" y2="{Y(75)}" stroke="{INK}" stroke-width="1.2" stroke-dasharray="6 4"/>')
    s.append(lab(x0+6, Y(75)-11, "T_{ref} = 75 °C", anchor="start", cls="axt"))
    # limit lines
    for f, t in ((0.5, "f_min = 0.5"), (1.3, "f_max = 1.3")):
        s.append(f'<line x1="{X(f)}" y1="{yt}" x2="{X(f)}" y2="{yb}" stroke="{GREY}" stroke-width="1" stroke-dasharray="2 3"/>')
        s.append(f'<text x="{X(f)+4}" y="{yb-6}" class="ax">{t}</text>')
    # series
    series = [(0.5, BLUE, "", "Normal cooling (R_ha = 0.5 K/W)"), (0.7, ORG, "7 4", "Weak cooling (R_ha = 0.7 K/W)")]
    for rha, c, dash, name in series:
        pts = []; f = fa
        while f <= fb + 1e-9:
            T = Tss(f, rha)
            if T <= Tb_: pts.append((X(f), Y(T)))
            f += 0.01
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a,b in pts)}" fill="none" stroke="{c}" stroke-width="2"{d} stroke-linecap="round"/>')
        fs = math.sqrt(((75 - TA) / (RDH + rha) - PI) / K)
        s.append(f'<circle cx="{X(fs):.1f}" cy="{Y(75):.1f}" r="5" fill="{c}" stroke="#fff" stroke-width="2"><title>{name}: f* = {fs:.3f} GHz</title></circle>')
        # hover targets
        f = 0.3
        while f <= 1.5 + 1e-9:
            T = Tss(f, rha)
            if T <= Tb_:
                s.append(f'<circle cx="{X(f):.1f}" cy="{Y(T):.1f}" r="9" fill="transparent"><title>{name}: f = {f:.1f} GHz → {T:.1f} °C</title></circle>')
            f += 0.1
    fs_n = math.sqrt(((75 - TA) / 0.8 - PI) / K); fs_w = math.sqrt(((75 - TA) / 1.0 - PI) / K)
    s.append(f'<text x="{X(fs_n)+8}" y="{Y(75)+18}" class="dl" fill="{INK}">f* = {fs_n:.3f}</text>')
    s.append(f'<text x="{X(fs_w)-8}" y="{Y(75)-10}" text-anchor="end" class="dl" fill="{INK}">f* = {fs_w:.3f}</text>')
    # direct labels at right end
    s.append(f'<text x="{X(1.3)+6}" y="{Y(Tss(1.3,0.5))+16}" class="dl">normal: {Tss(1.3,0.5):.1f} °C</text>')
    s.append(f'<text x="{X(1.3)-8}" y="{Y(Tss(1.3,0.7))+4}" text-anchor="end" class="dl">weak: {Tss(1.3,0.7):.1f} °C</text>')
    # legend
    s.append(f'<line x1="{x0}" y1="18" x2="{x0+26}" y2="18" stroke="{BLUE}" stroke-width="2.4"/><text x="{x0+32}" y="22" class="ax">Normal cooling</text>'); s.append(lab(x0+128, 22, "(R_{ha} = 0.5 K/W)", anchor="start", cls="ax"))
    s.append(f'<line x1="{x0+260}" y1="18" x2="{x0+286}" y2="18" stroke="{ORG}" stroke-width="2.4" stroke-dasharray="7 4"/><text x="{x0+292}" y="22" class="ax">Weak cooling</text>'); s.append(lab(x0+380, 22, "(R_{ha} = 0.7 K/W)", anchor="start", cls="ax"))
    s.append("</svg>")
    return "".join(s)

def tss_table():
    rows = "".join(f"<tr><td>{f:.1f}</td><td>{Tss(f,0.5):.1f}</td><td>{Tss(f,0.7):.1f}</td></tr>" for f in (0.5,0.7,0.9,1.0,1.1,1.2,1.3))
    return ('<details class="tbl"><summary>Table view of the chart</summary><table><thead><tr><th>f [GHz]</th><th>T<sub>d</sub> normal [°C]</th><th>T<sub>d</sub> weak [°C]</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></details>')

# ---------- Figure 6: linearized loop in deviation variables ----------
def fig_dev_loop():
    W, H = 760, 220
    s = [f'<svg class="svgfig" viewBox="0 0 {W} {H}" width="{W}" role="img" aria-label="Linearized loop in deviation variables">', arrow_defs()]
    y = 110
    def box(x, w, t):
        return (f'<rect x="{x}" y="{y-22}" width="{w}" height="44" rx="4" fill="#fff" stroke="{INK}" stroke-width="2"/>'
                + lab(x + w/2, y + 6, t))
    def arr(x1, x2, t=None, tx=None):
        r = f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{INK}" stroke-width="1.6" marker-end="url(#ah)"/>'
        if t: r += lab((x1+x2)/2 if tx is None else tx, y - 10, t)
        return r
    def summer(cx, cy):
        return (f'<circle cx="{cx}" cy="{cy}" r="12" fill="#fff" stroke="{INK}" stroke-width="1.6"/>'
                f'<text x="{cx}" y="{cy+5}" text-anchor="middle" class="st">Σ</text>')
    s.append(lab(14, y + 5, "ΔT_{ref} = 0", anchor="start"))
    s.append(arr(92, 124))
    s.append(summer(136, y))
    s.append(f'<text x="118" y="{y-14}" class="st" font-size="13">+</text>')
    s.append(f'<text x="140" y="{y+32}" class="st" font-size="15">−</text>')
    s.append(arr(148, 196, "e"))
    s.append(box(196, 60, "K_{p}"))
    s.append(hlab(226, y + 40, "controller"))
    s.append(arr(256, 312, "Δf"))
    s.append(box(312, 56, "g"))
    s.append(hlab(340, y + 40, "∂P/∂f"))
    s.append(arr(368, 418))
    s.append(summer(430, y))
    s.append(f'<text x="412" y="{y-14}" class="st" font-size="13">+</text>')
    s.append(f'<text x="436" y="{y-16}" class="st" font-size="13">+</text>')
    s.append(lab(430, 14, "ΔW"))
    s.append(f'<line x1="430" y1="20" x2="430" y2="34" stroke="{INK}" stroke-width="1.6" marker-end="url(#ah)"/>')
    s.append(f'<rect x="406" y="36" width="48" height="30" rx="4" fill="#fff" stroke="{INK}" stroke-width="2"/>')
    s.append(lab(430, 57, "d"))
    s.append(hlab(462, 56, "∂P/∂W", anchor="start"))
    s.append(f'<line x1="430" y1="66" x2="430" y2="{y-13}" stroke="{INK}" stroke-width="1.6" marker-end="url(#ah)"/>')
    s.append(arr(442, 500, "ΔP"))
    s.append(box(500, 88, "P_{T}(s)"))
    s.append(hlab(544, y + 40, "thermal plant"))
    s.append(arr(588, 740, "ΔT_{d}", tx=660))
    s.append(dot(700, y))
    s.append(wire((700, y), (700, 190), (136, 190)))
    s.append(f'<line x1="136" y1="190" x2="136" y2="{y+13}" stroke="{INK}" stroke-width="1.6" marker-end="url(#ah)"/>')
    s.append(hlab(420, 205, "ideal sensor: ΔT_meas = ΔT_d"))
    s.append("</svg>")
    return "".join(s)


import base64
def _png(name):
    return base64.b64encode(open("../../role2_classical_control/results/" + name, "rb").read()).decode()
PS2 = _png("p_controller_s2.png")
FIG = {"PS2IMG": PS2, "PIS1IMG": _png("pi_s1_antiwindup.png"), "PIS2IMG": _png("pi_s2.png"), "PIS4IMG": _png("pi_s4.png"), "DEVLOOP": fig_dev_loop(), "LOOP": fig_loop(), "TWONODE": fig_two_node(), "PRES": fig_p_resistor(), "SAT": fig_sat(), "TSS": fig_tss(), "TSSTABLE": tss_table()}

body = open("/tmp/notesbuild/content.html", encoding="utf-8").read()
for k, v in FIG.items():
    body = body.replace("{{" + k + "}}", v)
css = open("/tmp/notesbuild/style.css", encoding="utf-8").read()
fonts = open("/tmp/notesbuild/fonts.css", encoding="utf-8").read()
import re
kcss = open("/tmp/notesbuild/node_modules/katex/dist/katex.min.css", encoding="utf-8").read()
kcss = re.sub(r"@font-face\{[^}]*\}", "", kcss)
page = f"""<!DOCTYPE html>
<html lang="en" dir="ltr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Study Notes: AI-Accelerator Thermal Control</title>
<style>{fonts}{kcss}{css}</style></head>
<body>{body}</body></html>"""
open("/tmp/notesbuild/study_notes_src.html", "w", encoding="utf-8").write(page)
print("ok", len(page))
