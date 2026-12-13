"""Journal figure style (Elsevier / BSPC) built on SciencePlots + cmcrameri, with an automatic text-overlap check.

Widths: single column 90 mm, 1.5 column 140 mm, double column 190 mm. Text 6.5-8 pt sans-serif. Vector PDF + 600-dpi PNG.
Palette: Okabe-Ito (colour-blind safe). Sequential/diverging maps: Crameri scientific colour maps (batlow, vik).
"""
import itertools
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scienceplots  # noqa: F401  (registers the 'science' styles)
from cmcrameri import cm as ccm  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GAL = os.path.join(ROOT, "figure_gallery")
MM = 1 / 25.4
W1, W15, W2 = 90 * MM, 140 * MM, 190 * MM

OK = dict(black="#000000", orange="#E69F00", sky="#56B4E9", green="#009E73", yellow="#F0E442",
          blue="#0072B2", red="#D55E00", purple="#CC79A7", grey="#8C8C8C", lightblue="#9ECAE1")
CTRL_COLOR = {
    "MPC-PINN (ours)": OK["blue"], "PINN+MLP average": OK["blue"], "Micro MPC-PINN (ours)": OK["lightblue"],
    "MVP (AVD 350 ms)": OK["red"], "MVP (AVD 400 ms)": "#F4A582", "DDDR+AVsearch": OK["sky"],
    "MPC-MLP twin": OK["orange"], "MPC-physics twin": OK["green"], "MPC-GRU twin": OK["purple"],
    "Oracle MPC": OK["black"], "MPC-PINN no-censoring": OK["grey"], "MPC-PINN v1": "#4D4D4D",
}
SHORT = {
    "MPC-PINN (ours)": "Twin-MPC (ours)", "PINN+MLP average": "Hybrid ensemble (ours)",
    "Micro MPC-PINN (ours)": "Micro twin-MPC (ours)", "MVP (AVD 350 ms)": "MVP-style 350 ms",
    "MVP (AVD 400 ms)": "MVP-style 400 ms", "DDDR+AVsearch": "DDDR + AV search", "MPC-MLP twin": "MPC + MLP twin",
    "MPC-physics twin": "MPC + physics twin", "MPC-GRU twin": "MPC + GRU twin", "Oracle MPC": "Oracle MPC",
    "MPC-PINN no-censoring": "MPC, censoring ignored", "MPC-PINN v1": "MPC + hybrid PINN twin",
    "MPC-population": "MPC + population model", "MPC-MLP twin +robust": "MPC + MLP twin (robust)",
    "MPC-PINN (ours) w/o ensemble": "Twin-MPC w/o ensemble", "Micro MPC-MLP": "Micro MPC + MLP",
    "Micro MPC-physics": "Micro MPC + physics", "DDD (AVD 180 ms)": "DDD 180 ms", "DDD": "DDD 150 ms",
    "PINN wide-A": "Wide hybrid PINN", "PINN wide-B": "Wider hybrid PINN", "PINN wide-A + MLP average": "Wide hybrid + MLP",
}
IND = {"SND": "SND", "AVB1": "1st-deg. AVB", "MobitzI": "Mobitz I", "MobitzII": "Mobitz II", "CHB": "CHB",
       "BTS_AF": "Brady-tachy"}
IND_ORDER = ["SND", "BTS_AF", "AVB1", "MobitzI", "MobitzII", "CHB"]


def setup():
    plt.style.use(["science", "no-latex"])
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 7, "axes.labelsize": 7, "axes.titlesize": 7.5, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5,
        "legend.fontsize": 6.5, "legend.frameon": False, "axes.linewidth": 0.6, "lines.linewidth": 1.0,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.minor.visible": False, "ytick.minor.visible": False,
        "xtick.top": False, "ytick.right": False, "axes.spines.top": False, "axes.spines.right": False,
        "savefig.dpi": 600, "pdf.fonttype": 42, "ps.fonttype": 42, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "figure.constrained_layout.use": True,
    })


def panel(ax, letter):
    ax.set_title(f"({letter})", loc="left", fontweight="bold")


def _boxes(fig):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    out = []
    hidden = set()
    for ax in fig.axes:
        for axis in ax._axis_map.values():
            drawn = set()
            for tk in axis._update_ticks():
                drawn |= {id(tk.label1), id(tk.label2)}
            for tk in axis.get_major_ticks() + axis.get_minor_ticks():
                for lb in (tk.label1, tk.label2):
                    if id(lb) not in drawn or not lb.get_visible() or not ax.axison or not axis.get_visible():
                        hidden.add(id(lb))
    for t in fig.findobj(matplotlib.text.Text):
        if id(t) in hidden or not t.get_visible() or not t.get_text().strip():
            continue
        try:
            bb = t.get_window_extent(r)
        except Exception:
            continue
        if bb.width < 1 or bb.height < 1:
            continue
        out.append((t.get_text().strip()[:40], bb))
    return out, fig.bbox


def _data_pts(fig):
    """Display-space points of plotted data lines (densely resampled) and scatter markers, per axes."""
    import numpy as np
    pts = []
    for ax in fig.axes:
        n0 = len(pts)
        for ln in ax.lines:
            if not ln.get_visible() or ln.get_label().startswith("_child") and False:
                continue
            xy = ln.get_transform().transform(ln.get_xydata()) if len(ln.get_xydata()) else np.zeros((0, 2))
            xy = xy[np.isfinite(xy).all(1)]
            if len(xy) == 0:
                continue
            if ln.get_linestyle() not in ("None", "", " ") and len(xy) > 1:
                seg = [xy[:1]]
                for a, b in zip(xy[:-1], xy[1:]):
                    n = int(min(400, max(2, np.hypot(*(b - a)) / 2)))
                    seg.append(a + (b - a) * np.linspace(0, 1, n)[1:, None])
                xy = np.vstack(seg)
            pts.append(xy)
        for p in ax.patches:
            if not p.get_visible() or p.get_gid() == "bg":
                continue
            try:
                v = p.get_transform().transform(p.get_path().vertices)
            except Exception:
                continue
            v = v[np.isfinite(v).all(1)]
            if len(v) > 1:
                seg = [v[:1]]
                for a, b in zip(v[:-1], v[1:]):
                    n = int(min(400, max(2, np.hypot(*(b - a)) / 2)))
                    seg.append(a + (b - a) * np.linspace(0, 1, n)[1:, None])
                pts.append(np.vstack(seg))
        for col in ax.collections:
            if isinstance(col, matplotlib.collections.PathCollection) and col.get_visible():
                off = col.get_offsets()
                if len(off):
                    pts.append(col.get_offset_transform().transform(off))
        bb = ax.bbox
        for i in range(n0, len(pts)):
            q = pts[i]
            pts[i] = q[(q[:, 0] >= bb.x0 - 1) & (q[:, 0] <= bb.x1 + 1) & (q[:, 1] >= bb.y0 - 1) & (q[:, 1] <= bb.y1 + 1)]
    return np.vstack(pts) if pts else np.zeros((0, 2))


def _inside_filled(fig, bb):
    """Text whose bbox centre lies inside a filled bar/area patch (value labels are placed outside bars)."""
    cx, cy = (bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2
    for ax in fig.axes:
        if not ax.bbox.contains(cx, cy):
            continue
        for p in ax.patches:
            if p.get_visible() and p.get_gid() != "bg" and p.get_fill() and p.get_alpha() != 0 and p.contains_point((cx, cy)):
                return True
    return False


def overlaps(fig, tol=0.5):
    """Pairs of visible text objects whose boxes overlap (shrunk by tol px), plus text outside the figure."""
    boxes, fb = _boxes(fig)
    bad = []
    for (a, ba), (b, bb) in itertools.combinations(boxes, 2):
        if a == b and abs(ba.x0 - bb.x0) < 1 and abs(ba.y0 - bb.y0) < 1:
            continue
        if (min(ba.x1, bb.x1) - max(ba.x0, bb.x0) > tol) and (min(ba.y1, bb.y1) - max(ba.y0, bb.y0) > tol):
            bad.append(f"'{a}' x '{b}'")
    P = _data_pts(fig)
    for a, ba in boxes:
        if len(P) and (((P[:, 0] > ba.x0 + 1) & (P[:, 0] < ba.x1 - 1) & (P[:, 1] > ba.y0 + 1) & (P[:, 1] < ba.y1 - 1)).any()):
            bad.append(f"'{a}' on data")
        elif _inside_filled(fig, ba):
            bad.append(f"'{a}' inside filled patch")
    for a, ba in boxes:
        if ba.x0 < -1 or ba.y0 < -1 or ba.x1 > fb.x1 + 1 or ba.y1 > fb.y1 + 1:
            bad.append(f"'{a}' outside figure")
    return bad


REPORT = []


def save(fig, name, caption, sub="charts", source=""):
    bad = overlaps(fig)
    d = os.path.join(GAL, sub)
    os.makedirs(d, exist_ok=True)
    fig.savefig(os.path.join(d, name + ".pdf"))
    fig.savefig(os.path.join(d, name + ".png"), dpi=600)
    w, h = fig.get_size_inches()
    REPORT.append(dict(file=f"{sub}/{name}", caption=caption, source=source, width_mm=round(w / MM), height_mm=round(h / MM),
                       overlaps=bad))
    plt.close(fig)
    print(f"{name:40s} {round(w / MM)}x{round(h / MM)} mm  overlaps: {len(bad)}" + (f"  {bad[:3]}" if bad else ""))


def write_report(path):
    old = json.load(open(path)) if os.path.exists(path) else []
    keep = {r["file"]: r for r in old}
    for r in REPORT:
        keep[r["file"]] = r
    json.dump(sorted(keep.values(), key=lambda r: r["file"]), open(path, "w"), indent=1)
