"""Calibrate the healthy AV node of the simulator against real-world ventricular-pacing percentages.

External targets: BRADYCARE I+II (Arnold et al., EP Europace 2023; 2,592 pacemaker patients), median %VP:
  sinus node disease  : standard fixed AV delay 44 %, AV hysteresis 3 %
  AV block            : standard fixed AV delay 98 %, AV hysteresis 25 %
Proxies: standard = DDD, LR 60, fixed paced AV delay 180 ms (typical nominal); AV hysteresis = MVP-style, 400 ms.
Only the SND targets are used for calibration: the BRADYCARE AV-block group is mostly intermittent block, whereas
our AV-block scenarios include 25% complete heart block, so the AVB numbers are reported but not fitted.
Calibration patients use their own cohort base (7000) and are never used for tuning or testing.
Free parameters: healthy-AV-node ERP range and cycle-length dependence kcl of the ERP.
"""
import itertools
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
TARGET = dict(SND_std=44.0, SND_avh=3.0, AVB_std=98.0, AVB_avh=25.0)
ERP = [(0.25, 0.35), (0.22, 0.32), (0.20, 0.28)]
KCL = [0.0, 0.25, 0.5]
CMIN = [(0.12, 0.17), (0.10, 0.16), (0.12, 0.20)]


def one(args):
    erp, kcl, cmin = args
    from pacing.controllers import DDD, MVP
    from pacing.sim import DISEASES, make_patient, run_day
    cal = dict(erp=erp, kcl=kcl, cmin=cmin)
    vp = {k: [] for k in TARGET}
    plan = [("SND", 20)] + [(d, 5) for d in ("AVB1", "MobitzI", "MobitzII", "CHB")]
    for dis, n in plan:
        for i in range(n):
            p = make_patient(dis, i, 7000 * 10007 + DISEASES.index(dis) * 101 + i, i % 2 == 1, 20.0, cal=cal)
            g = "SND" if dis == "SND" else "AVB"
            vp[f"{g}_std"].append(run_day(p, DDD(0.18))["vpace_pct"])
            p = make_patient(dis, i, 7000 * 10007 + DISEASES.index(dis) * 101 + i, i % 2 == 1, 20.0, cal=cal)
            vp[f"{g}_avh"].append(run_day(p, MVP(0.40))["vpace_pct"])
    med = {k: float(np.median(v)) for k, v in vp.items()}
    loss = abs(med["SND_std"] - 44) / 44 + abs(med["SND_avh"] - 3) / 10      # SND only (see docstring)
    return dict(erp=erp, kcl=kcl, cmin=cmin, median_vp=med, loss=float(loss))


def main():
    os.environ.setdefault("PYTHONHASHSEED", "0")
    grid = list(itertools.product(ERP, KCL, CMIN))
    with get_context("spawn").Pool(10) as pool:
        res = pool.map(one, grid)
    res.sort(key=lambda r: r["loss"])
    print("targets", TARGET)
    for r in res:
        m = r["median_vp"]
        print(f"ERP {r['erp']} kcl {r['kcl']:.2f} cmin {r['cmin']}  SND std {m['SND_std']:5.1f} avh {m['SND_avh']:5.1f} | "
              f"AVB std {m['AVB_std']:5.1f} avh {m['AVB_avh']:5.1f}  loss {r['loss']:.3f}")
    json.dump(dict(targets=TARGET, results=res, chosen=res[0]),
              open(os.path.join(ROOT, "runs", "sim_calibration.json"), "w"), indent=1)
    print("chosen:", res[0]["erp"], res[0]["kcl"], res[0]["cmin"])


if __name__ == "__main__":
    main()
