"""PaceBench Part 3: real AV-node behaviour during atrial fibrillation (LTAFDB + MIT-BIH AFDB).

Every record stays one real patient from one source. Output (pacebench/part3_af_avnode/):
  records/<source>_<record>.npz  beat times t (s), in-AF flag, conducted flag, RR (s)
  patients.csv                   one row per patient: source, counts, AF burden, RR statistics, usability
  tasks.json                     task definitions (T1 chronological, T2 unseen fastest AF) and rules
  leaderboard.csv                baseline results already computed in runs/af2_* (development vs confirmation)
Run: .venv/bin/python -I pacebench/build_part3.py
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "pacebench", "part3_af_avnode")
os.makedirs(os.path.join(OUT, "records"), exist_ok=True)
BEATS = set("NLRBAaJSVrFejnE/fQ?")


def load_beats(source, rec):
    import wfdb
    path = os.path.join(ROOT, "data", source, rec)
    if source == "ltafdb":
        ann = wfdb.rdann(path, "atr")
        fs, rhythm, t, af, cond = float(ann.fs), None, [], [], []
        for smp, sym, aux in zip(ann.sample, ann.symbol, ann.aux_note):
            if sym == "+":
                rhythm = (aux or "").strip("\x00").strip()
            elif sym in BEATS:
                t.append(smp / fs)
                af.append(rhythm == "(AFIB")
                cond.append(sym in "N?")
        return np.array(t), np.array(af), np.array(cond), "manual beat + rhythm annotations (.atr)"
    ra = wfdb.rdann(path, "atr")
    fs = float(ra.fs)
    changes = [(s / fs, (a or "").strip("\x00").strip()) for s, a in zip(ra.sample, ra.aux_note)]
    ext = "qrsc" if os.path.exists(path + ".qrsc") else "qrs"
    t = wfdb.rdann(path, ext).sample / fs
    af = np.zeros(len(t), bool)
    for i, (s, lab) in enumerate(changes):
        e = changes[i + 1][0] if i + 1 < len(changes) else np.inf
        if lab == "(AFIB":
            af |= (t >= s) & (t < e)
    kind = "manually corrected beats (.qrsc)" if ext == "qrsc" else "automatic beat detections (.qrs)"
    return t, af, np.ones(len(t), bool), kind + " + manual rhythm (.atr)"


def usable_rr(t, af, cond):
    rr = np.diff(t)
    ok = af[1:] & af[:-1] & cond[1:] & cond[:-1] & (rr > 0.25) & (rr < 2.5)
    return rr, ok


def main():
    rows = []
    for source in ("ltafdb", "afdb"):
        d = os.path.join(ROOT, "data", source)
        recs = sorted({p.split(".")[0] for p in os.listdir(d) if p.endswith(".atr")})
        for rec in recs:
            try:
                t, af, cond, kind = load_beats(source, rec)
            except Exception as e:                       # record without usable annotations
                rows.append(dict(patient_id=f"{source}_{rec}", source=source, record=rec, usable=False,
                                 note=f"unreadable: {type(e).__name__}"))
                continue
            rr, ok = usable_rr(t, af, cond)
            np.savez_compressed(os.path.join(OUT, "records", f"{source}_{rec}.npz"), t=t.astype(np.float64),
                                in_af=af, conducted=cond)
            r_af = rr[ok]
            rows.append(dict(patient_id=f"{source}_{rec}", source=source, record=rec, annotation=kind,
                             n_beats=int(len(t)), duration_h=float((t[-1] - t[0]) / 3600) if len(t) else 0.0,
                             af_burden=float(af.mean()) if len(t) else 0.0, n_af_rr=int(ok.sum()),
                             mean_rr_af=float(r_af.mean()) if len(r_af) else float("nan"),
                             sd_rr_af=float(r_af.std()) if len(r_af) else float("nan"),
                             usable=bool(ok.sum() >= 2000 + 8), note=""))
            print(f"{source:6s} {rec:6s} beats {len(t):7d} AF RR {int(ok.sum()):7d} usable {rows[-1]['usable']}", flush=True)
    import csv
    keys = ["patient_id", "source", "record", "annotation", "n_beats", "duration_h", "af_burden", "n_af_rr",
            "mean_rr_af", "sd_rr_af", "usable", "note"]
    with open(os.path.join(OUT, "patients.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})
    tasks = dict(
        features="history of 8 consecutive usable AF RR intervals: [RR(n-1), RR(n-2), mean8, SD8]; target RR(n)",
        usable_rule="consecutive beats inside (AFIB, both AV-conducted, 0.25 < RR < 2.5 s, >= 2000 usable RR",
        T1="chronological: first 50% of a patient's usable AF beats -> train (last 20% of that = validation), "
           "second 50% -> test",
        T2="unseen regime: train on beats whose mean8 >= patient median (slower AF; last 20% = validation); "
           "test on beats with mean8 <= patient 20th percentile (fastest AF, never seen)",
        metrics="test negative log-likelihood per beat (primary), MAE of predicted mean RR (ms), 90% interval coverage",
        caps="train <= 15000, validation <= 4000, test <= 20000 beats per patient (random, seeded)",
        protocol="LTAFDB = development set; AFDB = held-out confirmation set (pre-registered in "
                 "realdata/PREREGISTRATION_AFDB.md)")
    json.dump(tasks, open(os.path.join(OUT, "tasks.json"), "w"), indent=1)
    lb = []
    for src, tag in (("ltafdb", "af2_ltafdb"), ("afdb", "af2_afdb")):
        p = os.path.join(ROOT, "runs", tag, "results.jsonl")
        if not os.path.exists(p):
            continue
        res = [json.loads(l) for l in open(p)]
        res = [r for r in res if "T1_hazs_hybrid" in r]
        for task in ("T1", "T2"):
            for k in ("exg_physics", "exg_mlp", "exg_hybrid", "haz_physics", "haz_mlp", "haz_hybrid",
                      "hazs_physics", "hazs_mlp", "hazs_hybrid"):
                v = lambda m: np.array([r[f"{task}_{k}"][m] for r in res])
                lb.append(dict(split=src, role="development" if src == "ltafdb" else "confirmation", task=task,
                               model=k, n_patients=len(res), nll_median=float(np.median(v("nll"))),
                               mae_ms=float(v("mae_ms").mean()), cov90=float(v("cov90").mean()),
                               n_params=int(res[0][f"{task}_{k}"]["n_params"])))
    with open(os.path.join(OUT, "leaderboard.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(lb[0].keys()))
        w.writeheader()
        w.writerows(lb)
    u = [r for r in rows if r.get("usable")]
    print(f"\n{len(rows)} patients, {len(u)} usable ({sum(r['source'] == 'ltafdb' for r in u)} LTAFDB, "
          f"{sum(r['source'] == 'afdb' for r in u)} AFDB), {sum(r.get('n_af_rr', 0) for r in u):,} usable AF RR intervals")


if __name__ == "__main__":
    main()
