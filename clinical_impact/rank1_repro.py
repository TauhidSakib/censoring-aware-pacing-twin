"""Reproducibility of the confirm4 rank-1 claim under the scheduling-dependent MLP pretrain cache.
Compares PINN+MLP average vs MLP twin (and physics) in the ORIGINAL run and in an independent REPLAY."""
import json, os
import numpy as np
from scipy.stats import wilcoxon
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, Bs = "PINN+MLP average", ["MPC-MLP twin", "MPC-physics twin"]


def get(rows, c):
    return {(r["pid"], r["seed"]): r["score"] for r in rows if r["ctrl"] == c}


orig = [json.loads(l) for l in open(os.path.join(ROOT, "runs", "confirm4", "results.jsonl"))]
rep = [json.loads(l) for l in open(os.path.join(ROOT, "clinical_impact", "out", "confirm4_safety.jsonl"))]
L = ["Rank-1 reproducibility (confirm4): PINN+MLP average minus comparator, composite (negative = ours better)", ""]
for b in Bs:
    for lab, rows in (("original run", orig), ("independent replay", rep)):
        x, y = get(rows, A), get(rows, b)
        k = sorted(set(x) & set(y))
        if len(k) < 50: continue
        d = np.array([x[i] - y[i] for i in k])
        g = np.random.default_rng(0)
        bs = [d[g.integers(0, len(d), len(d))].mean() for _ in range(5000)]
        seeds = sorted({i[1] // 10007 for i in k})
        per_seed = [d[[j for j, i in enumerate(k) if i[1] // 10007 == s]].mean() for s in seeds]
        L.append(f"vs {b:18s} {lab:19s} n={len(k)} diff {d.mean():+.4f} (95% CI {np.percentile(bs, 2.5):+.4f} to {np.percentile(bs, 97.5):+.4f}), "
                 f"p={wilcoxon(d).pvalue:.1e}, seeds better {sum(v < 0 for v in per_seed)}/{len(seeds)}")
# noise floor: same controller, original vs replay
for c in [A] + Bs:
    x, y = get(orig, c), get(rep, c)
    k = sorted(set(x) & set(y))
    if k:
        d = np.array([y[i] - x[i] for i in k])
        L.append(f"run-to-run noise {c:18s}: mean {d.mean():+.4f}, SD per patient-day {d.std():.4f}, exact {int((np.abs(d) < 1e-9).sum())}/{len(k)}")
open(os.path.join(ROOT, "clinical_impact", "out", "rank1_repro.txt"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
