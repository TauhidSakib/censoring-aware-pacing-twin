"""PaceBench Part 5: real-anchored virtual cohort.

For each usable real AF patient (Part 3), fit the simulator's AV node (refractory period ERP, atrial impulse interval,
concealed-conduction factor) so that the simulated ventricular response reproduces that patient's real RR
distribution (quantiles 10/25/50/75/90). Each fitted node becomes one virtual brady-tachy patient whose AV-node
refractoriness, also used during sinus rhythm, is anchored to a real person. Everything else is simulated and labelled
SYNTHETIC. Provenance (source patient id) is kept for every virtual patient.

Output (pacebench/part5_virtual_cohort/): fits.csv, fit_quality.json, cohort.json, fig_fit.png/pdf
Run: .venv/bin/python -I pacebench/build_part5.py
"""
import csv
import dataclasses
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
P3 = os.path.join(ROOT, "pacebench", "part3_af_avnode")
OUT = os.path.join(ROOT, "pacebench", "part5_virtual_cohort")
os.makedirs(OUT, exist_ok=True)
QS = [10, 25, 50, 75, 90]
D_FIT = 0.1          # resting-level demand during the fit


def gen_af_rr(p, n_beats, seed, d=D_FIT):
    """Ventricular response of the simulator's AF branch (identical logic to sim.run_day, no pacing backup)."""
    from pacing.sim import AVState, av_true
    rng = np.random.default_rng(seed)
    st = AVState(p.c_min)
    tV, next_af = 0.0, 0.05
    out = np.empty(n_beats)
    for b in range(n_beats):
        if next_af < tV:
            next_af = tV + 0.05
        t_back = tV + 3.0
        tV_new = None
        while True:
            ta = next_af
            if ta >= t_back:
                break
            next_af = ta + max(0.09, rng.normal(p.af_mu, p.af_sd))
            q, c = av_true(p, ta - tV, d, 0.0, st)
            if rng.random() < p.af_conceal * float(q):
                cs = float(c) + rng.normal(0, 0.008)
                if ta + cs < t_back:
                    tV_new = ta + cs
                    st.cprev = cs
                break
        if tV_new is None:
            tV_new = t_back
        out[b] = tV_new - tV
        st.rr_prev = out[b]
        tV = tV_new
    return out


def base_patient(i):
    from pacing.sim import make_patient
    return make_patient("BTS_AF", i, 8800 * 10007 + i, False, 20.0)      # v2 calibrated simulator


def with_params(p, x):
    erp, mu, conc = x
    return dataclasses.replace(p, erp=float(erp), af_mu=float(mu), af_conceal=float(conc))


def unpack(z):
    s = lambda v: 1 / (1 + np.exp(-v))
    return 0.12 + 0.78 * s(z[0]), 0.09 + 0.26 * s(z[1]), 0.05 + 0.95 * s(z[2])


def pack(x):
    lg = lambda v: np.log(v / (1 - v))
    return np.array([lg((x[0] - 0.12) / 0.78), lg((x[1] - 0.09) / 0.26), lg((x[2] - 0.05) / 0.95)])


def fit_one(args):
    idx, pid = args
    from scipy.optimize import minimize
    z = np.load(os.path.join(P3, "records", f"{pid}.npz"))
    t, af, cond = z["t"], z["in_af"], z["conducted"]
    rr = np.diff(t)
    ok = af[1:] & af[:-1] & cond[1:] & cond[:-1] & (rr > 0.25) & (rr < 2.5)
    real = rr[ok]
    target = np.percentile(real, QS)
    base = base_patient(idx)

    def loss(x, n=1500):
        sim = gen_af_rr(with_params(base, x), n, seed=idx)
        return float(np.sum((np.percentile(sim, QS) - target) ** 2))
    grid = [(e, m, c) for e in (0.2, 0.3, 0.45, 0.6, 0.8) for m in (0.12, 0.17, 0.24) for c in (0.2, 0.5, 0.9)]
    best = min(grid, key=loss)
    res = minimize(lambda zz: loss(unpack(zz), 3000), pack(best), method="Nelder-Mead",
                   options=dict(maxfev=160, xatol=1e-3, fatol=1e-6))
    x = unpack(res.x)
    sim = gen_af_rr(with_params(base, x), 6000, seed=idx + 1000)          # fresh seed for the quality check
    from scipy.stats import ks_2samp
    return dict(patient_id=pid, erp=x[0], af_mu=x[1], af_conceal=x[2], real_mean=float(real.mean()),
                real_sd=float(real.std()), sim_mean=float(sim.mean()), sim_sd=float(sim.std()),
                real_q=target.tolist(), sim_q=np.percentile(sim, QS).tolist(),
                ks=float(ks_2samp(real[np.random.default_rng(0).choice(len(real), min(len(real), 6000), False)],
                                  sim).statistic), loss=float(res.fun))


def main():
    pats = [r for r in csv.DictReader(open(os.path.join(P3, "patients.csv"))) if r["usable"] == "True"]
    done = {}
    fp = os.path.join(OUT, "fits.jsonl")
    if os.path.exists(fp):                               # resumable
        for l in open(fp):
            try:
                r = json.loads(l)
                done[r["patient_id"]] = r
            except json.JSONDecodeError:
                pass
    todo = [(i, r["patient_id"]) for i, r in enumerate(pats) if r["patient_id"] not in done]
    fo = open(fp, "a")
    with get_context("spawn").Pool(10) as pool:
        for r in pool.imap_unordered(fit_one, todo):
            done[r["patient_id"]] = r
            fo.write(json.dumps(r) + "\n")
            fo.flush()
            os.fsync(fo.fileno())
            print(f"{r['patient_id']:12s} ERP {r['erp']*1000:4.0f} ms  atrial {r['af_mu']*1000:4.0f} ms  conceal "
                  f"{r['af_conceal']:.2f} | mean RR real {r['real_mean']:.3f} sim {r['sim_mean']:.3f}  KS {r['ks']:.3f}",
                  flush=True)
    fo.close()
    fits = [done[r["patient_id"]] for r in pats]
    with open(os.path.join(OUT, "fits.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, ["patient_id", "erp", "af_mu", "af_conceal", "real_mean", "sim_mean", "real_sd", "sim_sd",
                               "ks", "loss"])
        w.writeheader()
        for r in fits:
            w.writerow({k: r[k] for k in w.fieldnames})
    rm, sm = np.array([r["real_mean"] for r in fits]), np.array([r["sim_mean"] for r in fits])
    rs, ss = np.array([r["real_sd"] for r in fits]), np.array([r["sim_sd"] for r in fits])
    ks = np.array([r["ks"] for r in fits])
    q = dict(n=len(fits), r_mean=float(np.corrcoef(rm, sm)[0, 1]), r_sd=float(np.corrcoef(rs, ss)[0, 1]),
             mae_mean_ms=float(1000 * np.abs(rm - sm).mean()), mae_sd_ms=float(1000 * np.abs(rs - ss).mean()),
             ks_median=float(np.median(ks)), ks_p90=float(np.percentile(ks, 90)))
    json.dump(q, open(os.path.join(OUT, "fit_quality.json"), "w"), indent=1)
    print("fit quality:", q)
    # virtual cohort: one virtual patient per real patient, 3 independent simulated days each
    cohort = []
    for i, (r, pr) in enumerate(zip(fits, pats)):
        for rep in range(3):
            from pacing.sim import make_patient
            p = make_patient("BTS_AF", i, 8900 * 10007 + i * 7 + rep, False, 20.0)
            p = with_params(p, (r["erp"], r["af_mu"], r["af_conceal"]))
            d = dataclasses.asdict(p)
            d["pid"] = f"RA-{r['patient_id']}-d{rep}"
            d["provenance"] = dict(source_patient=r["patient_id"], fitted=["erp", "af_mu", "af_conceal"],
                                   synthetic=["everything else"])
            cohort.append(d)
    json.dump(cohort, open(os.path.join(OUT, "cohort.json"), "w"))
    print(f"virtual cohort: {len(cohort)} patient-days from {len(fits)} real patients")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(6.6, 3.0))
    for ax, a, b, lab in ((axs[0], rm, sm, "mean RR in AF (s)"), (axs[1], rs, ss, "SD of RR in AF (s)")):
        lim = [min(a.min(), b.min()) * 0.9, max(a.max(), b.max()) * 1.05]
        ax.plot(lim, lim, color="#999", ls="--", lw=0.8)
        ax.scatter(a, b, s=12, color="#257de0", edgecolor="white", lw=0.4)
        ax.set_xlabel(f"real patient: {lab}")
        ax.set_ylabel(f"fitted virtual patient: {lab}")
        r_ = np.corrcoef(a, b)[0, 1]
        ax.set_title(f"r = {r_:.2f}", loc="left", fontsize=9)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"Real-anchored virtual cohort: fit to {len(fits)} real AF patients", x=0.02, ha="left", fontsize=10)
    fig.tight_layout()
    for e in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig_fit.{e}"), dpi=300, bbox_inches="tight")


if __name__ == "__main__":
    main()
