"""Charts C: beat-level AV intervals, battery/energy, embedded, calibration, PaceBench, theory."""
import csv
import glob
import json
import os
import sys

import numpy as np
from scipy import optimize, stats

sys.path.insert(0, os.path.dirname(__file__))
from style import CTRL_COLOR, GAL, OK, ROOT, W1, W15, W2, ccm, panel, plt, save, setup, write_report

setup()
CI_ = os.path.join(ROOT, "clinical_impact", "out")
BE = os.path.join(CI_, "beats", "final_v2")
PB = os.path.join(ROOT, "pacebench")

# ---- C21 AV interval distributions (conducted vs paced) per indication
fig, axs = plt.subplots(1, 3, figsize=(W2, 55 / 25.4), sharey=False)
bins = np.arange(0, 0.42, 0.01)
for ax, ind, L in zip(axs, ("SND", "AVB1", "MobitzI"), "abc"):
    for c, col, lab in (("MPC-PINN_(ours)", OK["blue"], "Twin-MPC (ours)"), ("MVP_(AVD_350_ms)", OK["red"], "MVP-style 350 ms")):
        fs = glob.glob(os.path.join(BE, c, f"{ind}-*.npz"))
        avi = np.concatenate([np.load(f)["avi"] for f in fs]) if fs else np.array([])
        ax.hist(avi, bins=bins, histtype="step", color=col, lw=1.0, density=True, label=lab)
    ax.set_xlabel("AV interval (s)")
    ax.set_title(f"({L}) {dict(SND='SND', AVB1='1st-degree AV block', MobitzI='Mobitz I')[ind]}", loc="left", fontweight="bold")
axs[0].set_ylabel("Density")
fig.legend([plt.Line2D([], [], color=OK["blue"]), plt.Line2D([], [], color=OK["red"])], ["Twin-MPC (ours)", "MVP-style 350 ms"],
           ncol=2, loc="outside upper center")
save(fig, "C21_av_interval_distributions", "Distribution of beat-level AV intervals under the twin-MPC and MVP-style "
     "algorithm, pooled over the four logged patient-days per indication.", source="clinical_impact/out/beats/final_v2")

# ---- C22 battery longevity difference by indication
B = json.load(open(os.path.join(CI_, "battery_life.json")))
comps = [("Twin-MPC full (pulses only; not implantable)", "Twin-MPC, pulses only", OK["blue"]),
         ("Micro MPC, optimised forecast", "Micro MPC, optimised firmware (forecast)", OK["sky"]),
         ("Micro MPC, measured board power", "Micro MPC, measured board power", OK["lightblue"])]
groups = ["All", "SND", "Brady-tachy+AF", "AVB1", "Mobitz I", "Mobitz II", "CHB"]
glab = ["All", "SND", "Brady-tachy", "1st-deg. AVB", "Mobitz I", "Mobitz II", "CHB"]
fig, ax = plt.subplots(figsize=(W2, 62 / 25.4))
w = 0.26
for j, (c, lab, col) in enumerate(comps):
    for i, g in enumerate(groups):
        r = next((r for r in B["rows"] if r["comparison"] == c and r["group"] == g), None)
        if r is None:
            continue
        x = i + (j - 1) * w
        ax.bar(x, r["delta_months"], w, color=col, edgecolor="white", lw=0.3, label=lab if i == 0 else None)
        ax.plot([x, x], [12 * r["sens_min_years"], 12 * r["sens_max_years"]], color="k", lw=0.6)
ax.axhline(0, color="k", lw=0.6)
ax.set_xticks(range(len(groups)))
ax.set_xticklabels(glab)
ax.set_ylabel("Projected longevity vs MVP-style\n(months; > 0 = longer)")
ax.legend(ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
save(fig, "C22_battery_longevity_by_indication", "Projected battery longevity relative to the MVP-style algorithm; bars = "
     "base case, whiskers = range over 243 sensitivity scenarios.", source="clinical_impact/out/battery_life.json")

# ---- C23 battery current budget (stacked)
A = B["assumptions"]
I_p = lambda ppm: A["V"] / A["R"] * A["pw"] * ppm / 60 / A["eta"] * 1e6
I_a = lambda uw: uw / A["Vbat"] / B["converter"]
allrow = {r["comparison"]: r for r in B["rows"] if r["group"] == "All"}
mvp_ppm = allrow["Twin-MPC full (pulses only; not implantable)"]["pulses_mvp"]
bars = [("MVP-style", mvp_ppm, 0), ("Twin-MPC\n(pulses only)", allrow["Twin-MPC full (pulses only; not implantable)"]["pulses_ours"], 0),
        ("Micro MPC\noptimised (forecast)", allrow["Micro MPC, optimised forecast"]["pulses_ours"], np.mean(B["algorithm_uW"]["micro optimised forecast"])),
        ("Micro MPC\nmeasured", allrow["Micro MPC, measured board power"]["pulses_ours"], np.mean(B["algorithm_uW"]["micro measured (EFM32PG1)"]))]
fig, ax = plt.subplots(figsize=(W1, 62 / 25.4))
for i, (lab, ppm, uw) in enumerate(bars):
    parts = [(A["I_house"] * 1e6, "Housekeeping", "0.75"), (I_p(ppm), "Pacing pulses", OK["orange"]), (I_a(uw), "Control algorithm", OK["blue"])]
    bot = 0
    for v, nm_, col in parts:
        ax.bar(i, v, 0.6, bottom=bot, color=col, edgecolor="white", lw=0.3, label=nm_ if i == 0 else None)
        bot += v
    ax.text(i, bot + 0.25, f"{bot:.1f}", ha="center", fontsize=5.5)
ax.set_xticks(range(len(bars)))
ax.set_xticklabels([b[0] for b in bars], fontsize=5.5)
ax.set_ylabel("Mean battery current (µA)")
ax.set_ylim(0, 17)
ax.legend(loc="upper left", fontsize=5.5)
save(fig, "C23_battery_current_budget", "Mean battery current budget by component (base-case assumptions; "
     "1 Ah, 2.8 V cell).", source="clinical_impact/out/battery_life.json")

# ---- C24 embedded cost: emulator vs real board
M = json.load(open(os.path.join(ROOT, "embedded", "report", "m4_results.json")))
RB = json.load(open(os.path.join(ROOT, "embedded", "report", "real_board.json")))
fig, axs = plt.subplots(1, 3, figsize=(W2, 55 / 25.4))
axs[0].bar([0, 1, 2], [M["instr_per_decision_mean"] / 1e3, M["instr_per_decision_max"] / 1e3, RB["reported"]["E_cycles_per_decision"] / 1e3],
           0.6, color=[OK["grey"], OK["grey"], OK["blue"]])
axs[0].set_xticks([0, 1, 2])
axs[0].set_xticklabels(["Emulator\nmean", "Emulator\nmax", "Board\n(measured)"])
axs[0].set_ylabel("Thousand per decision")
axs[0].set_title("(a) Instructions / cycles", loc="left", fontweight="bold")
k13 = RB["battery_side_13MHz"]
axs[1].bar([0], [np.mean(k13["K_uJ"])], 0.5, color=OK["blue"], yerr=[[np.mean(k13["K_uJ"]) - k13["K_uJ"][0]], [k13["K_uJ"][1] - np.mean(k13["K_uJ"])]],
           capsize=2, error_kw=dict(lw=0.7))
axs[1].bar([1], [np.mean(k13["L_uJ"]) / 100], 0.5, color=OK["sky"], yerr=[[(np.mean(k13["L_uJ"]) - k13["L_uJ"][0]) / 100], [(k13["L_uJ"][1] - np.mean(k13["L_uJ"])) / 100]],
           capsize=2, error_kw=dict(lw=0.7))
axs[1].set_xticks([0, 1])
axs[1].set_xticklabels(["Per decision\n(µJ)", "Per table\nrebuild (×100 µJ)"])
axs[1].set_ylabel("Energy")
axs[1].set_title("(b) Energy at 13 MHz, 1.8 V", loc="left", fontweight="bold")
N = k13["N_uW"]
axs[2].barh([0], [N[1] - N[0]], left=N[0], height=0.4, color=OK["blue"])
axs[2].barh([1], [2.3 - 1.2], left=1.2, height=0.4, color=OK["sky"])
axs[2].set_yticks([0, 1])
axs[2].set_yticklabels(["Measured", "Optimised\n(forecast)"])
axs[2].set_xlim(0, 10)
axs[2].set_ylim(-0.6, 1.6)
axs[2].set_xlabel("Average algorithm power (µW)")
axs[2].set_title("(c) Power range", loc="left", fontweight="bold")
save(fig, "C24_embedded_cost", "Cost of the micro MPC on the Cortex-M4F: (a) instructions (emulator) and cycles (board), "
     "(b) energy per decision and per table rebuild, (c) average power (Keithley 2450 supply-current measurement).",
     source="embedded/report/{m4_results,real_board}.json")

# ---- C25 memory footprint vs MCU capacity
fig, ax = plt.subplots(figsize=(W1, 45 / 25.4))
items = [("Flash: code", M["code_bytes"], 256 * 1024, OK["blue"]), ("Flash: weights", M["weights_bytes"], 256 * 1024, OK["sky"]),
         ("RAM: decision table", M["table_ram_bytes"], 32 * 1024, OK["orange"])]
for i, (lab, b, cap, col) in enumerate(items[::-1]):
    ax.barh(i, 100 * b / cap, 0.55, color=col)
    ax.text(100 * b / cap + 0.2, i, f"{b / 1024:.1f} KiB of {cap // 1024} KiB", va="center", fontsize=5.5)
ax.set_yticks(range(len(items)))
ax.set_yticklabels([x[0] for x in items[::-1]])
ax.set_xlim(0, 14)
ax.set_xlabel("Share of EFM32PG1B200F256 capacity (%)")
save(fig, "C25_memory_footprint", "Memory footprint of the micro MPC relative to the EFM32PG1B200F256 (256 KiB flash, "
     "32 KiB RAM).", source="embedded/report/m4_results.json")

# ---- C26 simulator calibration vs BRADYCARE
cal = json.load(open(os.path.join(ROOT, "runs", "sim_calibration.json")))
tg = cal["targets"]
best = min(cal["results"], key=lambda r: r["loss"])
keys = ["SND_std", "SND_avh", "AVB_std", "AVB_avh"]
labs = ["SND,\nfixed AVD", "SND,\nAV hysteresis", "AV block,\nfixed AVD", "AV block,\nAV hysteresis"]
fig, axs = plt.subplots(1, 2, figsize=(W15, 55 / 25.4), width_ratios=[1.5, 1])
x = np.arange(4)
axs[0].bar(x - 0.18, [tg[k] for k in keys], 0.36, color="0.6", label="BRADYCARE (median)")
axs[0].bar(x + 0.18, [best["median_vp"][k] for k in keys], 0.36, color=OK["blue"], label="Simulator (calibrated)")
axs[0].set_xticks(x)
axs[0].set_xticklabels(labs)
axs[0].set_ylabel("Median ventricular pacing (%)")
axs[0].set_ylim(0, 118)
axs[0].legend(ncol=2, loc="upper left")
panel(axs[0], "a")
ls = np.sort([r["loss"] for r in cal["results"]])
axs[1].plot(np.arange(1, len(ls) + 1), ls, "o-", ms=2, color=OK["grey"])
axs[1].plot(1, ls[0], "o", ms=4, color=OK["blue"])
axs[1].set_xlabel("Grid configuration (sorted)")
axs[1].set_ylabel("Calibration loss")
panel(axs[1], "b")
save(fig, "C26_simulator_calibration", "Calibration of the virtual-patient simulator to BRADYCARE pacing burden: (a) best "
     "configuration vs published medians, (b) loss over the calibration grid.", source="runs/sim_calibration.json")

# ---- C27 PaceBench Part 5 virtual-cohort fits
rows = list(csv.DictReader(open(os.path.join(PB, "part5_virtual_cohort", "fits.csv"))))
f = lambda k: np.array([float(r[k]) for r in rows])
fig, axs = plt.subplots(1, 3, figsize=(W2, 58 / 25.4))
for ax, (a, b, lab), L in zip(axs[:2], (("real_mean", "sim_mean", "Mean RR (s)"), ("real_sd", "sim_sd", "SD of RR (s)")), "ab"):
    ax.scatter(f(a), f(b), s=6, color=OK["blue"], alpha=0.7, lw=0)
    lim = [min(f(a).min(), f(b).min()) * 0.9, max(f(a).max(), f(b).max()) * 1.05]
    ax.plot(lim, lim, color="k", lw=0.5)
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_aspect("equal")
    ax.set_xlabel(f"Recorded patient: {lab}")
    ax.set_ylabel(f"Fitted twin: {lab}")
    r_ = np.corrcoef(f(a), f(b))[0, 1]
    ax.text(0.05, 0.95, f"r = {r_:.3f}", transform=ax.transAxes, va="top", fontsize=6)
    panel(ax, L)
axs[2].hist(f("ks"), bins=20, color=OK["grey"], edgecolor="white", lw=0.3)
axs[2].axvline(np.median(f("ks")), color=OK["red"], lw=0.8, ls="--")
axs[2].set_xlabel("Kolmogorov-Smirnov distance")
axs[2].set_ylabel("Patients")
panel(axs[2], "c")
save(fig, "C27_virtual_cohort_fit", f"Fit of {len(rows)} AF-patient twins to real ventricular-response recordings "
     "(PaceBench Part 5): (a) mean and (b) SD of RR, (c) distribution distance.", source="pacebench/part5_virtual_cohort/fits.csv")

# ---- C28 real-AF AV-node leaderboard
lb = list(csv.DictReader(open(os.path.join(PB, "part3_af_avnode", "leaderboard.csv"))))
fams = [("exg", "Exp.-Gaussian"), ("haz", "Hazard"), ("hazs", "Smoothed hazard")]
kinds = [("physics", "Physics", OK["green"]), ("mlp", "MLP", OK["orange"]), ("hybrid", "Hybrid", OK["blue"])]
fig, axs = plt.subplots(1, 2, figsize=(W2, 60 / 25.4), sharey=True)
for ax, (split, ttl), L in zip(axs, (("ltafdb", "LTAFDB (development)"), ("afdb", "AFDB (confirmation)")), "ab"):
    yl = []
    for gi, (fk, fl) in enumerate(fams):
        for ti, task in enumerate(("T1", "T2")):
            y = gi * 2 + ti
            yl.append(f"{fl}, " + ("chronological" if task == "T1" else "unseen fast AF"))
            for k, (kk, kl, col) in enumerate(kinds):
                r = next(r for r in lb if r["split"] == split and r["task"] == task and r["model"] == f"{fk}_{kk}")
                ax.scatter(float(r["mae_ms"]), y + (k - 1) * 0.2, s=14, color=col, label=kl if (y == 0 and L == "a") else None, zorder=3)
            ax.axhline(y + 0.5, color="0.9", lw=0.4, zorder=0)
    ax.set_yticks(range(6))
    ax.set_yticklabels(yl)
    ax.invert_yaxis()
    ax.set_xlabel("Mean absolute error (ms)")
    ax.set_title(f"({L}) {ttl}", loc="left", fontweight="bold")
fig.legend(*axs[0].get_legend_handles_labels(), ncol=3, loc="outside upper center")
save(fig, "C28_af_avnode_leaderboard", "Real-AF AV-node prediction benchmark (PaceBench Part 3): prediction error by "
     "model family and task, development vs confirmation database.", source="pacebench/part3_af_avnode/leaderboard.csv")

# ---- C29 theory: naive-learner bias (Prop. 1) + Monte Carlo check
al = np.linspace(-2.5, 2.5, 300)
lam = stats.norm.pdf(al) / stats.norm.cdf(al)
fig, axs = plt.subplots(1, 2, figsize=(W15, 58 / 25.4))
axs[0].plot(al, -lam, color=OK["red"], label=r"$(\hat c - c)/\sigma$  (mean bias)")
axs[0].plot(al, np.sqrt(1 - al * lam - lam ** 2), color=OK["purple"], label=r"$\hat\sigma/\sigma$  (spread)")
axs[0].axhline(0, color="k", lw=0.4)
axs[0].axhline(1, color="k", lw=0.4, ls=":")
axs[0].set_xlabel(r"Window position $\alpha = (W - c)/\sigma$")
axs[0].set_ylabel("Naive estimate relative to truth")
axs[0].legend(loc="lower right")
panel(axs[0], "a")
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
        y = ct[obs]
        est_n.append(y.mean())
        k_cens = n - obs.sum()

        def nll(p):
            qq = 1 / (1 + np.exp(-p[0]))
            c, s = p[1], np.exp(p[2])
            return -(obs.sum() * np.log(qq) + stats.norm.logpdf(y, c, s).sum()
                     + k_cens * np.log((1 - qq) + qq * stats.norm.sf((W - c) / s)))
        est_c.append(optimize.minimize(nll, [1.0, y.mean(), np.log(y.std())], method="Nelder-Mead",
                                       options=dict(xatol=1e-7, fatol=1e-7, maxiter=4000)).x[1])
    res.append((a, np.mean(est_n), np.std(est_n), np.mean(est_c), np.std(est_c)))
res = np.array(res)
axs[1].axhline(c0 * 1e3, color="k", lw=0.6, label="True mean conduction time")
axs[1].errorbar(res[:, 0] - 0.03, res[:, 1] * 1e3, yerr=res[:, 2] * 1e3, fmt="s", ms=3, color=OK["red"], capsize=1.5, lw=0.8,
                label="Naive (drops paced beats)")
axs[1].errorbar(res[:, 0] + 0.03, res[:, 3] * 1e3, yerr=res[:, 4] * 1e3, fmt="o", ms=3, color=OK["blue"], capsize=1.5, lw=0.8,
                label="Censoring-aware likelihood")
axs[1].plot(al[(al > -1.1) & (al < 1.6)], 1e3 * (c0 - s0 * lam[(al > -1.1) & (al < 1.6)]), color=OK["red"], lw=0.6, ls="--",
            label="Prop. 1 prediction")
axs[1].set_xlabel(r"Window position $\alpha$")
axs[1].set_ylabel("Estimated mean conduction time (ms)")
axs[1].legend(loc="lower right", fontsize=5.5)
panel(axs[1], "b")
save(fig, "C29_theory_censoring_bias", "Control-induced censoring: (a) asymptotic bias of a learner that drops paced beats "
     "(Proposition 1), (b) Monte Carlo check (40 replicates x 2000 beats, q = 0.8, c = 200 ms, sigma = 30 ms).",
     source="analytic + Monte Carlo (seed 20261202)")

# ---- C30 paced-ECG detection summary (PaceBench Part 1-2)
S = json.load(open(os.path.join(PB, "part12_paced_ecg", "summary.json")))
pdct = S["paced_detection"]
fig, axs = plt.subplots(1, 2, figsize=(W15, 58 / 25.4), width_ratios=[1.2, 1])
src = ["ptbxl", "mimic", "all"]
srcl = ["PTB-XL", "MIMIC-IV-ECG", "Pooled"]
for j, (m, ml, col) in enumerate((("logistic", "Logistic regression", OK["sky"]), ("gradient_boosting", "Gradient boosting", OK["blue"]))):
    axs[0].bar(np.arange(3) + (j - 0.5) * 0.36, [pdct[m][s]["auroc"] for s in src], 0.36, color=col, label=ml)
    for i, s in enumerate(src):
        axs[0].text(i + (j - 0.5) * 0.36, pdct[m][s]["auroc"] + 0.008, f"{pdct[m][s]['auroc']:.2f}", ha="center", fontsize=5)
axs[0].set_xticks(range(3))
axs[0].set_xticklabels(srcl)
axs[0].set_ylim(0.5, 1.08)
axs[0].set_ylabel("AUROC, paced vs non-paced ECG")
axs[0].legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=5.5)
panel(axs[0], "a")
mc = S["mimic_full_table"]["mode_counts"]
order = sorted(mc, key=mc.get)
axs[1].barh(range(len(order)), [mc[k] / 1000 for k in order], 0.6, color=ccm.batlow(np.linspace(0.15, 0.8, len(order))))
axs[1].set_yticks(range(len(order)))
axs[1].set_yticklabels([k.replace("demand/other", "Demand / other").capitalize() if k != "demand/other" else "Demand / other" for k in order])
axs[1].set_xlabel("Paced ECGs in MIMIC-IV-ECG (thousands)")
panel(axs[1], "b")
save(fig, "C30_paced_ecg_detection", "Paced-ECG detection (PaceBench Parts 1-2): (a) held-out AUROC by source and model, "
     f"(b) pacing modes among {S['mimic_full_table']['paced_ecgs']:,} paced MIMIC-IV-ECG recordings.",
     source="pacebench/part12_paced_ecg/summary.json")

write_report(os.path.join(GAL, "overlap_report.json"))
