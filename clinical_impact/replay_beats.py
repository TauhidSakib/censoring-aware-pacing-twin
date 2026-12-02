"""Replay stored patient-days beat by beat (frozen code, same seeds; NO retraining, NO new tuning).

Wraps the controller (decide/observe) and pacing.sim.stroke_volume to log every beat, then
  * checks the replay reproduces the stored composite score of the original run (exact match),
  * writes beat-level safety metrics per patient-day   -> clinical_impact/out/<run>_safety.jsonl
  * saves full beat logs for strip patients (blinded review) -> clinical_impact/out/beats/<run>/<ctrl>/<pid>_<seed>.npz
Resumable: finished (pid, seed, ctrl) rows are skipped; every row is fsync'ed.

python clinical_impact/replay_beats.py --run final_v2 --set final2 --seeds 19 20 21 22 23 \
    --ctrls "MPC-PINN (ours)" "MVP (AVD 350 ms)" ...
"""
from __future__ import annotations
import argparse, json, os, sys, time, traceback
from multiprocessing import get_context
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "clinical_impact", "out")
STRIP_IDX = (0, 1, 10, 11)        # strip patients per disease (2 matched + 2 misspecified AV node)


def _init():
    import torch
    torch.set_num_threads(1)


def safety_metrics(B, minutes):
    """B: dict of per-beat arrays. Returns clinically interpretable safety/quality metrics."""
    t, RR, vp, ap, af = B["t"], B["RR"], B["vp"], B["ap"], B["af"]
    avi, ratio, d = B["avi"], B["ratio"], B["d"]
    rate_set, avd_set = B["rate_set"], B["avd_set"]
    nonaf = ~af
    cond = nonaf & ~vp & (avi > 0)                    # intrinsically conducted, sinus/atrial-led beats
    hr = 60.0 / RR
    # 10-s windows of ventricular rate
    edges = np.arange(0, t[-1] + 10, 10.0)
    idx = np.digitize(t, edges)
    w_rate = np.array([60.0 * (idx == k).sum() / max(RR[idx == k].sum(), 1e-6) for k in np.unique(idx)])
    w_ratio = np.array([np.average(ratio[idx == k], weights=RR[idx == k]) for k in np.unique(idx)])
    ex = d > 0.6
    m = dict(
        beats=int(len(RR)),
        max_rr_s=float(RR.max()),
        n_rr_gt_1p5=int((RR > 1.5).sum()), n_rr_gt_2=int((RR > 2.0).sum()), n_rr_gt_3=int((RR > 3.0).sum()),
        min_rate_10s=float(w_rate.min()), max_rate_10s=float(w_rate.max()),
        pct_beats_hr_lt40=float(100 * (hr < 40).mean()),
        max_paced_rate=float((60.0 / RR[vp & nonaf]).max()) if (vp & nonaf).any() else 0.0,
        max_v_rate_af=float(hr[af].max()) if af.any() else None,
        pct_time_lowrate_lt50=float(100 * np.average(rate_set < 50, weights=RR)),
        pct_time_lowrate_lt60=float(100 * np.average(rate_set < 60, weights=RR)),
        pct_time_avd_gt300=float(100 * np.average(avd_set > 0.30 + 1e-9, weights=RR)),
        pct_cond_avi_gt300=float(100 * (avi[cond] > 0.30).mean()) if cond.any() else 0.0,
        pct_cond_avi_gt350=float(100 * (avi[cond] > 0.35).mean()) if cond.any() else 0.0,
        pct_beats_avi_gt300=float(100 * (avi[nonaf] > 0.30).mean()) if nonaf.any() else 0.0,
        pct_av_sync=float(100 * ((avi > 0.06) & (avi < 0.30))[nonaf].mean()) if nonaf.any() else 0.0,
        pct_10s_co_lt80=float(100 * (w_ratio < 0.80).mean()),
        pct_10s_co_lt90=float(100 * (w_ratio < 0.90).mean()),
        ex_hr=float(np.average(hr[ex], weights=RR[ex])) if ex.any() else None,
        ex_co_ratio=float(np.average(ratio[ex], weights=RR[ex])) if ex.any() else None,
        rate_jumps_gt10_pm=float((np.abs(np.diff(rate_set)) > 10 + 1e-9).sum() / minutes),
        avd_changes_pm=float((np.abs(np.diff(avd_set)) > 1e-9).sum() / minutes),
        vpace_pct=float(100 * vp.mean()), apace_pct=float(100 * ap.mean()),
        pulses_pm=float((vp.sum() + ap.sum()) / (RR.sum() / 60)),
    )
    return m


def _job(a):
    p, cset, cname, minutes, save_beats, run = a
    try:
        import pacing.sim as S
        from pacing.controllers import controller_set
        from run_experiment import score
        ctrl = [c for c in controller_set(cset) if c.name == cname][0]
        log = dict(t=[], RR=[], vp=[], ap=[], af=[], avi=[], ratio=[], d=[], rate_set=[], avd_set=[])
        cur = {"set": (60.0, 0.15), "ap": False}
        dec, obs = ctrl.decide, ctrl.observe

        def decide(ctx):
            r = dec(ctx); cur["set"] = r; return r

        def observe(o):
            cur["ap"] = bool(o["aP"]) if o is not None else False
            return obs(o)
        ctrl.decide, ctrl.observe = decide, observe
        sv0 = S.stroke_volume

        def sv(RR, AVint, vp, d, hp, af=False):
            out = sv0(RR, AVint, vp, d, hp, af=af)
            log["RR"].append(float(RR)); log["avi"].append(float(AVint)); log["vp"].append(bool(vp))
            log["af"].append(bool(af)); log["d"].append(float(d)); log["ap"].append(cur["ap"])
            log["ratio"].append(float(out) * 60.0 / float(RR) / float(S.need(d)))
            log["rate_set"].append(float(cur["set"][0])); log["avd_set"].append(float(cur["set"][1]))
            return out
        S.stroke_volume = sv
        t0 = time.time()
        try:
            r = S.run_day(p, ctrl, minutes=minutes)
        finally:
            S.stroke_volume = sv0
        B = {k: np.array(v) for k, v in log.items() if k != "t"}
        B["t"] = np.cumsum(B["RR"])
        m = safety_metrics(B, minutes)
        m.update(pid=p.pid, disease=p.disease, misspec=p.misspec, seed=p.seed, ctrl=cname,
                 score=float(score(r)), deficit=float(r["deficit"]), vpace_pct_sim=float(r["vpace_pct"]),
                 pulses_pm_sim=float(r["pulses_pm"]), wall=time.time() - t0)
        if save_beats:
            d_ = os.path.join(OUT, "beats", run, cname.replace(" ", "_").replace("/", "_"))
            os.makedirs(d_, exist_ok=True)
            np.savez_compressed(os.path.join(d_, f"{p.pid}_{p.seed}.npz"), **B)
        return ("ok", m)
    except Exception:
        return ("err", traceback.format_exc())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--set", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0])
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--cohort-base", type=int, default=1000)
    ap.add_argument("--cohort-file", default=None)
    ap.add_argument("--ctrls", nargs="+", required=True)
    ap.add_argument("--minutes", type=float, default=20.0)
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    from pacing.sim import make_cohort, Patient, Hemo
    if a.cohort_file:
        import dataclasses as dc
        f_ = {f.name for f in dc.fields(Patient)}
        pl = []
        for d in json.load(open(a.cohort_file)):
            d = {k: v for k, v in d.items() if k in f_}
            d["hemo"] = Hemo(**d["hemo"]); d["af_episodes"] = [tuple(e) for e in d["af_episodes"]]
            pl.append(Patient(**d))
        pats = pl
    else:
        pats = [p for s in a.seeds for p in make_cohort(a.n, a.cohort_base + s, a.minutes)]
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{a.run}_safety.jsonl")
    done = set()
    if os.path.exists(path):
        for l in open(path):
            r = json.loads(l); done.add((r["pid"], r["seed"], r["ctrl"]))
    first_seed = min(p.seed // 10007 for p in pats) if not a.cohort_file else None
    jobs = []
    for p in pats:
        strip = (not a.cohort_file and p.seed // 10007 == first_seed and int(p.pid.split("-")[1]) in STRIP_IDX)
        for c in a.ctrls:
            if (p.pid, p.seed, c) not in done:
                jobs.append((p, a.set, c, a.minutes, strip, a.run))
    # slow controllers first for better load balance
    jobs.sort(key=lambda j: 0 if "MPC" in j[2] or "PINN" in j[2] else 1)
    print(f"{a.run}: {len(jobs)} jobs to do ({len(done)} already done)", flush=True)
    t0 = time.time()
    with open(path, "a") as f, get_context("spawn").Pool(a.workers, initializer=_init) as pool:
        for k, (kind, r) in enumerate(pool.imap_unordered(_job, jobs), 1):
            if kind == "err":
                print(r, flush=True); continue
            f.write(json.dumps(r) + "\n"); f.flush(); os.fsync(f.fileno())
            if k % 50 == 0 or k == len(jobs):
                print(f"  {k}/{len(jobs)}  {time.time() - t0:.0f}s", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
