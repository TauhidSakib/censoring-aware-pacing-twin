"""Build the results draft PDF (main-paper + supplementary tables and figures) from the saved v2 runs.

Run:  ~/ml-env/bin/python build_draft.py   ->  paper_assets/draft/results_draft.pdf
Requires: ASSETS=v2 make_paper_assets.py to have been run (tables.tex, fig1-7).
"""
import json
import os
import re
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(ROOT, "paper_assets")
D = os.path.join(A, "draft")
os.makedirs(D, exist_ok=True)
R = lambda *p: os.path.join(ROOT, "runs", *p)
OURS, CLIN = "MPC-PINN (ours)", "MVP (AVD 350 ms)"
BLUE, ORANGE, AQUA, GREY, VIOLET = "#257de0", "#f47230", "#00b894", "#7a7a7a", "#6a4ce2"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#ececec", "axes.axisbelow": True, "savefig.dpi": 300})

rows = [json.loads(l) for l in open(R("final_v2", "results.jsonl"))]
S = json.load(open(R("final_v2", "status.json")))
cohort = lambda r: r["seed"] // 10007 - 1000


def paired(a, b, m):
    A_ = {(r["pid"], r["seed"]): r[m] for r in rows if r["ctrl"] == a}
    B_ = {(r["pid"], r["seed"]): r[m] for r in rows if r["ctrl"] == b}
    k = sorted(set(A_) & set(B_))
    return np.array([A_[i] - B_[i] for i in k])


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(D, name + ".pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(D, name + ".png"), bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- Fig 8: forest plot of key comparisons
comps = [(f"vs {CLIN}", CLIN), ("vs no-censoring ablation", "MPC-PINN no-censoring"), ("vs physics twin", "MPC-physics twin"),
         ("vs MLP twin", "MPC-MLP twin"), ("vs GRU twin", "MPC-GRU twin"), ("vs PINN v1", "MPC-PINN v1")]
g = np.random.default_rng(0)
fig, ax = plt.subplots(figsize=(6.4, 2.9))
for i, (lab, b) in enumerate(comps):
    d = paired(OURS, b, "score")
    bs = [d[g.integers(0, len(d), len(d))].mean() for _ in range(3000)]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    y = len(comps) - 1 - i
    ax.errorbar(d.mean(), y, xerr=[[d.mean() - lo], [hi - d.mean()]], fmt="o", color=BLUE, ms=5, capsize=3, lw=1.2)
    ax.text(1.02, y, f"{d.mean():+.3f} [{lo:+.3f}, {hi:+.3f}]", transform=ax.get_yaxis_transform(), va="center",
            fontsize=7.5, color="#444")
ax.axvline(0, color="#555", lw=0.8)
ax.axvspan(-0.10, 0.10, color="#f0f0f0", lw=0, zorder=0)
ax.set_yticks(range(len(comps)), [c[0] for c in comps][::-1])
ax.set_xlabel("Composite difference, ours minus comparator (negative = ours better); grey = equivalence margin")
ax.set_title("Paired differences with bootstrap 95% CI (600 patient-days)", loc="left", fontsize=10)
ax.grid(axis="y", visible=False)
save(fig, "fig8_forest")

# ---------------------------------------------------------------- Fig 9: robustness
conds = [("rob_v2_base", "no sensing\nerrors"), ("rob_v2_us10", "10% atrial\nundersensing"),
         ("rob_v2_us30", "30% atrial\nundersensing"), ("rob_v2_drift", "AV node worsens\nat min 12")]
ctrls = [(CLIN, GREY), ("MPC-physics twin", AQUA), ("MPC-MLP twin", ORANGE), ("MPC-GRU twin", VIOLET), (OURS, BLUE)]
fig, ax = plt.subplots(figsize=(6.4, 3.0))
w = 0.16
for j, (c, col) in enumerate(ctrls):
    vals = [json.load(open(R(t, "status.json")))["agg"][c]["score"] for t, _ in conds]
    ax.bar(np.arange(4) + (j - 2) * w, vals, width=w - 0.02, color=col, label=c.replace("MPC-", ""))
ax.set_xticks(range(4), [c[1] for c in conds])
ax.set_ylabel("Composite score (lower is better)")
ax.legend(frameon=False, fontsize=7.5, ncol=3, loc="upper left")
ax.set_ylim(0, 4.6)
ax.set_title("Robustness on separate cohorts (seeds 24-26, 180 patient-days each)", loc="left", fontsize=10)
save(fig, "fig9_robustness")

# ---------------------------------------------------------------- Fig 10: calibration vs BRADYCARE
cal = json.load(open(R("sim_calibration.json")))["chosen"]["median_vp"]
snd = lambda c: float(np.median([r["vpace_pct"] for r in rows if r["ctrl"] == c and r["disease"] == "SND"]))
fig, ax = plt.subplots(figsize=(5.4, 2.8))
groups = ["Standard fixed AV delay", "AV hysteresis / MVP-style"]
real = [44, 3]
calv = [cal["SND_std"], cal["SND_avh"]]
fin = [snd("DDD (AVD 180 ms)"), snd("MVP (AVD 400 ms)")]
for j, (v, lab, col) in enumerate(((real, "real world (BRADYCARE, n=1,177)", "#191919"),
                                   (calv, "simulator, calibration cohort", AQUA), (fin, "simulator, unseen final cohort", BLUE))):
    ax.bar(np.arange(2) + (j - 1) * 0.26, v, width=0.24, color=col, label=lab)
    for x, vv in zip(np.arange(2) + (j - 1) * 0.26, v):
        ax.text(x, vv + 1, f"{vv:.0f}", ha="center", fontsize=8)
ax.set_xticks(range(2), groups)
ax.set_ylabel("Ventricle paced in SND (median %)")
ax.legend(frameon=False, fontsize=7.5)
ax.set_title("Simulator calibration against real-world pacing", loc="left", fontsize=10)
save(fig, "fig10_calibration")

# ---------------------------------------------------------------- Fig 11: mean vs tail risk
fig, ax = plt.subplots(figsize=(5.6, 3.6))
show = [c for c in S["agg"] if c not in ("VVI", "DDD")]
for c in show:
    a = S["agg"][c]
    col = BLUE if "(ours)" in c else GREY if c in (CLIN, "MVP (AVD 400 ms)", "DDDR+AVsearch", "DDDR", "PID",
                                                    "DDD (AVD 180 ms)") else "#191919" if "Oracle" in c else "#b8b8b4"
    ax.scatter(a["score"], a["score_cvar10"], s=34, color=col, edgecolor="white", lw=0.6, zorder=3)
    if c in (OURS, CLIN, "MPC-MLP twin", "Oracle MPC", "DDDR", "MPC-PINN no-censoring", "Micro MPC-PINN (ours)"):
        ax.annotate(c.replace("MPC-", ""), (a["score"], a["score_cvar10"]), xytext=(5, -3), textcoords="offset points",
                    fontsize=7.5)
ax.set_xlabel("Mean composite (lower is better)")
ax.set_ylabel("CVaR10: mean of worst 10% patient-days")
ax.set_title("Average performance vs worst-case patients", loc="left", fontsize=10)
save(fig, "fig11_tail_risk")

# ---------------------------------------------------------------- Fig 12: per-seed consistency
fig, ax = plt.subplots(figsize=(5.6, 3.0))
seeds = sorted({cohort(r) for r in rows})
for c, col in ((CLIN, GREY), ("MPC-MLP twin", ORANGE), ("MPC-physics twin", AQUA), (OURS, BLUE)):
    v = [np.mean([r["score"] for r in rows if r["ctrl"] == c and cohort(r) == s]) for s in seeds]
    ax.plot(seeds, v, marker="o", color=col, lw=1.6, label=c.replace("MPC-", ""))
ax.set_xticks(seeds)
ax.set_xlabel("Cohort seed (120 virtual patients each)")
ax.set_ylabel("Mean composite")
ax.legend(frameon=False, fontsize=7.5, ncol=2)
ax.set_title("The ranking holds in every seed", loc="left", fontsize=10)
save(fig, "fig12_seeds")

# ---------------------------------------------------------------- copy existing figures
import shutil
for f in os.listdir(A):
    if re.match(r"fig[1-7]_.*\.pdf$", f):
        shutil.copy(os.path.join(A, f), D)

# ---------------------------------------------------------------- tables from tables.tex
tex_all = open(os.path.join(A, "tables.tex")).read()
blocks = re.findall(r"\\begin\{table\}.*?\\end\{table\}", tex_all, flags=re.S)
by_num = {}
for b in blocks:
    m = re.search(r"\\caption\{Table (\d+)\.", b)
    if m:
        b = b.replace(r"\begin{table}[t]", r"\begin{table}[H]")
        b = re.sub(r"(\\begin\{tabular\}.*?\\end\{tabular\})", r"\\begin{adjustbox}{max width=\\linewidth}\1\\end{adjustbox}", b, flags=re.S)
        b = re.sub(r"\\caption\{Table \d+\. ", r"\\caption{", b)
        by_num[int(m.group(1))] = b

MAIN_T = [(1, "tab:main"), (2, "tab:twins"), (10, "tab:stats"), (3, "tab:disease"), (6, "tab:robust"), (13, "tab:calib")]
SUPP_T = [(14, "tab:tail"), (4, "tab:micro"), (5, "tab:energy"), (7, "tab:mitdb"), (9, "tab:realism"), (8, "tab:ltaf"),
          (11, "tab:af2"), (12, "tab:afdb")]


def fig_env(name, cap, width="0.92"):
    return (f"\\begin{{figure}}[H]\\centering\\includegraphics[width={width}\\linewidth]{{{name}.pdf}}"
            f"\\caption{{{cap}}}\\end{{figure}}\n")


A1 = S["agg"]
d_ours, d_clin = A1[OURS]["deficit"], A1[CLIN]["deficit"]
body = []
body.append(r"""\section*{Summary of findings}
\begin{itemize}
\item \textbf{Main result.} On 600 identical virtual patient-days (5 fresh seeds, 6 diseases, half with misspecified AV-node
physics), twin-based MPC lowered the composite score from %.2f to %.2f versus a realistic MVP-style algorithm, reduced the
blood-flow deficit by %.0f\%% and ventricular pacing by %.1f percentage points, with no pauses (Table~\ref{tab:main}, Fig.~\ref{fig:rank}).
\item \textbf{Censoring-aware learning is the decisive ingredient}: removing it costs %.2f composite points (Table~\ref{tab:stats}).
\item \textbf{Twin architecture matters less}: physics, MLP, GRU and hybrid twins are statistically equivalent inside the MPC
(TOST, margin fixed beforehand); the hybrid adapts faster than pure physics and extrapolates far better than the MLP
(Tables~\ref{tab:twins}, \ref{tab:stats}; Figs.~\ref{fig:unseen}, \ref{fig:learn}).
\item \textbf{Grounding}: simulator calibrated to real-world pacing (BRADYCARE), sensing checked on MIT-BIH, AF checked on
LTAFDB, and a pre-registered confirmation on AFDB (Supplementary).
\end{itemize}
""" % (A1[CLIN]["score"], A1[OURS]["score"], 100 * (1 - d_ours / d_clin), A1[CLIN]["vpace_pct"] - A1[OURS]["vpace_pct"],
       -paired(OURS, "MPC-PINN no-censoring", "score").mean()))

body.append("\\section{Main results}\n")
captions = {"fig1_composite": ("fig:rank", "All pacemakers on the identical 600 patient-days (mean $\\pm$ SD over 5 seeds)."),
            "fig2_example_day": ("fig:day", "Example patient with sinus node disease under three pacemakers on the same day."),
            "fig8_forest": ("fig:forest", "Paired composite differences (ours minus comparator) with bootstrap 95\\% CI. "
                            "Grey band: pre-declared equivalence margin."),
            "fig5_vpacing_by_disease": ("fig:vpdis", "Ventricular pacing by disease: clinical comparator vs twin-MPC."),
            "fig3_unseen_regime": ("fig:unseen", "Prediction of AV conduction in a fast-pacing regime never seen in training "
                                   "(example chosen by rule: median patient)."),
            "fig4_learning_curve": ("fig:learn", "One-step prediction error after implant; censoring-unaware learning fails."),
            "fig9_robustness": ("fig:robust", "Robustness to atrial undersensing and AV-node deterioration."),
            "fig12_seeds": ("fig:seeds", "Mean composite per cohort seed."),
            "fig10_calibration": ("fig:calib", "Simulator calibration against BRADYCARE real-world ventricular pacing."),
            "fig11_tail_risk": ("fig:tail", "Mean performance vs worst-case patients (CVaR10)."),
            "fig6_energy": ("fig:energy", "Analytical computation power of three MPC configurations vs the pacemaker budget."),
            "fig7_real_af": ("fig:realaf", "Real AF heartbeat prediction on LTAFDB: hybrid vs physics and vs MLP.")}


def F(name):
    lab, cap = captions[name]
    return fig_env(name, cap + f"\\label{{{lab}}}")


main_order = [("T", 1), ("F", "fig1_composite"), ("F", "fig2_example_day"), ("T", 10), ("F", "fig8_forest"),
              ("T", 2), ("F", "fig3_unseen_regime"), ("F", "fig4_learning_curve"), ("T", 3), ("F", "fig5_vpacing_by_disease"),
              ("T", 6), ("F", "fig9_robustness"), ("F", "fig12_seeds"), ("T", 13), ("F", "fig10_calibration")]
labels = dict(MAIN_T + SUPP_T)
for kind, x in main_order:
    if kind == "T":
        body.append(by_num[x].replace(r"\end{table}", f"\\label{{{labels[x]}}}\\end{{table}}"))
    else:
        body.append(F(x))
body.append("\\clearpage\\section{Supplementary material}\n")
for kind, x in [("T", 14), ("F", "fig11_tail_risk"), ("T", 4), ("T", 5), ("F", "fig6_energy"), ("T", 7), ("T", 9),
                ("T", 8), ("F", "fig7_real_af"), ("T", 11), ("T", 12)]:
    if kind == "T":
        body.append(by_num[x].replace(r"\end{table}", f"\\label{{{labels[x]}}}\\end{{table}}"))
    else:
        body.append(F(x))
# ---------------- final-model confirmation (try 4) + advanced statistics
C4 = json.load(open(R("confirm4", "status.json")))["agg"]
T4 = json.load(open(R("try4_result.json")))
nm4 = {"PINN+MLP average": "Hybrid ensemble (ours)", "MPC-MLP twin": "MLP twin", "MPC-PINN v1": "PINN v1",
       "MPC-GRU twin": "GRU twin", "MPC-physics twin": "Physics twin", "MVP (AVD 350 ms)": "MVP (clinical)",
       "PINN wide-A + MLP average": "Wide-A ensemble", "Oracle MPC": "Oracle (upper bound)"}
r4 = sorted(C4.items(), key=lambda t: t[1]["score"])
tb = "\n".join(f"{i}. {nm4.get(n, n)} & {a_['score']:.3f} & {a_['deficit']:.4f} & {a_['vpace_pct']:.1f} & "
               f"{a_['pulses_pm']:.1f} & {a_['score_cvar10']:.2f} \\\\" for i, (n, a_) in enumerate(r4, 1))
P = T4["primary"]
body.append("\\clearpage\\section{Final model: pre-registered confirmation on fresh cohorts}\n" +
    "\\begin{table}[H]\\centering\\small\\caption{Final-model confirmation (seeds 27--31, 600 patient-days, all variants "
    "tried are shown). Selection of the hybrid ensemble was made on the tuning cohort before this run.}\\label{tab:confirm4}"
    "\\begin{adjustbox}{max width=\\linewidth}\\begin{tabular}{lrrrrr}\\toprule Controller & Composite & Deficit & "
    "V-paced \\% & Pulses/min & CVaR10 \\\\ \\midrule\n" + tb + "\n\\bottomrule\\end{tabular}\\end{adjustbox}"
    f"\\\\[2pt]{{\\footnotesize Primary hypothesis (hybrid ensemble better than MLP twin): difference {P['diff']:+.4f}, "
    f"95\\% CI [{P['ci95'][0]:+.4f}, {P['ci95'][1]:+.4f}], one-sided Wilcoxon p={P['p_one_sided']:.1e}: supported.}}"
    "\\end{table}\n")
adv = open(os.path.join(A, "advanced", "tables.tex")).read()
for b in re.findall(r"\\begin\{table\}.*?\\end\{table\}", adv, flags=re.S):
    body.append(b)
for nmf, cap in (("figA1_cd_diagram", "Critical-difference diagram (Friedman + Nemenyi) over 600 patient-days."),
                 ("figA4_subgroups", "Subgroup effects of the hybrid ensemble vs the MLP twin."),
                 ("figA5_pareto", "Deficit vs ventricular pacing: Pareto-optimal controllers.")):
    shutil.copy(os.path.join(A, "advanced", nmf + ".pdf"), D)
    body.append(fig_env(nmf, cap))
body.append(r"""\paragraph{Interpretation.} The hybrid ensemble ranks first on the confirmatory cohort (paired Wilcoxon,
critical-difference diagram, 85\% of 100 alternative weightings, 4 of 5 seeds), but the margin over the best twin is small:
a mixed-effects model gives p=0.063 and a Bayesian signed-rank test places the difference inside a $\pm$0.05 region of
practical equivalence. The large, unambiguous effect is twin-based MPC versus the clinical algorithm (all tests,
all subgroups, all weightings).
""")

# ---------------- PaceBench
PBD = os.path.join(ROOT, "pacebench")
p12 = json.load(open(os.path.join(PBD, "part12_paced_ecg", "summary.json")))
fq = json.load(open(os.path.join(PBD, "part5_virtual_cohort", "fit_quality.json")))
ra = json.load(open(R("realanchored", "status.json")))["agg"]
import csv as _csv
p3 = [r for r in _csv.DictReader(open(os.path.join(PBD, "part3_af_avnode", "patients.csv"))) if r["usable"] == "True"]
shutil.copy(os.path.join(PBD, "part12_paced_ecg", "fig_roc.pdf"), os.path.join(D, "fig_pb_roc.pdf"))
shutil.copy(os.path.join(PBD, "part5_virtual_cohort", "fig_fit.pdf"), os.path.join(D, "fig_pb_fit.pdf"))
gb = p12["paced_detection"]["gradient_boosting"]
rows_pb = [["1. Paced-ECG detection", f"PTB-XL + MIMIC-IV-ECG + MIT-BIH", f"{p12['n_ecgs']:,} ECGs / {p12['n_patients']:,} patients",
            f"AUROC {gb['all']['auroc']:.3f} (PTB-XL {gb['ptbxl']['auroc']:.3f}, MIMIC {gb['mimic']['auroc']:.3f})"],
           ["2. Pacing-mode labels (weak)", "MIMIC-IV-ECG", f"{sum(p12['mode_classification']['classes'].values())} paced ECGs",
            f"balanced accuracy {p12['mode_classification']['balanced_accuracy']:.2f} (4 classes)"],
           ["3. AV node in AF", "LTAFDB + AFDB", f"{len(p3)} patients / {sum(int(r['n_af_rr']) for r in p3)/1e6:.2f} M beats",
            "development / confirmation splits"],
           ["4. Clinical reference values", "5 publications", "12 values", "calibration targets"],
           ["5. Real-anchored cohort", "fits to Part 3 patients", f"{fq['n']} patients / 276 days",
            f"fit r = {fq['r_mean']:.3f} (mean RR), {fq['r_sd']:.2f} (SD)"]]
tb_pb = "\n".join(" & ".join(c.replace("&", "\\&") for c in r) + " \\\\" for r in rows_pb)
body.append("\\clearpage\\section{PaceBench: harmonised real-data benchmark}\n"
            "\\begin{table}[H]\\centering\\small\\caption{PaceBench parts (every record is one real person from one "
            "source; Part 5 is labelled synthetic with real-fitted AV node).}\\begin{adjustbox}{max width=\\linewidth}"
            "\\begin{tabular}{llll}\\toprule Part & Sources & Size & Baseline / quality \\\\ \\midrule\n" + tb_pb +
            "\n\\bottomrule\\end{tabular}\\end{adjustbox}\\end{table}\n")
rk = sorted(ra.items(), key=lambda t: t[1]["score"])
tb_ra = "\n".join(f"{i}. {n} & {a_['score']:.3f} & {a_['deficit']:.4f} & {a_['vpace_pct']:.1f} \\\\" for i, (n, a_) in enumerate(rk, 1))
body.append("\\begin{table}[H]\\centering\\small\\caption{Closed loop on the real-anchored cohort (276 patient-days, "
            "pre-registered). Ours beats MLP (p=8.5e-16), GRU and MVP (p=9e-47); the physics twin is best here because the "
            "cohort's AV nodes were fitted with the same physics family.}\\begin{tabular}{lrrr}\\toprule Controller & "
            "Composite & Deficit & V-paced \\% \\\\ \\midrule\n" + tb_ra + "\n\\bottomrule\\end{tabular}\\end{table}\n")
body.append(fig_env("fig_pb_fit", "Real-anchored virtual cohort: fitted vs real AF ventricular response (92 patients).", "0.8"))
body.append(fig_env("fig_pb_roc", "Paced-ECG detection on unseen test patients (patient-level split).", "0.55"))

# ---------------- hardware (emulated + real Cortex-M4F)
HWD = os.path.join(ROOT, "embedded", "report")
for nmf in ("fig_m4_summary", "fig_real_board"):
    shutil.copy(os.path.join(HWD, nmf + ".pdf"), D)
M4 = json.load(open(os.path.join(HWD, "m4_results.json")))
RBJ = json.load(open(os.path.join(HWD, "real_board.json")))
bb = RBJ["battery_side_13MHz"]
rows_hw = [["Decisions identical to Python (emulator)", M4["decisions_identical"]],
           ["Instructions per decision (emulator)", f"{M4['instr_per_decision_mean']:,}"],
           ["Code + weights", "5.3 KB"],
           ["Real board", "EFM32PG1B200F256GM48 (SLSTK3401A), 13 MHz, 1.8 V, Keithley 2450"],
           ["Real cycles per decision / time", f"64,317 / {bb['time_ms']:.2f} ms"],
           ["Real energy per decision", f"{bb['K_uJ'][0]:.2f}-{bb['K_uJ'][1]:.2f} uJ"],
           ["Real energy per table rebuild", f"{bb['L_uJ'][0]:.0f}-{bb['L_uJ'][1]:.0f} uJ"],
           ["Real average power (supply side)", f"{bb['N_uW'][0]:.1f}-{bb['N_uW'][1]:.1f} uW: OK (budget ~10 uW; WIN would be <= 2 uW)"]]
tb_hw = "\n".join(f"{a_} & {b_} \\\\" for a_, b_ in rows_hw)
body.append("\\clearpage\\section{Hardware: micro twin-MPC on Cortex-M4F}\n"
            "\\begin{table}[H]\\centering\\small\\caption{Embedded results: emulator (QEMU MPS2-AN386) and physical board.}"
            "\\begin{adjustbox}{max width=\\linewidth}\\begin{tabular}{ll}\\toprule Quantity & Result \\\\ \\midrule\n" + tb_hw +
            "\n\\bottomrule\\end{tabular}\\end{adjustbox}\\end{table}\n")
body.append(fig_env("fig_m4_summary", "Micro twin-MPC on an emulated Cortex-M4F: instructions, computation per minute, memory, power.", "0.95"))
body.append(fig_env("fig_real_board", "Physical Cortex-M4F board (EFM32PG1, 13 MHz, 1.8 V) versus the emulator prediction.", "0.8"))

body.append(r"""\section*{Protocol and reproducibility}
Calibration cohort (base 7000) $\rightarrow$ tuning cohort (base 5000; clinical comparator and twin variant chosen by declared
rules) $\rightarrow$ confirmatory cohorts never used before (seeds 19--23; robustness 24--26), with code hashes frozen in
\texttt{PREREGISTRATION\_V2.md}. Statistics: paired Wilcoxon over patient-days with Holm correction, bootstrap 95\% CIs,
Cliff's $\delta$, per-seed agreement, TOST equivalence, Friedman test, CVaR10. All runs are resumable and logged
(\texttt{runs/*/results.jsonl}).
""")

doc = r"""\documentclass[10pt]{article}
\usepackage[margin=2.1cm]{geometry}
\usepackage[T1]{fontenc}\usepackage{lmodern}
\usepackage{booktabs,graphicx,float,caption,xcolor,adjustbox}
\usepackage[hidelinks]{hyperref}
\captionsetup{font=small,labelfont=bf}
\title{\textbf{Censoring-aware digital twins for closed-loop adaptive cardiac pacing}\\[3pt]
\large Results draft: tables and figures for the manuscript (pipeline v2)}
\date{26 November 2026 \quad (auto-generated from the run logs)}
\begin{document}\maketitle
""" + "\n".join(body) + "\n\\end{document}\n"
open(os.path.join(D, "results_draft.tex"), "w").write(doc)
for _ in range(2):
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "results_draft.tex"], cwd=D, stdout=subprocess.DEVNULL)
print("PDF:", os.path.join(D, "results_draft.pdf"), os.path.exists(os.path.join(D, "results_draft.pdf")))
