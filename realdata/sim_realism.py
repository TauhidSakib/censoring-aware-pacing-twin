"""R3: does simulated AF look like real AF? Mean RR and RR-CV of intrinsically conducted AF beats
in simulated brady-tachy patients (VVI 40 backup, i.e. almost no pacing) vs the 84 real LTAFDB patients."""
import json, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pacing.controllers import Base
from pacing.sim import make_cohort, run_day

class VVI40(Base):
    name, mode = "VVI40", "VVI"
    def decide(self, ctx): return (40.0, 0.15)

def main():
    sim = []
    for seed in (19, 20, 21, 22, 23):
        for p in make_cohort(20, 1000 + seed, 20.0):
            if p.disease != "BTS_AF":
                continue
            b = []
            run_day(p, VVI40(), beats_out=b)
            rr = np.array([x[1] for x in b if x[2] and not x[3]])
            if len(rr) > 100:
                sim.append(dict(pid=p.pid, seed=seed, mean_rr=float(rr.mean()), cv_rr=float(rr.std() / rr.mean())))
    real = [json.loads(l) for l in open(os.path.join(ROOT, "runs/realdata/ltaf_results.jsonl"))]
    real = [r for r in real if "mean_rr" in r]
    def q(v): return [float(np.percentile(v, k)) for k in (5, 25, 50, 75, 95)]
    rm, rc = np.array([r["mean_rr"] for r in real]), np.array([r["cv_rr"] for r in real])
    sm, sc = np.array([r["mean_rr"] for r in sim]), np.array([r["cv_rr"] for r in sim])
    inside = np.mean((sm >= rm.min()) & (sm <= rm.max()) & (sc >= rc.min()) & (sc <= rc.max()))
    out = dict(real=dict(n=len(real), mean_rr_pct=q(rm), cv_pct=q(rc)),
               sim=dict(n=len(sim), mean_rr_pct=q(sm), cv_pct=q(sc)),
               sim_inside_real_range=float(inside))
    json.dump(out, open(os.path.join(ROOT, "runs/realdata/sim_realism.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
