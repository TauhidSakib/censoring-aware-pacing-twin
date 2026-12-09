"""Charts B: confirmation, robustness, determinism, clinical translation, beat-level traces."""
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from style import (CTRL_COLOR, GAL, IND, IND_ORDER, OK, ROOT, SHORT, W1, W15, W2, ccm, panel, plt, save, setup,
                   write_report)

setup()
RUNS = os.path.join(ROOT, "runs")
CI_ = os.path.join(ROOT, "clinical_impact", "out")
G = np.random.default_rng(1)
load = lambda p: [json.loads(l) for l in open(p)]
c4 = load(os.path.join(RUNS, "confirm4", "results.jsonl"))
FINAL = "PINN+MLP average"
MVP = "MVP (AVD 350 ms)"
OURS = "MPC-PINN (ours)"


def by(rows, c, m="score"):
    return {(r["pid"], r["seed"]): r[m] for r in rows if r["ctrl"] == c and r[m] == r[m]}


def ci(v, n=2000):
    v = np.asarray(v, float)
    b = [v[G.integers(0, len(v), len(v))].mean() for _ in range(n)]
    return v.mean(), np.percentile(b, 2.5), np.percentile(b, 97.5)


def pdiff(rows, a, b, m="score", flt=None):
    A, B = by([r for r in rows if flt is None or flt(r)], a, m), by([r for r in rows if flt is None or flt(r)], b, m)
    k = sorted(set(A) & set(B))
    return np.array([A[i] - B[i] for i in k])


def nm(c):
    return SHORT.get(c, c)


# ---- C11 confirm4: final model minus each competitor
comp = [c for c in ["PINN wide-A + MLP average", "MPC-MLP twin", "MPC-physics twin", "PINN wide-A", "MPC-PINN v1",
                    "MPC-GRU twin", "PINN wide-B"]]
fig, ax = plt.subplots(figsize=(W1, 58 / 25.4))
for i, c in enumerate(comp[::-1]):
    m, lo, hi = ci(pdiff(c4, FINAL, c))
    ax.errorbar(m, i, xerr=[[m - lo], [hi - m]], fmt="o", ms=3.2, color=OK["blue"] if hi < 0 else OK["grey"], capsize=1.5, lw=0.8)
ax.axvline(0, color="k", lw=0.6)
ax.set_yticks(range(len(comp)))
ax.set_yticklabels([nm(c) for c in comp[::-1]])
ax.set_xlabel("Hybrid ensemble minus competitor\n(composite; < 0 favours the ensemble)")
save(fig, "C11_confirmation_paired_differences", "Pre-registered confirmation: paired composite differences of the "
     "hybrid ensemble versus each twin (600 patient-days, 95% bootstrap CI; blue = CI excludes zero).", source="runs/confirm4")

# ---- C12 Bayesian ROPE probabilities
st = json.load(open(os.path.join(ROOT, "paper_assets", "advanced", "stats.json")))
A2 = st["A2"]
names = list(A2)
fig, ax = plt.subplots(figsize=(W15, 55 / 25.4))
left = np.zeros(len(names))
for key, lab, col in (("p_better", "Ensemble better", OK["blue"]), ("p_rope", "Practically equivalent (ROPE)", "0.82"),
                      ("p_worse", "Ensemble worse", OK["red"])):
    v = np.array([A2[n][key] for n in names])
    ax.barh(range(len(names)), v, left=left, color=col, label=lab, edgecolor="white", lw=0.3, height=0.65)
    left += v
ax.set_yticks(range(len(names)))
ax.set_yticklabels([nm(n) for n in names])
ax.invert_yaxis()
ax.set_xlim(0, 1)
ax.set_xlabel("Posterior probability (Bayesian signed-rank test vs hybrid ensemble)")
ax.legend(ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
save(fig, "C12_bayesian_rope", "Bayesian signed-rank comparison of the hybrid ensemble with each competitor: posterior "
     "probability of better, practically equivalent and worse.", source="paper_assets/advanced/stats.json (A2)")

# ---- C13 subgroup forest vs MLP twin (confirm4)
fig, ax = plt.subplots(figsize=(W1, 55 / 25.4))
groups = [("All", None)] + [(IND[d], d) for d in IND_ORDER]
for i, (lab, d) in enumerate(groups[::-1]):
    x = pdiff(c4, FINAL, "MPC-MLP twin", flt=(lambda r, d=d: d is None or r["disease"] == d))
    m, lo, hi = ci(x)
    ax.errorbar(m, i, xerr=[[m - lo], [hi - m]], fmt="D" if d is None else "s", ms=3.4 if d is None else 2.8,
                color="k" if d is None else OK["blue"], capsize=1.5, lw=0.8)
    ax.text(1.02, i, f"n={len(x)}", transform=ax.get_yaxis_transform(), va="center", fontsize=5.5)
ax.axvline(0, color="k", lw=0.6)
ax.set_yticks(range(len(groups)))
ax.set_yticklabels([g[0] for g in groups[::-1]])
ax.set_xlabel("Hybrid ensemble minus MLP twin (composite)")
save(fig, "C13_subgroup_forest_vs_MLP", "Subgroup analysis by indication: hybrid ensemble minus MLP twin "
     "(confirmation run, 95% bootstrap CI).", source="runs/confirm4")

# ---- C14 robustness across 4 conditions
conds = [("rob_v2_base", "Nominal"), ("rob_v2_us10", "10% under-\nsensing"), ("rob_v2_us30", "30% under-\nsensing"),
         ("rob_v2_drift", "Conduction\ndrift")]
sel = [OURS, "MPC-MLP twin", "MPC-physics twin", "MPC-GRU twin", "MPC-PINN no-censoring", MVP]
R = {k: load(os.path.join(RUNS, k, "results.jsonl")) for k, _ in conds}
fig, ax = plt.subplots(figsize=(W15, 58 / 25.4))
w = 0.13
for j, c in enumerate(sel):
    for i, (k, _) in enumerate(conds):
        m, lo, hi = ci(list(by(R[k], c).values()))
        ax.errorbar(i + (j - 2.5) * w, m, yerr=[[m - lo], [hi - m]], fmt="o", ms=2.8, color=CTRL_COLOR.get(c), capsize=1.2,
                    lw=0.7, label=nm(c) if i == 0 else None)
ax.set_xticks(range(len(conds)))
ax.set_xticklabels([l for _, l in conds])
ax.set_ylabel("Composite score (95% CI)")
ax.legend(ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
save(fig, "C14_robustness_conditions", "Robustness of each controller to sensing failures and conduction drift.",
     source="runs/rob_v2_{base,us10,us30,drift}")

# ---- C15 real-anchored cohort
ra = load(os.path.join(RUNS, "realanchored", "results.jsonl"))
cs = sorted({r["ctrl"] for r in ra}, key=lambda c: np.mean(list(by(ra, c).values())))
fig, axs = plt.subplots(1, 2, figsize=(W15, 58 / 25.4), width_ratios=[1.3, 1])
for i, c in enumerate(cs[::-1]):
    m, lo, hi = ci(list(by(ra, c).values()))
    axs[0].errorbar(m, i, xerr=[[m - lo], [hi - m]], fmt="o", ms=3, color=CTRL_COLOR.get(c, OK["grey"]), capsize=1.5, lw=0.8)
axs[0].set_yticks(range(len(cs)))
axs[0].set_yticklabels([nm(c) for c in cs[::-1]])
axs[0].set_xlabel("Composite score (95% CI)")
panel(axs[0], "a")
for k, c in enumerate([OURS, "MPC-physics twin", "MPC-MLP twin", MVP]):
    v = [r["vpace_pct"] for r in ra if r["ctrl"] == c]
    m, lo, hi = ci(v)
    axs[1].bar(k, m, 0.65, color=CTRL_COLOR.get(c), yerr=[[m - lo], [hi - m]], capsize=2, error_kw=dict(lw=0.7))
axs[1].set_xticks(range(4))
axs[1].set_xticklabels(["Twin-MPC\n(ours)", "Physics\ntwin", "MLP\ntwin", "MVP-\nstyle"])
axs[1].set_ylabel("Ventricular pacing (%)")
panel(axs[1], "b")
save(fig, "C15_real_anchored_cohort", "Cohort anchored to real AF recordings (PaceBench Part 5): (a) composite score, "
     "(b) ventricular pacing.", source="runs/realanchored")

# ---- C16 determinism: original non-deterministic vs deterministic re-run
fig, axs = plt.subplots(1, 2, figsize=(W15, 62 / 25.4))
for ax, run, L in ((axs[0], "final_v2", "a"), (axs[1], "confirm4", "b")):
    new = {(r["ctrl"], r["pid"], r["seed"]): r["score"] for r in load(os.path.join(RUNS, run, "results.jsonl"))}
    old = {(r["ctrl"], r["pid"], r["seed"]): r["score"] for r in load(os.path.join(RUNS, run + "_orig_nondet", "results.jsonl"))}
    k = sorted(set(new) & set(old))
    x = np.array([old[i] for i in k])
    y = np.array([new[i] for i in k])
    same = np.isclose(x, y, rtol=0, atol=1e-9)
    ax.scatter(x[same], y[same], s=2, color=OK["grey"], alpha=0.5, lw=0, label=f"identical ({same.sum()})")
    ax.scatter(x[~same], y[~same], s=3, color=OK["red"], alpha=0.7, lw=0, label=f"changed ({(~same).sum()})")
    lim = [min(x.min(), y.min()), max(x.max(), y.max())]
    ax.plot(lim, lim, color="k", lw=0.5)
    ax.set_xlabel("Composite, first execution")
    ax.set_ylabel("Composite, deterministic re-run")
    ax.legend(loc="upper left", markerscale=3)
    ax.set_title(f"({L}) {run}", loc="left", fontweight="bold")
save(fig, "C16_determinism_rerun", "Per-patient composite in the original (non-deterministic) execution versus the "
     "fixed-seed re-run; changes are confined to the MLP- and GRU-based twins that used the shared pre-training cache.",
     source="runs/{final_v2,confirm4}{,_orig_nondet}")

# ---- C17 projected relative hazard by indication
rp = json.load(open(os.path.join(CI_, "risk_projection.json")))
grp = ["PRIMARY: SND + brady-tachy", "All indications", "SND", "Brady-tachy + AF", "AVB1", "Mobitz I", "Mobitz II", "CHB"]
glab = ["Primary (SND + brady-tachy)", "All indications", "SND", "Brady-tachy", "1st-deg. AVB", "Mobitz I", "Mobitz II", "CHB"]
fig, axs = plt.subplots(1, 2, figsize=(W2, 62 / 25.4), sharey=True)
for ax, key, ttl, L in ((axs[0], "HF hosp. relative hazard (Sweeney)", "Heart-failure hospitalisation", "a"),
                        (axs[1], "AF relative hazard (Sweeney)", "Atrial fibrillation", "b")):
    for off, run, mk, col in ((-0.15, "Twin-MPC (main run)", "o", OK["blue"]), (0.15, "Final model (confirm4)", "s", OK["sky"])):
        for i, g in enumerate(grp[::-1]):
            v = rp[run].get(g, {}).get(key)
            if v:
                ax.errorbar(v[0], i + off, xerr=[[v[0] - v[1]], [v[2] - v[0]]], fmt=mk, ms=3, color=col, capsize=1.3, lw=0.8,
                            label=run.replace(" (main run)", "").replace("Final model (confirm4)", "Hybrid ensemble") if i == 0 else None)
    ax.axvline(1, color="k", lw=0.6)
    ax.axhspan(len(grp) - 1.5, len(grp) - 0.5, color="0.93", lw=0, zorder=0, gid="bg")
    ax.set_xscale("log")
    ax.set_xticks([0.25, 0.5, 1, 2])
    ax.set_xticklabels(["0.25", "0.5", "1", "2"])
    ax.xaxis.set_minor_formatter(plt.NullFormatter())
    ax.set_xlabel(f"Projected relative hazard vs MVP-style\n(< 1 favours twin-MPC)")
    ax.set_title(f"({L}) {ttl}", loc="left", fontweight="bold")
axs[0].set_yticks(range(len(grp)))
axs[0].set_yticklabels(glab[::-1])
axs[1].legend(loc="lower right")
save(fig, "C17_projected_hazard_by_indication", "Projected relative hazard of (a) heart-failure hospitalisation and (b) "
     "AF, from simulated ventricular pacing and published dose-response (Sweeney 2003); 95% CI.",
     source="clinical_impact/out/risk_projection.json")

# ---- C18 safety small multiples
sc = json.load(open(os.path.join(CI_, "safety_check.json")))["final_v2"]["table"]["All indications"]
ctr = [c for c in [OURS, "Micro MPC-PINN (ours)", MVP, "MVP (AVD 400 ms)", "DDDR+AVsearch", "DDD"] if c in sc]
mets = [("pct_av_sync", "AV synchrony (% beats)"), ("min_rate_10s", "Lowest 10-s rate (bpm)"),
        ("pct_time_lowrate_lt50", "Time with rate\nsetting < 50 bpm (%)"), ("rate_jumps_gt10_pm", "Rate jumps\n> 10 bpm per min"),
        ("pct_beats_avi_gt300", "Beats with AV\ninterval > 300 ms (%)"), ("pct_10s_co_lt80", "10-s windows with\noutput < 80% (%)")]
fig, axs = plt.subplots(2, 3, figsize=(W2, 85 / 25.4), sharey=True)
for ax, (k, lab), L in zip(axs.flat, mets, "abcdef"):
    for i, c in enumerate(ctr[::-1]):
        v = sc[c].get(k)
        if v is not None:
            ax.plot([0, v], [i, i], color="0.85", lw=0.8, zorder=1)
            ax.scatter(v, i, s=14, color=CTRL_COLOR.get(c, OK["grey"]), zorder=3)
    ax.set_xlabel(lab)
    ax.set_xlim(left=0)
    ax.set_title(f"({L})", loc="left", fontweight="bold")
for ax in axs[:, 0]:
    ax.set_yticks(range(len(ctr)))
    ax.set_yticklabels([nm(c) for c in ctr[::-1]])
save(fig, "C18_safety_metrics", "Pre-specified safety metrics over 600 patient-days for twin-based and clinical "
     "controllers. No pauses > 2 s occurred with any controller.", source="clinical_impact/out/safety_check.json")

# ---- C19 marker channel strip (same patient-day, ours vs MVP)
BE = os.path.join(CI_, "beats", "final_v2")
cands = sorted(os.path.basename(f) for f in glob.glob(os.path.join(BE, "MPC-PINN_(ours)", "SND*.npz")))
fn = cands[0]
_mv = np.load(os.path.join(BE, "MVP_(AVD_350_ms)", fn))
_c = np.array([((_mv["t"] >= s) & (_mv["t"] < s + 10) & _mv["vp"]).sum() for s in np.arange(0, _mv["t"][-1] - 10, 5)])
T0 = 5.0 * int(_c.argmax())
fig, axs = plt.subplots(2, 1, figsize=(W2, 62 / 25.4), sharex=True)
for ax, c, L in ((axs[0], "MPC-PINN_(ours)", "a"), (axs[1], "MVP_(AVD_350_ms)", "b")):
    d = np.load(os.path.join(BE, c, fn))
    t0 = T0
    m = (d["t"] >= t0) & (d["t"] < t0 + 10)
    t = d["t"][m] - t0
    avi = d["avi"][m]
    for ti, ap, vp, a in zip(t, d["ap"][m], d["vp"][m], avi):
        ta = ti - a
        ax.vlines(ta, 0.55, 0.95 if ap else 0.8, color=OK["orange"] if ap else OK["green"], lw=1.1)
        ax.vlines(ti, 0.05, 0.45 if vp else 0.3, color=OK["red"] if vp else OK["blue"], lw=1.1)
        ax.plot([ta, ti], [0.5, 0.5], color="0.75", lw=0.5)
    ax.set_ylim(0, 1.05)
    ax.set_yticks([0.25, 0.75])
    ax.set_yticklabels(["V", "A"])
    ax.set_title(f"({L}) {SHORT.get(c.replace('_', ' '), c.replace('_', ' '))}   "
                 f"VP {100 * d['vp'].mean():.0f}% of beats over the day", loc="left", fontweight="bold")
for lab, col in (("AP (atrial paced)", OK["orange"]), ("AS (atrial sensed)", OK["green"]), ("VP (ventricular paced)", OK["red"]),
                 ("VS (ventricular sensed)", OK["blue"])):
    axs[1].plot([], [], color=col, lw=1.2, label=lab)
axs[1].legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.35))
axs[1].set_xlabel(f"Time from minute {T0 / 60:.1f} of the session (s)")
save(fig, "C19_marker_channel", "Simulated marker channel for the same sinus-node-disease patient-day: tall marks = "
     "paced, short marks = sensed events.", source=f"clinical_impact/out/beats/final_v2/*/{fn}")

# ---- C20 session trace: rate setting, AV delay setting, cardiac output ratio
fig, axs = plt.subplots(3, 1, figsize=(W2, 95 / 25.4), sharex=True)
for c, lab in (("MPC-PINN_(ours)", "Twin-MPC (ours)"), ("MVP_(AVD_350_ms)", "MVP-style 350 ms")):
    d = np.load(os.path.join(BE, c, fn))
    col = OK["blue"] if "ours" in c else OK["red"]
    tm = d["t"] / 60
    axs[0].step(tm, 60 / d["RR"], color=col, lw=0.5, alpha=0.8, label=lab, where="post")
    axs[1].step(tm, 1000 * d["avd_set"], color=col, lw=0.7, where="post")
    k = 25
    axs[2].plot(tm[k - 1:], np.convolve(d["ratio"], np.ones(k) / k, "valid"), color=col, lw=0.7)
axs[0].set_ylabel("Heart rate\n(bpm)")
axs[1].set_ylabel("AV delay\nsetting (ms)")
axs[2].set_ylabel("Output / need\n(25-beat mean)")
axs[2].axhline(1, color="k", lw=0.4, ls=":")
axs[2].set_xlabel("Time (min)")
axs[0].legend(ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0))
for a, L in zip(axs, "abc"):
    a.text(-0.08, 1.0, f"({L})", transform=a.transAxes, fontweight="bold", va="top", ha="right")
save(fig, "C20_session_trace", "Beat-by-beat behaviour on one simulated sinus-node-disease patient-day: (a) heart rate, "
     "(b) programmed AV delay, (c) cardiac output relative to need.", source=f"clinical_impact/out/beats/final_v2/*/{fn}")

write_report(os.path.join(GAL, "overlap_report.json"))
