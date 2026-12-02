"""1. Projected HF / AF risk from V-pacing % (see ANALYSIS_PLAN.md). Uses stored results only."""
import json, os
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "clinical_impact", "out"); os.makedirs(OUT, exist_ok=True)
MVP = "MVP (AVD 350 ms)"
COMPS = [("final_v2", "MPC-PINN (ours)", "Twin-MPC (main run)"), ("final_v2", "Micro MPC-PINN (ours)", "Micro MPC (implantable)"),
         ("confirm4", "PINN+MLP average", "Final model (confirm4)"), ("realanchored", "MPC-PINN (ours)", "Real-anchored (Part 5)")]
LN = lambda lo, hi: (np.log(hi) - np.log(lo)) / (2 * 1.96)
E = dict(S_HF=(np.log(2.99), LN(1.15, 7.75)), S_AF=(np.log(1.36), LN(1.09, 1.69)),
         M_AF=(np.log(0.74), LN(0.57, 0.97)), M_CVH=(np.log(0.77), LN(0.61, 0.97)))
M_DVP = 45.11 - 7.96


def pairs(run, ours):
    A, B = {}, {}
    for l in open(os.path.join(ROOT, "runs", run, "results.jsonl")):
        r = json.loads(l)
        if r["ctrl"] == ours: A[(r["pid"], r["seed"])] = r
        if r["ctrl"] == MVP: B[(r["pid"], r["seed"])] = r
    k = sorted(set(A) & set(B))
    return np.array([A[i]["vpace_pct"] for i in k]), np.array([B[i]["vpace_pct"] for i in k]), np.array([A[i]["disease"] for i in k])


def metrics(a, b, e):
    """a, b: VP% ours / MVP. e: dict of log-effects. Returns ours-vs-MVP projections."""
    hf = lambda v: np.where(v > 40, np.exp(e["S_HF"]), 1.0)
    saf = lambda v: np.exp(e["S_AF"] * np.minimum(v, 85) / 25)
    bhf = lambda v: 1.3 + (v - 7) * (3.1 - 1.3) / (75 - 7)
    baf = lambda v: 5.3 + (v - 7) * (7.7 - 5.3) / (75 - 7)
    m = lambda key, v: np.exp(e[key] / (-M_DVP) * v)   # relative odds vs VP=0 (log-linear)
    return {
        "VP ours %": a.mean(), "VP MVP %": b.mean(),
        "VP>40% ours (share)": 100 * (a > 40).mean(), "VP>40% MVP (share)": 100 * (b > 40).mean(),
        "HF hosp. relative hazard (Sweeney)": hf(a).mean() / hf(b).mean(),
        "AF relative hazard (Sweeney)": saf(a).mean() / saf(b).mean(),
        "1-y HF hosp. per 1000 (BRADYCARE) ours": 10 * bhf(a).mean(), "1-y HF hosp. per 1000 (BRADYCARE) MVP": 10 * bhf(b).mean(),
        "1-y HF hosp. avoided per 1000 (BRADYCARE)": 10 * (bhf(b) - bhf(a)).mean(),
        "1-y pers. AF avoided per 1000 (BRADYCARE)": 10 * (baf(b) - baf(a)).mean(),
        "Pers. AF relative odds (Mei)": m("M_AF", a).mean() / m("M_AF", b).mean(),
        "CV hosp. relative odds (Mei)": m("M_CVH", a).mean() / m("M_CVH", b).mean(),
    }


def boot(a, b, n=2000, seed=0):
    g = np.random.default_rng(seed)
    point = metrics(a, b, {k: v[0] for k, v in E.items()})
    draws = []
    for _ in range(n):
        i = g.integers(0, len(a), len(a))
        e = {k: g.normal(m, s) for k, (m, s) in E.items()}
        draws.append(metrics(a[i], b[i], e))
    return {k: [point[k], *np.percentile([d[k] for d in draws], [2.5, 97.5])] for k in point}


def main():
    res = {}
    groups = [("PRIMARY: SND + brady-tachy", ("SND", "BTS_AF")), ("All indications", None),
              ("SND", ("SND",)), ("Brady-tachy + AF", ("BTS_AF",)), ("AVB1", ("AVB1",)), ("Mobitz I", ("MobitzI",)),
              ("Mobitz II", ("MobitzII",)), ("CHB", ("CHB",))]
    for run, ours, lab in COMPS:
        a, b, dis = pairs(run, ours)
        res[lab] = {}
        for gname, sel in groups:
            m = np.ones(len(a), bool) if sel is None else np.isin(dis, sel)
            if m.sum() < 5: continue
            res[lab][gname] = dict(n=int(m.sum()), **boot(a[m], b[m]))
    json.dump(res, open(os.path.join(OUT, "risk_projection.json"), "w"), indent=1)
    # markdown table
    f = lambda x: f"{x[0]:.2f} ({x[1]:.2f}-{x[2]:.2f})"
    g = lambda x: f"{x[0]:+.1f} ({x[1]:+.1f} to {x[2]:+.1f})"
    L = ["# Projected HF / AF risk: ours vs MVP (model-based; see ANALYSIS_PLAN.md)", "",
         "Relative values < 1 favour ours; 'avoided per 1000' > 0 favours ours. 95% intervals include patient AND literature uncertainty.", ""]
    for lab, d in res.items():
        L += [f"## {lab}", "", "| Group | n | VP ours vs MVP (%) | VP>40% share ours vs MVP | HF hosp. HR (Sweeney) | AF HR (Sweeney) | HF hosp. avoided /1000/y (BRADYCARE) | Pers. AF avoided /1000/y (BRADYCARE) | Pers. AF OR (Mei) | CV hosp. OR (Mei) |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for gname, r in d.items():
            L.append(f"| {gname} | {r['n']} | {r['VP ours %'][0]:.1f} vs {r['VP MVP %'][0]:.1f} | {r['VP>40% ours (share)'][0]:.0f}% vs {r['VP>40% MVP (share)'][0]:.0f}% | "
                     f"{f(r['HF hosp. relative hazard (Sweeney)'])} | {f(r['AF relative hazard (Sweeney)'])} | {g(r['1-y HF hosp. avoided per 1000 (BRADYCARE)'])} | "
                     f"{g(r['1-y pers. AF avoided per 1000 (BRADYCARE)'])} | {f(r['Pers. AF relative odds (Mei)'])} | {f(r['CV hosp. relative odds (Mei)'])} |")
        L.append("")
    open(os.path.join(OUT, "risk_projection.md"), "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
