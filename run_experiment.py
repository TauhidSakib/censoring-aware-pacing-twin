"""Run the virtual-patient study and stream live status for the monitor.

Pilot (go/no-go):   python run_experiment.py --tag pilot --n 4 --seeds 0
Full study:         python run_experiment.py --tag full --n 20 --seeds 0 1 2 3 4
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
import traceback
from multiprocessing import get_context

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

OURS = "MPC-PINN (ours)"
CLIN = "DDDR+AVsearch"
METRICS = ["deficit", "vpace_pct", "pulses_pm", "sync_pct", "pauses", "dec_ms", "score", "early_score", "brier"]
# Pre-declared composite (same weights as the MPC objective; fixed before any run)
W_DEF, W_VP, W_PPM = 30.0, 1.0, 0.004


def score(r):
    return W_DEF * r["deficit"] + W_VP * r["vpace_pct"] / 100 + W_PPM * r["pulses_pm"]


def _init_worker():
    import torch
    torch.set_num_threads(1)


def _job(args):
    kind, payload = args
    try:
        from pacing.controllers import all_controllers
        from pacing.extrap import extrap_test
        if kind == "loop":
            p, cset, ci, minutes, opts = payload
            from pacing.controllers import controller_set
            ctrl = controller_set(cset)[ci]
            from pacing.sim import run_day
            t0 = time.time()
            r = run_day(p, ctrl, minutes=minutes, **opts)
            r["score"] = score(r)
            r["early_score"] = W_DEF * r["early_deficit"] + W_VP * r["early_vpace_pct"] / 100 + W_PPM * r["early_pulses_pm"]
            tw = getattr(ctrl, "twin", None)
            r["brier"] = tw.brier / max(tw.n_brier, 1) if tw is not None else float("nan")
            if tw is not None:
                h = np.array(tw.brier_hist)
                r["brier_curve"] = [float(h[i:i + 100].mean()) for i in range(0, min(len(h), 1500), 100)]
                r["n_rollouts"] = getattr(ctrl, "n_rollouts", 0)
                r["twin_cfg"] = dict(update_every=tw.update_every, steps=tw.steps, window=tw.window)
            r.update(pid=p.pid, disease=p.disease, misspec=p.misspec, seed=p.seed, ctrl=ctrl.name,
                     wall=time.time() - t0)
            if getattr(ctrl, "twin", None) is not None:
                r["twin_params"] = ctrl.twin.n_params()
            return ("loop", r)
        p, seed = payload
        r = extrap_test(p, seed=seed)
        r.update(pid=p.pid, disease=p.disease, misspec=p.misspec)
        return ("extrap", r)
    except Exception:
        return ("error", traceback.format_exc())


class Status:
    def __init__(self, path, **meta):
        self.path = path
        self.s = dict(meta, started=time.time(), log=[], agg={}, extrap={}, verdict=None,
                      done=0, phase="starting", trace=None)
        self.logf = open(os.path.join(os.path.dirname(path), "run.log"), "a")

    def log(self, msg):
        line = time.strftime("%H:%M:%S ") + msg
        print(line, flush=True)
        if self.logf is not None:
            self.logf.write(line + "\n")
            self.logf.flush()
            os.fsync(self.logf.fileno())
        self.s["log"] = (self.s["log"] + [line])[-40:]

    def write(self):
        self.s["updated"] = time.time()
        el = self.s["updated"] - self.s["started"]
        self.s["elapsed_s"] = el
        d, t = self.s["done"], self.s.get("total", 1)
        self.s["eta_s"] = (el / d * (t - d)) if d else None
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.s, f, default=float)
        os.replace(tmp, self.path)


def aggregate(rows, names):
    agg = {}
    for n in names:
        rr = [r for r in rows if r["ctrl"] == n]
        if not rr:
            continue
        a = {"n": len(rr)}
        for m in METRICS:
            v = np.array([r[m] for r in rr], float)
            ok = v[~np.isnan(v)]
            a[m] = float(ok.mean()) if len(ok) else None
            a[m + "_sd"] = float(ok.std()) if len(ok) else None
        sc = np.sort(np.array([r["score"] for r in rr], float))
        a["score_cvar10"] = float(sc[-max(1, len(sc) // 10):].mean())      # mean of the worst 10% patient-days
        a["deficit_p99"] = float(np.percentile([r["deficit"] for r in rr], 99))
        agg[n] = a
    return agg


def verdict(rows, extrap):
    """Confirmatory success rule - written down BEFORE the full study (fresh cohorts).

    PRIMARY (all must pass -> GO); paired Wilcoxon over patient-days, Holm-corrected:
      P1 lower blood-flow deficit than DDDR+AVsearch
      P2 lower % ventricular pacing than DDDR+AVsearch
      P3 no more pauses than DDDR+AVsearch
      P4 better composite score than DDDR+AVsearch
      P5 censoring matters: better composite than the same PINN without censoring
    SECONDARY (reported, do not change GO):
      S1 non-inferior composite vs MLP-twin MPC (margin +0.10)
      S2 non-inferior composite vs physics-twin MPC (margin +0.10)
      S3 better first-5-min composite than physics-twin MPC
      S4 lower unseen-regime conduction error than MLP twin
    """
    from scipy.stats import wilcoxon

    def paired(a, b, m, subset=lambda r: True, alt="less"):
        A = {(r["pid"], r["seed"]): r[m] for r in rows if r["ctrl"] == a and subset(r)}
        B = {(r["pid"], r["seed"]): r[m] for r in rows if r["ctrl"] == b and subset(r)}
        k = sorted(set(A) & set(B))
        x, y = np.array([A[i] for i in k], float), np.array([B[i] for i in k], float)
        if len(k) < 5 or np.allclose(x, y):
            return dict(n=len(k), diff=float((x - y).mean()) if len(k) else 0.0, p=1.0)
        return dict(n=len(k), diff=float((x - y).mean()), p=float(wilcoxon(x, y, alternative=alt).pvalue))

    prim = [(f"P1 Lower blood-flow deficit than {CLIN}", paired(OURS, CLIN, "deficit")),
            (f"P2 Lower % V-pacing than {CLIN}", paired(OURS, CLIN, "vpace_pct")),
            (f"P4 Better composite than {CLIN}", paired(OURS, CLIN, "score")),
            ("P5 Censoring matters: better than PINN without censoring", paired(OURS, "MPC-PINN no-censoring", "score"))]
    # Holm correction over the tested primary hypotheses
    order = sorted(range(len(prim)), key=lambda i: prim[i][1]["p"])
    ok = [False] * len(prim)
    for rank, i in enumerate(order):
        if prim[i][1]["p"] * (len(prim) - rank) < 0.05 and prim[i][1]["diff"] < 0:
            ok[i] = True
        else:
            break
    checks = [(prim[i][0], ok[i], prim[i][1]) for i in range(len(prim))]
    t = paired(OURS, CLIN, "pauses", alt="greater")
    checks.insert(2, (f"P3 No more pauses than {CLIN}", t["diff"] <= 0.0, t))
    n_primary = len(checks)
    t = paired(OURS, "MPC-MLP twin", "score", alt="greater")
    checks.append(("S1 Non-inferior to MLP-twin MPC (margin 0.10)", t["diff"] <= 0.10, t))
    t = paired(OURS, "MPC-physics twin", "score", alt="greater")
    checks.append(("S2 Non-inferior to physics-twin MPC (margin 0.10)", t["diff"] <= 0.10, t))
    t = paired(OURS, "MPC-physics twin", "early_score")
    checks.append(("S3 Better first-5-min composite than physics-twin MPC", t["diff"] < 0 and t["p"] < 0.05, t))
    if extrap:
        x = np.array([e["pinn"]["q_mae_unseen"] for e in extrap]); y = np.array([e["mlp"]["q_mae_unseen"] for e in extrap])
        p = float(wilcoxon(x, y, alternative="less").pvalue) if not np.allclose(x, y) else 1.0
        checks.append(("S4 Lower unseen-regime conduction error than MLP twin", x.mean() < y.mean() and p < 0.05,
                       dict(pinn=float(x.mean()), mlp=float(y.mean()), p=p, n=len(x), diff=float((x - y).mean()))))
    t = paired(OURS, "MPC-MLP twin", "score")
    checks.append(("S5 Rank 1: better composite than MLP-twin MPC (superiority)", t["diff"] < 0 and t["p"] < 0.05, t))
    t = paired(OURS, "MPC-physics twin", "score")
    checks.append(("S6 Rank 1: better composite than physics-twin MPC (superiority)", t["diff"] < 0 and t["p"] < 0.05, t))
    # ---- v2 rules: tail risk, GRU baseline, upgrade over v1 (only evaluated when those controllers exist)
    def cvar_diff(a_, b_, m="score", nboot=2000):
        A = {(r["pid"], r["seed"]): r[m] for r in rows if r["ctrl"] == a_}
        B = {(r["pid"], r["seed"]): r[m] for r in rows if r["ctrl"] == b_}
        k = sorted(set(A) & set(B))
        if len(k) < 20:
            return None
        x, y = np.array([A[i] for i in k]), np.array([B[i] for i in k])
        cv = lambda v: np.sort(v)[-max(1, len(v) // 10):].mean()
        g = np.random.default_rng(0)
        bs = []
        for _ in range(nboot):
            idx = g.integers(0, len(k), len(k))
            bs.append(cv(x[idx]) - cv(y[idx]))
        lo, hi = np.percentile(bs, [2.5, 97.5])
        return dict(n=len(k), diff=float(cv(x) - cv(y)), ci95=[float(lo), float(hi)], p=float(np.mean(np.array(bs) >= 0)))
    names_present = {r["ctrl"] for r in rows}
    for b in ("MPC-MLP twin", "MPC-GRU twin"):
        if b in names_present:
            t = cvar_diff(OURS, b)
            if t:
                checks.append((f"S8 Lower tail risk (CVaR10 of composite) than {b}", t["ci95"][1] < 0, t))
    if "MPC-GRU twin" in names_present:
        t = paired(OURS, "MPC-GRU twin", "score", alt="greater")
        checks.append(("S9 Non-inferior to GRU-twin MPC (margin 0.10)", t["diff"] <= 0.10, t))
        t = paired(OURS, "MPC-GRU twin", "score")
        checks.append(("S9b Better composite than GRU-twin MPC (superiority)", t["diff"] < 0 and t["p"] < 0.05, t))
    if "MPC-PINN v1" in names_present:
        t = paired(OURS, "MPC-PINN v1", "score")
        checks.append(("S10 v2 upgrade better than PINN v1", t["diff"] < 0 and t["p"] < 0.05, t))
    if "MPC-MLP twin" in names_present:
        t = paired(OURS, "MPC-MLP twin", "score", alt="greater")
        checks.append(("S11 Non-inferior to MLP-twin MPC with tight margin 0.05", t["diff"] <= 0.05, t))
    MO = "Micro MPC-PINN (ours)"
    if any(r["ctrl"] == MO for r in rows):
        for b in ("Micro MPC-MLP", "Micro MPC-physics", CLIN):
            t = paired(MO, b, "score")
            checks.append((f"S7 Micro (pacemaker-budget) PINN better than {b}", t["diff"] < 0 and t["p"] < 0.05, t))
    go = all(c[1] for c in checks[:n_primary])
    return dict(go=bool(go), primary_pass=bool(go), n_primary=n_primary,
                checks=[dict(name=c[0], ok=bool(c[1]), stats=c[2]) for c in checks])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="pilot")
    ap.add_argument("--n", type=int, default=4, help="patients per disease per seed")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0])
    ap.add_argument("--minutes", type=float, default=20.0)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 2))
    ap.add_argument("--extrap-per-disease", type=int, default=4)
    ap.add_argument("--set", default="main", help="controller set: main | tune | tune2 | exp | lite")
    ap.add_argument("--undersense", type=float, default=0.0, help="fraction of atrial beats the device misses")
    ap.add_argument("--fresh", action="store_true", help="ignore saved results and start over")
    ap.add_argument("--drift-at", type=float, default=None, help="time (s) at which the AV node worsens")
    ap.add_argument("--cohort-base", type=int, default=1000, help="tuning cohorts use a different base")
    ap.add_argument("--cohort-file", default=None, help="JSON list of patients (e.g. PaceBench Part 5)")
    ap.add_argument("--clinical", default=None, help="primary clinical comparator (default DDDR+AVsearch)")
    a = ap.parse_args()
    global CLIN
    if a.clinical:
        CLIN = a.clinical

    from pacing.controllers import controller_set
    from pacing.sim import make_cohort
    names = [c.name for c in controller_set(a.set)]
    out_dir = os.path.join(ROOT, "runs", a.tag)
    os.makedirs(out_dir, exist_ok=True)
    latest = os.path.join(ROOT, "runs", "latest")
    if os.path.islink(latest) or os.path.exists(latest):
        os.remove(latest)
    os.symlink(out_dir, latest)

    opts = dict(atrial_undersense=a.undersense, drift_at=a.drift_at)
    if a.cohort_file:
        import dataclasses as _dc
        from pacing.sim import Hemo, Patient
        _f = {f_.name for f_ in _dc.fields(Patient)}
        _pl = []
        for d_ in json.load(open(a.cohort_file)):
            d_ = {k: v for k, v in d_.items() if k in _f}
            d_["hemo"] = Hemo(**d_["hemo"])
            d_["af_episodes"] = [tuple(e) for e in d_["af_episodes"]]
            _pl.append(Patient(**d_))
        a.seeds = [0]
        cohorts = {0: _pl}
    else:
        cohorts = {s: make_cohort(a.n, a.cohort_base + s, a.minutes) for s in a.seeds}
    loop_jobs = [("loop", (p, a.set, ci, a.minutes, opts)) for s in a.seeds for p in cohorts[s] for ci in range(len(names))]
    ex_pat = [] if a.extrap_per_disease == 0 else \
        [p for p in cohorts[a.seeds[0]] if int(p.pid.split("-")[1]) < a.extrap_per_disease]
    ex_jobs = [("extrap", (p, 0)) for p in ex_pat]
    # interleave: extrapolation first (fast feedback on the core claim), then closed loop
    jobs = ex_jobs + loop_jobs
    n_all = len(jobs)

    # ---- resume after a crash / power cut: every finished job is already on disk ----
    res_path = os.path.join(out_dir, "results.jsonl")
    ex_path = os.path.join(out_dir, "extrap.jsonl")
    if a.fresh:
        for pth in (res_path, ex_path):
            if os.path.exists(pth):
                os.remove(pth)

    def _read(pth):
        out = []
        if os.path.exists(pth):
            for line in open(pth):
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:   # half-written last line from a power cut
                    pass
        return out
    prev_rows, prev_ex = _read(res_path), _read(ex_path)
    # rewrite files without any torn line, then append from here on
    for pth, data in ((res_path, prev_rows), (ex_path, prev_ex)):
        with open(pth, "w") as fh:
            for r in data:
                fh.write(json.dumps(r) + "\n")
    done_loop = {(r["pid"], r["seed"], r["ctrl"]) for r in prev_rows}
    done_ex = {r["pid"] for r in prev_ex}
    jobs = [j for j in jobs if not (
        (j[0] == "loop" and (j[1][0].pid, j[1][0].seed, names[j[1][2]]) in done_loop) or
        (j[0] == "extrap" and j[1][0].pid in done_ex))]

    st = Status(os.path.join(out_dir, "status.json"), tag=a.tag, total=n_all, workers=a.workers,
                controllers=names, ours=OURS, clinical=CLIN, n_patients=sum(len(c) for c in cohorts.values()),
                seeds=a.seeds, minutes=a.minutes, n_extrap=len(ex_jobs), n_loop=len(loop_jobs))
    st.s["phase"] = "extrapolation test"
    st.log(f"run '{a.tag}': {st.s['n_patients']} patient-days x {len(names)} pacemakers "
           f"+ {len(ex_jobs)} extrapolation tests on {a.workers} workers")
    st.s["done"] = n_all - len(jobs)
    if st.s["done"]:
        st.log(f"RESUMING: {st.s['done']} jobs already saved on disk, {len(jobs)} left")
    st.write()

    rows, extrap, errors = list(prev_rows), list(prev_ex), 0
    trace_p = next((p for p in cohorts[a.seeds[0]] if p.disease == "SND"), cohorts[a.seeds[0]][0])
    trace_pid, trace_seed = trace_p.pid, trace_p.seed
    traces = {}
    fo = open(res_path, "a")
    fx = open(ex_path, "a")

    def _save(fh, r):
        fh.write(json.dumps(r) + "\n")
        fh.flush()
        os.fsync(fh.fileno())          # survives a power cut
    ctx = get_context("spawn")
    last_write = 0.0
    with ctx.Pool(a.workers, initializer=_init_worker) as pool:
        for kind, r in pool.imap_unordered(_job, jobs, chunksize=1):
            st.s["done"] += 1
            if kind == "error":
                errors += 1
                st.log("ERROR " + r.strip().splitlines()[-1])
            elif kind == "extrap":
                extrap.append(r)
                _save(fx, r)
                ex = {}
                for k in ("physics", "mlp", "pinn_naive", "pinn"):
                    ex[k] = dict(q_mae_unseen=float(np.mean([e[k]["q_mae_unseen"] for e in extrap])),
                                 c_mae_unseen_ms=float(np.nanmean([e[k]["c_mae_unseen_ms"] for e in extrap])),
                                 n=len(extrap))
                st.s["extrap"] = ex
                if r["disease"] == "MobitzI" and "curve" not in st.s:
                    st.s["curve"] = dict(pid=r["pid"], r_lo=r["r_lo"], **r["curves"])
                st.log(f"extrap {r['pid']:13s} unseen |q err|: PINN {r['pinn']['q_mae_unseen']:.3f}  "
                       f"MLP {r['mlp']['q_mae_unseen']:.3f}  physics {r['physics']['q_mae_unseen']:.3f}")
            else:
                tr = r.pop("trace")
                if r["pid"] == trace_pid and r["seed"] == trace_seed:
                    if r["ctrl"] in (OURS, CLIN, "DDDR"):
                        traces[r["ctrl"]] = tr
                        st.s["trace"] = dict(pid=trace_pid, series=traces)
                rows.append(r)
                _save(fo, r)
                if st.s["phase"] != "closed-loop pacing":
                    st.s["phase"] = "closed-loop pacing"
                if r["ctrl"] in (OURS, CLIN):
                    st.log(f"{r['pid']:13s} {r['ctrl']:16s} deficit {r['deficit']:.3f}  V-paced {r['vpace_pct']:5.1f}%  "
                           f"pulses/min {r['pulses_pm']:5.1f}")
            if time.time() - last_write > 1.0:
                st.s["agg"] = aggregate(rows, names)
                st.s["errors"] = errors
                st.write()
                last_write = time.time()
    fo.close()
    fx.close()
    st.s["agg"] = aggregate(rows, names)
    # per-disease and wrong-physics breakdown
    by = {}
    for dis in sorted({r["disease"] for r in rows}):
        by[dis] = aggregate([r for r in rows if r["disease"] == dis], names)
    st.s["by_disease"] = by
    st.s["by_misspec"] = {str(m): aggregate([r for r in rows if r["misspec"] == m], names) for m in (False, True)}
    st.s["verdict"] = verdict(rows, extrap)
    st.s["phase"] = "done"
    st.s["errors"] = errors
    v = st.s["verdict"]
    st.log(("GO ✅" if v["go"] else "NO-GO ❌") + " — " +
           ", ".join(("✓ " if c["ok"] else "✗ ") + c["name"] for c in v["checks"]))
    st.write()
    with open(os.path.join(out_dir, "extrap.json"), "w") as f:
        json.dump(extrap, f)


if __name__ == "__main__":
    main()
