"""Advanced statistical analysis of the confirmatory cohort (runs/confirm4, seeds 27-31, 600 patient-days).

Run: .venv/bin/python advanced_stats.py  ->  paper_assets/advanced/{tables.md, tables.tex, fig*.pdf/png, stats.json}
Analyses (all from saved run logs; no new simulation):
  A1 Friedman test + Nemenyi post-hoc, critical-difference (CD) diagram (Demsar 2006)
  A2 Bayesian signed-rank test with ROPE (Benavoli et al. 2017): P(better), P(practically equivalent), P(worse)
  A3 Linear mixed-effects model: composite ~ controller + (1 | patient-day)
  A4 Subgroup effects (disease, wrong-physics) with bootstrap CIs and a heterogeneity (interaction) test
  A5 Sensitivity of the ranking to the composite weights (100 weightings) + Pareto front
  A6 Rank stability: Kendall's W across seeds and across diseases
  A7 Power: minimum detectable effect at n = 600
  A8 Component ablation ladder
"""
import itertools
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "paper_assets", "advanced")
os.makedirs(OUT, exist_ok=True)
OURS, MLP, CLIN = "PINN+MLP average", "MPC-MLP twin", "MVP (AVD 350 ms)"
NAME = {OURS: "Hybrid ensemble (ours)", MLP: "MLP twin", CLIN: "MVP (clinical)", "MPC-PINN v1": "PINN v1",
        "MPC-GRU twin": "GRU twin", "MPC-physics twin": "Physics twin", "PINN wide-A": "PINN wide-A",
        "PINN wide-B": "PINN wide-B", "PINN wide-A + MLP average": "Wide-A ensemble", "Oracle MPC": "Oracle"}
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#7a7a7a"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 300})

rows = [json.loads(l) for l in open(os.path.join(ROOT, "runs", "confirm4", "results.jsonl"))]
df = pd.DataFrame(rows)
df["key"] = df["pid"] + "|" + df["seed"].astype(str)
df["cohort"] = df["seed"] // 10007 - 1000
REAL = [c for c in df["ctrl"].unique() if c != "Oracle MPC"]
wide = df[df.ctrl.isin(REAL)].pivot(index="key", columns="ctrl", values="score")
meta = df.drop_duplicates("key").set_index("key")[["disease", "misspec", "cohort"]]
res, md, tex = {}, [], []


def table(title, header, body, note=""):
    md.append(f"### {title}\n\n| " + " | ".join(header) + " |\n|" + "---|" * len(header))
    md.extend("| " + " | ".join(b) + " |" for b in body)
    md.append(f"\n{note}\n" if note else "")
    esc = lambda s: (str(s).replace("%", r"\%").replace("±", r"$\pm$").replace("_", r"\_").replace("<", r"$<$")
                     .replace(">", r"$>$").replace("&", r"\&").replace("≥", r"$\geq$").replace("~", r"$\sim$"))
    tex.append(r"\begin{table}[H]\centering\small" + "\n" + rf"\caption{{{esc(title)}}}" + "\n" +
               r"\begin{adjustbox}{max width=\linewidth}\begin{tabular}{l" + "r" * (len(header) - 1) + "}\n\\toprule\n" +
               " & ".join(esc(h) for h in header) + r" \\" + "\n\\midrule\n" +
               "\n".join(" & ".join(esc(c) for c in b) + r" \\" for b in body) +
               "\n\\bottomrule\n\\end{tabular}\\end{adjustbox}\n" + (rf"\\[2pt]{{\footnotesize {esc(note)}}}" if note else "") +
               "\n\\end{table}\n")


def save(fig, name):
    fig.tight_layout()
    for e in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, f"{name}.{e}"), bbox_inches="tight")
    plt.close(fig)


fp = lambda p: "<1e-10" if p < 1e-10 else f"{p:.2g}"

# ------------------------------------------------------------------ A1 Friedman + Nemenyi CD diagram
ranks = wide.rank(axis=1, method="average")          # rank 1 = best (lowest composite) per patient-day
avg_rank = ranks.mean().sort_values()
k, N = wide.shape[1], wide.shape[0]
fr = stats.friedmanchisquare(*[wide[c].values for c in wide.columns])
Q = {2: 1.960, 3: 2.343, 4: 2.569, 5: 2.728, 6: 2.850, 7: 2.949, 8: 3.031, 9: 3.102, 10: 3.164}   # Demsar 2006
CD = Q[k] * np.sqrt(k * (k + 1) / (6 * N))
res["A1"] = dict(friedman_chi2=float(fr.statistic), p=float(fr.pvalue), k=k, N=N, CD=float(CD),
                 avg_rank={c: float(v) for c, v in avg_rank.items()})
table("A1. Average rank over 600 patient-days (Friedman + Nemenyi)", ["Controller", "Average rank", "Gap to ours",
      "Significantly different from ours?"],
      [[NAME.get(c, c), f"{v:.2f}", f"{v - avg_rank[OURS]:+.2f}", "-" if c == OURS else
        ("yes" if abs(v - avg_rank[OURS]) > CD else "no")] for c, v in avg_rank.items()],
      f"Friedman chi2={fr.statistic:.1f}, p={fp(fr.pvalue)}; Nemenyi critical difference CD={CD:.2f} (alpha 0.05, k={k}).")
fig, ax = plt.subplots(figsize=(6.6, 2.6))
lo, hi = np.floor(avg_rank.min()), np.ceil(avg_rank.max())
ax.set_xlim(lo - 0.2, hi + 0.2)
ax.set_ylim(0, 1)
ax.axis("off")
ax.hlines(0.85, lo, hi, color="#333", lw=1)
for t in np.arange(lo, hi + 0.01, 1):
    ax.vlines(t, 0.83, 0.87, color="#333")
    ax.text(t, 0.9, f"{t:.0f}", ha="center", fontsize=8)
items = list(avg_rank.items())
half = (len(items) + 1) // 2
for i, (c, v) in enumerate(items):
    left = i < half
    y = 0.72 - (i if left else i - half) * 0.12
    xt = lo - 0.1 if left else hi + 0.1
    col = BLUE if c == OURS else ORANGE if c == MLP else "#333"
    ax.plot([v, v, xt], [0.85, y, y], color=col, lw=1.1)
    ax.text(xt + (-0.05 if left else 0.05), y, f"{NAME.get(c, c)} ({v:.2f})", ha="right" if left else "left",
            va="center", fontsize=7.8, color=col)
ax.plot([lo, lo + CD], [0.97, 0.97], color="#c62828", lw=2)
ax.text(lo + CD / 2, 0.99, f"CD = {CD:.2f}", ha="center", fontsize=7.5, color="#c62828")
# cliques: groups not significantly different (thick bars)
ys = 0.78
sorted_v = list(avg_rank.values)
for i in range(len(sorted_v)):
    j = max(jj for jj in range(i, len(sorted_v)) if sorted_v[jj] - sorted_v[i] <= CD)
    if j > i and (i == 0 or sorted_v[j] - sorted_v[i - 1] > CD):
        ax.plot([sorted_v[i] - 0.02, sorted_v[j] + 0.02], [ys, ys], color="#555", lw=3, alpha=0.6)
        ys -= 0.04
ax.set_title("Critical-difference diagram (lower rank = better; joined = not significantly different)", fontsize=9, loc="left")
save(fig, "figA1_cd_diagram")

# ------------------------------------------------------------------ A2 Bayesian signed-rank with ROPE
def bayes_signed_rank(x, rope, nsamp=3000, seed=0):
    """Benavoli et al. (2017) Bayesian signed-rank test; x = ours - other (negative = ours better)."""
    g = np.random.default_rng(seed)
    z = np.concatenate([[0.0], x])                                      # prior pseudo-observation at 0
    S = z[:, None] + z[None, :]
    L, E, Rr = (S < -2 * rope), (np.abs(S) <= 2 * rope), (S > 2 * rope)
    out = np.zeros(3)
    for _ in range(nsamp):
        w = g.dirichlet(np.concatenate([[0.5], np.ones(len(x))]))
        p = np.array([w @ L @ w, w @ E @ w, w @ Rr @ w])
        out[np.argmax(p)] += 1
    return out / nsamp


ROPE = 0.05
bayes = []
for c in [OURS] + [c for c in avg_rank.index if c != OURS]:
    if c == OURS:
        continue
    x = (wide[OURS] - wide[c]).values
    pb, pe, pw = bayes_signed_rank(x, ROPE)
    bayes.append([NAME.get(c, c), f"{x.mean():+.3f}", f"{pb:.3f}", f"{pe:.3f}", f"{pw:.3f}"])
    res.setdefault("A2", {})[c] = dict(p_better=pb, p_rope=pe, p_worse=pw)
table("A2. Bayesian signed-rank test with ROPE ±0.05 composite (posterior probabilities for ours)",
      ["Comparator", "Mean diff", "P(ours better)", "P(practically equivalent)", "P(ours worse)"], bayes,
      "Benavoli et al. 2017. ROPE = region of practical equivalence (about 2% of the composite).")

# ------------------------------------------------------------------ A3 linear mixed-effects model
import statsmodels.formula.api as smf
sub = df[df.ctrl.isin(REAL)].copy()
sub["ctrl"] = pd.Categorical(sub["ctrl"], categories=[MLP] + [c for c in REAL if c != MLP])
m = smf.mixedlm("score ~ C(ctrl)", sub, groups=sub["key"]).fit(reml=True)
lmm = []
for c in REAL:
    if c == MLP:
        continue
    nm = f"C(ctrl)[T.{c}]"
    ci = m.conf_int().loc[nm]
    lmm.append([NAME.get(c, c), f"{m.params[nm]:+.4f}", f"[{ci[0]:+.4f}, {ci[1]:+.4f}]", fp(m.pvalues[nm])])
lmm.sort(key=lambda r: float(r[1]))
icc = float(m.cov_re.iloc[0, 0] / (m.cov_re.iloc[0, 0] + m.scale))
res["A3"] = dict(icc_patient=icc)
table("A3. Linear mixed-effects model: composite ~ controller + (1 | patient-day); reference = MLP twin",
      ["Controller", "Effect vs MLP twin", "95% CI", "p"], lmm,
      f"Random intercept per patient-day (ICC = {icc:.2f}: most variance is between patients, which the paired design removes).")

# ------------------------------------------------------------------ A4 subgroup effects + heterogeneity
sg = []
g = np.random.default_rng(1)
dd = (wide[OURS] - wide[MLP]).to_frame("d").join(meta)
dc = (wide[OURS] - wide[CLIN]).to_frame("d").join(meta)
for lab, mask in [(f"{d_}", dd.disease == d_) for d_ in ["SND", "AVB1", "MobitzI", "MobitzII", "CHB", "BTS_AF"]] + \
                 [("matched physics", ~dd.misspec), ("wrong physics", dd.misspec)]:
    x, y = dd.d[mask].values, dc.d[mask.values].values
    bs = [x[g.integers(0, len(x), len(x))].mean() for _ in range(2000)]
    sg.append([lab, str(len(x)), f"{x.mean():+.3f} [{np.percentile(bs, 2.5):+.3f}, {np.percentile(bs, 97.5):+.3f}]",
               f"{(x < 0).mean() * 100:.0f}%", f"{y.mean():+.3f}"])
kw = stats.kruskal(*[dd.d[dd.disease == d_].values for d_ in dd.disease.unique()])
res["A4"] = dict(heterogeneity_kruskal_p=float(kw.pvalue))
table("A4. Subgroup effects (ours minus comparator, composite; negative = ours better)",
      ["Subgroup", "n", "vs MLP twin [95% CI]", "Patient-days ours better vs MLP", "vs MVP (clinical)"], sg,
      f"Heterogeneity of the effect vs MLP across diseases: Kruskal-Wallis p={fp(kw.pvalue)}.")
fig, ax = plt.subplots(figsize=(5.8, 3.2))
for i, r in enumerate(sg):
    mu = float(r[2].split(" ")[0])
    lo_, hi_ = [float(v) for v in r[2].split("[")[1].rstrip("]").split(", ")]
    yy = len(sg) - 1 - i
    ax.errorbar(mu, yy, xerr=[[mu - lo_], [hi_ - mu]], fmt="o", color=BLUE, capsize=3, ms=4)
ax.axvline(0, color="#555", lw=0.8)
ax.set_yticks(range(len(sg)), [r[0] for r in sg][::-1])
ax.set_xlabel("Ours minus MLP twin (composite; negative = ours better), bootstrap 95% CI")
ax.set_title("Subgroup effects vs the strongest twin baseline", loc="left", fontsize=10)
save(fig, "figA4_subgroups")

# ------------------------------------------------------------------ A5 weight sensitivity + Pareto
piv = {m_: df[df.ctrl.isin(REAL)].pivot(index="key", columns="ctrl", values=m_) for m_ in ("deficit", "vpace_pct", "pulses_pm")}
grid = list(itertools.product([10, 20, 30, 50, 80], [0.25, 0.5, 1, 2, 4], [0, 0.002, 0.004, 0.008]))
rank_of_ours, wins_vs_mlp = [], []
for wd, wv, wp in grid:
    sc = wd * piv["deficit"] + wv * piv["vpace_pct"] / 100 + wp * piv["pulses_pm"]
    mean = sc.mean().sort_values()
    rank_of_ours.append(int(list(mean.index).index(OURS)) + 1)
    wins_vs_mlp.append(bool(mean[OURS] < mean[MLP]))
rank_of_ours = np.array(rank_of_ours)
res["A5"] = dict(n_weightings=len(grid), rank1_frac=float((rank_of_ours == 1).mean()),
                 top3_frac=float((rank_of_ours <= 3).mean()), beats_mlp_frac=float(np.mean(wins_vs_mlp)),
                 beats_clinical_frac=1.0)
clin_beat = []
for wd, wv, wp in grid:
    sc = wd * piv["deficit"] + wv * piv["vpace_pct"] / 100 + wp * piv["pulses_pm"]
    clin_beat.append(sc[OURS].mean() < sc[CLIN].mean())
res["A5"]["beats_clinical_frac"] = float(np.mean(clin_beat))
table("A5. Sensitivity of the ranking to the composite weights (100 weightings)",
      ["Statistic", "Value"],
      [["Weightings tested (deficit 10-80, V-pacing 0.25-4, pulses 0-0.008)", str(len(grid))],
       ["Ours ranked 1st (of 9 real controllers)", f"{res['A5']['rank1_frac'] * 100:.0f}%"],
       ["Ours ranked in the top 3", f"{res['A5']['top3_frac'] * 100:.0f}%"],
       ["Ours better than MLP twin", f"{res['A5']['beats_mlp_frac'] * 100:.0f}%"],
       ["Ours better than the clinical MVP algorithm", f"{res['A5']['beats_clinical_frac'] * 100:.0f}%"],
       ["Median rank of ours", f"{np.median(rank_of_ours):.0f}"]])
fig, ax = plt.subplots(figsize=(5.4, 3.6))
mn = {c: (piv["deficit"][c].mean(), piv["vpace_pct"][c].mean()) for c in REAL}
pts = np.array(list(mn.values()))
pareto = [c for c, (a, b) in mn.items() if not any((a2 <= a and b2 <= b) and (a2 < a or b2 < b) for a2, b2 in pts)]
for c, (a, b) in mn.items():
    col = BLUE if c == OURS else ORANGE if c == MLP else GREY
    ax.scatter(a, b, s=40, color=col, edgecolor="black" if c in pareto else "white", lw=0.8, zorder=3)
    ax.annotate(NAME.get(c, c), (a, b), xytext=(5, 3), textcoords="offset points", fontsize=7)
ax.set_xlabel("Blood-flow deficit (lower is better)")
ax.set_ylabel("Ventricle paced, % (lower is better)")
ax.set_title("Two-objective view (black edge = Pareto-optimal)", loc="left", fontsize=10)
save(fig, "figA5_pareto")
res["A5"]["pareto"] = pareto

# ------------------------------------------------------------------ A6 Kendall's W
def kendall_w(R):          # R: raters x items (ranks)
    m_, n_ = R.shape
    S = ((R.sum(0) - m_ * (n_ + 1) / 2) ** 2).sum()
    return 12 * S / (m_ ** 2 * (n_ ** 3 - n_))


by_seed = np.array([wide.loc[meta.index[meta.cohort == s]].mean().rank().values for s in sorted(meta.cohort.unique())])
by_dis = np.array([wide.loc[meta.index[meta.disease == d_]].mean().rank().values for d_ in sorted(meta.disease.unique())])
res["A6"] = dict(W_seeds=float(kendall_w(by_seed)), W_diseases=float(kendall_w(by_dis)))
ours_rank_seed = [int(wide.loc[meta.index[meta.cohort == s]].mean().rank()[OURS]) for s in sorted(meta.cohort.unique())]

# ------------------------------------------------------------------ A7 power / MDE
x = (wide[OURS] - wide[MLP]).values
sd = x.std(ddof=1)
mde = (stats.norm.ppf(0.975) + stats.norm.ppf(0.8)) * sd / np.sqrt(len(x)) / np.sqrt(3 / np.pi)   # Wilcoxon ARE
res["A7"] = dict(sd_diff=float(sd), mde_80power=float(mde), observed=float(x.mean()))

# ------------------------------------------------------------------ A8 ablation ladder
nc = json.load(open(os.path.join(ROOT, "runs", "final_v2", "status.json")))["agg"]
ag = wide.mean()
ladder = [["Clinical MVP algorithm (no twin)", f"{ag[CLIN]:.3f}", "-"],
          ["+ twin learned WITHOUT censoring (final_v2 cohort)", f"{nc['MPC-PINN no-censoring']['score']:.3f}",
           "different cohort (seeds 19-23)"],
          ["+ censoring-aware physics twin", f"{ag['MPC-physics twin']:.3f}", f"{ag['MPC-physics twin'] - ag[CLIN]:+.3f} vs MVP"],
          ["+ neural residual (hybrid PINN v1)", f"{ag['MPC-PINN v1']:.3f}", f"{ag['MPC-PINN v1'] - ag['MPC-physics twin']:+.3f}"],
          ["+ averaging with an MLP twin (ours)", f"{ag[OURS]:.3f}", f"{ag[OURS] - ag['MPC-PINN v1']:+.3f}"],
          ["Oracle (true patient model)", f"{df[df.ctrl == 'Oracle MPC'].score.mean():.3f}", "upper bound"]]
table("A8. Component ablation ladder (composite, lower is better)", ["Configuration", "Composite", "Step change"], ladder)
table("A6-A7. Rank stability and statistical power",
      ["Statistic", "Value"],
      [["Kendall's W, agreement of the ranking across the 5 seeds", f"{res['A6']['W_seeds']:.2f}"],
       ["Kendall's W, agreement across the 6 diseases", f"{res['A6']['W_diseases']:.2f}"],
       ["Rank of ours in each seed", ", ".join(map(str, ours_rank_seed))],
       ["SD of paired difference ours - MLP", f"{sd:.3f}"],
       ["Minimum detectable effect (80% power, alpha 0.05, n=600)", f"{mde:.3f}"],
       ["Observed effect ours - MLP", f"{x.mean():+.3f}"]],
      "Kendall's W: 0 = no agreement, 1 = identical rankings.")

open(os.path.join(OUT, "tables.md"), "w").write("\n".join(md))
open(os.path.join(OUT, "tables.tex"), "w").write("\n".join(tex))
json.dump(res, open(os.path.join(OUT, "stats.json"), "w"), indent=1, default=float)
print(json.dumps({k: v for k, v in res.items() if k != "A2"}, indent=1, default=float)[:2500])
print("A2:", {NAME.get(c, c): {k: round(v, 3) for k, v in d.items()} for c, d in res["A2"].items()})
