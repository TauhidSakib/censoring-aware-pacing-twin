"""R1: QRS sensing accuracy on MIT-BIH Arrhythmia (48 records) with the wfdb GQRS detector.
Run: .venv/bin/python -I realdata/mitdb_sensing.py"""
import json, os
import numpy as np
import wfdb
from wfdb import processing as wp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "mitdb")
OUT = os.path.join(ROOT, "runs", "realdata")
BEATS = set("NLRBAaJSVrFejnE/fQ?")
PACED = {"102", "104", "107", "217"}

def one(rec):
    path = os.path.join(DATA, rec)
    r = wfdb.rdrecord(path, channels=[0], physical=False)
    ann = wfdb.rdann(path, "atr")
    ref = np.array([s for s, y in zip(ann.sample, ann.symbol) if y in BEATS])
    det = wp.gqrs_detect(d_sig=r.d_signal[:, 0], fs=r.fs, adc_gain=r.adc_gain[0], adc_zero=r.adc_zero[0])
    c = wp.compare_annotations(ref, np.asarray(det), int(0.15 * r.fs))
    m = np.asarray(c.matching_sample_nums)
    ok = m >= 0
    dif = 1000 * (np.asarray(det)[m[ok]] - ref[ok]) / r.fs   # signed timing difference (ms)
    return dict(rec=rec, paced=rec in PACED, n_ref=int(len(ref)), tp=int(c.tp), fn=int(c.fn), fp=int(c.fp),
                bias_ms=float(dif.mean()), jitter_ms=float(dif.std()))

def main():
    os.makedirs(OUT, exist_ok=True)
    recs = sorted(p[:-4] for p in os.listdir(DATA) if p.endswith(".atr"))
    rows = [one(r) for r in recs]
    def agg(rs):
        tp, fn, fp = (sum(r[k] for r in rs) for k in ("tp", "fn", "fp"))
        return dict(records=len(rs), beats=sum(r["n_ref"] for r in rs), sensitivity=tp / (tp + fn),
                    ppv=tp / (tp + fp), missed_pct=100 * fn / (tp + fn),
                    jitter_ms=float(np.average([r["jitter_ms"] for r in rs], weights=[r["tp"] for r in rs])),
                    bias_ms=float(np.average([r["bias_ms"] for r in rs], weights=[r["tp"] for r in rs])),
                    worst_record_missed_pct=max(100 * r["fn"] / max(r["tp"] + r["fn"], 1) for r in rs))
    out = dict(all=agg(rows), paced=agg([r for r in rows if r["paced"]]),
               non_paced=agg([r for r in rows if not r["paced"]]), per_record=rows)
    json.dump(out, open(os.path.join(OUT, "mitdb_sensing.json"), "w"), indent=1)
    for k in ("all", "non_paced", "paced"):
        a = out[k]
        print(f"{k:10s} records {a['records']:2d} beats {a['beats']:6d}  Se {100*a['sensitivity']:.2f}%  "
              f"PPV {100*a['ppv']:.2f}%  missed {a['missed_pct']:.2f}% (worst record {a['worst_record_missed_pct']:.1f}%)  "
              f"bias {a['bias_ms']:+.1f} ms, jitter (SD) {a['jitter_ms']:.1f} ms")

if __name__ == "__main__":
    main()
