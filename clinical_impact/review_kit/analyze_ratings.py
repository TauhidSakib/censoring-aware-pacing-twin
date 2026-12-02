"""Analyse returned blinded ratings. Usage: python analyze_ratings.py rater1.csv rater2.csv [...]
Unblinds with KEY_DO_NOT_SHARE.csv. Reports: % rated safe, appropriateness (Wilcoxon, ours vs MVP),
preference (two-sided sign test), per indication, and inter-rater agreement (Cohen/Fleiss kappa on preference)."""
import csv, os, sys
from collections import defaultdict
import numpy as np
from scipy.stats import wilcoxon, binomtest
HERE = os.path.dirname(os.path.abspath(__file__))
key = {int(r["case"]): r for r in csv.DictReader(open(os.path.join(HERE, "KEY_DO_NOT_SHARE.csv")))}
rows = []
for i, f in enumerate(sys.argv[1:]):
    for r in csv.DictReader(open(f)):
        if not r["A_appropriate_1to5"]: continue
        k = key[int(r["case"])]; o, m = ("A", "B") if k["A"] == "ours" else ("B", "A")
        pref = r["prefer_A_B_none"].strip().upper()
        rows.append(dict(rater=r["rater_id"] or f"r{i}", case=int(r["case"]), ind=k["indication"], sit=k["situation"],
                         safe_o=r[f"{o}_safe_YN"].strip().upper() == "Y", safe_m=r[f"{m}_safe_YN"].strip().upper() == "Y",
                         app_o=float(r[f"{o}_appropriate_1to5"]), app_m=float(r[f"{m}_appropriate_1to5"]),
                         pref="ours" if pref == o else "MVP" if pref == m else "none"))
def report(rs, lab):
    ao, am = np.array([r["app_o"] for r in rs]), np.array([r["app_m"] for r in rs])
    po, pm = sum(r["pref"] == "ours" for r in rs), sum(r["pref"] == "MVP" for r in rs)
    p_app = wilcoxon(ao, am).pvalue if not np.allclose(ao, am) else 1.0
    p_pref = binomtest(po, po + pm).pvalue if po + pm else 1.0
    print(f"{lab:28s} n={len(rs):3d} safe ours {100*np.mean([r['safe_o'] for r in rs]):5.1f}% MVP {100*np.mean([r['safe_m'] for r in rs]):5.1f}% | "
          f"appropriateness {ao.mean():.2f} vs {am.mean():.2f} (p={p_app:.3g}) | prefer ours {po} MVP {pm} none {len(rs)-po-pm} (p={p_pref:.3g})")
report(rows, "ALL")
for ind in sorted({r["ind"] for r in rows}): report([r for r in rows if r["ind"] == ind], ind)
for s in sorted({r["sit"] for r in rows}): report([r for r in rows if r["sit"] == s], s)
raters = sorted({r["rater"] for r in rows})
if len(raters) >= 2:
    cats = ["ours", "MVP", "none"]; by = defaultdict(dict)
    for r in rows: by[r["case"]][r["rater"]] = r["pref"]
    cases = [c for c in by if len(by[c]) == len(raters)]
    n = len(raters); M = np.array([[sum(by[c][x] == k for x in raters) for k in cats] for c in cases], float)
    P = ((M * (M - 1)).sum(1) / (n * (n - 1))).mean(); pe = ((M.sum(0) / M.sum()) ** 2).sum()
    print(f"Fleiss kappa (preference, {len(cases)} cases, {n} raters): {(P - pe) / (1 - pe):.2f}")
