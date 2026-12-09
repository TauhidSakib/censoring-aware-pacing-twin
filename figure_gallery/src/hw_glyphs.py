"""Flat, Tinkercad-like device drawings for the hardware figures (original artwork, no third-party content).
Coordinates are in px (= pt in the draw.io canvas); y grows upward inside matplotlib, see to_canvas()."""
import numpy as np
from matplotlib.patches import Circle, FancyBboxPatch, PathPatch, Polygon, Rectangle
from matplotlib.path import Path

from glyphs import axpx, fig, out

GOLD, GOLD_D, SILVER, SILVER_D = "#C9A43A", "#8C6E1E", "#C8CCD0", "#8A9096"
PCB, PCB_E = "#1E2120", "#0B0C0C"


def rbox(ax, x, y, w, h, fc, ec="none", lw=0.6, r=2, z=2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, zorder=z))


def pad(ax, x, y, r=3.4, z=3):
    ax.add_patch(Circle((x, y), r, fc=GOLD, ec=GOLD_D, lw=0.4, zorder=z))
    ax.add_patch(Circle((x, y), r * 0.45, fc="#2A2A2A", ec="none", zorder=z + 0.1))


def qfn(ax, cx, cy, s, n=12, label="EFM32"):
    pitch = s * 0.8 / n
    for i in range(n):
        o = -s * 0.4 + pitch * (i + 0.5)
        for (x, y, w, h) in ((cx + o - pitch * 0.25, cy - s / 2 - 2.2, pitch * 0.5, 2.6),
                             (cx + o - pitch * 0.25, cy + s / 2 - 0.4, pitch * 0.5, 2.6),
                             (cx - s / 2 - 2.2, cy + o - pitch * 0.25, 2.6, pitch * 0.5),
                             (cx + s / 2 - 0.4, cy + o - pitch * 0.25, 2.6, pitch * 0.5)):
            ax.add_patch(Rectangle((x, y), w, h, fc=SILVER, ec="none", zorder=4))
    rbox(ax, cx - s / 2, cy - s / 2, s, s, "#232526", "#4A4D50", 0.6, 1.2, 5)
    ax.add_patch(Circle((cx - s / 2 + 3.2, cy + s / 2 - 3.2), 1.1, fc="#5A5D60", ec="none", zorder=6))
    ax.text(cx, cy + 2, label, color="#D9D9D9", fontsize=5.2, ha="center", va="center", fontweight="bold", zorder=6)
    ax.text(cx, cy - 5, "Cortex-M4F", color="#9A9A9A", fontsize=3.6, ha="center", va="center", zorder=6)


def board(ax, x0, y0, W=360, H=200):
    """Starter-kit style board. Returns dict of named anchor points (mpl px)."""
    rbox(ax, x0, y0, W, H, PCB, PCB_E, 0.8, 7, 1)
    for hx, hy in ((x0 + 10, y0 + 10), (x0 + W - 10, y0 + 10), (x0 + 10, y0 + H - 10), (x0 + W - 10, y0 + H - 10)):
        ax.add_patch(Circle((hx, hy), 5, fc=GOLD, ec=GOLD_D, lw=0.4, zorder=2))
        ax.add_patch(Circle((hx, hy), 2.8, fc="#FFFFFF", ec="none", zorder=2.1))
    # silkscreen traces (subtle)
    rng = np.random.default_rng(3)
    for _ in range(26):
        xa, ya = x0 + rng.uniform(40, W - 40), y0 + rng.uniform(25, H - 25)
        xb = xa + rng.choice([-1, 1]) * rng.uniform(15, 50)
        ax.plot([xa, xb, xb], [ya, ya, ya + rng.choice([-1, 1]) * rng.uniform(5, 20)], color="#2C3130", lw=0.8, zorder=1.5)
    # headers
    px = [x0 + 62 + 12.5 * i for i in range(20)]
    for x in px:
        pad(ax, x, y0 + H - 14)
        pad(ax, x, y0 + 14)
    # right expansion header (pins)
    for i in range(10):
        yy = y0 + 40 + 12 * i
        ax.add_patch(Rectangle((x0 + W - 22, yy - 2.6), 16, 5.2, fc="#2E2E2E", ec="#111", lw=0.3, zorder=3))
        ax.add_patch(Rectangle((x0 + W - 14, yy - 0.9), 22, 1.8, fc=GOLD, ec="none", zorder=3.1))
    # LCD
    rbox(ax, x0 + 70, y0 + 58, 150, 96, "#7C8784", "#3C4442", 0.8, 1.5, 2)
    rbox(ax, x0 + 76, y0 + 64, 138, 84, "#5E6E69", "none", 0, 1, 2.1)
    for i in range(18):
        ax.add_patch(Rectangle((x0 + 80 + 7.4 * i, y0 + 155), 4, 4, fc=SILVER, ec="none", zorder=2.2))
    # MCU + crystal + decoupling
    mcu = (x0 + 270, y0 + 100)
    qfn(ax, *mcu, 46)
    rbox(ax, x0 + 222, y0 + 62, 16, 6.5, SILVER, SILVER_D, 0.4, 3, 3)
    for (cx, cy) in ((x0 + 238, y0 + 126), (x0 + 302, y0 + 72), (x0 + 302, y0 + 128), (x0 + 238, y0 + 80)):
        ax.add_patch(Rectangle((cx - 2.8, cy - 1.6), 5.6, 3.2, fc="#B79A6A", ec="#6D5A39", lw=0.3, zorder=3))
    # mini-USB (debug) top-left
    rbox(ax, x0 - 6, y0 + H - 54, 34, 24, SILVER, SILVER_D, 0.6, 1.5, 3)
    rbox(ax, x0 - 4, y0 + H - 48, 22, 12, "#3A3D40", "none", 0, 1, 3.1)
    # debug-side ICs and passives
    for (cx, cy, s) in ((x0 + 44, y0 + 128, 14), (x0 + 44, y0 + 104, 9), (x0 + 236, y0 + 36, 10)):
        rbox(ax, cx - s / 2, cy - s / 2, s, s, "#2B2D2F", "#45484B", 0.4, 0.8, 3)
    for k in range(16):
        cx, cy = x0 + 82 + 9 * (k % 8), y0 + 34 + 9 * (k // 8)
        ax.add_patch(Rectangle((cx, cy), 4.6, 2.6, fc="#B79A6A" if k % 3 else "#6B6F72", ec="none", zorder=3))
    # coin cell holder
    ax.add_patch(Circle((x0 + 36, y0 + 62), 24, fc=SILVER, ec=SILVER_D, lw=0.6, zorder=2.5))
    ax.add_patch(Circle((x0 + 36, y0 + 62), 17, fc="#A9AEB3", ec=SILVER_D, lw=0.4, zorder=2.6))
    # power-select switch
    rbox(ax, x0 + 18, y0 + 26, 34, 9, SILVER, SILVER_D, 0.5, 1, 3)
    rbox(ax, x0 + 22, y0 + 27.5, 9, 6, "#FFFFFF", "#888", 0.3, 1, 3.1)
    # push buttons
    for bx in (x0 + 250, x0 + 292):
        rbox(ax, bx - 8, y0 + 160, 16, 16, SILVER, SILVER_D, 0.5, 1.2, 3)
        ax.add_patch(Circle((bx, y0 + 168), 4.6, fc="#3A3D40", ec="none", zorder=3.1))
    return dict(mcu=mcu, usb=(x0 - 6, y0 + H - 42), vmcu=(px[17], y0 + 14), gnd=(px[15], y0 + 14), lcd=(x0 + 145, y0 + 106),
                sw=(x0 + 35, y0 + 30), hdr=(px[17], y0 + 14))


def smu(ax, x0, y0, W=230, H=150):
    """Generic bench source-measure unit (front panel). Returns jack anchors."""
    rbox(ax, x0, y0, W, H, "#D6D8DA", "#7E8286", 0.8, 6, 1)
    rbox(ax, x0 + 6, y0 + 6, W - 12, H - 12, "#C2C5C8", "none", 0, 4, 1.1)
    rbox(ax, x0 + 66, y0 + 46, 112, 80, "#11181F", "#2C3540", 0.8, 2, 2)
    ax.text(x0 + 72, y0 + 112, "SOURCE V", color="#7FB8E0", fontsize=5.2, ha="left", va="center", family="monospace", zorder=3)
    ax.text(x0 + 172, y0 + 96, "1.80000 V", color="#FFFFFF", fontsize=9.5, ha="right", va="center", family="monospace", zorder=3)
    ax.text(x0 + 72, y0 + 74, "MEASURE I", color="#7FB8E0", fontsize=5.2, ha="left", va="center", family="monospace", zorder=3)
    for i in range(4):
        ax.add_patch(Rectangle((x0 + 74 + 26 * i, y0 + 52), 20, 9, fc="#2A3A4A", ec="none", zorder=3))
    for i in range(5):
        rbox(ax, x0 + 70 + 22 * i, y0 + 22, 16, 10, "#9DA2A7", "#6F7479", 0.4, 1.5, 2)
    ax.add_patch(Circle((x0 + 205, y0 + 80), 15, fc="#8F9499", ec="#5F6468", lw=0.6, zorder=2))
    ax.add_patch(Circle((x0 + 205, y0 + 80), 10, fc="#A9AEB3", ec="none", zorder=2.1))
    rbox(ax, x0 + 192, y0 + 22, 26, 12, "#9DA2A7", "#6F7479", 0.4, 2, 2)
    jacks = {}
    for nm, (jx, jy), c in (("hi", (x0 + 24, y0 + 100), "#C62828"), ("lo", (x0 + 24, y0 + 64), "#1A1A1A"),
                            ("shi", (x0 + 48, y0 + 100), "#9E9E9E"), ("slo", (x0 + 48, y0 + 64), "#9E9E9E")):
        ax.add_patch(Circle((jx, jy), 8 if nm in ("hi", "lo") else 6, fc=c, ec="#333", lw=0.5, zorder=3))
        ax.add_patch(Circle((jx, jy), 3, fc="#D4AF37", ec="none", zorder=3.1))
        jacks[nm] = (jx, jy)
    ax.add_patch(Circle((x0 + 22, y0 + 26), 7, fc="#7E8286", ec="#555", lw=0.5, zorder=2))
    return jacks


def laptop(ax, x0, y0, W=200):
    H = W * 0.62
    ax.add_patch(Polygon([(x0, y0), (x0 + W, y0), (x0 + W - 12, y0 + 12), (x0 + 12, y0 + 12)], closed=True,
                         fc="#BFC3C8", ec="#83888D", lw=0.7, zorder=2))
    rbox(ax, x0 + 18, y0 + 12, W - 36, H, "#2A2D31", "#16181A", 0.8, 5, 2)
    rbox(ax, x0 + 26, y0 + 20, W - 52, H - 16, "#1B2530", "none", 0, 2, 2.1)
    rng = np.random.default_rng(5)
    yy = y0 + H - 6
    cols = ["#7FB8E0", "#9CCC65", "#E0E0E0", "#FFB74D"]
    for i in range(10):
        w = rng.uniform(25, W - 80)
        ax.plot([x0 + 34, x0 + 34 + w], [yy - 9 * i, yy - 9 * i], color=cols[i % 4], lw=2.2, solid_capstyle="round", zorder=2.2)
    return dict(port=(x0 + W - 6, y0 + 6))


def cable(ax, p0, p1, c0, c1, color, lw=2.6, edge="#000000"):
    P = [p0, c0, c1, p1]
    for w, col in ((lw + 1.2, edge), (lw, color)):
        ax.add_patch(PathPatch(Path(P, [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4]), fc="none", ec=col, lw=w,
                               capstyle="round", zorder=6))


def bench(W=1000, H=310):
    """Panel a scene. Returns (b64, anchors in draw.io coords relative to the image's top-left)."""
    f = fig(W, H)
    ax = axpx(f, W, H, 0, 0, 0, 0)
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    L = laptop(ax, 20, 70, 230)
    B = board(ax, 360, 80, 360, 200)
    J = smu(ax, 760, 70, 230, 160)
    cable(ax, L["port"], B["usb"], (L["port"][0] + 70, L["port"][1] - 10), (B["usb"][0] - 70, B["usb"][1]), "#5A5F66", 3.2, "#2E3236")
    vm, gn = B["vmcu"], B["gnd"]
    cable(ax, J["hi"], vm, (J["hi"][0] - 20, 8), (vm[0] + 6, 6), "#D32F2F", 2.4, "#7A1010")
    cable(ax, J["lo"], gn, (J["lo"][0] - 30, 22), (gn[0] - 4, 16), "#2B2B2B", 2.4, "#000000")
    for p, c in ((vm, "#D32F2F"), (gn, "#2B2B2B")):
        ax.add_patch(Circle(p, 4.2, fc=c, ec="#000", lw=0.5, zorder=7))
    anchors = dict(L, **{"b_" + k: v for k, v in B.items()}, **{"j_" + k: v for k, v in J.items()})
    anchors = {k: (v[0], H - v[1]) for k, v in anchors.items()}
    return out(f, "hw_bench"), anchors


def mem_bar(w, h, used, total, segs, unit="KB"):
    """Horizontal memory-usage bar. segs: list of (size, color)."""
    f = fig(w, h)
    ax = axpx(f, w, h, 0, 0, 0, 0)
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    ax.add_patch(Rectangle((0.5, 0.5), w - 1, h - 1, fc="#F2F2F2", ec="#8A8A8A", lw=0.7))
    x = 0.5
    for s, c in segs:
        ww = (w - 1) * s / total
        ax.add_patch(Rectangle((x, 0.5), ww, h - 1, fc=c, ec="#333", lw=0.4))
        x += ww
    return out(f, f"hw_mem_{total}")


def power(w=1000, h=215):
    """Power profile at diagram scale (1 px = 1 pt). Numbers from embedded/report/real_board.json (13 MHz, final)."""
    import json
    import os
    from glyphs import ROOT, BLUE, ORANGE
    rb = json.load(open(os.path.join(ROOT, "embedded", "report", "real_board.json")))["battery_side_13MHz"]
    I = float(np.mean(rb["vdd_current_mA"]))
    K, L = np.array(rb["K_uJ"]), np.array(rb["L_uJ"])
    t_tab = L.mean() * 1e-6 / (1.8 * I * 1e-3)
    p_dec, p_tab = K * 23.4 / 60, L * 1.03 / 60
    f = fig(w, h)
    a = f.add_axes([62 / w, 44 / h, 560 / w, (h - 64) / h])
    b = f.add_axes([690 / w, 44 / h, 290 / w, (h - 64) / h])
    period = 60 / 23.4
    for t in np.arange(0.6, 60, period):
        a.bar(t, I, width=0.14, color=BLUE, align="edge", lw=0)
    a.bar(31.2, I, width=t_tab, color=ORANGE, align="edge", lw=0)
    a.set_xlim(0, 60); a.set_ylim(0, 0.62)
    a.set_xlabel("time (s)"); a.set_ylabel("supply current (mA)")
    a.annotate(f"MPC decision: 4.95 ms, {K[0]:.1f}–{K[1]:.1f} µJ", xy=(0.6 + 3 * period, I), xytext=(1.0, 0.53),
               fontsize=11, color=BLUE, arrowprops=dict(arrowstyle="-", lw=0.7, color=BLUE))
    a.annotate(f"table rebuild: {t_tab:.2f} s, {L[0]:.0f}–{L[1]:.0f} µJ", xy=(31.6, I), xytext=(33.5, 0.53),
               fontsize=11, color="#9A6A00", arrowprops=dict(arrowstyle="-", lw=0.7, color="#9A6A00"))
    lo, hi = np.array([p_dec[0], p_tab[0]]), np.array([p_dec[1], p_tab[1]])
    mid = (lo + hi) / 2
    b.barh([0], [mid[0]], color=BLUE, height=0.5, label="decisions")
    b.barh([0], [mid[1]], left=[mid[0]], color=ORANGE, height=0.5, label="table rebuilds")
    tot = lo.sum(), hi.sum()
    m = np.mean(tot)
    b.errorbar([m], [0], xerr=[[m - tot[0]], [tot[1] - m]], color="k", capsize=2.5, lw=0.8)
    b.axvline(10, color="#555555", ls="--", lw=0.8)
    b.text(9.8, 1.5, "~10 µW budget", ha="right", va="center", fontsize=11, color="#555555")
    b.text(m, -0.55, f"{tot[0]:.1f}–{tot[1]:.1f} µW", ha="center", va="center", fontsize=11)
    b.set_xlim(0, 12); b.set_ylim(-0.85, 1.8); b.set_yticks([])
    b.spines["left"].set_visible(False)
    b.set_xlabel("average power (µW)")
    b.legend(loc="upper left", handlelength=1, fontsize=11, borderaxespad=0.1)
    return out(f, "hw_power")


# ----------------------------------------------------------------------------- academic measurement-circuit schematic
def circuit(w=390, h=300):
    f = fig(w, h)
    ax = axpx(f, w, h, 0, 0, 0, 0)
    ax.set_xlim(0, w); ax.set_ylim(h, 0); ax.axis("off")
    K, RED, BLK, BL = "#333333", "#C62828", "#1A1A1A", "#0072B2"
    kw = dict(fontsize=12, color=K, va="center")

    def box(x, y, bw, bh, fc="#FFFFFF", ec=K, ls="-", lw=1.0, r=3):
        ax.add_patch(FancyBboxPatch((x, y), bw, bh, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, ls=ls))

    def wire(P, c=K, lw=1.2):
        xs, ys = zip(*P)
        ax.plot(xs, ys, color=c, lw=lw, solid_capstyle="round", solid_joinstyle="round", zorder=3)

    # SMU
    box(6, 70, 150, 200, fc="#F6F7F8", ec="#8A8A8A", ls=(0, (4, 3)))
    ax.text(14, 84, "SMU (Keithley 2450)", fontsize=11.5, color="#555555", va="center", fontweight="bold")
    xs = 84
    wire([(150, 112), (xs, 112), (xs, 128)])
    ax.add_patch(Circle((xs, 150), 22, fc="#FFFFFF", ec=K, lw=1.2, zorder=4))
    ax.text(xs, 140, "+", ha="center", **kw, zorder=5); ax.text(xs, 161, "−", ha="center", **kw, zorder=5)
    ax.text(xs - 30, 150, "1.8 V", ha="right", **kw)
    wire([(xs, 172), (xs, 196)])
    ax.add_patch(Circle((xs, 218), 22, fc="#FFFFFF", ec=BL, lw=1.4, zorder=4))
    ax.text(xs, 218, "A", ha="center", fontsize=13, color=BL, va="center", fontweight="bold", zorder=5)
    ax.text(xs - 30, 218, "I", ha="right", fontsize=12, color=BL, va="center", style="italic")
    wire([(xs, 240), (xs, 252), (150, 252)])
    for y in (112, 252):
        ax.add_patch(Circle((150, y), 4, fc="#FFFFFF", ec=K, lw=1.1, zorder=5))
    ax.text(140, 103, "HI", ha="right", fontsize=10.5, color="#555555", va="center")
    ax.text(140, 262, "LO", ha="right", fontsize=10.5, color="#555555", va="center")
    # leads
    wire([(154, 112), (232, 112)], RED, 2.2)
    wire([(154, 252), (232, 252)], BLK, 2.2)
    # board
    box(232, 40, 152, 250, fc="#FFFFFF", ec=K, lw=1.1)
    ax.text(242, 56, "SLSTK3401A", ha="left", fontsize=11.5, color=K, va="center", fontweight="bold")
    for y, lab in ((112, "VMCU"), (252, "GND")):
        ax.add_patch(Rectangle((229, y - 4), 7, 8, fc=GOLD, ec=GOLD_D, lw=0.5, zorder=5))
        ax.text(242, y - 12 if y == 112 else y + 13, lab, fontsize=10.5, color="#555555", va="center")
    box(296, 70, 80, 30, fc="#F2F2F2")
    ax.text(336, 85, "J-Link", ha="center", fontsize=11.5, color=K, va="center")
    box(258, 124, 116, 112, fc="#EAF2FA", ec=BL, lw=1.2)
    ax.text(316, 138, "EFM32PG1", ha="center", fontsize=11.5, color=BL, va="center", fontweight="bold")
    box(268, 152, 96, 30, fc="#FFFFFF", ec="#7A9CC0")
    ax.text(316, 167, "DC-DC", ha="center", fontsize=11, color=K, va="center")
    box(268, 194, 96, 30, fc="#FFFFFF", ec="#7A9CC0")
    ax.text(316, 209, "M4F core", ha="center", fontsize=11, color=K, va="center")
    wire([(236, 112), (250, 112), (250, 167), (268, 167)], RED, 1.2)
    wire([(316, 182), (316, 194)], K, 1.0)
    wire([(236, 252), (316, 252), (316, 236)], BLK, 1.0)
    wire([(336, 100), (336, 124)], "#777777", 1.0)
    ax.text(340, 112, "SWD", fontsize=9.5, color="#777777", va="center")
    # host
    box(6, 8, 110, 34, fc="#F2F2F2")
    ax.text(61, 25, "host PC", ha="center", fontsize=11.5, color=K, va="center")
    wire([(116, 25), (356, 25), (356, 70)], "#777777", 1.2)
    ax.text(236, 16, "USB", ha="center", fontsize=10.5, color="#777777", va="center")
    return out(f, "hw_circuit")


def _grad(ax, x, y, color, a0=0.55, a1=0.02, z=2):
    """Vertical gradient fill under curve (x, y) down to 0."""
    import matplotlib.colors as mc
    from matplotlib.patches import Polygon as Pg
    rgb = mc.to_rgb(color)
    img = np.zeros((256, 1, 4)); img[..., :3] = rgb; img[..., 3] = np.linspace(a1, a0, 256)[:, None]
    x0, x1, y1 = min(x), max(x), max(y)
    im = ax.imshow(img, aspect="auto", extent=[x0, x1, 0, y1], origin="lower", zorder=z)
    poly = Pg(np.column_stack([np.r_[x[0], x, x[-1]], np.r_[0, y, 0]]), closed=True, fc="none", ec="none")
    ax.add_patch(poly)
    im.set_clip_path(poly)


def power2(w=1000, h=262):
    """Panel d, drawn with SciencePlots ('science' + 'no-latex', github.com/garrettj403/SciencePlots) at 1 px = 1 pt,
    same style family as charts C01-C30. Numbers from embedded/report/real_board.json (final 13 MHz result)."""
    import json
    import os
    import matplotlib.pyplot as plt
    import scienceplots  # noqa: F401
    from glyphs import ROOT
    BLUE, ORANGE, VERM = "#0072B2", "#E69F00", "#D55E00"
    rb = json.load(open(os.path.join(ROOT, "embedded", "report", "real_board.json")))["battery_side_13MHz"]
    Ilo, Ihi = rb["vdd_current_mA"]
    I = (Ilo + Ihi) / 2
    K, L = np.array(rb["K_uJ"]), np.array(rb["L_uJ"])
    td = rb["time_ms"]
    t_tab = L.mean() * 1e-6 / (1.8 * I * 1e-3)
    p_dec, p_tab = K * 23.4 / 60, L * 1.03 / 60
    rc = {"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica"], "font.size": 11,
          "axes.labelsize": 11.5, "xtick.labelsize": 10.5, "ytick.labelsize": 10.5, "legend.fontsize": 10.5,
          "axes.linewidth": 0.8, "xtick.major.width": 0.8, "ytick.major.width": 0.8, "xtick.minor.width": 0.6,
          "ytick.minor.width": 0.6, "xtick.major.size": 4, "ytick.major.size": 4, "xtick.minor.size": 2,
          "ytick.minor.size": 2, "lines.linewidth": 1.2, "svg.fonttype": "path", "legend.frameon": False,
          "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic"}
    with plt.style.context(["science", "no-latex"]), plt.rc_context(rc):
        f = plt.figure(figsize=(w / 72, h / 72))
        X = lambda px: px / w
        Y = lambda px: px / h
        a = f.add_axes([X(60), Y(150), X(482), Y(92)])
        e = f.add_axes([X(60), Y(42), X(482), Y(96)], sharex=a)
        z = f.add_axes([X(600), Y(42), X(190), Y(200)])
        b = f.add_axes([X(848), Y(42), X(76), Y(200)])
        ttl = dict(loc="left", fontsize=11.5, fontweight="bold", pad=5)
        # (i) current
        period = 60 / 23.4
        ts = np.arange(0.6, 60, period)
        a.axhspan(Ilo, Ihi, color=BLUE, alpha=0.12, lw=0)
        a.vlines(ts, 0, I, color=BLUE, lw=1.3, label="MPC decision")
        a.fill_between([31.2, 31.2 + t_tab], 0, I, color=ORANGE, lw=0, label="table rebuild")
        a.set_ylim(0, 0.55); a.set_yticks([0, 0.2, 0.4])
        a.set_ylabel("$I$ (mA)")
        a.tick_params(labelbottom=False)
        a.legend(loc="upper left", ncol=2, bbox_to_anchor=(0.0, 1.04), handlelength=1.2, columnspacing=1.2)
        a.set_title("(i) supply current and energy, 1 min", **ttl)
        tz = ts[3]
        a.add_patch(Rectangle((tz - 0.8, 0.0), 1.6, I + 0.04, fc="none", ec="0.35", lw=0.7, ls=(0, (2, 2)), clip_on=False))
        # (i) cumulative energy
        tt = np.linspace(0, 60, 4000)
        E = np.zeros_like(tt)
        for t in ts:
            E += (tt >= t) * K.mean()
        E += np.clip((tt - 31.2) / t_tab, 0, 1) * L.mean()
        Elo = np.zeros_like(tt); Ehi = np.zeros_like(tt)
        for t in ts:
            Elo += (tt >= t) * K[0]; Ehi += (tt >= t) * K[1]
        Elo += np.clip((tt - 31.2) / t_tab, 0, 1) * L[0]; Ehi += np.clip((tt - 31.2) / t_tab, 0, 1) * L[1]
        e.fill_between(tt, Elo, Ehi, color="0.5", alpha=0.25, lw=0)
        e.plot(tt, E, color="0.15", lw=1.2)
        e.set_xlim(0, 60); e.set_ylim(0, 600); e.set_yticks([0, 250, 500])
        e.set_xlabel("time (s)"); e.set_ylabel("$E$ ($\\mu$J)")
        e.text(59, E[-1] - 60, f"{E[-1]:.0f} $\\mu$J min$^{{-1}}$", ha="right", va="top", fontsize=10.5)
        # (ii) one decision
        tq = np.array([-1.5, 0, 0, td, td, 7]); cq = np.array([0, 0, I, I, 0, 0])
        z.axhspan(Ilo, Ihi, color=BLUE, alpha=0.12, lw=0)
        z.fill_between(tq, cq, color=BLUE, alpha=0.18, lw=0)
        z.plot(tq, cq, color=BLUE, lw=1.3)
        z.set_xlim(-1.5, 7); z.set_ylim(0, 0.55); z.set_yticks([0, 0.2, 0.4])
        z.set_xlabel("time (ms)"); z.set_ylabel("$I$ (mA)")
        z.annotate("", xy=(0, 0.47), xytext=(td, 0.47), arrowprops=dict(arrowstyle="<->", lw=0.7, color="0.15"))
        z.text(td / 2, 0.505, f"{td:.2f} ms", ha="center", va="center", fontsize=10.5)
        z.text(td / 2, 0.2, f"{K[0]:.1f}–{K[1]:.1f}\n$\\mu$J", ha="center", va="center", fontsize=10.5, color=BLUE)
        z.set_title("(ii) one decision", **ttl)
        # (iii) average power
        lo, hi = np.array([p_dec[0], p_tab[0]]), np.array([p_dec[1], p_tab[1]])
        mid = (lo + hi) / 2; tot = lo.sum(), hi.sum(); m = np.mean(tot)
        b.bar([0], [mid[0]], width=0.6, color=BLUE, ec="0.15", lw=0.6, label="decisions")
        b.bar([0], [mid[1]], bottom=[mid[0]], width=0.6, color=ORANGE, ec="0.15", lw=0.6, label="table rebuilds")
        b.errorbar([0], [m], yerr=[[m - tot[0]], [tot[1] - m]], color="0.15", capsize=3, lw=0.8)
        b.axhline(10, color=VERM, ls="--", lw=0.9)
        b.set_xlim(-0.6, 0.6); b.set_ylim(0, 12); b.set_xticks([]); b.minorticks_on(); b.tick_params(axis="x", which="both", bottom=False, top=False)
        b.set_ylabel("$P$ ($\\mu$W)")
        b.text(0.68, 10, "budget", color=VERM, fontsize=10.5, va="center", clip_on=False)
        b.text(0.68, m, f"{tot[0]:.1f}–{tot[1]:.1f}", fontsize=10.5, va="center", clip_on=False, fontweight="bold")
        b.text(0.68, mid[0] + mid[1] / 2, f"{100 * mid[1] / mid.sum():.0f}%", color="#A36F00", fontsize=10.5, va="center",
               clip_on=False)
        b.text(0.68, mid[0] / 2, f"{100 * mid[0] / mid.sum():.0f}%", color=BLUE, fontsize=10.5, va="center", clip_on=False)
        b.set_title("(iii) power", **ttl)
        return out(f, "hw_power2")
