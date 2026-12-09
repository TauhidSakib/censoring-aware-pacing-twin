"""The two paper diagrams (draw.io), journal style: thin strokes, panel letters, italic math, embedded data glyphs.
Every number and equation is taken from pacing/twin.py, pacing/controllers.py or the run outputs."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import glyphs as G
from drawio_lib import Diagram

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "diagrams")
INK = "#333333"
FONT = "Helvetica"


def T(fs=11, align="center", color=INK, bold=False, valign="middle"):
    return (f"text;html=1;whiteSpace=wrap;fontFamily={FONT};fontSize={fs};align={align};verticalAlign={valign};"
            f"fontColor={color};fontStyle={1 if bold else 0};spacing=0;")


def frame(d, nid, label, x, y, w, h):
    st = (f"rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#A0A0A0;strokeWidth=1;fontFamily={FONT};fontSize=13;"
          f"fontStyle=1;fontColor={INK};verticalAlign=top;align=left;spacingLeft=7;spacingTop=3;")
    d.node(nid, label, x, y, w, h, style=st, container=True)


def img(d, nid, b64, x, y, w, h):
    d.node(nid, "", x, y, w, h, style=f"shape=image;html=1;imageAspect=0;aspect=fixed;image=data:image/svg+xml,{b64};")


def arrow(width=1.3, color=INK, orth=True, dashed=False, jump=False, end="block"):
    return (f"endArrow={end};endFill=1;endSize=7;html=1;strokeColor={color};strokeWidth={width};rounded=0;"
            f"{'edgeStyle=orthogonalEdgeStyle;' if orth else ''}{'dashed=1;dashPattern=4 3;' if dashed else ''}"
            f"{'jumpStyle=arc;jumpSize=10;' if jump else ''}")


def shiftx(d, dx):
    for n in d.nodes.values():
        n["x"] += dx
    for e in d.edges:
        e["points"] = [(x + dx, y) for x, y in e["points"]]
        for k in ("p0", "p1"):
            if k in e:
                e[k] = (e[k][0] + dx, e[k][1])


def pframe(d, nid, x, y, w, h):
    st = "rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#A0A0A0;strokeWidth=1;"
    d.node(nid, "", x, y, w, h, style=st, container=True)


def shift(d, y_from, dy):
    """Move every node / edge point at or below y_from down by dy."""
    for n in d.nodes.values():
        if n["y"] >= y_from:
            n["y"] += dy
    for e in d.edges:
        e["points"] = [(x, y + dy if y >= y_from else y) for x, y in e["points"]]
        for k in ("p0", "p1"):
            if k in e and e[k][1] >= y_from:
                e[k] = (e[k][0], e[k][1] + dy)


def sub(d, nid, text, x, y, w, h=18):
    d.node(nid, text, x, y, w, h, style=T(12, align="left", color="#5A5A5A"))


def prune(d, ids):
    for i in ids:
        d.nodes.pop(i, None)


def letter(d, nid, L, x, y, title, w=375):
    d.node(nid, L, x, y, 18, 26, style=T(17, bold=True, align="left"))
    d.node(nid + "t", title, x + 22, y + 3, w, 21, style=T(14, align="left", bold=True))


# =====================================================================================================  Figure 1
GR = "#6A6A6A"


def fig1():
    d = Diagram("Diagram1_framework_overview")
    letter(d, "La", "a", 0, 0, "Closed-loop pacing with a censoring-aware digital twin", w=600)
    img(d, "heart", G.heart(215, 172), 0, 44, 215, 172)
    d.node("ht1", "patient (simulated)<br><font color='#6A6A6A'>600 patient-days, 6 indications</font>", 0, 226, 215, 36, style=T(12))

    frame(d, "fs", "sensing", 262, 35, 218, 255)
    mk, fn, t0 = G.markers(206, 125)
    img(d, "mk", mk, 268, 60, 206, 125)
    d.node("mk1", "<font color='#E69F00'>■</font> A &nbsp; <font color='#0072B2'>■</font> VS &nbsp; <font color='#D55E00'>■</font> VP",
           268, 192, 206, 18, style=T(12))
    d.node("mk2", "paced V: conduction time censored at the window <i>W</i>", 268, 218, 206, 50, style=T(12, color=GR))

    frame(d, "ft", "hybrid twin", 522, 35, 236, 255)
    img(d, "qc", G.qcurve(224, 135), 528, 60, 224, 135)
    d.node("eq", "<i>c</i> = <i>c</i><sub>0</sub> + 0.15 tanh <i>r<sub>c</sub></i><br>logit <i>q</i> = logit <i>q</i><sub>0</sub> + 3 tanh <i>r<sub>q</sub></i>", 528, 202, 224, 66, style=T(12))

    frame(d, "fm", "MPC", 800, 35, 200, 255)
    img(d, "hm", G.heat(188, 135), 806, 60, 188, 135)
    d.node("mp", "<i>u</i>* = argmin<sub><i>u</i></sub> E[<i>J</i>(<i>u</i>)]", 806, 202, 188, 66, style=T(12))

    d.edge("heart", "fs", style=arrow(), exit=(1, 0.567), entry=(0, 0.42))
    d.edge("fs", "ft", style=arrow(), exit=(1, 0.42), entry=(0, 0.42))
    d.edge("ft", "fm", style=arrow(), exit=(1, 0.42), entry=(0, 0.42))
    d.edge("fm", "heart", style=arrow(orth=True, color="#0072B2", width=1.3), exit=(0.5, 1), entry=(1, 0.8),
           points=[(900, 318), (238, 318), (238, 190)])
    d.node("ret", "<i>u</i>* = (rate, <i>W</i>)", 662, 296, 200, 18, style=T(12, color="#0072B2", align="left"))

    # ---- b: control-induced censoring
    letter(d, "Lb", "b", 0, 345, "Control-induced censoring")
    X0, MS, W = 150, 1.35, 250
    xw = X0 + W * MS
    lanes = ((425, "sensed"), (492, "paced"), (557, "blocked"))
    for yc, lab in lanes:
        d.line((X0 - 12, yc), (585, yc), color="#C8C8C8", width=1)
        d.node(f"ln{yc}", lab, 0, yc - 9, 132, 18, style=T(12, align="right"))
        d.node(f"a{yc}", "", X0 - 1.5, yc - 17, 3, 34, style="fillColor=#E69F00;strokeColor=none;", decor=True)
    xc = X0 + 175 * MS
    d.node("vs", "", xc - 1.5, 425 - 17, 3, 34, style="fillColor=#0072B2;strokeColor=none;", decor=True)
    d.line((X0 + 3, 450), (xc - 3, 450), color="#0072B2", width=1, end="block", start="block")
    d.node("cobs", "<i>c</i><sub>obs</sub>", X0 + 50, 453, 140, 18, style=T(12, color="#0072B2"))
    for yc in (492, 557):
        d.node(f"vp{yc}", "", xw - 2, yc - 22, 4, 44, style="fillColor=#D55E00;strokeColor=none;", decor=True)
    xg = X0 + 300 * MS
    d.node("ghost", "", xg - 1.5, 492 - 17, 3, 34, style="fillColor=none;strokeColor=#0072B2;dashed=1;strokeWidth=1;", decor=True)
    d.line((xw + 4, 517), (xg - 2, 517), color="#D55E00", width=1, dashed=True, end="block")
    d.node("cun", "<i>c</i> &gt; <i>W</i>", xw - 150, 499, 140, 18, style=T(12, align="right", color="#D55E00"))
    d.node("blk", "1 − <i>q</i>", xw - 150, 564, 140, 18, style=T(12, align="right", color="#D55E00"))
    d.line((xw, 392), (xw, 578), color="#555555", width=1, dashed=True)
    d.node("wl", "<i>W</i>", xw - 330, 380, 324, 18, style=T(12, align="right", color="#555555"))
    d.line((X0, 590), (585, 590), color=INK, width=0.9)
    for ms in (0, 100, 200, 300):
        d.line((X0 + ms * MS, 586), (X0 + ms * MS, 594), color=INK, width=0.9)
        d.node(f"tk{ms}", str(ms), X0 + ms * MS - 18, 597, 36, 18, style=T(11.5))
    d.node("tax", "time after atrial event (ms)", X0 + 60, 620, 300, 18, style=T(12))
    d.node("lik", "sensed: &nbsp;log <i>q</i> + log 𝒩(<i>c</i><sub>obs</sub>; <i>c</i>, <i>σ</i>)<br>"
           "paced: &nbsp;log[(1 − <i>q</i>) + <i>q</i>(1 − Φ((<i>W</i> − <i>c</i>)/<i>σ</i>))]", 0, 648, 590, 38,
           style=T(12, align="left"))

    # ---- c: bias
    letter(d, "Lc", "c", 600, 345, "Discarding paced beats biases the twin")
    img(d, "bias", G.bias(397, 306), 603, 380, 397, 306)
    for nid, txt, x in (("v1", "sense", 219), ("v2", "learn", 481), ("v3", "plan", 759)):
        d.node(nid, txt, x, 120, 40, 18, style=T(12, color="#555555"))
    shift(d, 375, 44)
    shift(d, 28, 30)
    sub(d, "sa", "Every beat is sensed, used to update a patient-specific twin, and the twin is used to plan the next pacing setting.", 22, 30, 960)
    sub(d, "sb", "Pacing at the window <i>W</i> hides when that beat would have conducted: the controller decides what is observed.", 22, 403, 560, 36)
    sub(d, "sc", "Learning only from sensed beats underestimates the conduction time; the censored likelihood recovers it.", 622, 403, 376, 36)
    shiftx(d, 10)
    pframe(d, "pb", 4, 368, 598, 400)
    pframe(d, "pc", 608, 368, 410, 400)
    d.edge("fs", "pb", style=arrow(color="#8A8A8A", dashed=True, jump=True, width=1.1), exit=(0.5, 1), entry=(0.636, 0))
    d.edge("ft", "pc", style=arrow(color="#8A8A8A", dashed=True, jump=True, width=1.1), exit=(0.5, 1), entry=(0.1, 0))
    d.node("z1", "detail", 388, 325, 48, 17, style=T(11, color="#8A8A8A", align="left"))
    d.node("z2", "detail", 598, 325, 48, 17, style=T(11, color="#8A8A8A", align="right"))
    prune(d, ["sa", "sb", "sc", "Lat", "Lbt", "Lct", "v1", "v2", "v3", "z1", "z2", "ht1", "mk2"])
    shift(d, 28, -36)
    shift(d, 404, -42)
    for k in ("pb", "pc"):
        d.nodes[k]["h"] -= 42
    enrich1(d)
    d.export(OUT)
    return d, fn, t0



# ----------------------------------------------------------------- readable labels + extra components (final coords)
BOXS = (f"rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor={INK};strokeWidth=1;fontFamily={FONT};"
        f"fontSize=11.5;fontColor={INK};spacing=3;")
G2 = "<font color='#6A6A6A'>"


def title(d, nid, text, x, y, w):
    d.node(nid, text, x, y, w, 21, style=T(14, align="left", bold=True))


def enrich1(d):
    N = d.nodes
    title(d, "Lat", "Closed-loop adaptive pacing", 32, 3, 420)
    title(d, "Lbt", "Control-induced censoring", 32, 342, 400)
    title(d, "Lct", "Bias from discarding paced beats", 632, 342, 370)
    N["fs"]["label"], N["fm"]["label"] = "device sensing", "predictive control"
    for k in ("eq", "mp"):
        N[k]["y"], N[k]["h"] = 194, 40
    d.node("cs", "beat log<br>" + G2 + "(<i>R</i>, <i>d</i>, <i>a</i><sub>P</sub>, <i>c</i><sub>obs</sub>, censored)</font>",
           282, 239, 198, 41, style=BOXS)
    d.node("ct", "online update<br>" + G2 + "Adam · 40 steps per 50 beats</font>", 542, 239, 216, 41, style=BOXS)
    d.node("cm", "133 candidates (19 × 7)<br>" + G2 + "horizon 8 · 8 scenarios</font>", 820, 239, 180, 41, style=BOXS)
    for nid, txt, x in (("e1", "EGM", 231), ("e2", "beats", 493), ("e3", "<i>q̂</i>, <i>ĉ</i>", 772)):
        d.node(nid, txt, x, 112, 36, 18, style=T(11, color="#555555"))
    d.node("pt", "patient · DDD pacemaker", 10, 216, 215, 18, style=T(12, color="#555555"))
    for yc, sub_ in ((425, "observed"), (492, "censored"), (557, "no conduction")):
        n = N[f"ln{yc}"]
        n["label"] = n["label"] + "<br>" + G2 + sub_ + "</font>"
        n["y"] -= 9
        n["h"] = 36


def enrich2(d):
    N = d.nodes
    title(d, "Lat", "Hybrid physics-informed twin", 46, 3, 400)
    title(d, "Lbt", "Censored likelihood", 46, 376, 300)
    title(d, "Lct", "Physics constraints at collocation points", 546, 376, 470)
    d.node("fut", "bounded fusion", 392, 122, 210, 18, style=T(12, bold=True))
    d.node("bnd", "bounded residual<br>" + G2 + "|Δ<i>c</i>| ≤ 150 ms<br>|Δ logit <i>q</i>| ≤ 3<br>zero-init last layer</font>",
           452, 214, 150, 76, style=BOXS)
    N["fn"]["label"] += " &nbsp;<span style='font-weight:normal;font-size:11px;color:#6A6A6A'>5–24–24–2, tanh</span>"
    d.node("ceq", "<font color='#9CCBEB'>■</font> observed <i>R</i> &nbsp; <font color='#777777'>●</font> collocation point"
           " &nbsp; <font color='#F3B79B'>■</font> refractory", 534, 586, 490, 18, style=T(11.5, align="left", color="#555555"))
    # rebuild loss as three term boxes
    for k in ("loss", "upd"):
        N.pop(k, None)
    d.edges = [e for e in d.edges if "loss" not in (e.get("s"), e.get("t"))]
    d.node("lb", "", 190, 648, 640, 56, style=f"rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor={INK};strokeWidth=1.2;",
           container=True)
    d.node("leq0", "<i>ℒ</i> =", 196, 660, 36, 32, style=T(13))
    for nid, x, w, a, b in (("Lc_", 238, 172, "cens", "censored NLL (b)"), ("Lp_", 438, 172, "phys", "constraints (c)"),
                            ("Lr_", 638, 184, "prior", "<i>θ</i> near population, <i>N</i> = 30")):
        d.node(nid, f"<i>ℒ</i><sub>{a}</sub><br>{G2}{b}</font>", x, 656, w, 40, style=BOXS)
    for nid, x in (("pl1", 416), ("pl2", 616)):
        d.node(nid, "+", x, 660, 16, 32, style=T(14))
    d.edge("pb", "Lc_", style=arrow(), exit=((324 - 14) / 498, 1), entry=(0.5, 0))
    d.edge("pc", "Lp_", style=arrow(), exit=(0.5, 1), entry=((560 - 438) / 172, 0), points=[(774, 638), (560, 638)])
    d.node("dat", "training window<br>" + G2 + "last 1500 beats<br>sensed + paced</font>", 860, 648, 160, 56, style=BOXS)
    d.edge("dat", "lb", style=arrow(), exit=(0, 0.5), entry=(1, 0.5))
    ex = (520 - 190) / 640
    fp, fn = N["fp"], N["fn"]
    d.edge("lb", "fp", style=arrow(color="#D55E00", dashed=True), exit=(ex, 1), entry=(0, 30 / fp["h"]),
           points=[(520, 734), (5, 734), (5, fp["y"] + 30)])
    d.edge("lb", "fn", style=arrow(color="#D55E00", dashed=True), exit=(ex, 1), entry=((234 - fn["x"]) / fn["w"], 1),
           points=[(520, 734), (5, 734), (5, 359), (234, 359)])
    d.node("upd", "∇<sub><i>θ</i>, <i>φ</i></sub> &nbsp;(Adam, lr 0.01)", 240, 738, 260, 18, style=T(12, color="#D55E00", align="left"))
    d.node("key", "<i>R</i> &nbsp;recovery time<br><i>d</i> &nbsp;autonomic drive<br><i>a</i><sub>P</sub> &nbsp;atrial paced"
           "<br><i>c</i><sub>prev</sub> &nbsp;last AV time<br><i>ℓ</i> &nbsp;nodal load", 40, 636, 140, 84,
           style=T(11.5, align="left", color="#555555"))


# =====================================================================================================  Figure 2
def fig2():
    d = Diagram("Diagram2_twin_internals")
    letter(d, "La", "a", 0, 0, "Hybrid physics-informed twin")
    feats = ["<i>R</i>", "<i>d</i>", "<i>a</i><sub>P</sub>", "<i>c</i><sub>prev</sub>", "<i>ℓ</i>"]
    ys5 = [250, 273, 296, 319, 342]
    frame(d, "fp", "physics prior <i>θ</i>", 80, 30, 270, 180)
    img(d, "ph", G.phys(258, 105), 86, 52, 258, 105)
    d.node("peq", "<i>c</i><sub>0</sub> = <i>c</i><sub>min</sub>(1 − <i>kd</i>) + <i>δa</i><sub>P</sub> + <i>A</i> e<sup>−<i>R</i>/<i>τ</i></sup><br>"
           "<i>q</i><sub>0</sub> = sig((<i>R</i> − ERP)/<i>w</i>)(1 − <i>p</i><sub>b</sub>)", 86, 163, 258, 40, style=T(12))
    frame(d, "fn", "residual network <i>φ</i>", 80, 222, 270, 132)
    xs = [118, 185, 252, 316]
    hid = [250 + 18.4 * k for k in range(6)]
    ns = [ys5, hid, hid, [278, 316]]
    for L in range(3):
        for y0 in ns[L]:
            for y1 in ns[L + 1]:
                d.line((xs[L] + 5, y0), (xs[L + 1] - 5, y1), color="#C9C9C9", width=0.5)
    for L, layer in enumerate(ns):
        for k, y in enumerate(layer):
            fill = "#FFFFFF" if L == 0 else ("#CC79A7" if L == 3 else "#F2DCEA")
            d.dot(f"n{L}_{k}", xs[L] - 5, y - 5, 10, fill=fill, stroke="#8E4F7A")
    d.node("nnr", "<i>r<sub>c</sub></i>", 324, 260, 22, 18, style=T(12, color="#8E4F7A"))
    d.node("nnr2", "<i>r<sub>q</sub></i>", 324, 322, 22, 18, style=T(12, color="#8E4F7A"))
    for i, (lab, y) in enumerate(zip(feats, ys5)):
        d.node(f"f{i}", lab, 0, y - 9.5, 46, 19, style=T(12.5, align="right"))
        d.line((50, y), (xs[0] - 6, y), color="#8C8C8C", width=0.8)
        if i < 3:
            d.dot(f"jn{i}", 60, y - 2.5, 5, fill="#E69F00", stroke="#E69F00")
    d.line((62.5, ys5[2]), (62.5, 120), color="#E69F00", width=1.1)
    d.line((62.5, 120), (80, 120), color="#E69F00", width=1.1, end="block")

    d.node("fu", "<i>c</i> = <i>c</i><sub>0</sub> + 0.15 tanh <i>r<sub>c</sub></i><br>logit <i>q</i> = logit <i>q</i><sub>0</sub> + 3 tanh <i>r<sub>q</sub></i>",
           368, 146, 210, 60, style=f"rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor={INK};strokeWidth=1;"
                                  f"fontFamily={FONT};fontSize=12;spacing=4;")
    d.node("fu2", "bounded:<br>|Δ<i>c</i>| ≤ 150 ms<br>|Δ logit <i>q</i>| ≤ 3<br>last layer starts at zero", 428, 214, 150, 80,
           style=T(12, color="#666666", align="left"))
    frame(d, "fo", "twin output", 592, 30, 408, 320)
    img(d, "qc", G.qcurve(394, 292), 599, 52, 394, 292)


    d.node("inx", "inputs", 0, 217, 56, 19, style=T(12, align="right", color="#5A5A5A"))
    d.node("fut", "bounded fusion", 368, 124, 210, 18, style=T(12, bold=True))
    letter(d, "Lb", "b", 0, 375, "Censored likelihood")
    img(d, "lik", G.lik(475, 170), 0, 406, 475, 170)
    d.node("leq", "sensed beat: &nbsp;log <i>q</i> + log 𝒩(<i>c</i><sub>obs</sub>; <i>c</i>, <i>σ</i>)<br>"
           "paced beat: &nbsp;log[(1 − <i>q</i>) + <i>q</i>(1 − Φ((<i>W</i> − <i>c</i>)/<i>σ</i>))]", 10, 584, 465, 38, style=T(12, align="left"))

    letter(d, "Lc", "c", 500, 375, "Physics constraints at collocation points")
    img(d, "con", G.constraints(500, 170), 500, 406, 500, 170)
    d.node("ceq", "blue: example observed <i>R</i> range · dots: collocation points · red: refractory zone",
           510, 584, 490, 36, style=T(12, align="left", color="#6A6A6A"))
    shift(d, 400, 44)
    shift(d, 28, 30)
    sub(d, "sa", "A physics model of the AV node provides the shape; a small neural network corrects it within fixed bounds.", 22, 30, 960)
    sub(d, "sb", "A sensed beat gives its exact conduction time; a paced beat only says conduction would have come after <i>W</i>.", 22, 433, 460, 36)
    sub(d, "sc", "Physical laws are enforced at random points, including recovery times that were never observed.", 522, 433, 476, 36)
    shiftx(d, 24)
    N = d.nodes
    # panel frames
    pframe(d, "pb", 14, 398, 498, 312)
    pframe(d, "pc", 518, 398, 512, 312)
    # forward connections inside a (orthogonal, straight)
    fp, fn, fu, fo = N["fp"], N["fn"], N["fu"], N["fo"]
    yfp = fu["y"] + 18
    d.edge("fp", "fu", style=arrow(), exit=(1, (yfp - fp["y"]) / fp["h"]), entry=(0, 18 / fu["h"]))
    xin = fu["x"] + 14
    d.edge("fn", "fu", style=arrow(), exit=(1, 0.3), entry=((xin - fu["x"]) / fu["w"], 1),
           points=[(xin, fn["y"] + 0.3 * fn["h"])])
    d.edge("fu", "fo", style=arrow(), exit=(1, 0.5), entry=(0, (fu["y"] + fu["h"] / 2 - fo["y"]) / fo["h"]))
    # predictions -> b and c
    xb = fu["x"] + 40
    d.edge("fu", "pb", style=arrow(color="#0072B2", jump=True), exit=((xb - fu["x"]) / fu["w"], 1), entry=((xb - 14) / 498, 0))
    d.node("pr1", "<i>q̂</i>, <i>ĉ</i>, <i>σ̂</i>", xb + 6, 335, 130, 18, style=T(12, color="#0072B2", align="left"))
    d.edge("fo", "pc", style=arrow(color="#0072B2", jump=True), exit=(0.5, 1), entry=((fo["x"] + fo["w"] / 2 - 518) / 512, 0))
    # loss box and update loop
    d.node("loss", "<i>ℒ</i> = <i>ℒ</i><sub>cens</sub> + <i>ℒ</i><sub>phys</sub> + <i>ℒ</i><sub>prior</sub>", 240, 740, 560, 50,
           style=f"rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor={INK};strokeWidth=1.2;fontFamily={FONT};fontSize=12;spacing=4;")
    d.edge("pb", "loss", style=arrow(), exit=(0.5, 1), entry=((263 - 240) / 560, 0))
    d.edge("pc", "loss", style=arrow(), exit=(0.5, 1), entry=((774 - 240) / 560, 0))
    d.edge("loss", "fp", style=arrow(color="#D55E00", dashed=True), exit=((520 - 240) / 560, 1), entry=(0, (fp["y"] + 30 - fp["y"]) / fp["h"]),
           points=[(520, 808), (5, 808), (5, fp["y"] + 30)])
    d.edge("loss", "fn", style=arrow(color="#D55E00", dashed=True), exit=((520 - 240) / 560, 1), entry=((210 - fn["x"]) / fn["w"], 1),
           points=[(520, 808), (5, 808), (5, 391), (210, 391)])
    d.node("upd", "∇<sub><i>θ</i>, <i>φ</i></sub>", 300, 812, 200, 18, style=T(12, color="#D55E00", align="left"))
    prune(d, ["sa", "sb", "sc", "Lat", "Lbt", "Lct", "fu2", "fut", "inx", "ceq"])
    shift(d, 28, -32)
    shift(d, 420, -42)
    for k in ("pb", "pc"):
        d.nodes[k]["h"] -= 52
    enrich2(d)
    d.export(OUT)
    return d


if __name__ == "__main__":
    _, fn, t0 = fig1()
    fig2()
    print("marker strip source:", fn, t0)
