"""Paper charts v2: every chart used in the BSPC manuscript, redrawn at its exact printed size.

v1 charts were drawn at 90/140/190 mm and scaled down by LaTeX (fonts printed at ~5-6 pt). v2 draws each figure at the
width it is printed at in the cas-dc template (text width 173.8 mm, column 83.7 mm), so 6.5-7.5 pt fonts stay true.
Output: figure_gallery/charts_paper_v2/Figure_*.pdf (+ 600 dpi png). Run: ~/ml-env/bin/python charts_paper_v2.py
Undo in the paper: paper_bspc/switch_charts.sh v1
"""
import csv
import glob
import json
import os
import sys

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy import optimize, stats
from scipy.stats import gaussian_kde, rankdata

sys.path.insert(0, os.path.dirname(__file__))
from style import CTRL_COLOR, GAL, MM, OK, ROOT, SHORT, ccm, overlaps, plt, setup  # noqa: E402

setup()
plt.rcParams.update({
    "font.size": 7, "axes.labelsize": 7, "axes.titlesize": 7, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5,
    "legend.fontsize": 6.5, "axes.titleweight": "normal", "axes.titlepad": 3.5,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold",
    "mathtext.sf": "Arial", "xtick.major.size": 2.5, "ytick.major.size": 2.5, "xtick.major.pad": 2, "ytick.major.pad": 2,
    "axes.labelpad": 2.5, "legend.handlelength": 1.4, "legend.handletextpad": 0.5, "legend.columnspacing": 1.2,
    "figure.constrained_layout.h_pad": 0.02, "figure.constrained_layout.w_pad": 0.02,
})
TW, CW = 173.8 * MM, 83.7 * MM          # cas-dc text width / column width
OUT = os.path.join(GAL, "charts_paper_v2")
os.makedirs(OUT, exist_ok=True)
RUNS = os.path.join(ROOT, "runs")
CI_ = os.path.join(ROOT, "clinical_impact", "out")
BE = os.path.join(CI_, "beats", "final_v2")
PB = os.path.join(ROOT, "pacebench")
MVP, OURS, FINAL = "MVP (AVD 350 ms)", "MPC-PINN (ours)", "PINN+MLP average"
BLUE, RED, GREY = OK["blue"], OK["red"], "0.45"
G = np.random.default_rng(0)
load = lambda p: [json.loads(l) for l in open(p)]
rows = load(os.path.join(RUNS, "final_v2", "results.jsonl"))
c4 = load(os.path.join(RUNS, "confirm4", "results.jsonl"))
nm = lambda c: SHORT.get(c, c)
SUMMARY = []


def by(rows_, c, m="score"):
    return {(r["pid"], r["seed"]): r[m] for r in rows_ if r["ctrl"] == c and r[m] == r[m]}


def ci(v, n=4000):
    v = np.asarray(v, float)
    b = v[G.integers(0, len(v), (n, len(v)))].mean(1)
    return v.mean(), np.percentile(b, 2.5), np.percentile(b, 97.5)


def paired(rows_, a, b, m="score"):
    A, B = by(rows_, a, m), by(rows_, b, m)
    k = sorted(set(A) & set(B))
    return np.array([A[i] - B[i] for i in k])


def title(ax, letter, text=""):
    ax.set_title(rf"$\bf{{({letter})}}$ {text}", loc="left")


def ygrid(ax, axis="y"):
    ax.grid(axis=axis, color="0.88", lw=0.4)
    ax.set_axisbelow(True)


def save(fig, name):
    bad = overlaps(fig)
    fig.savefig(os.path.join(OUT, name + ".pdf"))
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=600)
    w, h = fig.get_size_inches()
    SUMMARY.append((name, round(w / MM, 1), round(h / MM, 1), bad))
    plt.close(fig)
    print(f"{name:12s} {w / MM:6.1f} x {h / MM:5.1f} mm  overlaps: {len(bad)}" + (f"  {bad[:4]}" if bad else ""))


# =====================================================================================================  Figure 3
fn = sorted(os.path.basename(f) for f in glob.glob(os.path.join(BE, "MPC-PINN_(ours)", "SND*.npz")))[0]
D = {c: np.load(os.path.join(BE, c, fn)) for c in ("MPC-PINN_(ours)", "MVP_(AVD_350_ms)")}
fig, axs = plt.subplots(4, 1, figsize=(TW, 96 * MM), sharex=True, height_ratios=[0.42, 1, 0.8, 1])
d0 = D["MPC-PINN_(ours)"]
tm0 = d0["t"] / 60
axs[0].fill_between(tm0, 0, d0["d"], color="0.80", lw=0, step="post")
axs[0].plot(tm0, d0["d"], color="0.35", lw=0.6, drawstyle="steps-post")
axs[0].set_ylim(0, 1.3)
axs[0].set_yticks([0, 1])
axs[0].set_ylabel("Demand")
for x0, x1, lab in ((0, 5, "rest"), (5, 10, "moderate exercise"), (10, 15, "high exercise"), (16, 20, "recovery")):
    lvl = d0["d"][(tm0 >= x0) & (tm0 < x1)].max()
    axs[0].text((x0 + x1) / 2, lvl + 0.08, lab, ha="center", va="bottom", fontsize=6, color="0.25")
for c, lab, col in (("MPC-PINN_(ours)", "Twin-MPC (ours)", BLUE), ("MVP_(AVD_350_ms)", "MVP-style 350 ms", RED)):
    d = D[c]
    tm = d["t"] / 60
    axs[1].plot(tm, 60 / d["RR"], color=col, lw=0.55, alpha=0.85, label=lab, drawstyle="steps-post")
    axs[2].plot(tm, 1000 * d["avd_set"], color=col, lw=0.9, drawstyle="steps-post")
    k = 25
    r = np.convolve(d["ratio"], np.ones(k) / k, "valid")
    axs[3].plot(tm[k - 1:], r, color=col, lw=0.9)
    if c == "MPC-PINN_(ours)":
        r_ours, t_ours = r, tm[k - 1:]
    else:
        r_i = np.interp(t_ours, tm[k - 1:], r)
        axs[3].fill_between(t_ours, r_i, r_ours, where=r_i < r_ours, color=RED, alpha=0.13, lw=0, interpolate=True)
title(axs[1], "a", "Heart rate")
title(axs[2], "b", "Programmed AV delay")
title(axs[3], "c", "Cardiac output relative to metabolic need (25-beat mean)")
axs[1].set_ylabel("bpm")
axs[2].set_ylabel("ms")
axs[2].set_ylim(80, 380)
axs[3].set_ylabel("Output / need")
axs[3].axhline(1, color="k", lw=0.5, ls=(0, (2, 2)))
axs[3].set_xlabel("Time (min)")
axs[3].set_xlim(0, 20)
axs[3].set_xticks(range(0, 21, 2))
vp = {c: 100 * D[c]["vp"].mean() for c in D}
rt = {c: D[c]["ratio"].mean() for c in D}
axs[2].text(0.6, 300, f"ventricular pacing: twin-MPC {vp['MPC-PINN_(ours)']:.1f}% · MVP-style {vp['MVP_(AVD_350_ms)']:.1f}% of beats",
            ha="left", va="center", fontsize=6.3, color="0.2")
axs[3].text(0.15, 0.785, f"mean output/need: twin-MPC {rt['MPC-PINN_(ours)']:.3f} · MVP-style {rt['MVP_(AVD_350_ms)']:.3f}",
            ha="left", va="center", fontsize=6.3, color="0.2")
axs[3].set_ylim(0.745, 1.035)
for a in axs[1:]:
    ygrid(a)
for a in axs:
    a.spines["bottom"].set_position(("outward", 1.5))
leg = axs[1].legend(ncol=3, loc="lower right", bbox_to_anchor=(1.0, 1.0), borderaxespad=0.2,
                    handles=axs[1].get_legend_handles_labels()[0] + [Patch(color=RED, alpha=0.2, lw=0)],
                    labels=axs[1].get_legend_handles_labels()[1] + ["output gap of MVP-style vs twin-MPC in (c)"])
for h_ in leg.legend_handles[:2]:
    h_.set_linewidth(1.6)
fig.align_ylabels(axs)
save(fig, "Figure_3")

# =====================================================================================================  Figure 4
sel = [("Oracle MPC", "ref"), (OURS, "ours"), ("MPC-PINN (ours) w/o ensemble", "ours"), ("Micro MPC-PINN (ours)", "ours"),
       ("MPC-PINN v1", "twin"), ("MPC-physics twin", "twin"), ("MPC-MLP twin", "twin"), ("MPC-GRU twin", "twin"),
       ("Micro MPC-MLP", "twin"), ("Micro MPC-physics", "twin"), ("MPC-population", "abl"), ("MPC-PINN no-censoring", "abl"),
       ("DDDR+AVsearch", "clin"), ("MVP (AVD 400 ms)", "clin")]
grp_lab = dict(ref="Reference", ours="Hybrid twin (ours)", twin="Other twins", abl="Ablations", clin="Clinical algorithms")
fig, ax = plt.subplots(figsize=(CW, 84 * MM))
n = len(sel)
res4 = []
for i, (c, g) in enumerate(sel):
    m, lo, hi = ci(paired(rows, c, MVP))
    res4.append((c, g, m, lo, hi))
# "w/o ensemble" is the same single hybrid twin as "MPC-PINN v1" (600/600 identical scores): CI still drawn above
# (keeps the random stream, hence every other interval, unchanged) but the duplicate row is not plotted.
res4 = [r for r in res4 if r[0] != "MPC-PINN (ours) w/o ensemble"]
n = len(res4)
y = np.arange(n)[::-1].astype(float)
prev = None
for (c, g, m, lo, hi), yy in zip(res4, y):
    col = CTRL_COLOR.get(c, "0.35")
    if c in ("Micro MPC-MLP", "Micro MPC-physics"):
        col = "0.55"
    if c == "MPC-population":
        col = "#7F6A93"
    if c == "MPC-PINN (ours) w/o ensemble":
        col = "#3C8DC5"
    ax.plot([lo, hi], [yy, yy], color=col, lw=1.1, solid_capstyle="butt")
    ax.plot(m, yy, marker="D" if g == "ours" else "o", ms=3.6 if g == "ours" else 3.2, color=col, mec="white", mew=0.4)
    ax.text(1.03, yy, f"{m:+.2f}  [{lo:+.2f}, {hi:+.2f}]".replace("-", "−"), transform=ax.get_yaxis_transform(),
            va="center", ha="left", fontsize=6, color="0.15", fontweight="bold" if c == OURS else "normal")
    if prev is not None and g != prev:
        ax.axhline(yy + 0.5, color="0.75", lw=0.4, ls=(0, (1, 1.5)))
    prev = g
xl = (-1.62, 0.56)
ax.set_xlim(*xl)
ax.axvspan(xl[0], 0, color=BLUE, alpha=0.05, lw=0, gid="bg")
ax.axvline(0, color="k", lw=0.6)
ax.set_ylim(-0.7, n - 0.3)
ax.set_yticks(y)
ax.set_yticklabels([nm(c) for c, *_ in res4])
for tl, (c, g, *_) in zip(ax.get_yticklabels(), res4):
    if g == "ours":
        tl.set_fontweight("bold")
        tl.set_color(BLUE)
ax.text(1.03, n - 0.35, "Mean  [95% CI]", transform=ax.get_yaxis_transform(), ha="left", va="bottom", fontsize=6,
        color="0.3")
ax.text(-0.04, -0.62, "← favours controller", ha="right", va="bottom", fontsize=6, color=BLUE)
ax.set_xlabel("Paired composite difference vs MVP-style 350 ms")
ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)
ygrid(ax, "x")
save(fig, "Figure_4")

# =====================================================================================================  Figure 5
fig, axs = plt.subplots(1, 2, figsize=(128.6 * MM, 52 * MM), width_ratios=[1.55, 1])
d = paired(rows, "MPC-PINN no-censoring", OURS)
bins = np.linspace(np.floor(d.min() * 2) / 2, np.ceil(d.max() * 2) / 2, 44)
h, e = np.histogram(d, bins)
ctr = (e[:-1] + e[1:]) / 2
axs[0].bar(ctr, h, width=np.diff(e), color=np.where(ctr > 0, RED, BLUE), alpha=0.75, edgecolor="white", lw=0.25)
axs[0].axvline(0, color="k", lw=0.6)
axs[0].axvline(d.mean(), color="0.2", lw=0.8, ls=(0, (3, 1.5)))
ymax = h.max() * 1.18
axs[0].set_ylim(0, ymax)
axs[0].text(d.mean() + 0.08, ymax * 0.97, f"mean +{d.mean():.2f}", ha="left", va="top", fontsize=6.3)
axs[0].text(0.98, 0.62, f"{100 * (d > 0).mean():.0f}% of patient-days\nworse when censoring\nis ignored", transform=axs[0].transAxes,
            ha="right", va="center", fontsize=6.3, color=RED)
axs[0].set_xlabel("Composite: censoring ignored − censoring-aware")
axs[0].set_ylabel("Patient-days")
title(axs[0], "a", "Paired difference per patient-day")
ygrid(axs[0])
bv = []
for k, (c, lab, col) in enumerate(((OURS, "Censoring-\naware", BLUE), ("MPC-PINN no-censoring", "Censoring\nignored", GREY))):
    v = [r["brier"] for r in rows if r["ctrl"] == c and r["brier"] == r["brier"]]
    m, lo, hi = ci(v)
    bv.append(m)
    axs[1].bar(k, m, 0.56, color=col, alpha=0.9)
    axs[1].errorbar(k, m, yerr=[[m - lo], [hi - m]], color="k", capsize=2, lw=0.7, capthick=0.7)
    axs[1].text(k, hi + 0.012, f"{m:.3f}", ha="center", va="bottom", fontsize=6.3)
top = bv[1] * 1.5
axs[1].plot([0, 0, 1, 1], [bv[0] + 0.05, top * 0.9, top * 0.9, bv[1] + 0.065], color="0.3", lw=0.6)
axs[1].text(0.5, top * 0.91, f"{bv[1] / bv[0]:.1f}×", ha="center", va="bottom", fontsize=6.8, fontweight="bold")
axs[1].set_ylim(0, top * 1.08)
axs[1].set_xlim(-0.6, 1.6)
axs[1].set_xticks([0, 1])
axs[1].set_xticklabels(["Censoring-\naware", "Censoring\nignored"])
axs[1].set_ylabel("One-step Brier score (lower is better)")
title(axs[1], "b", "Prediction error")
ygrid(axs[1])
save(fig, "Figure_5")

# =====================================================================================================  Figure 6
ex = json.load(open(os.path.join(RUNS, "final_v2", "extrap.json")))
fig, axs = plt.subplots(1, 2, figsize=(128.6 * MM, 55 * MM), width_ratios=[1.35, 1])
err = np.array([e["pinn"]["q_mae_unseen"] for e in ex])
e0 = ex[int(np.argsort(err)[len(err) // 2])]
cv = e0["curves"]
R = np.array(cv["R"])
ax = axs[0]
ax.axvspan(R.min(), e0["r_lo"], color="0.92", lw=0, gid="bg")
ax.axvline(e0["r_lo"], color="0.5", lw=0.5, ls=(0, (2, 2)))
ax.plot(R, cv["true_q"], color="k", lw=1.6, label="True patient", zorder=4)
LAB6 = {"pinn": "Hybrid twin (ours)", "physics": "Physics twin", "mlp": "MLP twin"}
for k, c in (("pinn", OURS), ("physics", "MPC-physics twin"), ("mlp", "MPC-MLP twin")):
    ax.plot(R, cv[k], color=CTRL_COLOR[c], lw=1.0 if k != "pinn" else 1.2, ls="-" if k != "physics" else (0, (4, 1.5)),
            label=LAB6[k], zorder=5 if k == "pinn" else 3)
ax.text(R.min() + 0.035, 0.62, "never observed", rotation=90, ha="center", va="center", fontsize=6, color="0.3")
ax.text(0.62, 0.08, "observed range →", ha="left", va="bottom", fontsize=6, color="0.3")
ax.set_ylim(0, 1.04)
ax.set_xlim(R.min(), R.max())
ax.set_xlabel("Recovery time R (s)")
ax.set_ylabel("Conduction probability q")
ax.legend(loc="center right", fontsize=6.2, borderaxespad=0.3)
title(ax, "a", "Median patient")
ygrid(ax)
ax = axs[1]
keys = ("pinn", "physics", "mlp")
data = [np.array([e[k]["c_mae_unseen_ms"] for e in ex if e[k]["c_mae_unseen_ms"] == e[k]["c_mae_unseen_ms"]]) for k in keys]
cols = [CTRL_COLOR[OURS], CTRL_COLOR["MPC-physics twin"], CTRL_COLOR["MPC-MLP twin"]]
ld = [np.log10(np.maximum(v, 1e-3)) for v in data]
vp_ = ax.violinplot(ld, showextrema=False, widths=0.8)
for b, c in zip(vp_["bodies"], cols):
    b.set_facecolor(c)
    b.set_alpha(0.28)
    b.set_edgecolor(c)
    b.set_linewidth(0.6)
for i, (v, c) in enumerate(zip(ld, cols), 1):
    ax.scatter(i + G.uniform(-0.12, 0.12, len(v)), v, s=2.2, color=c, lw=0, alpha=0.75, zorder=3)
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    ax.plot([i, i], [q1, q3], color="k", lw=2.0, solid_capstyle="butt", zorder=4)
    ax.plot(i, med, "o", ms=3.2, color="white", mec="k", mew=0.7, zorder=5)
    ax.text(i + 0.43, med, f"{10 ** med:.0f}" if 10 ** med >= 10 else f"{10 ** med:.1f}", ha="left", va="center",
            fontsize=6.2, fontweight="bold")
lo_, hi_ = np.floor(min(v.min() for v in ld)), np.ceil(max(v.max() for v in ld))
ax.set_yticks(np.arange(lo_, hi_ + 1))
ax.set_ylim(min(v.min() for v in ld) - 0.2, max(v.max() for v in ld) + 0.2)
ax.set_yticklabels([f"{10 ** t:g}" for t in np.arange(lo_, hi_ + 1)])
ax.set_xticks([1, 2, 3])
ax.set_xticklabels(["Hybrid\n(ours)", "Physics", "MLP"])
ax.set_xlim(0.45, 3.85)
ax.set_ylabel("Conduction-time error (ms, log scale)")
title(ax, "b", "All patients, unseen regime")
ygrid(ax)
save(fig, "Figure_6")

# =====================================================================================================  Figure 7
names = sorted({r["ctrl"] for r in c4} - {"Oracle MPC"})
keys7 = sorted(set.intersection(*[set(by(c4, c)) for c in names]))
S = np.array([[by(c4, c)[k] for c in names] for k in keys7])
rk = np.array([rankdata(s) for s in S]).mean(0)
N, K = S.shape
CD = 3.102 * np.sqrt(K * (K + 1) / (6 * N))
order = np.argsort(rk)
fig, ax = plt.subplots(figsize=(TW, 50 * MM))
ax.axis("off")
lo_, hi_ = 3, 9
AX_Y = 0.80
ax.plot([lo_, hi_], [AX_Y, AX_Y], color="k", lw=0.9, solid_capstyle="butt")
for t in np.arange(lo_, hi_ + 0.01, 0.5):
    major = float(t).is_integer()
    ax.plot([t, t], [AX_Y, AX_Y + (0.035 if major else 0.02)], color="k", lw=0.8 if major else 0.5)
    if major:
        ax.text(t, AX_Y + 0.05, str(int(t)), ha="center", va="bottom", fontsize=7)
ax.text(6.4, AX_Y + 0.155, "Average rank (lower is better)", ha="center", va="bottom", fontsize=7)
ax.plot([lo_, lo_ + CD], [AX_Y + 0.21, AX_Y + 0.21], color=RED, lw=1.6, solid_capstyle="butt")
for xx_ in (lo_, lo_ + CD):
    ax.plot([xx_, xx_], [AX_Y + 0.19, AX_Y + 0.23], color=RED, lw=0.8)
ax.text(lo_ + CD + 0.07, AX_Y + 0.21, f"CD = {CD:.2f}", va="center", fontsize=6.5, color=RED)
half = (K + 1) // 2
for j, i in enumerate(order):
    left = j < half
    yy = 0.56 - (j if left else K - 1 - j) * 0.115
    xr = rk[i]
    xt = lo_ - 0.15 if left else hi_ + 0.15
    col = CTRL_COLOR.get(names[i], "0.35")
    ax.plot([xr, xr, xt], [AX_Y, yy, yy], color=col, lw=0.8)
    ax.plot(xr, AX_Y, "o", ms=3.6, color=col, mec="white", mew=0.5, zorder=5)
    bold = names[i] == FINAL
    ax.text(xt + (-0.07 if left else 0.07), yy, f"{nm(names[i])}  {xr:.2f}" if not left else f"{xr:.2f}  {nm(names[i])}",
            ha="right" if left else "left", va="center", fontsize=6.8, fontweight="bold" if bold else "normal",
            color=col if bold else "0.1")
sr = np.sort(rk)
cl = [(a, b) for a in range(K) for b in range(a + 1, K) if sr[b] - sr[a] <= CD]
cl = [c for c in cl if not any(c != d_ and d_[0] <= c[0] and d_[1] >= c[1] for d_ in cl)]
for k, (a, b) in enumerate(cl):
    yy = AX_Y - 0.06 - k * 0.04
    ax.plot([sr[a] - 0.04, sr[b] + 0.04], [yy, yy], color="0.25", lw=2.4, solid_capstyle="round")
ax.set_xlim(lo_ - 2.75, hi_ + 2.75)
ax.set_ylim(0.05, 1.06)
save(fig, "Figure_7")

# =====================================================================================================  Figure 8
prow = list(csv.DictReader(open(os.path.join(PB, "part5_virtual_cohort", "fits.csv"))))
f = lambda k: np.array([float(r[k]) for r in prow])
Sx = json.load(open(os.path.join(PB, "part12_paced_ecg", "summary.json")))
fig = plt.figure(figsize=(TW, 112 * MM))
sf_top, sf_bot = fig.subfigures(2, 1, height_ratios=[1.0, 0.9], hspace=0.02)
axs = sf_top.subplots(1, 3, width_ratios=[1, 1, 1.1])
for ax, (a, b, lab, unit), L in zip(axs[:2], (("real_mean", "sim_mean", "Mean RR", "s"), ("real_sd", "sim_sd", "SD of RR", "s")),
                                    "ab"):
    xa, xb = f(a), f(b)
    lim = [min(xa.min(), xb.min()) * 0.92, max(xa.max(), xb.max()) * 1.04]
    ax.fill_between(lim, [l * 0.9 for l in lim], [l * 1.1 for l in lim], color="0.92", lw=0, gid="bg")
    ax.plot(lim, lim, color="k", lw=0.6)
    ax.scatter(xa, xb, s=10, color=BLUE, alpha=0.8, edgecolor="white", lw=0.3, zorder=3)
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_aspect("equal")
    ax.set_xlabel(f"Recorded patient ({unit})")
    ax.set_ylabel(f"Fitted twin ({unit})")
    r_ = np.corrcoef(xa, xb)[0, 1]
    mape = 100 * np.median(np.abs(xb - xa) / xa)
    ax.text(0.04, 0.96, f"r = {r_:.3f}\nmedian error {mape:.1f}%", transform=ax.transAxes, va="top", fontsize=6.2)
    ax.text(0.96, 0.04, "±10% band", transform=ax.transAxes, ha="right", va="bottom", fontsize=6, color="0.4")
    title(ax, L, lab)
ax = axs[2]
ks = f("ks")
ax.hist(ks, bins=18, color=OK["sky"], edgecolor="white", lw=0.3)
ax.axvline(np.median(ks), color=RED, lw=0.9, ls=(0, (3, 1.5)))
yt = ax.get_ylim()[1]
ax.set_ylim(0, yt * 1.1)
ax.annotate(f"median {np.median(ks):.3f}", xy=(np.median(ks), yt * 0.75), xytext=(0.26, yt * 0.75), color=RED, fontsize=6.2,
            va="center", arrowprops=dict(arrowstyle="->", lw=0.6, color=RED))
ax.set_xlabel("Kolmogorov–Smirnov distance")
ax.set_ylabel(f"Patients (n = {len(prow)})")
title(ax, "c", "RR-distribution distance")
ygrid(ax)
axs = sf_bot.subplots(1, 2, width_ratios=[1.15, 1])
pdct = Sx["paced_detection"]
src, srcl = ["ptbxl", "mimic", "all"], ["PTB-XL", "MIMIC-IV-ECG", "Pooled"]
ax = axs[0]
for j, (m, ml, col) in enumerate((("logistic", "Logistic regression", OK["sky"]), ("gradient_boosting", "Gradient boosting", BLUE))):
    xs = np.arange(3) + (j - 0.5) * 0.36
    v = [pdct[m][s]["auroc"] for s in src]
    ax.bar(xs, v, 0.34, color=col, label=ml)
    for xi, vi in zip(xs, v):
        ax.text(xi, vi + 0.006, f"{vi:.3f}", ha="center", va="bottom", fontsize=6)
ax.set_xticks(range(3))
ax.set_xticklabels(srcl)
ax.set_ylim(0.5, 1.12)
ax.set_yticks(np.arange(0.5, 1.01, 0.1))
ax.set_ylabel("AUROC (held-out patients)")
ax.legend(loc="upper right", ncol=2, borderaxespad=0.2)
title(ax, "d", "Paced-ECG detection")
ygrid(ax)
ax = axs[1]
mc = Sx["mimic_full_table"]["mode_counts"]
order8 = sorted(mc, key=mc.get)
vals = np.array([mc[k] for k in order8]) / 1000
ax.barh(range(len(order8)), vals, 0.62, color="#3B7EA1")
for i, v in enumerate(vals):
    ax.text(v + vals.max() * 0.015, i, f"{v:.1f}k", va="center", fontsize=6)
ax.set_yticks(range(len(order8)))
ax.set_yticklabels(["Demand / other" if k == "demand/other" else k.capitalize() for k in order8])
ax.set_xlim(0, vals.max() * 1.16)
ax.set_xlabel(f"Paced ECGs in MIMIC-IV-ECG (thousands; n = {Sx['mimic_full_table']['paced_ecgs']:,})")
ax.tick_params(axis="y", length=0)
title(ax, "e", "Pacing-mode labels")
ygrid(ax, "x")
save(fig, "Figure_8")

# =====================================================================================================  Figure 10
rp = json.load(open(os.path.join(CI_, "risk_projection.json")))
grp = ["PRIMARY: SND + brady-tachy", "All indications", "SND", "Brady-tachy + AF", "AVB1", "Mobitz I", "Mobitz II", "CHB"]
glab = ["Primary (SND + brady-tachy)", "All indications", "SND", "Brady-tachy", "1st-degree AVB", "Mobitz I", "Mobitz II", "CHB"]
fig = plt.figure(figsize=(TW, 118 * MM))
sf_top, sf_bot = fig.subfigures(2, 1, height_ratios=[1.0, 0.9], hspace=0.02)
axs = sf_top.subplots(1, 2, sharey=True)
for ax, key, ttl, L in ((axs[0], "HF hosp. relative hazard (Sweeney)", "Heart-failure hospitalisation", "a"),
                        (axs[1], "AF relative hazard (Sweeney)", "Atrial fibrillation", "b")):
    ax.axvspan(0.15, 1, color=BLUE, alpha=0.05, lw=0, gid="bg")
    ax.axhspan(len(grp) - 1.5, len(grp) - 0.5, color="0.9", lw=0, zorder=0, gid="bg")
    for off, run, mk, col, lab in ((-0.16, "Twin-MPC (main run)", "o", BLUE, "Twin-MPC"),
                                   (0.16, "Final model (confirm4)", "s", OK["sky"], "Hybrid ensemble (confirmation)")):
        for i, g in enumerate(grp[::-1]):
            v = rp[run].get(g, {}).get(key)
            if v:
                ax.plot([v[1], v[2]], [i + off, i + off], color=col, lw=1.1, solid_capstyle="butt")
                ax.plot(v[0], i + off, mk, ms=3.4, color=col, mec="white", mew=0.4, label=lab if i == 0 else None)
    ax.axvline(1, color="k", lw=0.6)
    ax.set_xscale("log")
    ax.set_xlim(0.15, 2.7)
    ax.set_ylim(-1.1, len(grp) - 0.5)
    ax.set_xticks([0.25, 0.5, 1, 2])
    ax.set_xticklabels(["0.25", "0.5", "1", "2"])
    ax.xaxis.set_minor_formatter(plt.NullFormatter())
    ax.set_xlabel("Projected relative hazard vs MVP-style (log scale)")
    if L == "a":
        ax.text(0.95, -0.8, "← favours twin-MPC", ha="right", va="center", fontsize=6, color=BLUE)
    ax.tick_params(axis="y", length=0)
    title(ax, L, ttl)
    ygrid(ax, "x")
axs[0].set_yticks(range(len(grp)))
axs[0].set_yticklabels(glab[::-1])
axs[0].get_yticklabels()[-1].set_fontweight("bold")
axs[1].legend(loc="lower left", borderaxespad=0.3)
B = json.load(open(os.path.join(CI_, "battery_life.json")))
comps = [("Twin-MPC full (pulses only; not implantable)", "Twin-MPC, pulses only", BLUE),
         ("Micro MPC, optimised forecast", "Micro MPC, optimised firmware (forecast)", OK["sky"]),
         ("Micro MPC, measured board power", "Micro MPC, measured board power", OK["lightblue"])]
groups = ["All", "SND", "Brady-tachy+AF", "AVB1", "Mobitz I", "Mobitz II", "CHB"]
glab2 = ["All", "SND", "Brady-tachy", "1st-degree AVB", "Mobitz I", "Mobitz II", "CHB"]
ax = sf_bot.subplots()
w = 0.26
ax.axvspan(-0.5, 0.5, color="0.93", lw=0, zorder=0, gid="bg")
for j, (c, lab, col) in enumerate(comps):
    for i, g in enumerate(groups):
        r = next((r for r in B["rows"] if r["comparison"] == c and r["group"] == g), None)
        if r is None:
            continue
        x = i + (j - 1) * w
        ax.bar(x, r["delta_months"], w * 0.92, color=col, label=lab if i == 0 else None, zorder=2)
        lo, hi = 12 * r["sens_min_years"], 12 * r["sens_max_years"]
        ax.plot([x, x], [lo, hi], color="0.15", lw=0.6, zorder=3)
        ax.plot([x - 0.05, x + 0.05], [lo, lo], color="0.15", lw=0.6, zorder=3)
        ax.plot([x - 0.05, x + 0.05], [hi, hi], color="0.15", lw=0.6, zorder=3)
ax.axhline(0, color="k", lw=0.6, zorder=3)
ax.set_xticks(range(len(groups)))
ax.set_xticklabels(glab2)
ax.set_xlim(-0.5, len(groups) - 0.5)
ax.set_ylabel("Longevity vs MVP-style (months)")
yl = ax.get_ylim()
ax.set_ylim(yl[0], yl[1] + (yl[1] - yl[0]) * 0.22)
ax.text(len(groups) - 0.55, ax.get_ylim()[1] * 0.98, "> 0: longer battery life", ha="right", va="top", fontsize=6, color="0.3")
ax.legend(ncol=3, loc="upper left", borderaxespad=0.3)
ax.tick_params(axis="x", length=0)
title(ax, "c", "Modelled battery longevity (bars: base case; whiskers: range over 243 sensitivity scenarios)")
ygrid(ax)
save(fig, "Figure_10")

# =====================================================================================================  Figure A1
AW = 0.62 * TW
al = np.linspace(-2.5, 2.5, 300)
lam = stats.norm.pdf(al) / stats.norm.cdf(al)
fig, axs = plt.subplots(2, 1, figsize=(CW, 100 * MM))
ax = axs[0]
ax.axhline(0, color="k", lw=0.5)
ax.axhline(1, color="k", lw=0.5, ls=(0, (2, 2)))
ax.plot(al, -lam, color=RED, lw=1.2)
ax.plot(al, np.sqrt(1 - al * lam - lam ** 2), color=OK["purple"], lw=1.2)
ax.text(-1.0, -1.85, r"mean bias $(\hat{c}-c)/\sigma$", color=RED, fontsize=6.2, ha="left")
ax.text(0.6, 0.55, r"spread $\hat{\sigma}/\sigma$", color=OK["purple"], fontsize=6.2, ha="left")
ax.set_xlabel(r"Window position $\alpha = (W-c)/\sigma$")
ax.set_ylabel("Naive estimate relative to truth")
ax.set_xlim(-2.5, 2.5)
title(ax, "a", "Asymptotic bias")
ygrid(ax)
rng = np.random.default_rng(20261202)
c0, s0, q0 = 0.200, 0.030, 0.8
res = []
for a in (-1.0, -0.5, 0.0, 0.5, 1.0, 1.5):
    W = c0 + a * s0
    est_n, est_c = [], []
    for _ in range(40):
        n = 2000
        cond = rng.random(n) < q0
        ct = rng.normal(c0, s0, n)
        obs = cond & (ct < W)
        yv = ct[obs]
        est_n.append(yv.mean())
        k_cens = n - obs.sum()

        def nll(p):
            qq = 1 / (1 + np.exp(-p[0]))
            c, s = p[1], np.exp(p[2])
            return -(obs.sum() * np.log(qq) + stats.norm.logpdf(yv, c, s).sum()
                     + k_cens * np.log((1 - qq) + qq * stats.norm.sf((W - c) / s)))
        est_c.append(optimize.minimize(nll, [1.0, yv.mean(), np.log(yv.std())], method="Nelder-Mead",
                                       options=dict(xatol=1e-7, fatol=1e-7, maxiter=4000)).x[1])
    res.append((a, np.mean(est_n), np.std(est_n), np.mean(est_c), np.std(est_c)))
res = np.array(res)
ax = axs[1]
ax.axhline(c0 * 1e3, color="k", lw=0.6)
m_ = (al > -1.1) & (al < 1.6)
ax.plot(al[m_], 1e3 * (c0 - s0 * lam[m_]), color=RED, lw=0.7, ls=(0, (3, 1.5)))
ax.errorbar(res[:, 0] - 0.04, res[:, 1] * 1e3, yerr=res[:, 2] * 1e3, fmt="s", ms=3, color=RED, capsize=1.5, lw=0.8, mec="white",
            mew=0.3)
ax.errorbar(res[:, 0] + 0.04, res[:, 3] * 1e3, yerr=res[:, 4] * 1e3, fmt="o", ms=3, color=BLUE, capsize=1.5, lw=0.8, mec="white",
            mew=0.3)
ax.set_xlabel(r"Window position $\alpha$")
ax.set_ylabel("Mean conduction time (ms)")
ax.set_xlim(-1.3, 1.8)
ax.set_ylim(150, 212)
ax.legend([Line2D([], [], color="k", lw=0.6), Line2D([], [], color=BLUE, marker="o", ms=3, lw=0),
           Line2D([], [], color=RED, marker="s", ms=3, lw=0), Line2D([], [], color=RED, lw=0.7, ls=(0, (3, 1.5)))],
          ["Truth", "Censored likelihood", "Naive (drops paced)", "Prop. 1 prediction"], loc="lower right", fontsize=6,
          borderaxespad=0.2, handlelength=1.6)
title(ax, "b", "Monte Carlo check")
ygrid(ax)
save(fig, "Figure_A1")

# =====================================================================================================  Figure A2
cal = json.load(open(os.path.join(ROOT, "runs", "sim_calibration.json")))
tg = cal["targets"]
best = min(cal["results"], key=lambda r: r["loss"])
ck = ["SND_std", "SND_avh", "AVB_std", "AVB_avh"]
labs = ["SND\nfixed", "SND\nhyst.", "AVB\nfixed", "AVB\nhyst."]
fig, axs = plt.subplots(1, 2, figsize=(CW, 60 * MM), width_ratios=[1.45, 1])
ax = axs[0]
x = np.arange(4)
for dx, vals_, col, lab in ((-0.19, [tg[k] for k in ck], "0.62", "BRADYCARE (median)"),
                            (0.19, [best["median_vp"][k] for k in ck], BLUE, "Simulator (calibrated)")):
    ax.bar(x + dx, vals_, 0.36, color=col, label=lab)
    for xi, v in zip(x + dx, vals_):
        ax.text(xi, v + 1.5, f"{v:.0f}", ha="center", va="bottom", fontsize=6)
ax.set_xticks(x)
ax.set_xticklabels(labs)
ax.set_ylabel("Median V-pacing (%)")
ax.set_ylim(0, 112)
ax.set_yticks([0, 25, 50, 75, 100])
fig.legend(ncol=2, loc="outside upper center", fontsize=6)
ax.tick_params(axis="x", length=0)
title(ax, "a", "Best configuration")
ygrid(ax)
ax = axs[1]
ls = np.sort([r["loss"] for r in cal["results"]])
ax.plot(np.arange(1, len(ls) + 1), ls, "-", color="0.55", lw=0.8)
ax.plot(np.arange(1, len(ls) + 1), ls, "o", ms=1.8, color="0.55")
ax.plot(1, ls[0], "o", ms=4.5, color=BLUE, mec="white", mew=0.5, zorder=4)
ax.annotate("selected", xy=(1, ls[0]), xytext=(4, ls[0] + 0.05), fontsize=6, color=BLUE, va="center",
            arrowprops=dict(arrowstyle="-", lw=0.5, color=BLUE))
ax.set_xlabel("Configuration (sorted)")
ax.set_ylabel("Calibration loss")
title(ax, "b", "Grid loss")
ygrid(ax)
save(fig, "Figure_A2")

# =====================================================================================================  Figure A3
conds = [("rob_v2_base", "Nominal"), ("rob_v2_us10", "10% under-\nsensing"), ("rob_v2_us30", "30% under-\nsensing"),
         ("rob_v2_drift", "Conduction\ndrift")]
sel = [OURS, "MPC-MLP twin", "MPC-physics twin", "MPC-GRU twin", "MPC-PINN no-censoring", MVP]
Rr = {k: load(os.path.join(RUNS, k, "results.jsonl")) for k, _ in conds}
fig, ax = plt.subplots(figsize=(CW, 60 * MM))
w = 0.12
for j, c in enumerate(sel):
    pts = []
    for i, (k, _) in enumerate(conds):
        m, lo, hi = ci(list(by(Rr[k], c).values()))
        xx_ = i + (j - 2.5) * w
        pts.append((xx_, m))
        ax.plot([xx_, xx_], [lo, hi], color=CTRL_COLOR.get(c), lw=0.9)
        ax.plot(xx_, m, "D" if c == OURS else "o", ms=3.2 if c == OURS else 2.8, color=CTRL_COLOR.get(c), mec="white", mew=0.3,
                label=nm(c) if i == 0 else None)
    pts = np.array(pts)
    ax.plot(pts[:, 0], pts[:, 1], color=CTRL_COLOR.get(c), lw=0.45, alpha=0.6, zorder=1)
for i in range(len(conds) - 1):
    ax.axvline(i + 0.5, color="0.85", lw=0.4)
ax.set_xticks(range(len(conds)))
ax.set_xticklabels([l for _, l in conds])
ax.set_xlim(-0.5, len(conds) - 0.5)
ax.set_ylabel("Composite (mean, 95% CI)")
ax.tick_params(axis="x", length=0)
ax.legend(ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=6, borderaxespad=0.2)
ygrid(ax)
save(fig, "Figure_A3")

print("total overlaps:", sum(len(b) for *_, b in SUMMARY))
