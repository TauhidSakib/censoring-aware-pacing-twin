"""Build results/final_results.json: every headline number of the paper, recomputed from the raw run files,
with provenance (run tag, results-file SHA-256, row count, cohort seeds, code hashes, pre-registration file).

Read-only with respect to runs/. Usage:  python analysis/build_final_results.py
"""
import hashlib
import json
import os
import subprocess

import numpy as np
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OURS, MVP, MLP = "MPC-PINN (ours)", "MVP (AVD 350 ms)", "MPC-MLP twin"
CODE = ["pacing/sim.py", "pacing/twin.py", "pacing/controllers.py", "run_experiment.py", "runs/v2_selection.json"]


def sha(path):
    return hashlib.sha256(open(os.path.join(ROOT, path), "rb").read()).hexdigest()


def load(tag):
    path = f"runs/{tag}/results.jsonl"
    rows = [json.loads(line) for line in open(os.path.join(ROOT, path))]
    d = {}
    for r in rows:
        d.setdefault(r["ctrl"], {})[(r["pid"], r["seed"])] = r
    seeds = sorted({r["seed"] // 10007 - 1000 for r in rows if r["seed"] > 10007 * 1000})
    prov = dict(run=tag, file=path, sha256=sha(path), rows=len(rows),
                log=f"runs/{tag}/run.log" if os.path.exists(os.path.join(ROOT, f"runs/{tag}/run.log")) else None,
                cohort_seeds=seeds or "PaceBench Part 5 cohort file")
    return d, prov


def mean(d, c, k="score"):
    return float(np.nanmean([r[k] for r in d[c].values()]))


def paired(d, a, b, k="score", nboot=4000, alt="two-sided"):
    keys = sorted(set(d[a]) & set(d[b]))
    x = np.array([d[a][q][k] for q in keys])
    y = np.array([d[b][q][k] for q in keys])
    df = x - y
    g = np.random.default_rng(0)
    bs = [df[g.integers(0, len(df), len(df))].mean() for _ in range(nboot)]
    return dict(n=len(df), diff=float(df.mean()), ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                p=float(stats.wilcoxon(x, y, alternative=alt).pvalue), frac_worse=float((df > 0).mean()))


def table(d, ctrls, keys=("score", "deficit", "vpace_pct", "pulses_pm")):
    return {c: {k: mean(d, c, k) for k in keys} for c in ctrls if c in d}


def main():
    out = {"generated_by": "analysis/build_final_results.py",
           "code_sha256": {p: sha(p) for p in CODE},
           "code_registration": "PREREGISTRATION_DETFIX.md",
           "git_commit": subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"],
                                        capture_output=True, text=True).stdout.strip()}
    # ---- main confirmation (Table 1)
    d, prov = load("final_v2")
    ex = json.load(open(os.path.join(ROOT, "runs/final_v2/extrap.json")))
    cm = {k: np.array([e[k]["c_mae_unseen_ms"] for e in ex], float) for k in ("pinn", "mlp", "physics")}
    out["main"] = dict(provenance=prov, table=table(d, list(d)),
                       ours_vs_mvp=paired(d, OURS, MVP),
                       censoring_ignored_vs_ours=paired(d, "MPC-PINN no-censoring", OURS),
                       population_vs_ours=paired(d, "MPC-population", OURS),
                       early_ours_vs_physics=paired(d, OURS, "MPC-physics twin", "early_score"),
                       micro_vs_mvp=paired(d, "Micro MPC-PINN (ours)", MVP),
                       micro_vs_micro_mlp=paired(d, "Micro MPC-PINN (ours)", "Micro MPC-MLP"),
                       brier={c: mean(d, c, "brier") for c in (OURS, "MPC-PINN no-censoring")},
                       unseen_regime_ms=dict(n_evaluable=int(np.isfinite(cm["pinn"]).sum()), n_total=len(ex),
                                             mean={k: float(np.nanmean(v)) for k, v in cm.items()},
                                             median={k: float(np.nanmedian(v)) for k, v in cm.items()}),
                       vpace_by_disease={dis: {c: float(np.mean([r["vpace_pct"] for r in d[c].values()
                                                                  if r["disease"] == dis])) for c in (OURS, MVP)}
                                         for dis in ("SND", "AVB1", "MobitzI", "MobitzII", "CHB", "BTS_AF")})
    # ---- final-model confirmation (Table 2)
    d4, prov = load("confirm4")
    E = "PINN+MLP average"
    ctr = sorted(c for c in d4 if c != "Oracle MPC")
    keys = sorted(set.intersection(*[set(d4[c]) for c in ctr]))
    M = np.array([[d4[c][k]["score"] for c in ctr] for k in keys])
    ranks = dict(zip(ctr, stats.rankdata(M, axis=1).mean(0).tolist()))
    fr = stats.friedmanchisquare(*M.T)
    out["final_model"] = dict(provenance=prov, table=table(d4, list(d4)), average_rank=ranks,
                              friedman_chi2=float(fr.statistic),
                              nemenyi_cd=float(3.102 * np.sqrt(len(ctr) * (len(ctr) + 1) / (6 * len(keys)))),
                              ensemble_vs_mlp=paired(d4, E, MLP),
                              ensemble_vs_mlp_one_sided_p=paired(d4, E, MLP, alt="less")["p"],
                              wide_ensemble_vs_ensemble=paired(d4, "PINN wide-A + MLP average", E))
    # ---- robustness (Table 3)
    out["robustness"] = {}
    for cond in ("base", "us10", "us30", "drift"):
        dr, prov = load(f"rob_v2_{cond}")
        out["robustness"][cond] = dict(provenance=prov, composite={c: mean(dr, c) for c in
                                                                   (MVP, "MPC-physics twin", MLP, "MPC-GRU twin", OURS)})
    # ---- real-anchored (Table 4), patient-day level as pre-registered
    dra, prov = load("realanchored")
    out["real_anchored"] = dict(provenance=prov, table=table(dra, list(dra)),
                                ours_minus={b: paired(dra, OURS, b, alt="less") for b in
                                            (MVP, "MPC-PINN no-censoring", MLP, "MPC-GRU twin", "MPC-physics twin")})
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "results", "final_results.json"), "w"), indent=1, default=str)
    print("wrote results/final_results.json")


if __name__ == "__main__":
    main()
