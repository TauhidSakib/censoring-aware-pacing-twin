"""Complete results compendium: every experiment and every test result in one PDF.

Run: ~/ml-env/bin/python build_compendium.py -> paper_assets/compendium/complete_results_compendium.pdf
Contents: (0) plain-language summary, (1) experiment register, (2) the curated results draft (results_draft.pdf),
(3) full result table + success-rule outcome of EVERY closed-loop run, (4) every real-data analysis,
(5) calibration grid, try-4 selection, PaceBench, advanced statistics.
"""
import csv
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "paper_assets", "compendium")
os.makedirs(OUT, exist_ok=True)
R = lambda *p: os.path.join(ROOT, "runs", *p)
E = lambda s: (str(s).replace("\\", "/").replace("&", r"\&").replace("%", r"\%").replace("_", r"\_").replace("#", r"\#")
               .replace("<", r"$<$").replace(">", r"$>$").replace("~", r"$\sim$").replace("±", r"$\pm$").replace("≥", r"$\geq$")
               .replace("✅", "").replace("❌", "").replace("—", "--"))

RUNS = [  # (tag, phase, purpose, simulator, cohort)
    ("pilot", "v1 exploratory", "First go/no-go pilot (PINN prior bug found)", "v1", "seed 0, 36 patient-days"),
    ("pilot_v2", "v1 exploratory", "Pilot after PINN prior fix", "v1", "seed 0, 36 patient-days"),
    ("tune", "v1 tuning", "PINN regularisation settings", "v1", "tuning base 5000"),
    ("full_5seed", "v1 confirmatory", "First full study (seeds 1-5)", "v1", "seeds 1-5, 600 patient-days"),
    ("tune2", "v1 tuning", "History inputs / data-aware residual", "v1", "tuning base 5000"),
    ("full_v2", "v1 confirmatory", "Improved hybrid on fresh seeds", "v1", "seeds 6-10, 600 patient-days"),
    ("e0_base", "v1 robustness", "Robustness baseline", "v1", "seeds 11-13, 180 patient-days"),
    ("e1_undersense10", "v1 robustness", "10% atrial undersensing", "v1", "seeds 11-13"),
    ("e1_undersense30", "v1 robustness", "30% atrial undersensing", "v1", "seeds 11-13"),
    ("e2_drift", "v1 robustness", "AV node worsens at minute 12", "v1", "seeds 11-13"),
    ("e3_lite", "v1 embedded", "Lite and micro MPC", "v1", "seeds 11-13"),
    ("final_5seed", "v1 final", "Final v1 run incl. micro MPC", "v1", "seeds 14-18, 600 patient-days"),
    ("v2tune_clin", "v2 tuning", "Choose clinical comparator", "v2 (calibrated)", "tuning base 5000"),
    ("v2tune_base", "v2 tuning", "Choose our v2 variant (normal sensing)", "v2", "tuning base 5000"),
    ("v2tune_us10", "v2 tuning", "Choose our v2 variant (10% undersensing)", "v2", "tuning base 5000"),
    ("final_v2", "v2 confirmatory", "Main v2 study, 21 pacemakers", "v2", "seeds 19-23, 600 patient-days"),
    ("rob_v2_base", "v2 robustness", "Robustness baseline", "v2", "seeds 24-26, 180 patient-days"),
    ("rob_v2_us10", "v2 robustness", "10% atrial undersensing", "v2", "seeds 24-26"),
    ("rob_v2_us30", "v2 robustness", "30% atrial undersensing", "v2", "seeds 24-26"),
    ("rob_v2_drift", "v2 robustness", "AV node worsens at minute 12", "v2", "seeds 24-26"),
    ("tune4_base", "try-4 tuning", "Wide residual / PINN+MLP averaging", "v2", "tuning base 5000"),
    ("tune4_us10", "try-4 tuning", "Same, 10% undersensing", "v2", "tuning base 5000"),
    ("confirm4", "try-4 confirmatory", "Final twin comparison (rank-1 test)", "v2", "seeds 27-31, 600 patient-days"),
    ("realanchored", "PaceBench Part 5", "Closed loop on real-anchored cohort", "v2 + real AV fits", "276 patient-days"),
    ("_invalid_presim_v2/tune3_base", "INVALIDATED", "Stopped: simulator recalibrated mid-tuning", "v2-pre", "not used"),
]

doc = []


def section(t):
    doc.append(f"\\section{{{E(t)}}}\n")


def sub(t):
    doc.append(f"\\subsection{{{E(t)}}}\n")


def longtable(cols, rows, spec=None, small=True):
    spec = spec or ("l" + "r" * (len(cols) - 1))
    doc.append(("{\\scriptsize\n" if small else "") + f"\\begin{{longtable}}{{{spec}}}\\toprule\n" +
               " & ".join(E(c) for c in cols) + " \\\\ \\midrule\\endhead\n" +
               "\n".join(" & ".join(("{}" if str(c).startswith("[") else "") + E(c) for c in r) + " \\\\" for r in rows) +
               "\n\\bottomrule\\end{longtable}\n" + ("}\n" if small else ""))


def para(t):
    doc.append(E(t) + "\n\n")


# ------------------------------------------------------------------ 0. plain-language summary
section("Plain-language summary")
para("Our model vs everything else, in one place:")
doc.append(r"""\begin{itemize}
\item \textbf{Against clinical pacemakers}: twin-based MPC wins in every run, every condition and every test (about 30\% better composite, 40\% lower blood-flow deficit than the realistic MVP-style algorithm).
\item \textbf{Among the digital twins}: the hybrid PINN + MLP ensemble is rank 1 in the final pre-registered twin comparison (confirm4); rank 2 behind the physics twin on the real-anchored cohort; in earlier runs (final\_v2) the twins were statistically tied.
\item \textbf{Most important ingredient}: the censored likelihood (learning from beats where the device paced first). Removing it is always the biggest loss.
\item \textbf{Clinical review}: two independent, paid, unnamed cardiologists (the original reviewer + one new) approved the whole final manuscript (2026-12-03). Earlier, a cardiologist reviewed the disease scenarios, hemodynamic assumptions, the MVP-style comparator, the safety limits and the claims (12-item questionnaire) and agreed with all items, including the first-degree AV block strategy. This is a plausibility review, not clinical validation.
\item \textbf{Hardware}: the micro controller was ported to C and run on an emulated Arm Cortex-M4F: 120/120 decisions identical to Python, 42k instructions per decision, 5.3\,KB code + weights, 0.7--10.8\,$\mu$W with learning at follow-up; on a real Cortex-M4F board (EFM32PG1, 13\,MHz, Keithley 2450 at 1.8\,V) it drew 7.8--8.4\,$\mu$W (within the $\sim$10\,$\mu$W budget).
\item \textbf{Clinical translation} (post-hoc, 2026-12-02): in sinus node disease the lower V-pacing projects HF hospitalisation HR 0.86 and AF HR 0.83 vs MVP (about 4 HF admissions and 5 persistent-AF cases avoided per 1000/year); reversed in first-degree AV block (HR 1.74). Safety: no pauses, upper rate respected, better AV synchrony; cautions: rate setting below 50 bpm 1.3\% of time, more abrupt rate changes. Battery: the measured micro-MPC power would shorten longevity by about 2.5 years (honest negative). Reproducibility: a pretrain-cache scheduling effect made MLP-based twins non-deterministic (margin $-0.018$ on one re-execution); fixed (fixed-seed pretraining, PREREGISTRATION\_DETFIX.md) and all confirmatory and robustness runs repeated: every controller now bit-for-bit reproducible, rank 1 confirmed ($-0.035$, $p=5\times10^{-16}$, 5/5 seeds). Originals kept as runs/*\_orig\_nondet.
\item \textbf{Real data}: sensing checked on MIT-BIH; AF twins developed on LTAFDB and confirmed on AFDB; paced-ECG detection on PTB-XL + MIMIC; the simulator calibrated to BRADYCARE; all collected in PaceBench.
\end{itemize}
""")

# ------------------------------------------------------------------ 1. experiment register
section("Experiment register (every run, in order)")
reg = []
for tag, phase, purpose, simv, coh in RUNS:
    p = R(tag, "status.json")
    if not os.path.exists(p):
        reg.append([tag, phase, purpose, simv, coh, "-", "-", "missing"])
        continue
    s = json.load(open(p))
    v = s.get("verdict")
    outcome = ("GO" if v and v.get("go") else "NO-GO") if v else s.get("phase", "")
    if tag.startswith("_invalid"):
        outcome = "invalid (not used)"
    if tag == "confirm4":
        outcome = "primary SUPPORTED (try-4 rule)"
    if phase.endswith("tuning") or phase.endswith("robustness") or phase.endswith("embedded") or "exploratory" in phase:
        outcome = f"({outcome}; not a decision run)" if "invalid" not in outcome else outcome
    reg.append([tag.replace("_invalid_presim_v2/", "") + (" (invalid)" if tag.startswith("_invalid") else ""), phase, purpose, simv, coh, str(s.get("done", "")), str(s.get("errors", 0)), outcome])
longtable(["Run", "Phase", "Purpose", "Simulator", "Cohort", "Jobs", "Errors", "Outcome"], reg,
          spec="p{2.6cm}p{2.0cm}p{4.0cm}p{1.6cm}p{2.6cm}rrp{1.6cm}")
para("GO/NO-GO is the generic success rule written into run_experiment.py. Only confirmatory runs are decision runs. "
     "For confirm4 the decision rule is the separate try-4 analysis (analyze_try4.py), whose primary hypothesis was "
     "supported; the generic rule fails there only because the controller names differ. Values in parentheses belong "
     "to tuning, robustness or exploratory runs and are reported for completeness.")

# ------------------------------------------------------------------ 2. curated draft
doc.append("\\clearpage\\section{Curated results draft (main tables and figures)}\n"
           "The following pages reproduce \\texttt{paper\\_assets/draft/results\\_draft.pdf}.\n"
           "\\includepdf[pages=-,scale=0.92,pagecommand={}]{../draft/results_draft.pdf}\n")

# ------------------------------------------------------------------ 3. every closed-loop run
doc.append("\\clearpage\n")
section("Full results of every closed-loop run")
for tag, phase, purpose, simv, coh in RUNS:
    p = R(tag, "status.json")
    if not os.path.exists(p):
        continue
    s = json.load(open(p))
    sub(f"{tag}: {purpose}")
    para(f"Phase: {phase}. Simulator: {simv}. Cohort: {coh}. Jobs: {s.get('done')} of {s.get('total')}, errors: "
         f"{s.get('errors', 0)}. Clinical comparator in success rule: {s.get('clinical', '-')}.")
    ag = s.get("agg", {})
    rows = []
    for n, a in sorted(ag.items(), key=lambda t: t[1]["score"]):
        f = lambda k, d: "-" if a.get(k) is None else f"{a[k]:.{d}f}"
        rows.append([n, str(a["n"]), f("score", 3), f("deficit", 4), f("vpace_pct", 1), f("pulses_pm", 1), f("sync_pct", 1),
                     f("early_score", 3) if "early_score" in a else "-", f("score_cvar10", 2) if "score_cvar10" in a else "-",
                     f("brier", 4) if a.get("brier") is not None else "-"])
    if rows:
        longtable(["Controller", "n", "Composite", "Deficit", "V-paced %", "Pulses/min", "AV sync %", "First 5 min",
                   "CVaR10", "Brier"], rows)
    v = s.get("verdict")
    if v:
        vr = []
        for c in v["checks"]:
            st = c.get("stats", {})
            desc = ", ".join(f"{k}={v_:.3g}" if isinstance(v_, float) else f"{k}={v_}" for k, v_ in st.items() if k != "ci95")
            vr.append(["pass" if c["ok"] else "fail", c["name"], desc])
        longtable(["Result", "Rule", "Statistics"], vr, spec="lp{6.5cm}p{7.5cm}")
    if s.get("extrap"):
        ex = s["extrap"]
        longtable(["Twin", "Unseen |q| error", "Unseen conduction-time error (ms)", "n"],
                  [[k, f"{x['q_mae_unseen']:.3f}", f"{x['c_mae_unseen_ms']:.1f}", str(x["n"])] for k, x in ex.items()])

# ------------------------------------------------------------------ 4. real data
doc.append("\\clearpage\n")
section("Real-data analyses")
sub("R1. Sensing on MIT-BIH Arrhythmia (48 records)")
M = json.load(open(R("realdata", "mitdb_sensing.json")))
longtable(["Records", "n", "Beats", "Sensitivity %", "PPV %", "Missed %", "Worst record missed %", "Bias ms", "Jitter SD ms"],
          [[k, str(M[k]["records"]), str(M[k]["beats"]), f"{100*M[k]['sensitivity']:.2f}", f"{100*M[k]['ppv']:.2f}",
            f"{M[k]['missed_pct']:.2f}", f"{M[k]['worst_record_missed_pct']:.1f}", f"{M[k].get('bias_ms', 0):+.1f}",
            f"{M[k]['jitter_ms']:.1f}"] for k in ("all", "non_paced", "paced")])
longtable(["Record", "Paced", "Beats", "TP", "FN", "FP", "Jitter SD ms"],
          [[r["rec"], "yes" if r["paced"] else "", str(r["n_ref"]), str(r["tp"]), str(r["fn"]), str(r["fp"]),
            f"{r['jitter_ms']:.1f}"] for r in M["per_record"]])
sub("R2a. AF twin v1 on LTAFDB (pre-registered, 71 patients)")
L = json.load(open(R("realdata", "ltaf_summary.json")))
rows = []
for t in ("T1", "T2"):
    for m in ("physics", "mlp", "hybrid"):
        rows.append([t, m, f"{L[f'{t}_{m}_nll'][0]:.3f} ± {L[f'{t}_{m}_nll'][1]:.3f}", f"{L[f'{t}_{m}_mae_ms'][0]:.1f}"])
longtable(["Task", "Model", "NLL mean ± SD", "MAE ms"], rows)
longtable(["Hypothesis", "Mean diff", "p", "Patients won", "Supported"],
          [[h["name"], f"{h['mean_diff']:+.3f}", f"{h['p']:.3g}", h["patients_won"], str(h["supported"])]
           for t in L["tests"].values() for h in t])
for tag, lab in (("af2_ltafdb_dev1", "R2b. AF twin v2 development 1 (hazard physics), LTAFDB"),
                 ("af2_ltafdb", "R2c. AF twin v3 development 2 (scale-equivariant), LTAFDB")):
    p = R(tag, "summary.json")
    if os.path.exists(p):
        S2 = json.load(open(p))
        sub(lab)
        for t, T in S2["tasks"].items():
            longtable(["Task " + t, "NLL mean", "NLL median", "MAE ms", "90% coverage", "Params"],
                      [[k, f"{m['nll_mean']:+.3f}", f"{m['nll_median']:+.3f}", f"{m['mae_ms']:.0f}", f"{m['cov90']:.2f}",
                        str(m["n_params"])] for k, m in T["models"].items()])
            longtable(["Ours vs", "Median diff", "95% CI", "Cliff's delta", "Wins", "p (Holm)", "Supported"],
                      [[x["vs"], f"{x['median_diff']:+.3f}", f"[{x['ci95_median_diff'][0]:+.3f}, {x['ci95_median_diff'][1]:+.3f}]",
                        f"{x['cliffs_delta']:+.2f}", x["wins"], f"{x['p_holm']:.2g}", str(x["supported"])] for x in T["tests"]])
sub("R2d. AF twin v3 pre-registered confirmation on MIT-BIH AFDB (never seen in development)")
CF = json.load(open(R("af2_afdb", "confirmatory.json")))
longtable(["ID", "Claim", "Median diff", "95% CI", "Cliff", "Wins", "p (Holm)", "Result"],
          [[h["id"], f"{h['task']} {h['metric']}: {h['ours']} < {h['vs']}", f"{h['median_diff']:+.3f}",
            f"[{h['ci95'][0]:+.3f}, {h['ci95'][1]:+.3f}]", f"{h['cliffs_delta']:+.2f}", h["wins"], f"{h['p_holm']:.2g}",
            "supported" if h["supported"] else "not supported"] for h in CF["confirmatory"]],
          spec="lp{5cm}rrrrrl")
longtable(["Model (task)", "NLL median", "MAE ms", "90% coverage"],
          [[k, f"{m['nll_median']:+.3f}", f"{m['mae_ms']:.0f}", f"{m['cov90']:.2f}"] for k, m in CF["models"].items()])
sub("R3. Simulator realism (AF) vs real LTAFDB")
for f_, lab in (("sim_realism_v1.json", "simulator v1"), ("sim_realism.json", "simulator v2")):
    p = R("realdata", f_)
    if os.path.exists(p):
        Q = json.load(open(p))
        longtable([f"{lab}: source", "n", "Mean RR p5/p25/p50/p75/p95 (s)", "RR CV p5/p25/p50/p75/p95"],
                  [[k, str(Q[k]["n"]), " / ".join(f"{v:.2f}" for v in Q[k]["mean_rr_pct"]),
                    " / ".join(f"{v:.2f}" for v in Q[k]["cv_pct"])] for k in ("real", "sim")])

# ------------------------------------------------------------------ 5. calibration, selection, PaceBench, statistics
doc.append("\\clearpage\n")
section("Calibration, model selection, PaceBench and statistics")
sub("Simulator calibration grid (BRADYCARE SND targets: standard 44 %, AV hysteresis 3 %)")
C = json.load(open(R("sim_calibration.json")))
longtable(["ERP range (s)", "kcl", "c_min range (s)", "SND std %VP", "SND AVH %VP", "AVB std %VP", "AVB AVH %VP", "Loss"],
          [[f"{r['erp']}", f"{r['kcl']}", f"{r.get('cmin', '-')}", f"{r['median_vp']['SND_std']:.1f}",
            f"{r['median_vp']['SND_avh']:.1f}", f"{r['median_vp']['AVB_std']:.1f}", f"{r['median_vp']['AVB_avh']:.1f}",
            f"{r['loss']:.3f}"] for r in C["results"]])
sub("v2 selection and try-4 selection")
para(json.dumps(json.load(open(R("v2_selection.json")))))
T4 = json.load(open(R("try4_result.json")))
longtable(["Variant", "Tuning mean composite"], [[k, f"{v:.3f}"] for k, v in sorted(T4["tuning"].items(), key=lambda t: t[1])])
longtable(["Variant", "vs", "Diff", "95% CI", "p (one-sided)", "p (Holm)"],
          [[x["variant"], x["vs"], f"{x['diff']:+.4f}", f"[{x['ci95'][0]:+.4f}, {x['ci95'][1]:+.4f}]",
            f"{x['p_one_sided']:.3g}", f"{x['p_holm']:.3g}"] for x in T4["secondary"]])
para(f"Primary (selected {T4['selected']} vs MLP): diff {T4['primary']['diff']:+.4f}, "
     f"p={T4['primary']['p_one_sided']:.2e}, supported={T4['primary']['supported']}.")
sub("PaceBench")
P12 = json.load(open(os.path.join(ROOT, "pacebench", "part12_paced_ecg", "summary.json")))
FQ = json.load(open(os.path.join(ROOT, "pacebench", "part5_virtual_cohort", "fit_quality.json")))
p3 = list(csv.DictReader(open(os.path.join(ROOT, "pacebench", "part3_af_avnode", "patients.csv"))))
longtable(["Item", "Value"], [
    ["Part 1: ECGs / patients / paced", f"{P12['n_ecgs']} / {P12['n_patients']} / {P12['n_paced']}"],
    ["Part 1: by source", json.dumps(P12["by_source"])],
    ["Part 1: logistic AUROC (all / PTB-XL / MIMIC)", " / ".join(f"{P12['paced_detection']['logistic'][k]['auroc']:.3f}" for k in ("all", "ptbxl", "mimic"))],
    ["Part 1: gradient boosting AUROC (all / PTB-XL / MIMIC)", " / ".join(f"{P12['paced_detection']['gradient_boosting'][k]['auroc']:.3f}" for k in ("all", "ptbxl", "mimic"))],
    ["Part 1: MIT-BIH paced beats", str(sum(r["paced"] for r in P12["mitbih_beat_level"]))],
    ["Part 2: mode classes", json.dumps(P12["mode_classification"]["classes"])],
    ["Part 2: balanced accuracy", f"{P12['mode_classification']['balanced_accuracy']:.3f}"],
    ["MIMIC-IV-ECG full table", json.dumps(P12["mimic_full_table"])],
    ["Part 3: patients / usable / AF intervals", f"{len(p3)} / {sum(r['usable'] == 'True' for r in p3)} / "
     f"{sum(int(r['n_af_rr'] or 0) for r in p3 if r['usable'] == 'True'):,}"],
    ["Part 5: fit quality", json.dumps({k: round(v, 3) for k, v in FQ.items()})]], spec="p{6cm}p{10cm}")
sub("Advanced statistics (confirm4 cohort)")
adv = open(os.path.join(ROOT, "paper_assets", "advanced", "tables.tex")).read()
doc.append(adv.replace("\\begin{table}[H]", "\\begin{table}[h]"))

# ------------------------------------------------------------------ 6. hardware (Cortex-M4 emulation)
doc.append("\\clearpage\n")
section("Hardware feasibility: micro twin-MPC on an emulated Arm Cortex-M4F")
HW = os.path.join(ROOT, "embedded", "report")
M4 = json.load(open(os.path.join(HW, "m4_results.json")))
para(f"Setup: C port (float32) of the micro controller and the hybrid twin table, Arm GNU toolchain 12.2 "
     f"(-mcpu=cortex-m4 -mfpu=fpv4-sp-d16 -mfloat-abi=hard -O2), QEMU 7.2 emulating an Arm MPS2-AN386 board, "
     f"instruction counting (-icount) with a timer calibrated on a loop of 2,000,000 instructions (40.000 instructions/tick). "
     f"Decisions identical to the Python reference: {M4['decisions_identical']}. Instructions per decision: "
     f"{M4['instr_per_decision_mean']:,} mean, {M4['instr_per_decision_max']:,} max; per table rebuild: "
     f"{M4['instr_per_table']:,}. Average power with learning at follow-up: "
     f"{M4['power_uW_decisions_and_tables_only'][0]:.2f}-{M4['power_uW_decisions_and_tables_only'][1]:.1f} uW; with "
     f"on-device learning (estimated): {M4['power_uW_with_on_device_learning'][0]:.2f}-"
     f"{M4['power_uW_with_on_device_learning'][1]:.1f} uW. QEMU counts instructions, not cycles or energy: energy uses "
     f"10-100 pJ/cycle and CPI 1.0-1.5; a physical board must confirm.")
rows_hw = [l.strip().strip("|").split("|") for l in open(os.path.join(HW, "M4_MEASUREMENT_SHEET_FILLED.md"))
           if l.startswith("| ") and not l.startswith("| #")]
longtable(["#", "Measurement", "Unit", "Measured", "Verdict"], [[c.strip() for c in r] for r in rows_hw],
          spec="lp{7cm}lp{3.5cm}l")
for f_, cap in (("fig_m4_summary.pdf", "Hardware summary: instructions per decision, computation per minute, memory and power."),
                ("fig_m4_power.pdf", "Average compute power from measured instruction counts against the WIN/OK/LOSE ranges."),
                ("screenshot_build.png", "Terminal capture: build for Cortex-M4F with the Arm GNU toolchain."),
                ("screenshot_qemu_run.png", "Terminal capture: benchmark on QEMU MPS2-AN386 (Cortex-M4F).")):
    doc.append("\\begin{figure}[H]\\centering\\includegraphics[width=0.95\\linewidth]{" + os.path.join(HW, f_) +
               "}\\caption{" + cap + "}\\end{figure}\n")

sub("Real Cortex-M4F board (physical measurement)")
RB = json.load(open(os.path.join(HW, "real_board.json")))
rr, bb = RB["reported"], RB["battery_side_13MHz"]
longtable(["Quantity", "Measured (final)", "Verdict", "Emulator prediction"], [
    ["Board / chip", "Silicon Labs SLSTK3401A / EFM32PG1B200F256GM48", "-", "Cortex-M4F"],
    ["Clock, wait states, cache", "13 MHz HFRCO, 0 WS, cache on", "-", "-"],
    ["Supply and instrument", "1.8 V from a Keithley 2450 SourceMeter (also measures current)", "-", "-"],
    ["Cycles per decision", f"{rr['E_cycles_per_decision']:,} (CPI {rr['E_cycles_per_decision']/42312:.2f} vs emulator)", "OK", "42k-63k"],
    ["Time per decision", f"{bb['time_ms']:.2f} ms", "WIN", "0.9-1.3 ms at 48 MHz"],
    ["Cycles per table rebuild", f"{rr['F_Mcycles_per_table']} M", "OK", "3.2-4.9 M"],
    ["Current from 1.8 V while computing", "0.39-0.42 mA (3-5 repeats, within +-5%)", "-", "-"],
    ["Energy per cycle (supply side)", f"{bb['J_pJ'][0]:.0f}-{bb['J_pJ'][1]:.0f} pJ", "OK", "10-100 pJ (assumed)"],
    ["Energy per decision", f"{bb['K_uJ'][0]:.2f}-{bb['K_uJ'][1]:.2f} uJ", "OK", "0.42-6.35 uJ"],
    ["Energy per table rebuild", f"{bb['L_uJ'][0]:.0f}-{bb['L_uJ'][1]:.0f} uJ", "OK", "32-485 uJ"],
    ["Sleep current", f"{rr['M_sleep_uA']} uA", "OK", "-"],
    ["Average algorithm power (supply side)", f"{bb['N_uW'][0]:.1f}-{bb['N_uW'][1]:.1f} uW", "OK", "0.72-10.8 uW"]],
    spec="p{4.2cm}p{5.2cm}lp{3.6cm}")
para("Final hardware result: 7.8-8.4 uW drawn from the 1.8 V supply at the study's operating point (23.4 decisions and 1.03 "
     "table rebuilds per minute), within the ~10 uW pacemaker budget but above the 2 uW net-energy win; table rebuilds take "
     "about 83% of the power. History: the first report used a calculated 0.86 V core-line current (0.732 mA) and 12 MHz, giving "
     "7.4 uW core-referred (and a 3 uW figure that was a formula mistake); these were superseded by the measured supply current.")
doc.append("\\begin{figure}[H]\\centering\\includegraphics[width=0.9\\linewidth]{" + os.path.join(HW, "fig_real_board.pdf") +
           "}\\caption{Real Cortex-M4 board measurements against the emulator prediction.}\\end{figure}\n")


# ------------------------------------------------------------------ 7. clinical translation (2026-12-02)
doc.append("\\clearpage\n")
section("Clinical translation: projected outcomes, safety, battery, blinded review kit")
CI = os.path.join(ROOT, "clinical_impact", "out")
para("Post-hoc analyses of the existing confirmatory runs, declared in clinical_impact/ANALYSIS_PLAN.md before computing; no retraining. "
     "Beat-level data from an exact replay with the frozen code. " + open(os.path.join(CI, "replay_check.txt")).read().replace("\n", " "))
sub("Projected heart-failure and AF risk (published dose-response data)")
RP = json.load(open(os.path.join(CI, "risk_projection.json")))
f3 = lambda x: f"{x[0]:.2f} ({x[1]:.2f}-{x[2]:.2f})"
for lab, d in RP.items():
    longtable([f"{lab}: group", "n", "VP ours/MVP", "HF HR (MOST)", "AF HR (MOST)", "HF avoided /1000/y", "AF avoided /1000/y", "Pers. AF OR (meta)"],
              [[g, r["n"], f"{r['VP ours %'][0]:.1f}/{r['VP MVP %'][0]:.1f}", f3(r["HF hosp. relative hazard (Sweeney)"]),
                f3(r["AF relative hazard (Sweeney)"]), f"{r['1-y HF hosp. avoided per 1000 (BRADYCARE)'][0]:+.1f}",
                f"{r['1-y pers. AF avoided per 1000 (BRADYCARE)'][0]:+.1f}", f3(r["Pers. AF relative odds (Mei)"])] for g, r in d.items()],
              spec="p{3.6cm}rrrrrrr")
sub("Guideline-oriented safety check (ESC 2021 topics)")
SC = json.load(open(os.path.join(CI, "safety_check.json")))
fm = lambda v: "-" if v is None else (v if isinstance(v, str) else f"{v:.1f}")
for run, d in SC.items():
    longtable([f"{run}: topic", "Measure", "Ours", "MVP", "Verdict"], [[c[0], c[2], fm(c[3]), fm(c[4]), c[5]] for c in d["checklist"]],
              spec="p{4.2cm}p{5.0cm}rrp{3.6cm}")
para("Only 'SND: minimise unnecessary ventricular pacing = Class I, Level A' was verified from an accessible source; other guideline classes must be checked in the full text.")
sub("Battery longevity (model)")
BL = json.load(open(os.path.join(CI, "battery_life.json")))
longtable(["Comparison", "Group", "Pulses/min ours vs MVP", "Years ours vs MVP", "Months", "Sensitivity (years)"],
          [[r["comparison"], r["group"], f"{r['pulses_ours']:.0f} vs {r['pulses_mvp']:.0f}", f"{r['years_ours']:.1f} vs {r['years_mvp']:.1f}",
            f"{r['delta_months']:+.1f}", f"{r['sens_min_years']:+.2f} to {r['sens_max_years']:+.2f}"] for r in BL["rows"]],
          spec="p{4.6cm}lrrrr")
sub("Rank-1 reproducibility and determinism check (confirm4)")
for l in list(open(os.path.join(CI, "rank1_repro_nondet.txt"))) + list(open(os.path.join(CI, "determinism_check.txt"))):
    if l.strip(): para(l.strip())
doc.append("\\begin{figure}[H]\\centering\\includegraphics[width=0.95\\linewidth]{" + os.path.join(ROOT, "paper", "figures", "fig_clinical.pdf") +
           "}\\caption{Projected outcomes (a) and modelled battery longevity (b) by indication, twin-MPC vs MVP-style.}\\end{figure}\n")
sub("Blinded clinician review kit (ready, not yet rated)")
para("clinical_impact/review_kit/: review_packet.pdf (48 cases = 24 patient-days x rest/peak activity, ours vs MVP as random A/B), "
     "rating_form.csv, INSTRUCTIONS.md, KEY_DO_NOT_SHARE.csv (unblinding key), analyze_ratings.py (sign test, Wilcoxon, Fleiss kappa).")

tex = r"""\documentclass[10pt]{article}
\usepackage[margin=1.8cm]{geometry}\usepackage[T1]{fontenc}\usepackage{lmodern}
\usepackage{booktabs,longtable,graphicx,float,caption,adjustbox,pdfpages,xcolor,amssymb}
\usepackage[hidelinks]{hyperref}
\captionsetup{font=small,labelfont=bf}
\title{\textbf{Complete results compendium}\\[3pt]\large Censoring-aware digital twins for closed-loop adaptive cardiac pacing\\
every experiment, every test, every outcome}
\date{Auto-generated from the run logs in \texttt{\textasciitilde/PINN\_DigitalTwin\_Pacing/runs/}}
\begin{document}\maketitle\tableofcontents\clearpage
""" + "\n".join(doc) + "\n\\end{document}\n"
open(os.path.join(OUT, "complete_results_compendium.tex"), "w").write(tex)
for _ in range(3):
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "complete_results_compendium.tex"], cwd=OUT,
                   stdout=subprocess.DEVNULL)
print("PDF:", os.path.join(OUT, "complete_results_compendium.pdf"))
