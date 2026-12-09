"""Hardware figures (draw.io): H1 bench setup + representative board photo, H2 on-chip firmware architecture.
All numbers from embedded/report/real_board.json (battery_side_13MHz = final) and m4_results.json."""
import base64
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import hw_glyphs as HG
from diagrams import FONT, INK, T, arrow, img
from drawio_lib import Diagram

GAL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(GAL, "hardware")
BOXS = (f"rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor={INK};strokeWidth=1;fontFamily={FONT};"
        f"fontSize=12;fontColor={INK};spacing=3;")
G2 = "<font color='#6A6A6A'>"


PAREN = os.environ.get("PANEL_PAREN") == "1"   # v2: "(a)" panel letters, matching the chart figures


def head(d, nid, L, title, x, y, w=600):
    if PAREN:
        d.node(nid, f"({L})", x, y, 30, 26, style=T(15, bold=True, align="left"))
        d.node(nid + "t", title, x + 34, y + 3, w, 21, style=T(14, align="left", bold=False))
        return
    d.node(nid, L, x, y, 18, 26, style=T(17, bold=True, align="left"))
    d.node(nid + "t", title, x + 22, y + 3, w, 21, style=T(14, align="left", bold=True))


def lead(d, nid, p_label, p_pt, color="#E69F00"):
    """Leader drawn as a connected edge between invisible anchors so it renders above images."""
    inv = "fillColor=none;strokeColor=none;"
    d.node(nid + "_a", "", p_label[0] - 0.5, p_label[1] - 0.5, 1, 1, style=inv, decor=True)
    d.dot(nid, p_pt[0] - 3.5, p_pt[1] - 3.5, 7, fill="#FFFFFF", stroke=color)
    d.edge(nid + "_a", nid, style=f"endArrow=none;html=1;strokeColor={color};strokeWidth=1.2;rounded=0;"
                                   f"exitX=0.5;exitY=0.5;entryX=0.5;entryY=0.5;")


# ===================================================================================================== H1
def h1(photo=True):
    d = Diagram("H1_bench_setup")
    head(d, "La", "a", "Bench measurement setup", 0, 0)
    b64, A = HG.bench(1000, 310)
    Y = 32
    img(d, "scene", b64, 0, Y, 1000, 310)
    d.nodes["scene"]["decor"] = True
    P = {k: (v[0], v[1] + Y) for k, v in A.items()}
    d.node("lap", "host PC<br>" + G2 + "build · flash · read-out</font>", 20, Y + 246, 230, 36, style=T(12))
    d.node("usb", "USB<br>(J-Link)", 270, Y + 246, 80, 36, style=T(11.5, color="#555555"))
    d.node("brd", "SLSTK3401A starter kit", 360, Y + 2, 210, 20, style=T(12, bold=True, align="left"))
    d.node("mcu", "EFM32PG1B200F256 · Cortex-M4F · 13 MHz", 600, Y + 2, 300, 20, style=T(12, align="left"))
    lead(d, "mcud", (650, Y + 22), (P["b_mcu"][0] + 4, P["b_mcu"][1] - 24))
    d.node("smu", "source-measure unit<br>" + G2 + "Keithley 2450</font>", 760, Y + 36, 230, 36, style=T(12))
    d.node("hi", "<font color='#D32F2F'>━━</font> HI → VMCU (1.8 V)", 360, Y + 268, 200, 18, style=T(12, align="left"))
    d.node("lo", "<font color='#2B2B2B'>━━</font> LO → GND", 360, Y + 292, 200, 18, style=T(12, align="left"))
    d.node("meas", "measured: 0.39–0.42 mA", 800, Y + 250, 190, 20, style=T(12, align="center", color="#0072B2"))

    if photo is False:
        return d
    # ---- b: representative photo with callouts
    yb = 400
    head(d, "Lb", "b", "Cortex-M4F EFM32 starter kit (representative photo)", 0, yb)
    jpg = base64.b64encode(open(os.path.join(GAL, "assets", "wonder_gecko_stk_1800.jpg"), "rb").read()).decode()
    PX, PY, PW = 200, yb + 40, 600
    s = PW / 2576
    PH = round(PW * 1812 / 3884)
    d.node("photo", "", PX, PY, PW, PH, style=f"shape=image;html=1;imageAspect=0;aspect=fixed;image=data:image/jpeg,{jpg};", decor=True)
    pts = {  # display coords of the 2576-px preview
        "jl": (240, 230), "lcd": (1060, 420), "cc": (280, 760), "sw": (460, 1045),
        "mcu": (1310, 820), "exp": (2420, 600), "vm": (1790, 1062)}
    P2 = {k: (PX + x * s, PY + y * s) for k, (x, y) in pts.items()}
    left = (("jl", "J-Link debugger (USB)", 20), ("lcd", "segment LCD", 90), ("cc", "coin-cell holder", 160),
            ("sw", "power-select switch", 230))
    right = (("exp", "expansion header", 120), ("mcu", "EFM32 MCU (Cortex-M4F)", 180), ("vm", "VMCU / GND pins", 240))
    for k, txt, dy in left:
        y = PY + dy
        d.node("t" + k, txt, 0, y - 9, 176, 18, style=T(12, align="right"))
        lead(d, "d" + k, (180, y), P2[k])
    for k, txt, dy in right:
        y = PY + dy
        d.node("t" + k, txt, 824, y - 9, 176, 18, style=T(12, align="left"))
        lead(d, "d" + k, (820, y), P2[k])
    d.export(OUT)


# ===================================================================================================== H2
def h2(export=True):
    d = Diagram("H2_firmware_architecture")
    head(d, "La", "a", "On-chip resources", 0, 0, w=420)
    chip = (f"rounded=1;arcSize=3;whiteSpace=wrap;html=1;fillColor=#F7F7F7;strokeColor={INK};strokeWidth=2;fontFamily={FONT};"
            f"fontSize=13;fontStyle=1;fontColor={INK};verticalAlign=top;align=left;spacingLeft=8;spacingTop=4;")
    d.node("chip", "EFM32PG1B200F256 (QFN48)", 20, 40, 440, 400, style=chip, container=True)
    for i in range(11):  # package pins
        for (x, y, w, h) in ((48 + 36 * i, 33, 8, 7), (48 + 36 * i, 440, 8, 7), (13, 66 + 34 * i, 7, 8), (460, 66 + 34 * i, 7, 8)):
            d.node(f"pin{i}_{x}_{y}", "", x, y, w, h, style="fillColor=#9AA0A6;strokeColor=none;", decor=True)
    d.node("core", "Cortex-M4F core + FPU<br>" + G2 + "float32 · hardware FPU</font>", 40, 72, 196, 48, style=BOXS)
    d.node("clk", "HFRCO 13 MHz<br>" + G2 + "on-chip DC-DC · 1.8 V in</font>", 248, 72, 196, 48, style=BOXS)
    d.node("fl", "Flash 256 KB", 40, 140, 404, 18, style=T(12, bold=True, align="left"))
    d.node("flb", "", 40, 166, 404, 16,
           style=f"shape=image;html=1;imageAspect=0;image=data:image/svg+xml,"
                 f"{HG.mem_bar(404, 16, 5.4, 256, [(2.2, '#0072B2'), (3.2, '#56B4E9')])};")
    d.node("flt", "<font color='#0072B2'>■</font> code 2.2 KB &nbsp; <font color='#56B4E9'>■</font> twin weights θ, φ 3.2 KB"
           " &nbsp;" + G2 + "(2.1 % used)</font>", 40, 186, 404, 18, style=T(11.5, align="left"))
    d.node("ram", "RAM 32 KB", 40, 216, 404, 18, style=T(12, bold=True, align="left"))
    d.node("rab", "", 40, 242, 404, 16,
           style=f"shape=image;html=1;imageAspect=0;image=data:image/svg+xml,"
                 f"{HG.mem_bar(404, 16, 11.2, 32, [(2.8, '#E69F00'), (8.4, '#F3CC80')])};")
    d.node("rat", "<font color='#E69F00'>■</font> active twin table 2.8 KB &nbsp; <font color='#F3CC80'>■</font> 3 cached tables"
           " &nbsp;" + G2 + "(35 %)</font>", 40, 262, 404, 18, style=T(11.5, align="left"))
    d.node("irq", "GPIO interrupt<br>" + G2 + "sensed A / V events</font>", 40, 300, 196, 48, style=BOXS)
    d.node("tim", "timers<br>" + G2 + "A / V pacing outputs</font>", 248, 300, 196, 48, style=BOXS)
    d.node("perf", "per decision: 64.3 k cycles · 4.95 ms · 3.5–3.7 µJ<br>per table: 7 M cycles · 378–407 µJ",
           40, 366, 404, 52, style=T(12, color="#0072B2"))

    # ---- b: firmware loop
    head(d, "Lb", "b", "Beat-by-beat firmware loop", 500, 0, w=470)
    X = 540
    rnd = BOXS + "rounded=1;arcSize=30;"
    d.node("ev", "beat event (IRQ)", X, 50, 200, 36, style=rnd)
    d.node("mpc", "micro-MPC<br>" + G2 + "≤ 15 candidates · H = 4 · S = 2</font>", X, 116, 206, 56, style=BOXS)
    d.node("set", "set rate and AV window <i>W</i>", X, 202, 200, 36, style=BOXS)
    d.node("slp", "sleep", X, 268, 200, 36, style=rnd + "fillColor=#F2F2F2;")
    d.edge("ev", "mpc", style=arrow(), exit=(0.5, 1), entry=(0.5, 0))
    d.edge("mpc", "set", style=arrow(), exit=(0.5, 1), entry=(0.5, 0))
    d.edge("set", "slp", style=arrow(), exit=(0.5, 1), entry=(0.5, 0))
    d.edge("slp", "ev", style=arrow(), exit=(0, 0.5), entry=(0, 0.5), points=[(X - 24, 286), (X - 24, 68)])
    d.node("tab", "twin table<br>" + G2 + "<i>q̂</i>(<i>R</i>), <i>ĉ</i>(<i>R</i>) on 360 points</font>", 800, 116, 190, 48,
           style=BOXS + "fillColor=#FDF3E1;strokeColor=#E69F00;")
    d.node("wts", "twin weights θ, φ", 800, 222, 190, 36, style=BOXS + "fillColor=#E8F3FB;strokeColor=#0072B2;")
    d.edge("tab", "mpc", style=arrow(), exit=(0, 0.5), entry=(1, 0.5))
    d.node("tl", "lookup", 752, 116, 44, 18, style=T(11, color="#555555"))
    d.edge("wts", "tab", style=arrow(color="#E69F00"), exit=(0.5, 0), entry=(0.5, 1))
    d.node("rb", "rebuild ≈ 1 / min", 900, 180, 96, 34, style=T(11, color="#B07800", align="left"))
    d.node("fu", "clinic follow-up<br>" + G2 + "θ, φ re-fitted off-device</font>", 800, 320, 190, 48,
           style=BOXS + "dashed=1;dashPattern=4 3;")
    d.edge("fu", "wts", style=arrow(color="#0072B2", dashed=True), exit=(0.5, 0), entry=(0.5, 1))
    d.node("rate", "23.4 decisions / min &nbsp;·&nbsp; 1.03 table rebuilds / min", X, 330, 240, 36,
           style=T(11.5, color="#555555", align="left"))
    d.node("pw", "average power 7.8–8.4 µW (1.8 V supply)", X, 392, 450, 22, style=T(13, bold=True, color="#0072B2", align="left"))
    if export:
        d.export(OUT)
    return d


def merge(dst, src, dy, pre, relabel=None):
    for k, n in src.nodes.items():
        m = dict(n, id=pre + k, y=n["y"] + dy)
        if relabel and k in relabel:
            m["label"] = relabel[k]
        dst.nodes[pre + k] = m
    for e in src.edges:
        e2 = dict(e, points=[(x, y + dy) for x, y in e["points"]])
        if e["s"] is not None:
            e2["s"], e2["t"] = pre + e["s"], pre + e["t"]
        for k in ("p0", "p1"):
            if k in e:
                e2[k] = (e[k][0], e[k][1] + dy)
        dst.edges.append(e2)


def journal():
    d = Diagram("journal_hardware")
    BLUE = "#0072B2"
    # ---- a: bench simulation (own artwork)
    merge(d, h1(photo=False), 0, "a_", relabel={"Lat": "Bench setup (simulated view)"})
    # ---- b: real board photo with numbered callouts
    Y0 = 352
    head(d, "Lb", "b", "Hardware platform", 0, Y0, w=400)
    jpg = base64.b64encode(open(os.path.join(GAL, "assets", "pearl_gecko_slstk3401a_silabs_3x.jpg"), "rb").read()).decode()
    PX, PY, PW = 0, Y0 + 36, 590
    PH = round(PW * 975 / 1845)
    d.node("photo", "", PX, PY, PW, PH, decor=True,
           style=f"shape=image;html=1;imageAspect=0;aspect=fixed;image=data:image/jpeg,{jpg};")
    sc = PW / 615          # feature coordinates below are in the 615 x 325 original
    feats = [((445, 150), (-34, 44), "EFM32PG1 MCU (Cortex-M4F)"),
             ((35, 52), (40, 26), "on-board J-Link debugger (USB)"),
             ((165, 297), (-2, -50), "VMCU / GND supply pins"),
             ((128, 283), (-36, -24), "AEM / BAT power switch"),
             ((548, 165), (-40, 40), "expansion header"),
             ((240, 125), (0, 0), "memory LCD"),
             ((52, 232), (0, 0), "coin-cell holder")]
    for k, ((dx, dy), (ox, oy), txt) in enumerate(feats, 1):
        fx, fy = PX + dx * sc, PY + dy * sc
        bx, by = fx + ox, fy + oy
        d.badge(f"bd{k}", k, bx - 10, by - 10, color=BLUE, r=20)
        if ox or oy:
            d.dot(f"fd{k}", fx - 3.5, fy - 3.5, 7, fill="#FFFFFF", stroke=BLUE)
            d.edge(f"bd{k}", f"fd{k}", style="endArrow=none;html=1;strokeColor=#FFFFFF;strokeWidth=1.6;rounded=0;")
        col, row = (0, k - 1) if k <= 4 else (1, k - 5)
        lx, ly = 300 * col, PY + PH + 12 + 22 * row
        d.badge(f"lg{k}", k, lx, ly + 1, color=BLUE, r=16)
        d.node(f"lt{k}", txt, lx + 22, ly, 262, 18, style=T(12, align="left"))
    d.node("rep", "<i>image © Silicon Labs (SLSTK3401A)</i>", 322, PY + PH + 12 + 66, 268, 18,
           style=T(11, align="left", color="#6A6A6A"))
    # ---- c: firmware loop (compact)
    head(d, "Lc", "c", "On-device firmware", 618, Y0, w=380)
    X, Xr, W1, W2 = 622, 830, 176, 170
    rnd = BOXS + "rounded=1;arcSize=30;"
    y = Y0 + 44
    d.node("ev", "beat event (IRQ)", X, y, W1, 34, style=rnd)
    d.node("mpc", "micro-MPC<br>" + G2 + "≤ 15 cand. · H = 4 · S = 2</font>", X, y + 56, W1, 58, style=BOXS)
    d.node("set", "set rate, AV window <i>W</i>", X, y + 134, W1, 34, style=BOXS)
    d.node("slp", "sleep", X, y + 192, W1, 34, style=rnd + "fillColor=#F2F2F2;")
    for a_, b_ in (("ev", "mpc"), ("mpc", "set"), ("set", "slp")):
        d.edge(a_, b_, style=arrow(), exit=(0.5, 1), entry=(0.5, 0))
    d.edge("slp", "ev", style=arrow(), exit=(0, 0.5), entry=(0, 0.5), points=[(X - 14, y + 209), (X - 14, y + 17)])
    d.node("tab", "twin table<br>" + G2 + "<i>q̂</i>, <i>ĉ</i> on 360 points</font>", Xr, y + 56, W2, 58,
           style=BOXS + "fillColor=#FDF3E1;strokeColor=#E69F00;")
    d.edge("tab", "mpc", style=arrow(), exit=(0, 0.5), entry=(1, 0.5))
    d.node("wts", "weights θ, φ", Xr, y + 158, W2, 34, style=BOXS + "fillColor=#E8F3FB;strokeColor=#0072B2;")
    d.edge("wts", "tab", style=arrow(color="#E69F00"), exit=(0.5, 0), entry=(0.5, 1))
    d.node("rb", "rebuild ≈ 1/min", Xr + 90, y + 124, 80, 30, style=T(11, color="#B07800", align="left"))
    d.node("fu", "follow-up re-fit<br>" + G2 + "off-device</font>", Xr, y + 226, W2, 44,
           style=BOXS + "dashed=1;dashPattern=4 3;")
    d.edge("fu", "wts", style=arrow(color="#0072B2", dashed=True), exit=(0.5, 1 - 1), entry=(0.5, 1))
    stats = ("Flash 5.4 / 256 KB &nbsp;·&nbsp; RAM 11.2 / 32 KB<br>"
             "decision: 64.3 k cycles · 4.95 ms · 3.5–3.7 µJ<br>"
             "table: 7 M cycles · 378–407 µJ")
    d.node("st", stats, X - 4, y + 290, 382, 60, style=T(11.5, color=BLUE, align="left"))
    # ---- d: power profile
    y = PY + PH + 104
    head(d, "Ld", "d", "Measured power profile", 0, y, w=500)
    img(d, "pow", HG.power2(1000, 262), 0, y + 30, 1000, 262)
    d.export(OUT)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "journal":
        journal()
    else:
        h1()
        h2()
