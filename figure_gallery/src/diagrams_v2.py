"""Figures 1 and 2, version 2: colour-coded modules, numbered steps, extra components.
Builds on diagrams.py (v1 geometry) without changing it. Output: figure_gallery/diagrams_v2/.
v1 stays in figure_gallery/diagrams/ and figure_gallery/backup_2026-12-07_fig1_fig2/."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import drawio_lib
import glyphs as G

_export = drawio_lib.Diagram.export
drawio_lib.Diagram.export = lambda self, outdir, strict=True: None      # build v1 geometry without exporting
import diagrams as D                                                      # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "diagrams_v2")
FONT, INK = D.FONT, D.INK
ORANGE, BLUE, GREEN, RED, PURPLE = "#E69F00", "#0072B2", "#009E73", "#D55E00", "#CC79A7"
TINT = {ORANGE: "#FFF7EA", BLUE: "#EDF5FB", GREEN: "#EAF6F1", RED: "#FDEEE7", PURPLE: "#FBEFF6"}
DARK = {ORANGE: "#A86F00", BLUE: "#005A8C", GREEN: "#00704F", RED: "#A6450A", PURPLE: "#9A4C7E"}


def T(fs=11.5, align="center", color=INK, bold=False):
    return D.T(fs, align=align, color=color, bold=bold)


def tint_frame(n, c, title_color=True):
    st = n["style"]
    st = st.replace("rounded=0", "rounded=1").replace("fillColor=none", f"fillColor={TINT[c]}")
    st = re.sub(r"strokeColor=#[0-9A-Fa-f]{6}", f"strokeColor={c}", st)
    st = re.sub(r"strokeWidth=[\d.]+", "strokeWidth=1.3", st)
    if title_color:
        st = re.sub(r"fontColor=#[0-9A-Fa-f]{6}", f"fontColor={DARK[c]}", st)
    n["style"] = st + "arcSize=3;absoluteArcSize=1;"


def soft_frame(n):
    st = n["style"].replace("rounded=0", "rounded=1").replace("fillColor=none", "fillColor=#FBFBFB")
    st = re.sub(r"strokeColor=#[0-9A-Fa-f]{6}", "strokeColor=#BDBDBD", st)
    n["style"] = st + "arcSize=4;absoluteArcSize=1;"


def box(c, fs=11.5, fill="#FFFFFF", dashed=False, bold=False):
    return (f"rounded=1;arcSize=10;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={c};strokeWidth=1.2;"
            f"fontFamily={FONT};fontSize={fs};fontColor={INK};spacing=3;{'fontStyle=1;' if bold else ''}"
            f"{'dashed=1;dashPattern=4 3;' if dashed else ''}")


def recolor_box(n, c):
    st = n["style"].replace("rounded=0", "rounded=1;arcSize=10")
    st = re.sub(r"strokeColor=#[0-9A-Fa-f]{6}", f"strokeColor={c}", st)
    n["style"] = st


def round_edges(d):
    for e in d.edges:
        if e["s"] is not None:
            e["style"] = e["style"].replace("rounded=0", "rounded=1")


def step(d, nid, k, x, y, c):
    d.badge(nid, k, x, y, color=c, r=20)


def arrow(color=INK, dashed=False, width=1.3, end="block"):
    return D.arrow(width=width, color=color, dashed=dashed, end=end).replace("rounded=0", "rounded=1")


# =====================================================================================================  Figure 1 v2
def fig1v2():
    d, _, _ = D.fig1()
    d.name = "Figure1_v2_framework_overview"
    N = d.nodes
    # ---- colour-coded stages
    for k, c in (("fs", ORANGE), ("ft", BLUE), ("fm", GREEN)):
        tint_frame(N[k], c)
    for k, c in (("cs", ORANGE), ("ct", BLUE), ("cm", GREEN)):
        recolor_box(N[k], c)
    for k in ("pb", "pc"):
        soft_frame(N[k])
    # numbered loop steps
    for nid, k, fr, c in (("s1", 1, "fs", ORANGE), ("s2", 2, "ft", BLUE), ("s3", 3, "fm", GREEN)):
        f = N[fr]
        step(d, nid, k, f["x"] + f["w"] - 28, f["y"] + 7, c)
    # cost function under argmin
    N["mp"]["label"] = ("<i>u</i>* = argmin<sub><i>u</i></sub> E[<i>J</i>(<i>u</i>)]<br>"
                        "<font color='#555555' style='font-size:11px'><i>J</i> = 30<i>D</i> + <i>V</i> + 0.004<i>P</i></font>")
    # ---- safety layer on the return path (replaces the direct MPC -> heart edge)
    d.edges = [e for e in d.edges if not (e["s"] == "fm" and e["t"] == "heart")]
    d.node("safe", "<b>safety limits</b><br>" + D.G2 + "upper rate 130 bpm<br>V backup at <i>W</i></font>",
           60, 244, 150, 54, style=box(GREEN, fill="#FFFFFF"))
    N["pt"]["y"] = 214
    fm = N["fm"]
    xm = fm["x"] + fm["w"] / 2
    d.edge("fm", "safe", style=arrow(GREEN), exit=(0.5, 1), entry=(0.5, 1), points=[(xm, 312), (135, 312)])
    d.edge("safe", "heart", style=arrow(GREEN), exit=(1, 0.5), entry=(1, 0.8), points=[(238, 271), (238, 175.6)])
    N["ret"]["style"] = T(12, align="left", color=DARK[GREEN])
    step(d, "s4", 4, 250, 300, GREEN)
    # ---- panel b: shade the unobserved region after W
    xw = 160 + 250 * 1.35
    d.node("band", "", xw, 386, 595 - xw, 190,
           style=f"rounded=0;whiteSpace=wrap;html=1;fillColor={TINT[RED]};strokeColor=none;", container=True)
    d.node("bandt", "unobserved<br>after <i>W</i>", xw + 6, 392, 84, 30, style=T(10.5, color=DARK[RED], align="left"))
    # ---- panel d: self-reinforcing bias loop
    Y = 704
    d.node("pd", "", 4, Y, 1014, 150, style="rounded=1;arcSize=4;absoluteArcSize=1;whiteSpace=wrap;html=1;"
           "fillColor=#FBFBFB;strokeColor=#BDBDBD;strokeWidth=1;", container=True)
    D.letter(d, "Ld", "d", 10, Y + 6, "Why ignoring censoring is self-reinforcing", w=520)
    yb, hb = Y + 48, 50
    loop = [("q1", 24, 172, "controller shortens<br>the AV window <i>W</i>"),
            ("q2", 226, 172, "more ventricular beats<br>paced (censored)"),
            ("q3", 428, 196, "naive twin: <i>ĉ</i> too short,<br><i>q̂</i> → 1 (Prop. 1)"),
            ("q4", 654, 160, "conduction looks<br>faster than it is")]
    for nid, x, w, txt in loop:
        d.node(nid, txt, x, yb, w, hb, style=box(RED, fill="#FFFFFF"))
    for a, b in (("q1", "q2"), ("q2", "q3"), ("q3", "q4")):
        d.edge(a, b, style=arrow(RED), exit=(1, 0.5), entry=(0, 0.5))
    x1 = 24 + 172 / 2
    x4 = 654 + 80
    d.edge("q4", "q1", style=arrow(RED), exit=(0.5, 1), entry=(0.5, 1),
           points=[(x4, yb + hb + 16), (x1, yb + hb + 16)])
    d.node("inv", "invites an even shorter <i>W</i>", 300, yb + hb + 20, 240, 18, style=T(11.5, color=DARK[RED]))
    d.node("q5", "<b>censored likelihood</b><br>" + D.G2 + "<i>W<sub>k</sub></i> logged with every beat:<br>"
           "exact for any control policy<br>(Prop. 2)</font>", 830, yb - 18, 184, 88, style=box(GREEN, fill=TINT[GREEN]))
    d.edge("q5", "q4", style=arrow(GREEN, dashed=True, end="oval"), exit=(0, 0.5), entry=(1, 0.5))
    d.node("brk", "breaks the loop", 760, Y + 8, 110, 18, style=T(10.5, color=DARK[GREEN]))
    paren_letters(d)
    font_scale(d)
    round_edges(d)
    return _export(d, OUT)


def font_scale(d):
    """FONT_SCALE=x: enlarge all drawio text by x (keeps printed text >= ~6 pt after LaTeX scaling)."""
    f = float(os.environ.get("FONT_SCALE", "1"))
    if f == 1:
        return
    sc = lambda m: f"{m.group(1)}{float(m.group(2)) * f:.1f}"
    for n in d.nodes.values():
        n["style"] = re.sub(r"(fontSize=)([\d.]+)", sc, n["style"])
        n["label"] = re.sub(r"(font-size:)([\d.]+)", sc, str(n["label"]))
    for e in d.edges:
        e["style"] = re.sub(r"(fontSize=)([\d.]+)", sc, e["style"] or "")
    for n in d.nodes.values():                     # panel letters "(a)": widen so they do not wrap
        if re.fullmatch(r"\([a-z]\)", str(n["label"])):
            n["w"] = 38
            d.nodes[[k for k, v in d.nodes.items() if v is n][0] + "t"]["x"] += 8
    for _ in range(4):                             # grow spilling text around its centre
        grew = False
        for msg in d.check():
            m = re.match(r"text spill (\S+) \(need (\d+)px, have ([\d.]+)px\)", msg)
            if m:
                n = d.nodes[m.group(1)]
                need = float(m.group(2)) + 1
                n["y"] -= (need - n["h"]) / 2
                n["h"] = need
                grew = True
        if not grew:
            break


def paren_letters(d):
    """PANEL_PAREN=1: "(a)" panel letters with regular-weight titles, matching the chart figures."""
    if os.environ.get("PANEL_PAREN") != "1":
        return
    for nid, n in list(d.nodes.items()):
        if n["w"] == 18 and n["h"] == 26 and re.fullmatch(r"[a-z]", str(n["label"])) and nid + "t" in d.nodes:
            n["label"] = f"({n['label']})"
            n["w"] = 30
            n["style"] = re.sub(r"fontSize=[\d.]+", "fontSize=15", n["style"])
            t = d.nodes[nid + "t"]
            t["x"] += 12
            t["w"] -= 12
            t["style"] = t["style"].replace("fontStyle=1", "fontStyle=0")


# =====================================================================================================  Figure 2 v2
def fig2v2():
    d = D.fig2()
    d.name = "Figure2_v2_twin_internals"
    N = d.nodes
    tint_frame(N["fp"], ORANGE)
    tint_frame(N["fn"], PURPLE)
    tint_frame(N["fo"], BLUE)
    for k in ("pb", "pc"):
        soft_frame(N[k])
    N["fp"]["label"] += (" &nbsp;<span style='font-weight:normal;font-size:11px;color:#6A6A6A'>"
                         "9 parameters · MAP</span>")
    N["peq"]["label"] = ("<i>c</i><sub>0</sub> = <i>c</i><sub>min</sub>(1 − <i>ad</i>) + <i>δa</i><sub>P</sub>"
                         " + <i>c</i><sub>A</sub> exp(−<i>R</i>/<i>τ</i>)<br>"
                         "<i>q</i><sub>0</sub> = (1 − <i>p</i><sub>∞</sub>) sig((<i>R</i> − <i>E</i>(1 − <i>ad</i>/2))/<i>w</i>)")
    N["peq"]["style"] = re.sub(r"fontSize=[\d.]+", "fontSize=11.5", N["peq"]["style"])
    recolor_box(N["fu"], INK)
    N["fu"]["style"] = N["fu"]["style"].replace("fillColor=#FFFFFF", "fillColor=#F3F3F3")
    N["bnd"]["style"] = box("#8A8A8A", dashed=True)
    for k in ("Lc_", "Lp_", "Lr_"):
        recolor_box(N[k], RED)
    N["lb"]["style"] = N["lb"]["style"].replace("rounded=0", "rounded=1;arcSize=8") \
                                        .replace("fillColor=none", f"fillColor={TINT[RED]}")
    N["lb"]["style"] = re.sub(r"strokeColor=#[0-9A-Fa-f]{6}", f"strokeColor={RED}", N["lb"]["style"])
    recolor_box(N["dat"], ORANGE)
    # ---- twin output: shorter curve + ensemble block
    fo = N["fo"]
    N["qc"]["style"] = re.sub(r"image=data:image/svg\+xml,[^;]+;", "image=data:image/svg+xml," + G.qcurve(394, 244) + ";",
                              N["qc"]["style"])
    N["qc"]["h"] = 244
    d.node("ens", "<b>hybrid ensemble</b> (final model) &nbsp;=&nbsp; ½ (hybrid PINN + MLP twin)",
           fo["x"] + 10, fo["y"] + 22 + 244 + 8, fo["w"] - 20, 40, style=box(BLUE, fill="#FFFFFF"))
    # ---- numbered training steps
    step(d, "s1", 1, N["fu"]["x"] - 10, N["fu"]["y"] - 10, INK)
    step(d, "s2", 2, N["lb"]["x"] - 10, N["lb"]["y"] - 10, RED)
    N["upd"]["label"] = ("∇<sub><i>θ</i>, <i>φ</i></sub> &nbsp;Adam (lr 0.01): 40 steps every 50 sensed beats")
    N["upd"]["w"] = 470
    step(d, "s3", 3, N["upd"]["x"] - 28, N["upd"]["y"] - 1, RED)
    d.node("stepk", "<b>1</b> forward &nbsp; <b>2</b> loss &nbsp; <b>3</b> online update",
           760, 738, 264, 18, style=T(11, color="#555555", align="right"))
    paren_letters(d)
    font_scale(d)
    round_edges(d)
    return _export(d, OUT)


if __name__ == "__main__":
    fig1v2()
    fig2v2()
