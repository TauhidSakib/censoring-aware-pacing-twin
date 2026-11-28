"""Try-4 analysis (rule fixed in PREREGISTRATION_TRY4.md before any try-4 run).
Selection: the new variant with the lowest mean composite over tune4_base and tune4_us10 (tuning cohort 5000).
Primary: selected variant better than MLP twin on confirm4 (fresh seeds 27-31), one-sided paired Wilcoxon p < 0.05.
Secondary: every variant vs MLP twin and vs PINN v1 (Holm), bootstrap CIs, ranks. All outcomes are reported."""
import json, os
import numpy as np
from scipy.stats import wilcoxon
ROOT = os.path.dirname(os.path.abspath(__file__))
NEW = ["PINN wide-A", "PINN wide-B", "PINN+MLP average", "PINN wide-A + MLP average"]
ag = lambda t: json.load(open(os.path.join(ROOT, "runs", t, "status.json")))["agg"]
tb, tu = ag("tune4_base"), ag("tune4_us10")
tune = {n: (tb[n]["score"] + tu[n]["score"]) / 2 for n in tb}
sel = min(NEW, key=lambda n: tune[n])
rows = [json.loads(l) for l in open(os.path.join(ROOT, "runs", "confirm4", "results.jsonl"))]
def d(a, b):
    A = {(r["pid"], r["seed"]): r["score"] for r in rows if r["ctrl"] == a}
    B = {(r["pid"], r["seed"]): r["score"] for r in rows if r["ctrl"] == b}
    k = sorted(set(A) & set(B)); return np.array([A[i] - B[i] for i in k])
def stat(a, b):
    x = d(a, b); g = np.random.default_rng(0)
    bs = [x[g.integers(0, len(x), len(x))].mean() for _ in range(3000)]
    return dict(diff=float(x.mean()), ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                p_one_sided=float(wilcoxon(x, alternative="less").pvalue), n=len(x))
out = dict(tuning=tune, selected=sel, primary=dict(variant=sel, vs="MPC-MLP twin", **stat(sel, "MPC-MLP twin")))
out["primary"]["supported"] = out["primary"]["p_one_sided"] < 0.05 and out["primary"]["diff"] < 0
sec = [dict(variant=v, vs=b, **stat(v, b)) for v in NEW for b in ("MPC-MLP twin", "MPC-PINN v1")]
ps = [s["p_one_sided"] for s in sec]; order = np.argsort(ps); run = 0.0
for rank, i in enumerate(order):
    run = max(run, min(1.0, ps[i] * (len(ps) - rank))); sec[i]["p_holm"] = run
out["secondary"] = sec
cf = ag("confirm4")
out["confirm_ranking"] = sorted(((n, a["score"]) for n, a in cf.items()), key=lambda t: t[1])
json.dump(out, open(os.path.join(ROOT, "runs", "try4_result.json"), "w"), indent=1)
print("tuning means:", {k: round(v, 3) for k, v in sorted(tune.items(), key=lambda t: t[1])})
print("SELECTED:", sel)
p = out["primary"]
print(f"PRIMARY {sel} vs MLP: diff {p['diff']:+.4f} CI [{p['ci95'][0]:+.4f}, {p['ci95'][1]:+.4f}] p={p['p_one_sided']:.3g} -> "
      f"{'SUPPORTED: rank 1' if p['supported'] else 'NOT supported'}")
for s in sec:
    print(f"  {s['variant']:28s} vs {s['vs']:13s} {s['diff']:+.4f} [{s['ci95'][0]:+.4f},{s['ci95'][1]:+.4f}] p_holm {s['p_holm']:.3g}")
print("confirm4 ranking:"); [print(f"  {i+1}. {n:28s} {v:.3f}") for i, (n, v) in enumerate(out["confirm_ranking"])]
