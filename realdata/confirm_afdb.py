"""Pre-registered confirmatory analysis on MIT-BIH AFDB (see PREREGISTRATION_AFDB.md). Run once.

  .venv/bin/python -I realdata/af2_run.py afdb          # trains/evaluates every model on every AFDB patient
  .venv/bin/python -I realdata/confirm_afdb.py          # applies the frozen hypotheses
"""
import json
import os

import numpy as np
from scipy.stats import wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "runs", "af2_afdb", "results.jsonl")

HYPOTHESES = [  # (id, task, metric, ours, comparator)
    ("H1", "T2", "nll", "hazs_hybrid", "exg_mlp"),
    ("H2", "T2", "nll", "hazs_hybrid", "haz_mlp"),
    ("H3", "T2", "nll", "hazs_mlp", "exg_mlp"),
    ("H4", "T2", "nll", "hazs_physics", "exg_mlp"),
    ("H5", "T2", "nll", "hazs_hybrid", "haz_hybrid"),
    ("H6", "T1", "nll", "hazs_hybrid", "hazs_physics"),
    ("H7", "T2", "mae_ms", "hazs_hybrid", "exg_mlp"),
]
DESCRIPTIVE = [("T1", "nll", "hazs_hybrid", "hazs_mlp"), ("T2", "nll", "hazs_hybrid", "hazs_mlp"),
               ("T1", "nll", "hazs_hybrid", "exg_mlp")]


def boot_ci(d, n=5000, seed=0):
    r = np.random.default_rng(seed)
    b = [np.median(r.choice(d, len(d))) for _ in range(n)]
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def test(rows, task, metric, a, b, alt="less"):
    x = np.array([r[f"{task}_{a}"][metric] for r in rows])
    y = np.array([r[f"{task}_{b}"][metric] for r in rows])
    p = float(wilcoxon(x, y, alternative=alt).pvalue) if not np.allclose(x, y) else 1.0
    return dict(task=task, metric=metric, ours=a, vs=b, n=len(x), median_diff=float(np.median(x - y)),
                ci95=boot_ci(x - y), cliffs_delta=float(np.mean(np.sign(y - x))), wins=f"{int((x < y).sum())}/{len(x)}",
                p=p)


def main():
    rows = [json.loads(l) for l in open(RES)]
    rows = [r for r in rows if "T1_hazs_hybrid" in r]
    out = dict(n_patients=len(rows), confirmatory=[], descriptive=[], models={})
    res = [dict(id=h[0], **test(rows, *h[1:])) for h in HYPOTHESES]
    order = np.argsort([r["p"] for r in res])
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, res[i]["p"] * (len(res) - rank)))
        res[i]["p_holm"] = run
        res[i]["supported"] = bool(run < 0.05 and res[i]["median_diff"] < 0)
    out["confirmatory"] = res
    out["descriptive"] = [test(rows, *d, alt="two-sided") for d in DESCRIPTIVE]
    for task in ("T1", "T2"):
        for k in ("exg_physics", "exg_mlp", "exg_hybrid", "haz_physics", "haz_mlp", "haz_hybrid",
                  "hazs_physics", "hazs_mlp", "hazs_hybrid"):
            v = lambda m: np.array([r[f"{task}_{k}"][m] for r in rows])
            out["models"][f"{task}_{k}"] = dict(nll_median=float(np.median(v("nll"))), mae_ms=float(v("mae_ms").mean()),
                                                cov90=float(v("cov90").mean()))
    json.dump(out, open(os.path.join(ROOT, "runs", "af2_afdb", "confirmatory.json"), "w"), indent=1)
    print(f"AFDB confirmatory analysis, n = {len(rows)} patients")
    for r in res:
        print(f" {r['id']} {r['task']} {r['metric']:6s} {r['ours']:12s} < {r['vs']:12s} median diff {r['median_diff']:+.3f} "
              f"CI [{r['ci95'][0]:+.3f}, {r['ci95'][1]:+.3f}] Cliff {r['cliffs_delta']:+.2f} wins {r['wins']} "
              f"p_holm {r['p_holm']:.2g} -> {'SUPPORTED' if r['supported'] else 'not supported'}")
    for r in out["descriptive"]:
        print(f" (desc) {r['task']} {r['ours']} vs {r['vs']}: median diff {r['median_diff']:+.3f} wins {r['wins']} p {r['p']:.2g}")


if __name__ == "__main__":
    main()
