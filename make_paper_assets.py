"""Build every table and figure for the manuscript from the saved run files.

Run:  ~/ml-env/bin/python make_paper_assets.py      ->  paper_assets/
Seed-level numbers: mean +- SD over the 5 cohort seeds (each seed = 120 virtual patients).
Statistics: paired Wilcoxon over patient-days (n = 600), Holm-corrected.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import wilcoxon

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "paper_assets")
os.makedirs(OUT, exist_ok=True)
R = lambda *p: os.path.join(ROOT, "runs", *p)

VERSION = os.environ.get("ASSETS", "v2")
OURS = "MPC-PINN (ours)"
CLIN = "MVP (AVD 350 ms)" if VERSION == "v2" else "DDDR+AVsearch"
FINAL = "final_v2" if VERSION == "v2" else "final_5seed"
ROB = ([("rob_v2_base", "No sensing errors"), ("rob_v2_us10", "10% atrial undersensing"),
        ("rob_v2_us30", "30% atrial undersensing"), ("rob_v2_drift", "AV node worsens at min 12")] if VERSION == "v2" else
       [("e0_base", "No sensing errors"), ("e1_undersense10", "10% atrial undersensing"),
        ("e1_undersense30", "30% atrial undersensing"), ("e2_drift", "AV node worsens at min 12")])
COL = {OURS: "#257de0", "MPC-MLP twin": "#f47230", "MPC-physics twin": "#00b894", CLIN: "#7a7a7a",
       "DDDR": "#b0b0b0", "Oracle MPC": "#191919"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#ececec", "grid.linewidth": 0.8, "axes.axisbelow": True,
                     "savefig.dpi": 300, "font.family": "sans-serif"})


def rows(tag):
    return [json.loads(l) for l in open(R(tag, "results.jsonl"))]


def cohort(r):
    return r["seed"] // 10007 - 1000


def seed_stats(rs, ctrl, m):
    by = {}
    for r in rs:
        if r["ctrl"] == ctrl and r.get(m) is not None and not (isinstance(r[m], float) and np.isnan(r[m])):
            by.setdefault(cohort(r), []).append(r[m])
    v = np.array([np.mean(x) for x in by.values()])
    return v.mean(), v.std(ddof=1) if len(v) > 1 else 0.0, len(v)


def paired(rs, a, b, m, alt="two-sided"):
    A = {(r["pid"], r["seed"]): r[m] for r in rs if r["ctrl"] == a}
    B = {(r["pid"], r["seed"]): r[m] for r in rs if r["ctrl"] == b}
    k = sorted(set(A) & set(B))
    x, y = np.array([A[i] for i in k]), np.array([B[i] for i in k])
    if np.allclose(x, y):
        return float((x - y).mean()), 1.0, len(k)
    return float((x - y).mean()), float(wilcoxon(x, y, alternative=alt).pvalue), len(k)


def holm(ps):
    order = np.argsort(ps)
    adj = np.empty(len(ps))
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, ps[i] * (len(ps) - rank)))
        adj[i] = run
    return adj


def fp(p):
    return "<1e-10" if p < 1e-10 else f"{p:.2g}"


md, tex = [], []


def table(title, header, body, note=""):
    md.append(f"### {title}\n\n| " + " | ".join(header) + " |\n|" + "---|" * len(header))
    for b in body:
        md.append("| " + " | ".join(b) + " |")
    if note:
        md.append(f"\n{note}")
    md.append("")
    esc = lambda s: s.replace("%", r"\%").replace("±", r"$\pm$").replace("_", r"\_").replace("<", r"$<$").replace("&", r"\&")
    tex.append(r"\begin{table}[t]\centering\small" + "\n" + rf"\caption{{{esc(title)}}}" + "\n"
               + r"\begin{tabular}{l" + "r" * (len(header) - 1) + "}\n\\toprule\n"
               + " & ".join(esc(h) for h in header) + r" \\" + "\n\\midrule\n"
               + "\n".join(" & ".join(esc(c) for c in b) + r" \\" for b in body)
               + "\n\\bottomrule\n\\end{tabular}\n" + (rf"\\[2pt]{{\footnotesize {esc(note)}}}" if note else "")
               + "\n\\end{table}\n")


# ============================================================ main results
F = rows(FINAL)
S = json.load(open(R(FINAL, "status.json")))
ctrls = [c for c in S["controllers"] if c in S["agg"]]
order = sorted(ctrls, key=lambda c: S["agg"][c]["score"])
p_vs_clin = holm([paired(F, c, CLIN, "score")[1] if c != CLIN else 1.0 for c in order])
body = []
for c, padj in zip(order, p_vs_clin):
    cells = [c]
    for m, d in (("deficit", 3), ("vpace_pct", 1), ("sync_pct", 1), ("pulses_pm", 1), ("score", 3)):
        mu, sd, _ = seed_stats(F, c, m)
        cells.append(f"{mu:.{d}f} ± {sd:.{d}f}")
    cells.append("–" if c == CLIN else fp(padj))
    body.append(cells)
table("Table 1. Closed-loop results, 600 virtual patient-days (5 seeds x 6 diseases x 20 patients)",
      ["Pacemaker", "Flow deficit", "V-paced %", "AV sync %", "Pulses/min", "Composite", f"p vs {CLIN} (Holm)"],
      body, "Mean ± SD over the 5 cohort seeds; lower is better except AV sync. No controller produced a pause > 2 s. "
            "Composite = 30*deficit + V-paced fraction + 0.004*pulses/min (fixed before any run).")

# ============================================================ twin comparison
EX = [json.loads(l) for l in open(R(FINAL, "extrap.jsonl"))] if os.path.exists(R(FINAL, "extrap.jsonl")) \
    else json.load(open(R(FINAL, "extrap.json")))
twin_rows = []
pmap = {}
for r in F:
    if "twin_params" in r:
        pmap[r["ctrl"]] = r["twin_params"]
exkey = {"MPC-physics twin": "physics", "MPC-MLP twin": "mlp", "MPC-PINN no-censoring": "pinn_naive", OURS: "pinn"}
for c in [x for x in ("MPC-physics twin", "MPC-MLP twin", "MPC-MLP twin +robust", "MPC-GRU twin",
                      "MPC-PINN v1 (no history/data-aware)", "MPC-PINN v1", "MPC-PINN (ours) w/o ensemble",
                      "MPC-PINN no-censoring", OURS) if x in S["agg"]]:
    cells = [c, str(pmap.get(c, "–"))]
    for m, d in (("score", 3), ("early_score", 3), ("brier", 4)):
        mu, sd, _ = seed_stats(F, c, m)
        cells.append(f"{mu:.{d}f} ± {sd:.{d}f}")
    k = exkey.get(c)
    if k:
        q = np.array([e[k]["q_mae_unseen"] for e in EX])
        cm = np.array([e[k]["c_mae_unseen_ms"] for e in EX], float)
        cells += [f"{q.mean():.3f}", f"{np.nanmean(cm):.0f}"]
    else:
        cells += ["–", "–"]
    twin_rows.append(cells)
tests = [("Composite: ours vs MLP twin", paired(F, OURS, "MPC-MLP twin", "score")),
         ("Composite: ours vs physics twin", paired(F, OURS, "MPC-physics twin", "score")),
         ("First 5 min: ours vs physics twin", paired(F, OURS, "MPC-physics twin", "early_score")),
         ("Composite: ours vs no-censoring", paired(F, OURS, "MPC-PINN no-censoring", "score"))]
x = np.array([e["pinn"]["q_mae_unseen"] for e in EX])
y = np.array([e["mlp"]["q_mae_unseen"] for e in EX])
tests.append(("Unseen |q| error: ours vs MLP", (float((x - y).mean()), float(wilcoxon(x, y).pvalue), len(x))))
table("Table 2. Twin comparison inside the same MPC",
      ["Twin", "Params", "Composite", "First 5 min", "Brier (1-step)", "Unseen |q| err", "Unseen c err (ms)"],
      twin_rows, "Unseen-regime test: twins learned from 5 min of slow pacing at rest, evaluated at shorter recovery "
                 "times never observed (120 patients). Paired tests (mean diff, p, n): "
                 + "; ".join(f"{n}: {d:+.4f}, p={fp(p)}, n={k}" for n, (d, p, k) in tests) + ".")

# ============================================================ per disease
dis_rows = []
for dis in ("SND", "AVB1", "MobitzI", "MobitzII", "CHB", "BTS_AF"):
    sub = [r for r in F if r["disease"] == dis]
    cells = [dis]
    for c in (CLIN, "MPC-MLP twin", OURS, "Oracle MPC"):
        a = np.mean([r["deficit"] for r in sub if r["ctrl"] == c])
        v = np.mean([r["vpace_pct"] for r in sub if r["ctrl"] == c])
        cells.append(f"{a:.3f} / {v:.0f}%")
    d, p, n = paired(sub, OURS, CLIN, "score")
    cells.append(fp(p))
    dis_rows.append(cells)
table("Table 3. Results by disease (flow deficit / % V-paced), 100 patient-days each",
      ["Disease", "DDDR+AVsearch", "MLP twin", "PINN (ours)", "Oracle", "p ours vs clinical"], dis_rows,
      "In 1st-degree AV block the MPC chooses to pace more because atrial kick at a 150 ms AV delay outweighs the "
      "dyssynchrony penalty; this trade-off must be discussed.")

# ============================================================ embedded / energy
import importlib.util
spec = importlib.util.spec_from_file_location("eb", os.path.join(ROOT, "energy_budget.py"))
eb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(eb)
saved = S["agg"]["DDDR"]["pulses_pm"] - S["agg"]["Micro MPC-PINN (ours)"]["pulses_pm"]
E = eb.main(saved)
emb_rows = []
for c in ("Micro MPC-physics", "Micro MPC-MLP", "Micro MPC-PINN (ours)", CLIN, OURS):
    mu, sd, _ = seed_stats(F, c, "score")
    v, _, _ = seed_stats(F, c, "vpace_pct")
    emb_rows.append([c, f"{mu:.3f} ± {sd:.3f}", f"{v:.1f}", f"{S['agg'][c]['pulses_pm']:.1f}"])
mt = [(b, paired(F, "Micro MPC-PINN (ours)", b, "score")) for b in ("Micro MPC-MLP", "Micro MPC-physics", CLIN)]
table("Table 4. Pacemaker-budget (micro) MPC: 15 local candidates, horizon 4, 2 samples, learning every 1000 beats",
      ["Controller", "Composite", "V-paced %", "Pulses/min"], emb_rows,
      "Micro PINN vs: " + "; ".join(f"{b}: {d:+.3f}, p={fp(p)}" for b, (d, p, n) in mt) + ".")
table("Table 5. Analytical energy budget (order of magnitude)",
      ["Configuration", "Rollouts/decision", "Mcycles/min", "Power at 10 pJ/cycle (uW)", "Power at 100 pJ/cycle (uW)"],
      [[r["name"], str(r["rollouts_per_decision"]), f"{r['Mcycles_per_min']:.1f}", f"{r['uW_at_10pJ']:.2f}",
        f"{r['uW_at_100pJ']:.1f}"] for r in E["configs"]],
      f"Pulse energy saved by micro PINN vs DDDR: {saved:.1f} pulses/min = {E['pulse_energy_saved_uW']:.2f} uW "
      "(5 uJ/pulse). A pacemaker draws about 10 uW in total. Only the micro configuration is compatible with an implant.")

# ============================================================ robustness
rob = []
for tag, label in ROB:
    rr = rows(tag)
    s = json.load(open(R(tag, "status.json")))["agg"]
    cells = [label] + [f"{s[c]['score']:.3f}" for c in (CLIN, "MPC-physics twin", "MPC-MLP twin", OURS)]
    for b in ("MPC-MLP twin", "MPC-physics twin"):
        d, p, n = paired(rr, OURS, b, "score")
        cells.append(f"{d:+.3f} (p={fp(p)})")
    rob.append(cells)
table("Table 6. Robustness (separate cohorts, seeds 11-13, 180 patient-days per condition): composite score",
      ["Condition", "DDDR+AVsearch", "Physics twin", "MLP twin", "PINN (ours)", "Ours - MLP", "Ours - physics"], rob,
      "Real QRS detection misses 0.28% of beats (MIT-BIH), so 10% and 30% undersensing are deliberate stress tests.")

# ============================================================ real data
M = json.load(open(R("realdata", "mitdb_sensing.json")))
L = json.load(open(R("realdata", "ltaf_summary.json")))
RS = json.load(open(R("realdata", "sim_realism.json")))
real_rows = [[k, str(M[k]["records"]), str(M[k]["beats"]), f"{100*M[k]['sensitivity']:.2f}", f"{100*M[k]['ppv']:.2f}",
              f"{M[k]['worst_record_missed_pct']:.1f}", f"{M[k]['jitter_ms']:.1f}"] for k in ("non_paced", "paced", "all")]
table("Table 7. Sensing on MIT-BIH Arrhythmia (GQRS vs cardiologist annotations, 150 ms window)",
      ["Records", "n", "Beats", "Se %", "PPV %", "Worst record missed %", "Jitter SD (ms)"], real_rows)
lt = []
for t, lab in (("T1", "T1 chronological (first half -> second half)"), ("T2", "T2 unseen fastest AF")):
    lt.append([lab] + [f"{L[f'{t}_{m}_nll'][0]:.3f} / {L[f'{t}_{m}_mae_ms'][0]:.0f}" for m in ("physics", "mlp", "hybrid")]
              + [f"{h['mean_diff']:+.3f}, p={fp(h['p'])}, won {h['patients_won']}" for h in L["tests"][t]])
table(f"Table 8. Real AV-node prediction in AF, LTAFDB ({L['n_patients']} patients; NLL per beat / MAE ms, lower is better)",
      ["Split", "Physics", "MLP", "Hybrid (ours)", "Hybrid vs MLP", "Hybrid vs physics"], lt,
      "Pre-registered (realdata/PREREGISTRATION.md). Hypotheses H1 and H3 (hybrid beats MLP) were NOT supported; "
      "H4 (hybrid beats physics, chronological) was supported.")
table("Table 9. Simulator realism: AF in simulated brady-tachy patients vs real LTAFDB AF",
      ["Source", "n", "Mean RR p5 / p50 / p95 (s)", "RR CV p5 / p50 / p95"],
      [[k, str(RS[k]["n"]), " / ".join(f"{v:.2f}" for v in RS[k]["mean_rr_pct"][::2]),
        " / ".join(f"{v:.2f}" for v in RS[k]["cv_pct"][::2])] for k in ("real", "sim")])

# ============================================================ extended statistics
from scipy.stats import friedmanchisquare


def ext_stats(rs, a, b, m, margin=None, nboot=4000):
    A = {(r["pid"], r["seed"]): r for r in rs if r["ctrl"] == a}
    B = {(r["pid"], r["seed"]): r for r in rs if r["ctrl"] == b}
    k = sorted(set(A) & set(B))
    d = np.array([A[i][m] - B[i][m] for i in k])
    g = np.random.default_rng(0)
    boot = [d[g.integers(0, len(d), len(d))].mean() for _ in range(nboot)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    cliff = float(np.mean(np.sign(-d)))           # + means `a` better (lower)
    seeds = {}
    for i, key in enumerate(k):
        seeds.setdefault(cohort(A[key]), []).append(d[i])
    fav = sum(np.mean(v) < 0 for v in seeds.values())
    p = float(wilcoxon(d).pvalue) if not np.allclose(d, 0) else 1.0
    tost = ""
    if margin is not None:
        p1 = float(wilcoxon(d + margin, alternative="greater").pvalue)
        p2 = float(wilcoxon(d - margin, alternative="less").pvalue)
        tost = f"equivalent within ±{margin} (TOST p={fp(max(p1, p2))})" if max(p1, p2) < 0.05 else "not shown equivalent"
    return [f"{d.mean():+.3f}", f"[{lo:+.3f}, {hi:+.3f}]", f"{cliff:+.2f}", f"{fav}/{len(seeds)}", fp(p), tost]


comps = [(f"Ours vs {CLIN} (composite)", OURS, CLIN, "score", None),
         (f"Ours vs {CLIN} (flow deficit)", OURS, CLIN, "deficit", None),
         (f"Ours vs {CLIN} (% V-paced)", OURS, CLIN, "vpace_pct", None),
         ("Ours vs no-censoring ablation", OURS, "MPC-PINN no-censoring", "score", None),
         ("Ours vs MLP twin", OURS, "MPC-MLP twin", "score", 0.10),
         ("Ours vs physics twin", OURS, "MPC-physics twin", "score", 0.10),
         ("Ours vs physics twin (first 5 min)", OURS, "MPC-physics twin", "early_score", None),
         ("Micro ours vs micro MLP", "Micro MPC-PINN (ours)", "Micro MPC-MLP", "score", None),
         ("Micro ours vs micro physics", "Micro MPC-PINN (ours)", "Micro MPC-physics", "score", None)]
if "MPC-GRU twin" in S["agg"]:
    comps.append(("Ours vs GRU twin", OURS, "MPC-GRU twin", "score", 0.10))
if "MPC-PINN v1" in S["agg"]:
    comps.append(("Ours (v2 ensemble) vs PINN v1", OURS, "MPC-PINN v1", "score", 0.10))
srows = [[n] + ext_stats(F, a, b, m, mg) for n, a, b, m, mg in comps]
tw = [c for c in ("MPC-physics twin", "MPC-MLP twin", "MPC-GRU twin", "MPC-PINN v1 (no history/data-aware)",
                  "MPC-PINN v1", OURS) if c in S["agg"]]
keys = sorted({(r["pid"], r["seed"]) for r in F})
mat = {c: {(r["pid"], r["seed"]): r["score"] for r in F if r["ctrl"] == c} for c in tw}
fr = friedmanchisquare(*[[mat[c][k] for k in keys] for c in tw])
table("Table 10. Statistical robustness of the key comparisons (600 paired patient-days)",
      ["Comparison", "Mean diff", "Bootstrap 95% CI", "Cliff's delta", "Seeds favouring ours", "Wilcoxon p", "Equivalence"],
      srows, f"Negative difference / positive Cliff's delta = ours better. Equivalence margin 0.10 was fixed before the "
             f"confirmatory run (non-inferiority rule S1/S2). Friedman test across the {len(tw)} full-MPC twins ({', '.join(tw)}): "
             f"chi2={fr.statistic:.1f}, p={fp(fr.pvalue)}.")

# ============================================================ AF twin v3: development and confirmation
DEV = json.load(open(R("af2_ltafdb", "summary.json")))
CF = json.load(open(R("af2_afdb", "confirmatory.json")))
labels = {"exg_physics": "Ex-Gaussian physics", "exg_mlp": "Black-box MLP", "haz_physics": "Hazard physics",
          "haz_mlp": "Hazard MLP", "haz_hybrid": "Hazard hybrid", "hazs_physics": "Scale-equivariant physics",
          "hazs_mlp": "Scale-equivariant MLP", "hazs_hybrid": "Scale-equivariant hybrid (ours)"}
dv = []
for k, lab in labels.items():
    a1, a2 = DEV["tasks"]["T1"]["models"][k], DEV["tasks"]["T2"]["models"][k]
    b1, b2 = CF["models"][f"T1_{k}"], CF["models"][f"T2_{k}"]
    dv.append([lab, str(a1["n_params"]), f"{a2['nll_median']:+.3f} / {a2['mae_ms']:.0f} / {a2['cov90']:.2f}",
               f"{b2['nll_median']:+.3f} / {b2['mae_ms']:.0f} / {b2['cov90']:.2f}"])
table(f"Table 11. AF twin on unseen fastest AF (T2): development on LTAFDB (n={DEV['n_patients']}) vs confirmation on "
      f"AFDB (n={CF['n_patients']}); median NLL / MAE ms / 90% interval coverage",
      ["Model", "Params", "LTAFDB (development)", "AFDB (confirmation, never seen)"], dv,
      "Designs were chosen on LTAFDB only; AFDB was downloaded after the plan and code hashes were frozen "
      "(realdata/PREREGISTRATION_AFDB.md).")
table("Table 12. Pre-registered confirmatory hypotheses on AFDB (one-sided paired Wilcoxon, Holm across 7)",
      ["ID", "Claim", "Median diff [95% CI]", "Cliff's delta", "Patients won", "p (Holm)", "Result"],
      [[h["id"], f"{h['task']} {h['metric']}: {h['ours']} < {h['vs']}",
        f"{h['median_diff']:+.3f} [{h['ci95'][0]:+.3f}, {h['ci95'][1]:+.3f}]", f"{h['cliffs_delta']:+.2f}", h["wins"],
        fp(h["p_holm"]), "supported" if h["supported"] else "not supported"] for h in CF["confirmatory"]],
      "Only H6 (the neural residual improves on pure physics) replicated. Scale equivariance gave the lowest point "
      "error and best calibration on AFDB, but not a better likelihood; the black-box MLP had better NLL in 14/19 patients.")

if VERSION == "v2":
    CALJ = json.load(open(R("sim_calibration.json")))
    ch = CALJ["chosen"]
    snd = lambda c: float(np.median([r["vpace_pct"] for r in F if r["ctrl"] == c and r["disease"] == "SND"]))
    table("Table 13. Simulator calibration against real-world ventricular pacing (BRADYCARE I+II, Arnold et al. 2023)",
          ["Sinus node disease, median % V-paced", "Real world (n=1,177)", "Calibration cohort", "Final v2 cohort (unseen)"],
          [["Standard fixed AV delay", "44", f"{ch['median_vp']['SND_std']:.1f}", f"{snd('DDD (AVD 180 ms)'):.1f}"],
           ["AV hysteresis / MVP-style", "3", f"{ch['median_vp']['SND_avh']:.1f}", f"{snd('MVP (AVD 400 ms)'):.1f}"],
           ["Twin-MPC (ours)", "-", "-", f"{snd(OURS):.1f}"]],
          f"Calibrated parameters: healthy AV-node ERP {ch['erp'][0]*1000:.0f}-{ch['erp'][1]*1000:.0f} ms, cycle-length "
          f"dependence {ch['kcl']}. AV-block targets were not fitted (case mix differs: our AV-block scenarios include 25% "
          "complete heart block).")
    tail = []
    for c in order:
        a_ = S["agg"][c]
        tail.append([c, f"{a_['score']:.3f}", f"{a_['score_cvar10']:.3f}", f"{a_['deficit_p99']:.3f}"])
    table("Table 14. Tail risk: worst-case patients (lower is better)",
          ["Pacemaker", "Mean composite", "CVaR10 (mean of worst 10% patient-days)", "99th-percentile flow deficit"], tail)

open(os.path.join(OUT, "tables.md"), "w").write("\n".join(md))
open(os.path.join(OUT, "tables.tex"), "w").write("% needs \\usepackage{booktabs}\n" + "\n".join(tex))


# ============================================================ figures
def save(fig, name):
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"), bbox_inches="tight")
    plt.close(fig)


# Fig 1: composite per controller
fig, ax = plt.subplots(figsize=(6.2, 4.2))
vals = [seed_stats(F, c, "score") for c in order]
y = np.arange(len(order))[::-1]
ax.barh(y, [v[0] for v in vals], xerr=[v[1] for v in vals], height=0.62,
        color=[COL[OURS] if "(ours)" in c else COL[CLIN] if c == CLIN else "#2b2b2b" if c == "Oracle MPC"
               else "#c9c9c4" for c in order],
        error_kw=dict(lw=0.8, capsize=2))
ax.set_yticks(y, order)
for yi, v in zip(y, vals):
    ax.text(v[0] + v[1] + 0.08, yi, f"{v[0]:.2f}", va="center", fontsize=8)
ax.set_xlabel("Composite score (lower is better), mean ± SD over 5 seeds")
ax.set_title("All pacemakers on the identical 600 patient-days", loc="left", fontsize=10)
ax.grid(axis="y", visible=False)
save(fig, "fig1_composite")

# Fig 2: example day
tr = S["trace"]
fig, axs = plt.subplots(2, 1, figsize=(6.2, 4.4), sharex=True)
for c in (CLIN, "DDDR", OURS):
    if c in tr["series"]:
        a = np.array(tr["series"][c])
        lab = c + ("" if c != OURS else "")
        axs[0].plot(a[:, 0] / 60, a[:, 1], color=COL[c], lw=1.6, label=lab)
        axs[1].plot(a[:, 0] / 60, a[:, 2], color=COL[c], lw=1.6)
axs[1].axhline(1.0, color="#555", lw=0.8, ls="--")
axs[0].set_ylabel("Heart rate (bpm)")
axs[1].set_ylabel("Cardiac output / need")
axs[1].set_xlabel("Time (min): rest, walk, exercise, recovery")
axs[0].legend(frameon=False, fontsize=8, ncol=3, loc="upper left")
axs[0].set_title(f"Example patient {tr['pid']} (sinus node disease), same day under three pacemakers", loc="left", fontsize=10)
save(fig, "fig2_example_day")

# Fig 3: unseen regime curve
# example chosen by rule (not cherry-picked): patients whose unseen region contains the block point;
# take the one with the MEDIAN (PINN - MLP) unseen error
cand = []
for e in EX:
    Rg_ = np.array(e["curves"]["R"]); tq = np.array(e["curves"]["true_q"])
    un = Rg_ < e["r_lo"]
    if e["r_lo"] > 0.3 and un.any() and tq[un].min() < 0.1 and tq[un].max() > 0.9:
        cand.append((e["pinn"]["q_mae_unseen"] - e["mlp"]["q_mae_unseen"], e))
cand.sort(key=lambda t: t[0])
med = cand[len(cand) // 2][1]
cv = dict(pid=med["pid"], r_lo=med["r_lo"], **med["curves"])
fig3_note = f"example = median of {len(cand)} eligible patients"
fig, ax = plt.subplots(figsize=(5.2, 3.4))
Rg = np.array(cv["R"])
ax.axvspan(cv["r_lo"], Rg.max(), color="#efefef", lw=0)
ax.text(cv["r_lo"] + 0.02, 0.45, "seen in\ntraining", fontsize=8, color="#555")
ax.text(0.03, 0.45, "never seen\n(fast pacing)", fontsize=8, color="#555")
ax.plot(Rg, cv["true_q"], color="#191919", lw=2.2, label="true patient")
for k, lab, c in (("mlp", "MLP (black box)", COL["MPC-MLP twin"]), ("physics", "Physics only", COL["MPC-physics twin"]),
                  ("pinn", "PINN (ours)", COL[OURS])):
    ax.plot(Rg, cv[k], color=c, lw=1.8, label=lab)
ax.set_xlabel("Recovery time R since last ventricular beat (s)")
ax.set_ylabel("P(beat conducts through AV node)")
ax.set_title(f"Unseen-regime prediction, patient {cv['pid']} ({fig3_note})", loc="left", fontsize=9)
ax.set_xlim(0, 1.4)
ax.legend(frameon=False, fontsize=8, loc="lower right")
save(fig, "fig3_unseen_regime")

# Fig 4: learning curve
fig, ax = plt.subplots(figsize=(5.2, 3.2))
for c in ("MPC-physics twin", "MPC-MLP twin", "MPC-PINN no-censoring", OURS):
    cur = [r["brier_curve"][:12] for r in F if r["ctrl"] == c and len(r.get("brier_curve", [])) >= 12]
    m = np.mean(cur, 0)
    ax.plot(np.arange(1, 13) * 100, m, color=COL.get(c, "#9887ef"), lw=1.8, marker="o", ms=3,
            label=c.replace("MPC-", ""), ls="--" if "no-censoring" in c else "-")
ax.set_yscale("log")
ax.set_xlabel("Beats since implant")
ax.set_ylabel("One-step Brier score (log)")
ax.set_title("How fast each twin learns the patient", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=8)
save(fig, "fig4_learning_curve")

# Fig 5: per-disease V-pacing
dis = ["SND", "AVB1", "MobitzI", "MobitzII", "CHB", "BTS_AF"]
fig, ax = plt.subplots(figsize=(6.2, 3.2))
w = 0.38
for i, c in enumerate((CLIN, OURS)):
    v = [np.mean([r["vpace_pct"] for r in F if r["ctrl"] == c and r["disease"] == d]) for d in dis]
    ax.bar(np.arange(6) + (i - 0.5) * w, v, width=w - 0.04, color=COL[c], label=c)
ax.set_xticks(np.arange(6), dis)
ax.set_ylabel("Ventricle paced (% of beats)")
ax.legend(frameon=False, fontsize=8)
ax.set_title("Unnecessary ventricular pacing by disease", loc="left", fontsize=10)
save(fig, "fig5_vpacing_by_disease")

# Fig 6: energy budget
fig, ax = plt.subplots(figsize=(5.6, 2.8))
names = ["Full MPC", "Lite MPC", "Micro MPC"]
lo = [r["uW_at_10pJ"] for r in E["configs"]]
hi = [r["uW_at_100pJ"] for r in E["configs"]]
for i in range(3):
    ax.plot([lo[i], hi[i]], [i, i], color=COL[OURS], lw=6, solid_capstyle="round")
ax.axvline(E["pulse_energy_saved_uW"], color="#0a7d24", lw=1.2, ls="--")
ax.text(E["pulse_energy_saved_uW"] * 1.08, 1.5, "pulse energy\nsaved", color="#0a7d24", fontsize=8, va="center")
ax.axvline(10, color="#c62828", lw=1.2, ls=":")
ax.text(11, 0.45, "whole-pacemaker\nbudget (about 10 uW)", color="#c62828", fontsize=8, va="center")
ax.set_xscale("log")
ax.set_yticks(range(3), names)
ax.set_xlabel("Computation power (uW), 10-100 pJ/cycle")
ax.set_title("Can the controller run inside a pacemaker?", loc="left", fontsize=10, pad=8)
ax.set_ylim(-0.6, 2.6)
ax.grid(axis="y", visible=False)
save(fig, "fig6_energy")

# Fig 7: real AF
res = [json.loads(l) for l in open(R("realdata", "ltaf_results.jsonl"))]
res = [r for r in res if "T1_hybrid" in r]
fig, axs = plt.subplots(1, 2, figsize=(6.4, 3.0))
for ax, other, lab in ((axs[0], "physics", "Physics only"), (axs[1], "mlp", "MLP (black box)")):
    a = np.array([r["T1_hybrid"]["nll"] for r in res])
    b = np.array([r[f"T1_{other}"]["nll"] for r in res])
    lim = [min(a.min(), b.min()) - 0.1, max(a.max(), b.max()) + 0.1]
    ax.plot(lim, lim, color="#999", lw=0.8, ls="--")
    ax.scatter(b, a, s=12, color=COL[OURS], edgecolor="white", lw=0.4)
    ax.set_xlabel(f"{lab}: test NLL")
    ax.set_ylabel("Hybrid (ours): test NLL")
    ax.set_title(f"below line = ours better ({(a < b).sum()}/{len(a)})", loc="left", fontsize=9)
fig.suptitle(f"Real AF heartbeat prediction, LTAFDB ({len(res)} patients)", x=0.02, ha="left", fontsize=10)
save(fig, "fig7_real_af")
print("wrote", sorted(os.listdir(OUT)))
