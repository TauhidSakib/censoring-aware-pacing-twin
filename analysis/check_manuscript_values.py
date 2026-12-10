"""Compare the numbers reported in the manuscript with results/final_results.json.

Each entry: (label, path into final_results.json, reported value, decimals printed in the paper).
A value passes if it rounds to the reported value at the printed precision. Exit code 1 on any mismatch.
Usage:  python analysis/check_manuscript_values.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O, M, L = "MPC-PINN (ours)", "MVP (AVD 350 ms)", "MPC-MLP twin"
T1 = ("main", "table")
REPORTED = [
    # Abstract / Table 1 / Section 4.1
    ("Table 1 ours composite", (*T1, O, "score"), 2.56, 2),
    ("Table 1 MVP composite", (*T1, M, "score"), 3.62, 2),
    ("Table 1 oracle composite", (*T1, "Oracle MPC", "score"), 2.20, 2),
    ("Table 1 ours deficit", (*T1, O, "deficit"), 0.053, 3),
    ("Table 1 MVP deficit", (*T1, M, "deficit"), 0.089, 3),
    ("Table 1 ours V-paced %", (*T1, O, "vpace_pct"), 51.3, 1),
    ("Table 1 MVP V-paced %", (*T1, M, "vpace_pct"), 56.8, 1),
    ("Table 1 censoring-ignored composite", (*T1, "MPC-PINN no-censoring", "score"), 3.40, 2),
    ("Table 1 micro hybrid composite", (*T1, "Micro MPC-PINN (ours)", "score"), 3.42, 2),
    ("Table 1 population composite", (*T1, "MPC-population", "score"), 3.98, 2),
    ("Ours - MVP difference", ("main", "ours_vs_mvp", "diff"), -1.07, 2),
    ("Ours - MVP CI low", ("main", "ours_vs_mvp", "ci95", 0), -1.14, 2),
    ("Ours - MVP CI high", ("main", "ours_vs_mvp", "ci95", 1), -1.00, 2),
    # Section 4.2
    ("Censoring cost", ("main", "censoring_ignored_vs_ours", "diff"), 0.84, 2),
    ("Censoring cost CI low", ("main", "censoring_ignored_vs_ours", "ci95", 0), 0.75, 2),
    ("Censoring cost CI high", ("main", "censoring_ignored_vs_ours", "ci95", 1), 0.93, 2),
    ("Share of days worse without censoring", ("main", "censoring_ignored_vs_ours", "frac_worse"), 0.77, 2),
    ("Brier censoring ignored", ("main", "brier", "MPC-PINN no-censoring"), 0.245, 3),
    ("Brier ours", ("main", "brier", O), 0.047, 3),
    ("Population model cost", ("main", "population_vs_ours", "diff"), 1.43, 2),
    # Section 4.3
    ("Early adaptation vs physics", ("main", "early_ours_vs_physics", "diff"), -0.066, 3),
    ("Unseen regime evaluable patients", ("main", "unseen_regime_ms", "n_evaluable"), 66, 0),
    ("Unseen regime hybrid mean ms", ("main", "unseen_regime_ms", "mean", "pinn"), 36, 0),
    ("Unseen regime MLP mean ms", ("main", "unseen_regime_ms", "mean", "mlp"), 180, 0),
    ("Unseen regime hybrid median ms", ("main", "unseen_regime_ms", "median", "pinn"), 26, 0),
    ("Unseen regime MLP median ms", ("main", "unseen_regime_ms", "median", "mlp"), 73, 0),
    ("AVB1 V-paced ours", ("main", "vpace_by_disease", "AVB1", O), 85, 0),
    ("AVB1 V-paced MVP", ("main", "vpace_by_disease", "AVB1", M), 41, 0),
    ("Micro hybrid vs MVP", ("main", "micro_vs_mvp", "diff"), -0.20, 2),
    ("Micro hybrid vs micro MLP", ("main", "micro_vs_micro_mlp", "diff"), -0.03, 2),
    # Table 2
    ("Table 2 ensemble composite", ("final_model", "table", "PINN+MLP average", "score"), 2.627, 3),
    ("Table 2 MLP composite", ("final_model", "table", L, "score"), 2.661, 3),
    ("Table 2 MVP composite", ("final_model", "table", M, "score"), 3.725, 3),
    ("Table 2 ensemble rank", ("final_model", "average_rank", "PINN+MLP average"), 3.80, 2),
    ("Table 2 MLP rank", ("final_model", "average_rank", L), 4.67, 2),
    ("Ensemble - MLP", ("final_model", "ensemble_vs_mlp", "diff"), -0.035, 3),
    ("Ensemble - MLP CI low", ("final_model", "ensemble_vs_mlp", "ci95", 0), -0.050, 3),
    ("Ensemble - MLP CI high", ("final_model", "ensemble_vs_mlp", "ci95", 1), -0.020, 3),
    ("Friedman chi2", ("final_model", "friedman_chi2"), 1053, 0),
    ("Nemenyi CD", ("final_model", "nemenyi_cd"), 0.49, 2),
    ("Wide ensemble - ensemble", ("final_model", "wide_ensemble_vs_ensemble", "diff"), 0.005, 3),
    # Table 3
    *[(f"Table 3 {cond} {c}", ("robustness", cond, "composite", c), v, 2)
      for cond, vals in {"base": (3.44, 2.48, 2.46, 2.52, 2.47), "us10": (3.48, 2.68, 2.62, 2.63, 2.65),
                         "us30": (3.61, 2.93, 2.81, 2.82, 2.93), "drift": (3.73, 2.83, 2.78, 2.74, 2.74)}.items()
      for c, v in zip((M, "MPC-physics twin", L, "MPC-GRU twin", O), vals)],
    # Table 4
    ("Table 4 physics composite", ("real_anchored", "table", "MPC-physics twin", "score"), 2.402, 3),
    ("Table 4 ensemble composite", ("real_anchored", "table", O, "score"), 2.422, 3),
    ("Table 4 MVP composite", ("real_anchored", "table", M, "score"), 3.493, 3),
    ("Real-anchored ours - MLP", ("real_anchored", "ours_minus", L, "diff"), -0.018, 3),
    ("Real-anchored ours - GRU", ("real_anchored", "ours_minus", "MPC-GRU twin", "diff"), -0.029, 3),
    ("Real-anchored ours - MVP", ("real_anchored", "ours_minus", M, "diff"), -1.07, 2),
    ("Real-anchored ours - physics", ("real_anchored", "ours_minus", "MPC-physics twin", "diff"), 0.020, 3),
    ("Real-anchored censoring effect", ("real_anchored", "ours_minus", "MPC-PINN no-censoring", "diff"), -0.25, 2),
    # Section 4.5 patient-level sensitivity (results/realanchored_clustered.json, 92 source patients)
    ("RA patient-level ours - MVP", ("ra_patient", "ours_minus", M, "diff"), -1.07, 2),
    ("RA patient-level CI low vs MVP", ("ra_patient", "ours_minus", M, "ci95", 0), -1.15, 2),
    ("RA patient-level CI high vs MVP", ("ra_patient", "ours_minus", M, "ci95", 1), -0.98, 2),
    ("RA patient-level ours - no-censoring", ("ra_patient", "ours_minus", "MPC-PINN no-censoring", "diff"), -0.25, 2),
    ("RA patient-level ours - MLP", ("ra_patient", "ours_minus", L, "diff"), -0.02, 2),
    ("RA patient-level ours - GRU", ("ra_patient", "ours_minus", "MPC-GRU twin", "diff"), -0.03, 2),
    ("RA patient-level ours - physics", ("ra_patient", "ours_minus", "MPC-physics twin", "diff"), 0.02, 2),
]


def get(d, path):
    for k in path:
        d = d[k]
    return d


def main():
    res = json.load(open(os.path.join(ROOT, "results", "final_results.json")))
    res["ra_patient"] = json.load(open(os.path.join(ROOT, "results", "realanchored_clustered.json")))
    bad = 0
    for label, path, rep, dec in REPORTED:
        val = get(res, path)
        ok = round(val, dec) == round(rep, dec) or abs(val - rep) <= 0.5 * 10 ** (-dec) + 1e-12
        bad += not ok
        print(f"{'OK ' if ok else 'BAD'} {label:42s} reported {rep:<8g} computed {val:.4f}")
    print(f"\n{len(REPORTED) - bad}/{len(REPORTED)} manuscript values match the raw results")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
