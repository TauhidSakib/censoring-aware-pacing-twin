"""Charts A: main closed-loop results, censoring, learning, twins (data: runs/final_v2, runs/confirm4)."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from style import (CTRL_COLOR, IND, IND_ORDER, OK, ROOT, SHORT, W1, W15, W2, ccm, panel, plt, save, setup,
                   write_report, GAL)
from adjustText import adjust_text

setup()
RUNS = os.path.join(ROOT, "runs")
rows = [json.loads(l) for l in open(os.path.join(RUNS, "final_v2", "results.jsonl"))]
c4 = [json.loads(l) for l in open(os.path.join(RUNS, "confirm4", "results.jsonl"))]
MVP = "MVP (AVD 350 ms)"
OURS = "MPC-PINN (ours)"
G = np.random.default_rng(0)


def by(rows_, c, m="score"):
    return {(r["pid"], r["seed"]): r[m] for r in rows_ if r["ctrl"] == c and r[m] == r[m]}


def ci(v, n=2000):
    v = np.asarray(v, float)
    b = [v[G.integers(0, len(v), len(v))].mean() for _ in range(n)]
    return v.mean(), np.percentile(b, 2.5), np.percentile(b, 97.5)


def paired(rows_, a, b, m="score"):
    A, B = by(rows_, a, m), by(rows_, b, m)
    k = sorted(set(A) & set(B))
    return np.array([A[i] - B[i] for i in k]), k


ctrls = sorted({r["ctrl"] for r in rows}, key=lambda c: np.mean(list(by(rows, c).values())))
FAM = lambda c: "ours" if "ours" in c else ("clin" if c in ("VVI", "DDD", "DDD (AVD 180 ms)", "DDDR", "DDDR+AVsearch",
                                                              MVP, "MVP (AVD 400 ms)", "PID") else "model")
FAMC = dict(ours=OK["blue"], clin=OK["red"], model=OK["grey"])

# ---- C01 composite of all 21 controllers
fig, ax = plt.subplots(figsize=(W15, 95 / 25.4))
for i, c in enumerate(ctrls[::-1]):
    m, lo, hi = ci(list(by(rows, c).values()))
    col = OK["black"] if c == "Oracle MPC" else FAMC[FAM(c)]
    ax.errorbar(m, i, xerr=[[m - lo], [hi - m]], fmt="o", ms=3.2, color=col, capsize=1.5, lw=0.8)
ax.set_yticks(range(len(ctrls)))
ax.set_yticklabels([SHORT.get(c, c) for c in ctrls[::-1]])
ax.set_xlabel("Composite score (mean, 95% bootstrap CI; lower is better)")
for lab, col in (("Twin-MPC (ours)", OK["blue"]), ("Model-based MPC", OK["grey"]), ("Clinical algorithm", OK["red"]),
                 ("Oracle (true patient)", OK["black"])):
    ax.plot([], [], "o", color=col, ms=3.2, label=lab)
ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.09), ncol=4)
ax.axvline(np.mean(list(by(rows, MVP).values())), color=OK["red"], lw=0.5, ls=":")
save(fig, "C01_composite_all_controllers", "Composite score of all 21 pacing controllers on 600 confirmatory "
     "virtual patient-days (seeds 19-23); dotted line = MVP-style mean.", source="runs/final_v2")

# ---- C02 forest: paired difference vs MVP
sel = ["Oracle MPC", OURS, "MPC-PINN (ours) w/o ensemble", "MPC-PINN v1", "MPC-physics twin", "MPC-MLP twin",
       "MPC-GRU twin", "MPC-population", "Micro MPC-PINN (ours)", "Micro MPC-MLP", "Micro MPC-physics",
       "MPC-PINN no-censoring", "DDDR+AVsearch", "MVP (AVD 400 ms)"]
fig, ax = plt.subplots(figsize=(W1, 75 / 25.4))
for i, c in enumerate(sel[::-1]):
    d, _ = paired(rows, c, MVP)
    m, lo, hi = ci(d)
    ax.errorbar(m, i, xerr=[[m - lo], [hi - m]], fmt="s", ms=2.8, color=CTRL_COLOR.get(c, OK["grey"]), capsize=1.5, lw=0.8)
ax.axvline(0, color="k", lw=0.6)
ax.set_yticks(range(len(sel)))
ax.set_yticklabels([SHORT.get(c, c) for c in sel[::-1]])
ax.set_xlabel("Paired composite difference vs MVP-style\n(< 0 favours the controller)")
save(fig, "C02_forest_vs_MVP", "Paired composite differences versus the MVP-style algorithm (600 patient-days, "
     "bootstrap 95% CI).", source="runs/final_v2")

# ---- C03 Pareto: deficit vs ventricular pacing (a: all, b: zoom of the model-based cluster, numbered markers)
pts = []
for c in ctrls:
    rr = [r for r in rows if r["ctrl"] == c]
    pts.append((c, np.mean([r["vpace_pct"] for r in rr]), np.mean([r["deficit"] for r in rr])))
col_of = lambda c: OK["black"] if c == "Oracle MPC" else FAMC[FAM(c)]
fig, axs = plt.subplots(1, 2, figsize=(W2, 72 / 25.4), width_ratios=[1, 1.25])
X0, X1, Y0, Y1 = 44, 59, 0.035, 0.108
ax = axs[0]
texts = []
for c, x, y in pts:
    ax.scatter(x, y, s=22, color=col_of(c), edgecolor="white", lw=0.4, zorder=3)
    if not (X0 <= x <= X1 and Y0 <= y <= Y1):
        texts.append(ax.text(x, y, SHORT.get(c, c), fontsize=5.5))
ax.add_patch(plt.Rectangle((X0, Y0), X1 - X0, Y1 - Y0, fill=False, ls="--", lw=0.6, ec="0.4"))
ax.text(X0 + 0.5, Y1 + 0.004, "zoom (b)", fontsize=5.5, color="0.35")
ax.set_xlabel("Ventricular pacing (% of beats)")
ax.set_ylabel("Blood-flow deficit (fraction of need)")
ax.set_xlim(40, 100)
adjust_text(texts, ax=ax, expand=(1.2, 1.5), arrowprops=dict(arrowstyle="-", lw=0.3, color="0.5"))
panel(ax, "a")
ax = axs[1]
nums = []
inz = sorted([p for p in pts if X0 <= p[1] <= X1 and Y0 <= p[2] <= Y1], key=lambda p: p[2])
for k, (c, x, y) in enumerate(inz, 1):
    ax.scatter(x, y, s=18, color=col_of(c), edgecolor="white", lw=0.4, zorder=3)
    nums.append(ax.text(x, y, str(k), fontsize=6, fontweight="bold", color=col_of(c)))
    ax.plot([], [], "o", ms=4, color=col_of(c), label=f"{k}  {SHORT.get(c, c)}")
ax.set_xlim(X0, X1)
ax.set_ylim(Y0, Y1)
ax.set_xlabel("Ventricular pacing (% of beats)")
ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), handlelength=0.8, labelspacing=0.5)
adjust_text(nums, ax=ax, x=[p[1] for p in inz], y=[p[2] for p in inz], expand=(1.8, 2.2), force_text=(0.6, 0.8),
            arrowprops=dict(arrowstyle="-", lw=0.3, color="0.5"))
panel(ax, "b")
for lab, cc in (("Twin-MPC (ours)", OK["blue"]), ("Model-based MPC", OK["grey"]), ("Clinical", OK["red"]), ("Oracle", OK["black"])):
    axs[0].plot([], [], "o", color=cc, ms=3.5, label=lab)
axs[0].legend(loc="upper right")
save(fig, "C03_pareto_deficit_vs_vpacing", "Trade-off between blood-flow deficit and ventricular pacing (lower-left is "
     "better): (a) all 21 controllers, (b) zoom of the twin-based cluster.", source="runs/final_v2")

# ---- C04 ventricular pacing per indication
sel4 = ["DDDR+AVsearch", MVP, OURS, "Micro MPC-PINN (ours)", "Oracle MPC"]
fig, ax = plt.subplots(figsize=(W2, 60 / 25.4))
w = 0.16
for j, c in enumerate(sel4):
    m = [np.mean([r["vpace_pct"] for r in rows if r["ctrl"] == c and r["disease"] == d]) for d in IND_ORDER]
    ax.bar(np.arange(6) + (j - 2) * w, m, w, color=CTRL_COLOR.get(c), label=SHORT.get(c, c), edgecolor="white", lw=0.3)
ax.set_xticks(range(6))
ax.set_xticklabels([IND[d] for d in IND_ORDER])
ax.set_ylabel("Ventricular pacing (%)")
ax.set_ylim(0, 112)
ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.13))
save(fig, "C04_vpacing_by_indication", "Ventricular pacing by indication for clinical and twin-based controllers.",
     source="runs/final_v2")

# ---- C05 heatmap composite controller x indication
sel5 = [c for c in ctrls if c not in ("VVI", "DDD", "DDD (AVD 180 ms)", "PID", "DDDR")]
M = np.array([[np.mean([r["score"] for r in rows if r["ctrl"] == c and r["disease"] == d]) for d in IND_ORDER] for c in sel5])
fig, ax = plt.subplots(figsize=(W15, 95 / 25.4))
im = ax.imshow(M, cmap=ccm.batlow, aspect="auto")
ax.set_xticks(range(6))
ax.set_xticklabels([IND[d] for d in IND_ORDER])
ax.set_yticks(range(len(sel5)))
ax.set_yticklabels([SHORT.get(c, c) for c in sel5])
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=5,
                color="white" if M[i, j] < np.percentile(M, 60) else "black")
cb = fig.colorbar(im, ax=ax, shrink=0.8)
cb.set_label("Composite (lower is better)")
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
save(fig, "C05_heatmap_controller_by_indication", "Mean composite score per controller and indication "
     "(Crameri batlow colour map).", source="runs/final_v2")

# ---- C06 censoring ablation
fig, axs = plt.subplots(1, 2, figsize=(W15, 55 / 25.4))
d, _ = paired(rows, "MPC-PINN no-censoring", OURS)
axs[0].hist(d, bins=40, color=OK["grey"], edgecolor="white", lw=0.3)
axs[0].axvline(0, color="k", lw=0.6)
axs[0].axvline(d.mean(), color=OK["red"], lw=0.9, ls="--")
axs[0].set_xlabel("Composite: censoring ignored minus\ncensoring-aware (per patient-day)")
axs[0].set_ylabel("Patient-days")
axs[0].text(0.97, 0.95, f"mean +{d.mean():.2f}\n{100 * (d > 0).mean():.0f}% worse", transform=axs[0].transAxes,
            ha="right", va="top", fontsize=6)
panel(axs[0], "a")
for k, (c, lab) in enumerate(((OURS, "Censoring-aware"), ("MPC-PINN no-censoring", "Censoring ignored"))):
    v = [r["brier"] for r in rows if r["ctrl"] == c and r["brier"] == r["brier"]]
    m, lo, hi = ci(v)
    axs[1].bar(k, m, 0.6, color=[OK["blue"], OK["grey"]][k], yerr=[[m - lo], [hi - m]], capsize=2, error_kw=dict(lw=0.7))
axs[1].set_xticks([0, 1])
axs[1].set_xticklabels(["Censoring-\naware", "Censoring\nignored"])
axs[1].set_ylabel("One-step Brier score")
panel(axs[1], "b")
save(fig, "C06_censoring_ablation", "Effect of ignoring censored (paced) beats: (a) paired composite difference, "
     "(b) one-step prediction error.", source="runs/final_v2")

# ---- C07 learning curves (Brier vs beats)
fig, ax = plt.subplots(figsize=(W1, 55 / 25.4))
for c in [OURS, "MPC-physics twin", "MPC-MLP twin", "MPC-GRU twin", "MPC-PINN no-censoring"]:
    curves = [r["brier_curve"] for r in rows if r["ctrl"] == c and r.get("brier_curve")]
    L = min(len(x) for x in curves)
    A = np.array([x[:L] for x in curves])
    x = (np.arange(L) + 0.5) * 100
    m = A.mean(0)
    se = A.std(0) / np.sqrt(len(A)) * 1.96
    ax.plot(x, m, color=CTRL_COLOR.get(c), label=SHORT.get(c, c))
    ax.fill_between(x, m - se, m + se, color=CTRL_COLOR.get(c), alpha=0.18, lw=0)
ax.set_xlabel("Beats since implantation")
ax.set_ylabel("One-step Brier score")
ax.set_yscale("log")
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=5.5)
save(fig, "C07_learning_curves", "Online learning: one-step conduction-prediction error after implantation "
     "(mean, 95% CI over 600 patient-days).", source="runs/final_v2 (brier_curve)")

# ---- C08 early adaptation (first 5 min) and whole day, separate panels
fig, axs = plt.subplots(1, 2, figsize=(W15, 55 / 25.4))
sel8 = [OURS, "MPC-physics twin", "MPC-MLP twin", "MPC-GRU twin", "MPC-PINN v1"]
lab8 = ["Hybrid\n(ours)", "Physics", "MLP", "GRU", "Hybrid\nv1"]
for ax, (m_, ttl, L) in zip(axs, (("early_score", "First 5 min after implantation", "a"), ("score", "Whole day", "b"))):
    for i, c in enumerate(sel8):
        mm, lo, hi = ci([r[m_] for r in rows if r["ctrl"] == c])
        ax.errorbar(i, mm, yerr=[[mm - lo], [hi - mm]], fmt="o", ms=3.5, color=CTRL_COLOR.get(c), capsize=2, lw=0.9)
    ax.set_xticks(range(len(sel8)))
    ax.set_xticklabels(lab8)
    ax.set_xlim(-0.5, len(sel8) - 0.5)
    ax.set_ylabel("Composite score (95% CI)")
    ax.set_title(f"({L}) {ttl}", loc="left", fontweight="bold")
save(fig, "C08_early_adaptation", "Composite score by twin (a) in the first five minutes after implantation and "
     "(b) over the whole day (mean, 95% bootstrap CI).", source="runs/final_v2")

# ---- C09 unseen-regime extrapolation
ex = json.load(open(os.path.join(RUNS, "final_v2", "extrap.json")))
fig, axs = plt.subplots(1, 2, figsize=(W15, 58 / 25.4))
err = np.array([e["pinn"]["q_mae_unseen"] for e in ex])
e0 = ex[int(np.argsort(err)[len(err) // 2])]
cv = e0["curves"]
R = np.array(cv["R"])
axs[0].axvspan(R.min(), e0["r_lo"], color="0.92", lw=0, gid="bg")
axs[0].text(R.min() + 0.012, 0.62, "never observed", rotation=90, ha="left", va="center", fontsize=5.5, color="0.35")
axs[0].plot(R, cv["true_q"], color="k", lw=1.4, label="True patient")
for k, c in (("pinn", OURS), ("physics", "MPC-physics twin"), ("mlp", "MPC-MLP twin")):
    axs[0].plot(R, cv[k], color=CTRL_COLOR[c], label={"pinn": "Hybrid (ours)", "physics": "Physics twin", "mlp": "MLP twin"}[k])
axs[0].set_xlabel("Recovery time R (s)")
axs[0].set_ylabel("Conduction probability q")
axs[0].legend(loc="lower right", fontsize=5.5)
panel(axs[0], "a")
data = [[e[k]["c_mae_unseen_ms"] for e in ex if e[k]["c_mae_unseen_ms"] == e[k]["c_mae_unseen_ms"]] for k in ("pinn", "physics", "mlp")]
vp = axs[1].violinplot(data, showmedians=True, widths=0.7)
for b, c in zip(vp["bodies"], (OURS, "MPC-physics twin", "MPC-MLP twin")):
    b.set_facecolor(CTRL_COLOR[c])
    b.set_alpha(0.6)
for k in ("cbars", "cmins", "cmaxes", "cmedians"):
    vp[k].set_color("k")
    vp[k].set_linewidth(0.6)
axs[1].set_xticks([1, 2, 3])
axs[1].set_xticklabels(["Hybrid\n(ours)", "Physics", "MLP"])
axs[1].set_yscale("log")
axs[1].set_ylabel("Conduction-time error,\nunseen regime (ms)")
panel(axs[1], "b")
save(fig, "C09_unseen_regime_extrapolation", "Extrapolation to a fast-pacing regime never observed: (a) median "
     "patient, (b) conduction-time error over patients.", source="runs/final_v2/extrap.json")

# ---- C10 critical-difference diagram (confirm4)
names = sorted({r["ctrl"] for r in c4} - {"Oracle MPC"})
keys = sorted(set.intersection(*[set(by(c4, c)) for c in names]))
S = np.array([[by(c4, c)[k] for c in names] for k in keys])
from scipy.stats import rankdata
rk = np.array([rankdata(s) for s in S]).mean(0)
N, K = S.shape
q = 3.102  # Nemenyi q_0.05 for k=9
CD = q * np.sqrt(K * (K + 1) / (6 * N))
order = np.argsort(rk)
fig, ax = plt.subplots(figsize=(W2, 52 / 25.4))
lo_, hi_ = 3, 9
ax.set_xlim(lo_ - 0.2, hi_ + 0.2)
ax.set_ylim(0, 1)
ax.axis("off")
ax.plot([lo_, hi_], [0.82, 0.82], color="k", lw=0.8)
for t in range(lo_, hi_ + 1):
    ax.plot([t, t], [0.82, 0.85], color="k", lw=0.8)
    ax.text(t, 0.88, str(t), ha="center", fontsize=6.5)
ax.text(hi_, 0.97, "Average rank (lower is better)", ha="right", fontsize=6.5)
ax.plot([lo_, lo_ + CD], [0.97, 0.97], color=OK["red"], lw=1.5)
ax.text(lo_ + CD + 0.08, 0.97, f"CD = {CD:.2f}", va="center", fontsize=6, color=OK["red"])
half = (K + 1) // 2
for j, i in enumerate(order):
    left = j < half
    y = 0.62 - (j if left else K - 1 - j) * 0.105
    xr = rk[i]
    xt = lo_ - 0.1 if left else hi_ + 0.1
    ax.plot([xr, xr, xt], [0.82, y, y], color=CTRL_COLOR.get(names[i], "0.3"), lw=0.7)
    ax.text(xt + (-0.05 if left else 0.05), y, f"{SHORT.get(names[i], names[i])} ({xr:.2f})", ha="right" if left else "left",
            va="center", fontsize=6)
# clique bars: groups not significantly different
sr = np.sort(rk)
cl = [(a, b) for a in range(K) for b in range(a + 1, K) if sr[b] - sr[a] <= CD]
cl = [c for c in cl if not any(c != d and d[0] <= c[0] and d[1] >= c[1] for d in cl)]
for k, (a, b) in enumerate(cl):
    yy = 0.77 - k * 0.025
    ax.plot([sr[a] - 0.03, sr[b] + 0.03], [yy, yy], color="k", lw=2.0, solid_capstyle="butt")
ax.set_xlim(lo_ - 2.6, hi_ + 2.6)
ax.set_ylim(0.15, 1.03)
save(fig, "C10_critical_difference_confirm4", "Critical-difference diagram (Friedman + Nemenyi, alpha = 0.05) of nine "
     "controllers in the deterministic final-model confirmation (600 patient-days).", source="runs/confirm4")

write_report(os.path.join(GAL, "overlap_report.json"))
