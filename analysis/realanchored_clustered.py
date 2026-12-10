"""Real-anchored cohort (PaceBench Part 5): 276 patient-days = 92 real AF patients x 3 simulated days.
Days of the same source patient share the fitted AV node, so they are not independent. This script repeats the
pre-registered comparisons at the level of the 92 source patients: (a) paired Wilcoxon on per-patient means,
(b) patient-clustered bootstrap CI of the mean difference. Read-only; writes results/realanchored_clustered.json."""
import json, os, numpy as np
from scipy import stats
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [json.loads(l) for l in open(os.path.join(ROOT, "runs", "realanchored", "results.jsonl"))]
def src(pid):                     # "RA-ltafdb_00-d1" -> "ltafdb_00"
    return pid[3:pid.rfind("-d")]
D = {}
for r in rows: D.setdefault(r["ctrl"], {}).setdefault(src(r["pid"]), []).append(r["score"])
O = "MPC-PINN (ours)"
pats = sorted(D[O]); g = np.random.default_rng(0); out = {"n_patients": len(pats), "days_per_patient": sorted({len(v) for v in D[O].values()})}
def holm(ps):
    o = np.argsort(ps); m = len(ps); a = np.zeros(m); run = 0
    for i, j in enumerate(o): run = max(run, (m - i) * ps[j]); a[j] = min(1, run)
    return a
fam = {"primary": ["MVP (AVD 350 ms)", "MPC-PINN no-censoring"], "secondary": ["MPC-MLP twin", "MPC-GRU twin", "MPC-physics twin", "MPC-PINN v1"]}
res = {}
for fname, comps in fam.items():
    ps = []
    for b in comps:
        x = np.array([np.mean(D[O][p]) for p in pats]); y = np.array([np.mean(D[b][p]) for p in pats]); d = x - y
        bs = [d[g.integers(0, len(d), len(d))].mean() for _ in range(10000)]
        p1 = stats.wilcoxon(x, y, alternative="less").pvalue
        ps.append(p1)
        res[b] = dict(diff=float(d.mean()), ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                      p_one_sided=float(p1), patients_better=f"{int((d < 0).sum())}/{len(d)}")
    for b, h in zip(comps, holm(ps)): res[b]["p_holm"] = float(h)
out["ours_minus"] = res
os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
json.dump(out, open(os.path.join(ROOT, "results", "realanchored_clustered.json"), "w"), indent=1)
for b, v in res.items():
    print(f"ours - {b:22s} {v['diff']:+.4f} CI[{v['ci95'][0]:+.4f},{v['ci95'][1]:+.4f}] p1={v['p_one_sided']:.2g} Holm={v['p_holm']:.2g} better {v['patients_better']}")
print(out["n_patients"], "patients; days per patient", out["days_per_patient"])
