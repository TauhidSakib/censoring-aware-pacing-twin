"""Writes live PaceBench build status every 5 s to runs/pacebench_status/status.json (read by monitor/pacebench.html
and the SwiftBar overlay). Run in the background: python monitor/pacebench_status.py"""
import csv
import glob
import json
import os
import re
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "runs", "pacebench_status")
os.makedirs(OUT, exist_ok=True)
PB = os.path.join(ROOT, "pacebench")
hist = []          # (time, n_downloaded) for rate


def part3():
    p = os.path.join(PB, "part3_af_avnode", "patients.csv")
    if not os.path.exists(p):
        return dict(state="pending")
    r = list(csv.DictReader(open(p)))
    u = [x for x in r if x["usable"] == "True"]
    return dict(state="done", patients=len(r), usable=len(u),
                af_rr=sum(int(x["n_af_rr"] or 0) for x in u),
                by_source={s: sum(x["source"] == s for x in u) for s in ("ltafdb", "afdb")})


def part4():
    p = os.path.join(PB, "part4_clinical_reference", "reference_values.csv")
    if not os.path.exists(p):
        return dict(state="pending")
    r = list(csv.DictReader(open(p)))
    return dict(state="done", values=len(r), publications=len({x["source"] for x in r}))


def part5():
    q = os.path.join(PB, "part5_virtual_cohort", "fit_quality.json")
    s = os.path.join(ROOT, "runs", "realanchored", "status.json")
    out = dict(state="pending")
    if os.path.exists(q):
        out = dict(state="done", **json.load(open(q)))
    if os.path.exists(s):
        ag = json.load(open(s))["agg"]
        out["ranking"] = sorted(([k, round(v["score"], 3)] for k, v in ag.items()), key=lambda t: t[1])
    return out


def part12():
    logp = os.path.join(ROOT, "runs_part12.log")
    summ = os.path.join(PB, "part12_paced_ecg", "summary.json")
    log = open(logp).read().splitlines() if os.path.exists(logp) else []
    total = None
    for l in log:
        m = re.search(r"index: (\d+) ECGs \((\d+) paced\) from (\d+) patients", l)
        if m:
            total, paced, pats = map(int, m.groups())
    n = len(glob.glob(os.path.join(ROOT, "data", "paced_ecg_waveforms", "**", "*.dat"), recursive=True))
    now = time.time()
    hist.append((now, n))
    while len(hist) > 2 and now - hist[0][0] > 300:
        hist.pop(0)
    rate = (hist[-1][1] - hist[0][1]) / max(hist[-1][0] - hist[0][0], 1) * 60 if len(hist) > 1 else 0.0
    if os.path.exists(summ):
        state = "done"
    elif total and n >= total:
        state = "computing features + baselines"
    elif total:
        state = "downloading waveforms"
    else:
        state = "indexing"
    out = dict(state=state, total=total, downloaded=min(n, total or n), rate_per_min=round(rate, 1),
               eta_s=((total - n) / rate * 60) if (total and rate > 0 and n < total) else None, log=log[-12:])
    if total:
        out.update(paced=paced, patients=pats)
    if state == "done":
        out["summary"] = json.load(open(summ))
    return out


def main():
    t0 = time.time()
    while True:
        p = dict(p3=part3(), p4=part4(), p5=part5(), p12=part12())
        parts_done = sum(v["state"] == "done" for v in p.values())
        dl = p["p12"]
        # dashboard-compatible fields so the SwiftBar overlay keeps working
        s = dict(tag="PaceBench build", phase=f"part 1-2: {dl['state']}", parts=p, parts_done=parts_done,
                 total=dl.get("total") or 1, done=dl.get("downloaded") or 0, eta_s=dl.get("eta_s"), started=t0,
                 updated=time.time(), elapsed_s=time.time() - t0, log=dl.get("log", []), controllers=[], agg={},
                 ours="", clinical="", n_patients=dl.get("patients") or 0, extrap={}, verdict=None)
        tmp = os.path.join(OUT, "status.json.tmp")
        json.dump(s, open(tmp, "w"))
        os.replace(tmp, os.path.join(OUT, "status.json"))
        if parts_done == 4:
            break
        time.sleep(5)


if __name__ == "__main__":
    main()
