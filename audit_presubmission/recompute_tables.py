"""Independent recomputation of the manuscript's tables and key statistics from raw runs/*/results.jsonl.
Written from scratch for the pre-submission audit (does not import the project's analysis scripts)."""
import json, sys, os, numpy as np
from scipy import stats
R = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(0)
def load(tag):
    return [json.loads(l) for l in open(f"{R}/runs/{tag}/results.jsonl")]
def tab(rows, key="score"):
    d = {}
    for r in rows: d.setdefault(r["ctrl"], {})[(r["pid"], r["seed"])] = r
    return d
def mean(d, c, k): return float(np.nanmean([r[k] for r in d[c].values()]))
def cvar(d, c, q=0.10):
    s = np.sort([r["score"] for r in d[c].values()])[::-1]; return float(s[:max(1, int(round(q * len(s))))].mean())
def paired(d, a, b, k="score", alt="two-sided"):
    keys = sorted(set(d[a]) & set(d[b]))
    x = np.array([d[a][q][k] for q in keys]); y = np.array([d[b][q][k] for q in keys]); df = x - y
    bs = [rng.choice(df, len(df)).mean() for _ in range(5000)]
    p = stats.wilcoxon(x, y, alternative=alt).pvalue
    gt = (x[:, None] > y[None, :]).mean(); lt = (x[:, None] < y[None, :]).mean()
    seeds = {}
    for q, v in zip(keys, df): seeds.setdefault(q[1] // 10007, []).append(v)
    agree = sum(np.mean(v) < 0 for v in seeds.values()) if df.mean() < 0 else sum(np.mean(v) > 0 for v in seeds.values())
    return dict(n=len(df), diff=df.mean(), lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5), p=p,
                cliff=lt - gt, seeds=f"{agree}/{len(seeds)}", worse=float((df > 0).mean()))
def show(name, s): print(f"  {name:45s} n={s['n']} diff={s['diff']:+.3f} CI[{s['lo']:+.3f},{s['hi']:+.3f}] p={s['p']:.2g} "
                         f"cliff={s['cliff']:+.2f} seeds={s['seeds']} frac>0={s['worse']:.2f}")

print("== Table 1 (final_v2, 600 patient-days) ==")
d = tab(load("final_v2")); MVP = "MVP (AVD 350 ms)"; OURS = "MPC-PINN (ours)"
for c in sorted(d, key=lambda c: mean(d, c, "score")):
    print(f"  {c:32s} def={mean(d,c,'deficit'):.3f} VP={mean(d,c,'vpace_pct'):.1f} pulses={mean(d,c,'pulses_pm'):.0f} "
          f"comp={mean(d,c,'score'):.2f} CVaR10={cvar(d,c):.2f} pauses={sum(r['pauses'] for r in d[c].values())} brier={mean(d,c,'brier'):.3f}")
for c in (OURS, "MPC-PINN (ours) w/o ensemble", "MPC-physics twin", "MPC-MLP twin", "MPC-GRU twin", "MPC-PINN no-censoring",
          "Micro MPC-PINN (ours)", "Micro MPC-MLP", "MPC-population", "Oracle MPC"):
    show(f"{c} - MVP", paired(d, c, MVP))
show("no-censoring - ours(ens)", paired(d, "MPC-PINN no-censoring", OURS))
show("no-censoring - hybrid single", paired(d, "MPC-PINN no-censoring", "MPC-PINN (ours) w/o ensemble"))
show("population - ours(ens)", paired(d, "MPC-population", OURS))
show("micro PINN - micro physics", paired(d, "Micro MPC-PINN (ours)", "Micro MPC-physics"))
show("micro PINN - micro MLP", paired(d, "Micro MPC-PINN (ours)", "Micro MPC-MLP"))
show("EARLY ours - physics", paired(d, OURS, "MPC-physics twin", "early_score"))
show("EARLY hybrid single - physics", paired(d, "MPC-PINN (ours) w/o ensemble", "MPC-physics twin", "early_score"))
for a in ("MPC-physics twin", "MPC-MLP twin", "MPC-GRU twin"):
    keys = sorted(set(d[OURS]) & set(d[a])); df = np.array([d[OURS][k]["score"] - d[a][k]["score"] for k in keys])
    p_tost = max(stats.wilcoxon(df + 0.10, alternative="greater").pvalue, stats.wilcoxon(df - 0.10, alternative="less").pvalue)
    print(f"  TOST ours vs {a}: p={p_tost:.2g}")
print("  per-disease V-paced (ours vs MVP):")
for dis in ("SND", "AVB1", "MOBITZ1", "MOBITZ2", "CHB", "BTS_AF"):
    o = [r["vpace_pct"] for r in d[OURS].values() if r["disease"] == dis]; m = [r["vpace_pct"] for r in d[MVP].values() if r["disease"] == dis]
    if o: print(f"    {dis:8s} {np.mean(o):5.1f} vs {np.mean(m):5.1f}  (n={len(o)})")
print("  diseases present:", sorted({r['disease'] for r in d[OURS].values()}))

print("== Table 2 (confirm4) ==")
d4 = tab(load("confirm4")); E = "PINN+MLP average"
ctr = sorted(d4); keys = sorted(set.intersection(*[set(d4[c]) for c in ctr]))
M = np.array([[d4[c][k]["score"] for c in ctr] for k in keys]); ranks = stats.rankdata(M, axis=1).mean(0)
for c, rk in sorted(zip(ctr, ranks), key=lambda t: mean(d4, t[0], "score")):
    print(f"  {c:28s} comp={mean(d4,c,'score'):.3f} def={mean(d4,c,'deficit'):.4f} VP={mean(d4,c,'vpace_pct'):.1f} rank(all {len(ctr)})={rk:.2f}")
ctr9 = [c for c in ctr if c != "Oracle MPC"]; M9 = np.array([[d4[c][k]["score"] for c in ctr9] for k in keys])
r9 = stats.rankdata(M9, axis=1).mean(0); print("  ranks excl. oracle:", {c: round(float(r), 2) for c, r in zip(ctr9, r9)})
fr = stats.friedmanchisquare(*M9.T); print(f"  Friedman (9 ctrls, excl oracle) chi2={fr.statistic:.0f} p={fr.pvalue:.2g}")
k, N = len(ctr9), len(keys); print(f"  Nemenyi CD (q0.05=3.102 for k=9) = {3.102*np.sqrt(k*(k+1)/(6*N)):.2f}")
show("ens - MLP (two-sided)", paired(d4, E, "MPC-MLP twin")); print(f"    one-sided p={paired(d4, E, 'MPC-MLP twin', alt='less')['p']:.2g}")
show("ens - physics", paired(d4, E, "MPC-physics twin"))
show("wideA+MLP - ens", paired(d4, "PINN wide-A + MLP average", E))

print("== Table robust (rob_v2_*) ==")
for t in ("base", "us10", "us30", "drift"):
    dr = tab(load(f"rob_v2_{t}"))
    print(f"  {t:6s}", " ".join(f"{c.replace('MPC-','')[:14]}={mean(dr,c,'score'):.2f}" for c in
          (MVP, "MPC-physics twin", "MPC-MLP twin", "MPC-GRU twin", OURS)), f"n={len(dr[MVP])}")

print("== Table real-anchored ==")
dra = tab(load("realanchored"))
for c in sorted(dra, key=lambda c: mean(dra, c, "score")):
    print(f"  {c:28s} comp={mean(dra,c,'score'):.3f} def={mean(dra,c,'deficit'):.4f} VP={mean(dra,c,'vpace_pct'):.1f}")
for b in ("MPC-MLP twin", "MPC-GRU twin", MVP, "MPC-physics twin"): show(f"ours - {b}", paired(dra, OURS, b))
show("no-censoring - ours", paired(dra, "MPC-PINN no-censoring", OURS))
