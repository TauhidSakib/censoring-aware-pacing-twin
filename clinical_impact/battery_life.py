"""2. Battery longevity model (see ANALYSIS_PLAN.md). Uses stored pulse rates + measured micro-MPC power."""
import json, os, itertools
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "clinical_impact", "out")
MVP = "MVP (AVD 350 ms)"
BASE = dict(V=2.5, pw=0.4e-3, R=500.0, eta=0.7, I_house=7e-6, cap_Ah=1.0, Vbat=2.8)
ALG_UW = {"none": (0.0, 0.0), "micro measured (EFM32PG1)": (7.8, 8.4), "micro optimised forecast": (1.2, 2.3)}
CONV = 0.85


def years(ppm, alg_uw=0.0, **kw):
    c = {**BASE, **kw}
    I_pulse = c["V"] / c["R"] * c["pw"] * ppm / 60.0 / c["eta"]
    I_alg = alg_uw * 1e-6 / c["Vbat"] / CONV
    return c["cap_Ah"] / (c["I_house"] + I_pulse + I_alg) / 8766.0


def load(run, ctrl):
    out = {}
    for l in open(os.path.join(ROOT, "runs", run, "results.jsonl")):
        r = json.loads(l)
        if r["ctrl"] == ctrl: out[(r["pid"], r["seed"])] = (r["pulses_pm"], r["disease"])
    return out


def main():
    rows = []
    C = [("final_v2", "MPC-PINN (ours)", "Twin-MPC full (pulses only; not implantable)", "none"),
         ("final_v2", "Micro MPC-PINN (ours)", "Micro MPC, measured board power", "micro measured (EFM32PG1)"),
         ("final_v2", "Micro MPC-PINN (ours)", "Micro MPC, optimised forecast", "micro optimised forecast"),
         ("final_v2", "DDDR+AVsearch", "DDDR+AV search", "none"),
         ("confirm4", "PINN+MLP average", "Final model (pulses only)", "none"),
         ("realanchored", "MPC-PINN (ours)", "Real-anchored twin-MPC (pulses only)", "none")]
    groups = [("All", None), ("SND", "SND"), ("Brady-tachy+AF", "BTS_AF"), ("AVB1", "AVB1"), ("Mobitz I", "MobitzI"),
              ("Mobitz II", "MobitzII"), ("CHB", "CHB")]
    for run, ctrl, lab, alg in C:
        A, B = load(run, ctrl), load(run, MVP)
        k = sorted(set(A) & set(B))
        for gname, dis in groups:
            kk = [i for i in k if dis is None or A[i][1] == dis]
            if not kk: continue
            pa = np.array([A[i][0] for i in kk]); pb = np.array([B[i][0] for i in kk])
            lo, hi = ALG_UW[alg]
            ya = np.array([years(p, (lo + hi) / 2) for p in pa]); yb = np.array([years(p) for p in pb])
            # sensitivity over device/lead/battery assumptions (paired, mean over patients)
            sens = []
            for V, R, Ih, cap, eta, au in itertools.product((1.5, 2.5, 3.5), (400, 500, 1000), (5e-6, 7e-6, 10e-6),
                                                             (0.8, 1.0, 1.2), (0.5, 0.7, 0.9), (lo, hi)):
                kw = dict(V=V, R=R, I_house=Ih, cap_Ah=cap, eta=eta)
                sens.append(np.mean([years(p, au, **kw) for p in pa]) - np.mean([years(p, **kw) for p in pb]))
            rows.append(dict(comparison=lab, group=gname, n=len(kk), pulses_ours=float(pa.mean()), pulses_mvp=float(pb.mean()),
                             years_ours=float(ya.mean()), years_mvp=float(yb.mean()), delta_years=float((ya - yb).mean()),
                             delta_months=float(12 * (ya - yb).mean()), sens_min_years=float(min(sens)), sens_max_years=float(max(sens)),
                             share_longer=float(100 * (ya > yb).mean())))
    json.dump(dict(assumptions=BASE, algorithm_uW=ALG_UW, converter=CONV, rows=rows), open(os.path.join(OUT, "battery_life.json"), "w"), indent=1)
    L = ["# Battery longevity: ours vs MVP 350 ms (model-based)", "",
         "Base case 2.5 V / 0.4 ms / 500 Ohm, output efficiency 0.7, housekeeping 7 uA, 1.0 Ah. MVP algorithm cost assumed inside housekeeping.",
         "Sensitivity range = min..max of the paired difference over 3^5 x 2 device/lead/battery/algorithm-power settings.", "",
         "| Comparison | Group | Pulses/min ours vs MVP | Years ours vs MVP | Difference (months) | Sensitivity (years) | Patient-days longer |",
         "|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['comparison']} | {r['group']} | {r['pulses_ours']:.0f} vs {r['pulses_mvp']:.0f} | {r['years_ours']:.1f} vs {r['years_mvp']:.1f} | "
                 f"{r['delta_months']:+.1f} | {r['sens_min_years']:+.2f} to {r['sens_max_years']:+.2f} | {r['share_longer']:.0f}% |")
    open(os.path.join(OUT, "battery_life.md"), "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
