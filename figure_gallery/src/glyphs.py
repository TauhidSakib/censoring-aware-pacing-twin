"""Small data-driven plots ("glyphs") embedded in the two draw.io diagrams.
1 px in the diagram = 1 pt here, so font sizes match the diagram text. All content is computed from project data/code:
  heart      : schematic (no data)
  markers    : beat log of a real simulated patient-day (clinical_impact/out/beats/final_v2)
  qcurve     : twin output on the never-observed regime (runs/final_v2/extrap.json)
  heat       : frequency of (rate, AV delay) settings chosen by the twin-MPC (beat logs)
  bias       : Proposition 1 (analytic) + Monte Carlo check
  phys       : physics backbone at the population prior POP (pacing/twin.py)
  lik        : censored likelihood illustration with the POP conduction-time distribution
"""
import base64
import glob
import io
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, PathPatch
from matplotlib.path import Path
from scipy import optimize, stats

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GDIR = os.path.join(ROOT, "figure_gallery", "diagrams", "glyphs")
os.makedirs(GDIR, exist_ok=True)
BLUE, RED, GREEN, ORANGE, GREY, PURPLE, SKY = "#0072B2", "#D55E00", "#009E73", "#E69F00", "#6E6E6E", "#CC79A7", "#56B4E9"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica"], "font.size": 12,
                     "axes.linewidth": 0.7, "xtick.major.width": 0.7, "ytick.major.width": 0.7, "xtick.major.size": 2.5,
                     "ytick.major.size": 2.5, "xtick.labelsize": 11, "ytick.labelsize": 11, "axes.labelsize": 12,
                     "axes.spines.top": False, "axes.spines.right": False, "svg.fonttype": "path", "legend.frameon": False,
                     "legend.fontsize": 11, "mathtext.fontset": "custom", "mathtext.it": "Arial:italic", "mathtext.rm": "Arial"})


def fig(w, h):
    return plt.figure(figsize=(w / 72, h / 72))


def axpx(f, w, h, l, b, r=6, t=6):
    """Axes with margins in px (= pt): left, bottom, right, top."""
    return f.add_axes([l / w, b / h, (w - l - r) / w, (h - b - t) / h])


def out(f, name):
    buf = io.BytesIO()
    f.savefig(buf, format="svg", transparent=True, dpi=600)
    f.savefig(os.path.join(GDIR, name + ".svg"), transparent=True, dpi=600)
    plt.close(f)
    return base64.b64encode(buf.getvalue()).decode()


# --------------------------------------------------------------------------- anatomical heart + dual-chamber pacemaker
HEART_PNG = os.path.join(ROOT, "figure_gallery", "assets", "heart_cc", "heart_conduction_clean_bold.png")


def _bez(ax, P, **kw):
    ax.add_patch(PathPatch(Path(P, [Path.MOVETO] + [Path.CURVE4] * (len(P) - 1)), fc="none", capstyle="round", **kw))


def heart(w, h, labels=True):
    """Heart: 'Conduction system of the heart' by Madhero88 (Wikimedia Commons, CC BY 3.0), text labels removed;
    pacemaker, leads and labels drawn here."""
    img = plt.imread(HEART_PNG)
    H, W = img.shape[:2]
    f = fig(w, h)
    ax = f.add_axes([0, 0, 1, 1])
    X0 = -1150
    ax.imshow(img, extent=[0, W, H, 0], interpolation="lanczos", zorder=1)
    ax.set_xlim(X0, W + 10)
    ax.set_ylim(H + 10, -20)
    ax.set_aspect("equal")
    ax.axis("off")
    LEAD = "#2E2E2E"
    svc = (262, 330)
    # generator (IPG) in the left upper chest
    ax.add_patch(FancyBboxPatch((X0 + 60, 40), 430, 300, boxstyle="round,pad=0,rounding_size=110", fc="#C9CED4", ec="#55595E", lw=1.0, zorder=3))
    ax.add_patch(FancyBboxPatch((X0 + 150, 0), 250, 70, boxstyle="round,pad=0,rounding_size=20", fc="#E3E6EA", ec="#55595E", lw=0.9, zorder=2))
    ax.text(X0 + 275, 200, "IPG", ha="center", va="center", fontsize=11, color="#33373B", zorder=4)
    for dy in (-12, 12):
        _bez(ax, [(X0 + 400, 30 + dy), (-120, -40 + dy), (180, 120 + dy), svc], ec=LEAD, lw=1.5, zorder=5)
    # atrial J-lead to the right-atrial appendage; ventricular lead across the tricuspid valve to the RV apex
    _bez(ax, [svc, (300, 1080), (95, 1110), (150, 860)], ec=LEAD, lw=1.5, zorder=5)
    _bez(ax, [svc, (215, 900), (300, 1500), (505, 1830)], ec=LEAD, lw=1.5, zorder=5)
    for (x, y) in ((150, 860), (505, 1830)):
        ax.plot(x, y, "o", ms=4.2, color=LEAD, zorder=6)
    if labels:
        L = dict(fontsize=11, color="#333333", ha="right", va="center", zorder=7)
        tx = -90
        for (lx, ly), (px, py), lab in (((tx, 790), (236, 815), "SA node"), ((tx, 1000), (160, 875), "atrial lead"),
                                        ((tx, 1250), (560, 1165), "AV node"), ((tx, 1790), (490, 1822), "ventricular\nlead")):
            ax.text(lx, ly, lab, **L)
            ax.plot([lx + 25, px], [ly, py], color="#8A8A8A", lw=0.6, zorder=6)
    return out(f, "heart")


# --------------------------------------------------------------------------- marker channel from a real beat log
def markers(w, h):
    BE = os.path.join(ROOT, "clinical_impact", "out", "beats", "final_v2", "MPC-PINN_(ours)")
    best = None
    for fn in sorted(glob.glob(os.path.join(BE, "AVB1-*.npz")) + sorted(glob.glob(os.path.join(BE, "MobitzI-*.npz")))):
        dd = np.load(fn)
        for s in np.arange(60, dd["t"][-1] - 6, 3.0):
            m = (dd["t"] >= s) & (dd["t"] < s + 5.5)
            nv = dd["vp"][m].sum()
            if 2 <= nv <= 3 and (~dd["vp"][m]).sum() >= 3 and not dd["af"][m].any():
                best = (fn, s)
                break
        if best:
            break
    fn, s = best
    dd = np.load(fn)
    m = (dd["t"] >= s) & (dd["t"] < s + 5.5)
    f = fig(w, h)
    ax = axpx(f, w, h, 22, 36, 6, 4)
    for tv, vp, avi, ap in zip(dd["t"][m] - s, dd["vp"][m], dd["avi"][m], dd["ap"][m]):
        ta = tv - avi
        ax.vlines(ta, 1.15, 1.85, color=ORANGE, lw=1.4)
        ax.vlines(tv, 0.15, 0.85 if vp else 0.6, color=RED if vp else BLUE, lw=1.6 if vp else 1.4)
    ax.set_yticks([0.5, 1.5])
    ax.set_yticklabels(["V", "A"])
    ax.set_ylim(0, 2)
    ax.set_xlim(-0.1, 5.5)
    ax.set_xlabel("time (s)", labelpad=1)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    return out(f, "markers"), os.path.basename(fn), float(s)


# --------------------------------------------------------------------------- twin output on the unseen regime
def qcurve(w, h, legend=True):
    ex = json.load(open(os.path.join(ROOT, "runs", "final_v2", "extrap.json")))
    err = np.array([e["pinn"]["q_mae_unseen"] for e in ex])
    e0 = ex[int(np.argsort(err)[len(err) // 2])]
    cv = e0["curves"]
    R = np.array(cv["R"])
    f = fig(w, h)
    ax = axpx(f, w, h, 50, 38, 14, 6)
    ax.axvspan(R.min(), e0["r_lo"], color="#EDEDED", lw=0)
    ax.text((R.min() + e0["r_lo"]) / 2, 0.52, "unseen", rotation=90, ha="center", va="center", fontsize=11, color="#777777")
    ax.plot(R, cv["true_q"], color="k", lw=1.6, label="patient")
    ax.plot(R, cv["pinn"], color=BLUE, lw=1.3, label="hybrid")
    ax.plot(R, cv["mlp"], color=ORANGE, lw=1.1, ls="--", label="MLP")
    ax.set_xlabel(r"recovery time $R$ (s)", labelpad=1)
    ax.set_ylabel(r"$\hat q(R)$", labelpad=1)
    ax.set_ylim(-0.03, 1.05)
    ax.set_xlim(R.min(), 1.0)
    if legend:
        ax.legend(loc="lower right", handlelength=1.4, borderaxespad=0.1)
    return out(f, "qcurve")


# --------------------------------------------------------------------------- chosen settings heat map
def heat(w, h):
    RATES = np.arange(40, 131, 5)
    AVDS = np.array([0.10, 0.13, 0.16, 0.20, 0.25, 0.30, 0.35])
    H = np.zeros((len(AVDS), len(RATES)))
    for fn in glob.glob(os.path.join(ROOT, "clinical_impact", "out", "beats", "final_v2", "MPC-PINN_(ours)", "*.npz")):
        dd = np.load(fn)
        ok = ~dd["af"]
        ri = np.clip(np.round((dd["rate_set"][ok] - 40) / 5).astype(int), 0, len(RATES) - 1)
        ai = np.argmin(np.abs(dd["avd_set"][ok][:, None] - AVDS[None]), 1)
        np.add.at(H, (ai, ri), 1)
    H /= H.sum()
    from cmcrameri import cm as ccm
    f = fig(w, h)
    ax = axpx(f, w, h, 46, 36, 6, 4)
    ax.imshow(np.log10(H + 1e-4), cmap="Blues", aspect="auto", origin="lower", extent=[37.5, 132.5, -0.5, 6.5])
    ax.set_yticks([0, 3, 6])
    ax.set_yticklabels(["100", "200", "350"])
    ax.set_xticks([40, 70, 100, 130])
    ax.set_xlabel("rate (bpm)", labelpad=1)
    ax.set_ylabel(r"$W$ (ms)", labelpad=1)
    for s_ in ax.spines.values():
        s_.set_visible(True)
    return out(f, "heat")


# --------------------------------------------------------------------------- Proposition 1 + Monte Carlo
def bias(w, h):
    al = np.linspace(-1.25, 2.0, 200)
    lam = stats.norm.pdf(al) / stats.norm.cdf(al)
    rng = np.random.default_rng(20261202)
    c0, s0, q0 = 0.200, 0.030, 0.8
    pts = []
    for a in (-1.0, -0.5, 0.0, 0.5, 1.0, 1.5):
        W = c0 + a * s0
        en, ec = [], []
        for _ in range(30):
            n = 2000
            cond = rng.random(n) < q0
            ct = rng.normal(c0, s0, n)
            obs = cond & (ct < W)
            y = ct[obs]
            en.append(y.mean())
            k = n - obs.sum()
            nll = lambda p: -(obs.sum() * np.log(1 / (1 + np.exp(-p[0]))) + stats.norm.logpdf(y, p[1], np.exp(p[2])).sum()
                              + k * np.log(1 - 1 / (1 + np.exp(-p[0])) + 1 / (1 + np.exp(-p[0])) * stats.norm.sf((W - p[1]) / np.exp(p[2]))))
            ec.append(optimize.minimize(nll, [1.0, y.mean(), np.log(y.std())], method="Nelder-Mead",
                                        options=dict(xatol=1e-7, fatol=1e-7, maxiter=4000)).x[1])
        pts.append((a, np.mean(en), np.mean(ec)))
    pts = np.array(pts)
    f = fig(w, h)
    ax = axpx(f, w, h, 56, 40, 6, 6)
    ax.set_xlim(-1.3, 2.05)
    ax.axhline(200, color="k", lw=0.8)
    ax.fill_between(al, 1e3 * (c0 - s0 * lam), 200, color=RED, alpha=0.10, lw=0)
    ax.plot(al, 1e3 * (c0 - s0 * lam), color=RED, lw=1.2)
    b0 = 1e3 * s0 * stats.norm.pdf(0) / stats.norm.cdf(0)
    ax.annotate("", xy=(0.0, 200 - b0), xytext=(0.0, 200), arrowprops=dict(arrowstyle="<->", color="#7A2E25", lw=0.9, shrinkA=0, shrinkB=0))
    ax.text(0.07, 200 - b0 / 2, r"$-\sigma\lambda(\alpha)$", fontsize=11, color="#7A2E25", va="center")
    ax.plot(pts[:, 0], 1e3 * pts[:, 1], "s", ms=4.5, color=RED, label="paced beats dropped")
    ax.plot(pts[:, 0], 1e3 * pts[:, 2], "o", ms=4.5, color=BLUE, label="censored likelihood")
    ax.plot([], [], color=RED, lw=1.2, label="Prop. 1")
    ax.plot([], [], color="k", lw=0.8, label="true $c$")
    ax.set_xlabel(r"window position $\alpha=(W-c)/\sigma$", labelpad=1)
    ax.set_ylabel(r"estimated $c$ (ms)", labelpad=1)
    ax.set_ylim(145, 212)
    ax.legend(loc="lower right", handlelength=1.4)
    return out(f, "bias")


# --------------------------------------------------------------------------- physics backbone at the population prior
POP = dict(c_min=0.16, c_a=0.20, c_tau=0.18, erp=0.33, erp_w=0.02, p_infra=0.03, auto=0.2, off=0.03)


def phys_c(R, d=0.0):
    return POP["c_min"] * (1 - POP["auto"] * d) + POP["c_a"] * np.exp(-R / POP["c_tau"])


def phys_q(R, d=0.0):
    return (1 - POP["p_infra"]) / (1 + np.exp(-(R - POP["erp"] * (1 - 0.5 * POP["auto"] * d)) / POP["erp_w"]))


def phys(w, h):
    R = np.linspace(0.02, 1.2, 300)
    f = fig(w, h)
    hw = w / 2
    a1 = f.add_axes([46 / w, 36 / h, (hw - 46 - 10) / w, (h - 36 - 5) / h])
    a2 = f.add_axes([(hw + 40) / w, 36 / h, (hw - 40 - 4) / w, (h - 36 - 5) / h])
    for d, ls in ((0.0, "-"), (1.0, "--")):
        a1.plot(R, 1e3 * phys_c(R, d), color=ORANGE, lw=1.3, ls=ls)
        a2.plot(R, phys_q(R, d), color=ORANGE, lw=1.3, ls=ls, label=f"d = {d:.0f}")
    a1.set_ylabel(r"$c_0$ (ms)", labelpad=1)
    a2.set_ylabel(r"$q_0$", labelpad=1)
    for a in (a1, a2):
        a.set_xlabel(r"$R$ (s)", labelpad=1)
        a.set_xticks([0, 0.5, 1.0])
    a2.set_yticks([0, 1])
    a2.legend(loc="lower right", handlelength=1.2, borderaxespad=0)
    return out(f, "phys")


# --------------------------------------------------------------------------- censored likelihood
def lik(w, h):
    c, s, W, cobs = 0.200, 0.030, 0.230, 0.185
    x = np.linspace(0.11, 0.30, 400)
    pdf = stats.norm.pdf(x, c, s)
    f = fig(w, h)
    ax = axpx(f, w, h, 14, 38, 10, 4)
    ax.plot(x * 1e3, pdf, color="k", lw=1.2)
    xs = x[x >= W]
    ax.fill_between(xs * 1e3, 0, stats.norm.pdf(xs, c, s), color=RED, alpha=0.35, lw=0)
    ax.axvline(W * 1e3, color="#333333", lw=1.0, ls="--")
    ax.text(W * 1e3 + 2, pdf.max() * 0.93, r"$W$", fontsize=11)
    ax.plot([cobs * 1e3] * 2, [0, stats.norm.pdf(cobs, c, s)], color=BLUE, lw=1.6)
    ax.plot(cobs * 1e3, stats.norm.pdf(cobs, c, s), "o", ms=5, color=BLUE)
    ax.text(cobs * 1e3 - 3, stats.norm.pdf(cobs, c, s) * 1.04, r"$c_{\mathrm{obs}}$", ha="right", fontsize=11, color=BLUE)
    ax.annotate(r"$P(c>W)$", xy=(W * 1e3 + 10, stats.norm.pdf(W + 0.01, c, s) * 0.45), xytext=(W * 1e3 + 22, pdf.max() * 0.55),
                fontsize=11, color=RED, arrowprops=dict(arrowstyle="-", color=RED, lw=0.8))
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel(r"conduction time $c$ (ms)", labelpad=1)
    ax.set_xlim(110, 300)
    ax.set_ylim(0, pdf.max() * 1.15)
    return out(f, "lik")


# --------------------------------------------------------------------------- physics constraints with collocation points
def constraints(w, h):
    R = np.linspace(0.02, 1.2, 300)
    rng = np.random.default_rng(3)
    col = np.sort(0.02 + 1.18 * rng.random(26))
    f = fig(w, h)
    lo, hi = 0.45, 1.2
    specs = [(phys_c(R) * 1e3, r"$\partial c/\partial R\leq 0$", r"$c$ (ms)"), (phys_q(R), r"$\partial q/\partial R\geq 0$", r"$q$"),
             (phys_q(R), r"$q\rightarrow 0,\ R<0.1$ s", r"$q$")]
    for k, (yv, ttl, yl) in enumerate(specs):
        cw = w / 3
        ax = f.add_axes([(k * cw + 52) / w, 36 / h, (cw - 52 - 8) / w, (h - 36 - 24) / h])
        ax.axvspan(lo, hi, color="#E3F2FB", lw=0)
        ax.plot(R, yv, color=BLUE, lw=1.3)
        if k == 2:
            ax.axvspan(0.02, 0.10, color="#FBE0D3", lw=0)
        yc = np.interp(col, R, yv)
        ax.plot(col, yc, "o", ms=2.6, color=GREY, mec="none")
        ax.set_title(ttl, fontsize=11, pad=3)
        ax.set_xticks([0, 0.5, 1.0])
        ax.set_xlabel(r"$R$ (s)", labelpad=1)
        ax.set_ylabel(yl, labelpad=3)
        ax.set_xlim(0, 1.2)
        if k:
            ax.set_yticks([0, 0.5, 1])
    return out(f, "constraints")


if __name__ == "__main__":
    print(len(heart(170, 170)), markers(200, 110)[1:], len(qcurve(200, 130)), len(heat(190, 130)), len(bias(330, 200)),
          len(phys(300, 105)), len(lik(300, 150)), len(constraints(470, 150)))
