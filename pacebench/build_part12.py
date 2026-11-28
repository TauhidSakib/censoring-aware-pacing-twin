"""PaceBench Parts 1-2: real paced 12-lead ECGs (PTB-XL + MIMIC-IV-ECG) and beat-level paced labels (MIT-BIH).

Part 1 (paced vs not paced, ECG level): PTB-XL 'PACE' (cardiologist-validated) + matched non-paced ECGs;
         MIMIC-IV-ECG machine-report text (weak labels), one ECG per patient.
Part 2 (pacing mode, weak labels): MIMIC-IV-ECG reports -> atrial-paced / ventricular-paced / dual-paced / demand.
Beat level: MIT-BIH Arrhythmia paced records 102, 104, 107, 217 (paced '/' and fusion 'f' beats).
Baseline: handcrafted pacing features (spike slope energy, QRS width proxy) + logistic regression and gradient boosting,
patient-level train/val/test split (no patient in two splits).
Resumable: waveforms already on disk are skipped.  Run: .venv/bin/python -I pacebench/build_part12.py [--n-mimic 1500]
"""
import argparse
import ast
import csv
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "pacebench", "part12_paced_ecg")
WAV = os.path.join(ROOT, "data", "paced_ecg_waveforms")
os.makedirs(OUT, exist_ok=True)
os.makedirs(WAV, exist_ok=True)
PACED = re.compile(r"paced|pacing|pacemaker")
MODES = [("dual-paced", r"dual[- ]paced|av dual|a-v dual|atrial and ventricular|av sequential"),
         ("ventricular-paced", r"ventricular[- ]pac|v[- ]paced"),
         ("atrial-paced", r"atrial[- ]pac"),
         ("demand/other", r"demand|intermittent|pacemaker|paced|pacing")]


def fetch(url_base, rel):
    """Download rel.hea and rel.dat under WAV (skip if present)."""
    ok = True
    for ext in (".hea", ".dat"):
        dst = os.path.join(WAV, rel + ext)
        if os.path.exists(dst) and os.path.getsize(dst) > 0:
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        r = subprocess.run(["curl", "-sfL", "--retry", "3", "--max-time", "120", "-o", dst + ".part", f"{url_base}/{rel}{ext}"])
        if r.returncode == 0:
            os.replace(dst + ".part", dst)
        else:
            ok = False
    return ok


def index_ptbxl(rng):
    d = pd.read_csv(os.path.join(ROOT, "data", "ptbxl", "ptbxl_database.csv"))
    d["codes"] = d.scp_codes.apply(ast.literal_eval)
    d["paced"] = d.codes.apply(lambda c: "PACE" in c)
    pos = d[d.paced]
    neg = d[~d.paced & ~d.patient_id.isin(pos.patient_id)].sample(2 * len(pos), random_state=0)
    out = []
    for _, r in pd.concat([pos, neg]).iterrows():
        out.append(dict(source="ptbxl", record=f"ptbxl/{r.filename_hr}", patient=f"ptbxl_{int(r.patient_id)}",
                        paced=bool(r.paced), mode="", label_quality="cardiologist (SCP code PACE)",
                        url="https://physionet-open.s3.amazonaws.com/ptb-xl/1.0.3", rel=r.filename_hr))
    return out


def index_mimic(n, rng):
    mm = pd.read_csv(os.path.join(ROOT, "data", "mimic_ecg", "machine_measurements.csv"), low_memory=False)
    rl = pd.read_csv(os.path.join(ROOT, "data", "mimic_ecg", "record_list.csv"))
    rep = mm[[c for c in mm.columns if c.startswith("report_")]].fillna("").astype(str).agg(" | ".join, axis=1).str.lower()
    mm["paced"] = rep.str.contains(PACED)
    mm["mode"] = ""
    for name, pat in MODES[::-1]:                    # most specific label wins
        mm.loc[mm.paced & rep.str.contains(pat, regex=True), "mode"] = name
    mm = mm.merge(rl[["study_id", "path"]], on="study_id")
    pos = mm[mm.paced].groupby("subject_id").head(1)
    neg = mm[~mm.subject_id.isin(mm[mm.paced].subject_id)].groupby("subject_id").head(1)
    pos = pos.sample(min(n, len(pos)), random_state=0)
    neg = neg.sample(min(n, len(neg)), random_state=0)
    out = []
    for _, r in pd.concat([pos, neg]).iterrows():
        out.append(dict(source="mimic", record=f"mimic/{r.path}", patient=f"mimic_{int(r.subject_id)}",
                        paced=bool(r.paced), mode=r["mode"], label_quality="machine report (weak)",
                        url="https://physionet.org/files/mimic-iv-ecg/1.0", rel=r.path))
    stats = dict(total_ecgs=int(len(mm)), paced_ecgs=int(mm.paced.sum()),
                 paced_patients=int(mm[mm.paced].subject_id.nunique()),
                 mode_counts={k: int(v) for k, v in mm[mm.paced]["mode"].value_counts().items()})
    return out, stats


def features(rec_path):
    """Handcrafted pacing features from a 12-lead 10-s ECG at 500 Hz."""
    import wfdb
    sig, f = wfdb.rdsamp(rec_path)
    sig = np.nan_to_num(sig)
    fs = f["fs"]
    d1 = np.diff(sig, axis=0) * fs                            # mV/s: pacing spikes are extremely steep
    sl = np.abs(d1)
    feats = []
    for q in (99.5, 99.9, 100):
        feats.append(np.log1p(np.percentile(sl, q, axis=0)).mean())
    spike_thr = np.percentile(sl, 99.9, axis=0)
    peaks = (sl > 0.5 * spike_thr[None, :]).sum(0)
    feats += [np.log1p(peaks).mean(), np.log1p(np.median(sl, axis=0)).mean()]
    lead = sig[:, 1] if sig.shape[1] > 1 else sig[:, 0]       # lead II
    env = np.convolve(np.abs(np.diff(lead)), np.ones(int(0.04 * fs)) / int(0.04 * fs), mode="same")
    above = env > 0.3 * env.max()
    runs = np.diff(np.flatnonzero(np.diff(np.r_[0, above.astype(int), 0])))[::2] if above.any() else np.array([0])
    feats += [np.median(runs) / fs, np.percentile(runs, 90) / fs]              # QRS-width proxy (s)
    kurt = ((sl - sl.mean(0)) ** 4).mean(0) / (sl.var(0) ** 2 + 1e-9)
    feats.append(np.log1p(kurt).mean())
    return np.array(feats, float)


def mitbih_beats():
    import wfdb
    rows = []
    for rec in ("102", "104", "107", "217"):
        a = wfdb.rdann(os.path.join(ROOT, "data", "mitdb", rec), "atr")
        sy = np.array(a.symbol)
        rows.append(dict(record=rec, paced=int((sy == "/").sum()), fusion=int((sy == "f").sum()),
                         normal=int((sy == "N").sum()), other=int(np.isin(sy, list("LRVAaJSEj!jQ")).sum())))
    return rows


def split_patients(items, seed=0):
    pats = sorted({it["patient"] for it in items})
    g = np.random.default_rng(seed)
    g.shuffle(pats)
    n = len(pats)
    lab = {p: "train" if i < 0.7 * n else "val" if i < 0.85 * n else "test" for i, p in enumerate(pats)}
    for it in items:
        it["split"] = lab[it["patient"]]
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-mimic", type=int, default=1500)
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    items = index_ptbxl(rng)
    mim, mstats = index_mimic(a.n_mimic, rng)
    items = split_patients(items + mim)
    print(f"index: {len(items)} ECGs ({sum(i['paced'] for i in items)} paced) from {len({i['patient'] for i in items})} "
          f"patients; downloading waveforms (resumable) ...", flush=True)
    with ThreadPoolExecutor(24) as ex:
        ok = list(ex.map(lambda it: fetch(it["url"], it["rel"]), items))
    items = [it for it, o in zip(items, ok) if o]
    print(f"waveforms on disk: {len(items)}", flush=True)
    X, keep = [], []
    for it in items:
        try:
            X.append(features(os.path.join(WAV, it["rel"])))
            keep.append(it)
        except Exception:
            pass
    X, items = np.array(X), keep
    with open(os.path.join(OUT, "index.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, ["source", "record", "patient", "paced", "mode", "label_quality", "split"])
        w.writeheader()
        for it in items:
            w.writerow({k: it[k] for k in w.fieldnames})
    np.save(os.path.join(OUT, "features.npy"), X)
    # ---------------- baselines (patient-level split)
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import f1_score, roc_auc_score
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    y = np.array([it["paced"] for it in items], int)
    sp = np.array([it["split"] for it in items])
    src = np.array([it["source"] for it in items])
    res = {}
    for name, mdl in (("logistic", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))),
                      ("gradient_boosting", HistGradientBoostingClassifier(max_iter=300, random_state=0))):
        mdl.fit(X[sp == "train"], y[sp == "train"])
        pr = mdl.predict_proba(X)[:, 1]
        r = {}
        for s in ("ptbxl", "mimic", "all"):
            m = (sp == "test") & ((src == s) if s != "all" else True)
            if m.sum() > 10 and len(set(y[m])) == 2:
                r[s] = dict(n=int(m.sum()), auroc=float(roc_auc_score(y[m], pr[m])),
                            f1=float(f1_score(y[m], pr[m] > 0.5)))
        res[name] = r
    # mode classification (MIMIC paced only, weak labels)
    mi = np.array([(it["source"] == "mimic" and it["paced"] and it["mode"] != "") for it in items])
    modes = np.array([it["mode"] for it in items])
    mode_res = {}
    if mi.sum() > 100:
        tr, te = mi & (sp == "train"), mi & (sp == "test")
        clf = HistGradientBoostingClassifier(max_iter=300, random_state=0).fit(X[tr], modes[tr])
        from sklearn.metrics import balanced_accuracy_score
        mode_res = dict(n_test=int(te.sum()), balanced_accuracy=float(balanced_accuracy_score(modes[te], clf.predict(X[te]))),
                        classes={k: int((modes[mi] == k).sum()) for k in sorted(set(modes[mi]))})
    summary = dict(n_ecgs=len(items), n_paced=int(y.sum()), n_patients=len({it["patient"] for it in items}),
                   by_source={s: dict(n=int((src == s).sum()), paced=int(y[src == s].sum())) for s in ("ptbxl", "mimic")},
                   mimic_full_table=mstats, paced_detection=res, mode_classification=mode_res,
                   mitbih_beat_level=mitbih_beats())
    json.dump(summary, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
    print(json.dumps(summary, indent=1)[:3000])


if __name__ == "__main__":
    main()
