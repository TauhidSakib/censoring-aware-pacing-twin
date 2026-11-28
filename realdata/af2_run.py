"""Run AF twin v2 on a dataset. Resumable (fsync after every patient), live status for the monitor.

  .venv/bin/python -I realdata/af2_run.py ltafdb    # development (exploratory)
  .venv/bin/python -I realdata/af2_run.py afdb      # confirmation (pre-registered, run once)
"""
import json
import os
import sys
import time
import traceback
from multiprocessing import get_context

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "realdata"))
OURS = "hazs_hybrid"


def features(t, ok):
    rr = np.diff(t)
    valid = ok[1:] & ok[:-1] & (rr > 0.25) & (rr < 2.5)
    X, y = [], []
    for k in range(8, len(rr)):
        if valid[k - 8:k + 1].all():
            h = rr[k - 8:k]
            X.append([h[-1], h[-2], h.mean(), h.std()])
            y.append(rr[k])
    return np.array(X, np.float32), np.array(y, np.float32)


def load(dataset, rec):
    import wfdb
    path = os.path.join(ROOT, "data", dataset, rec)
    if dataset == "ltafdb":
        ann = wfdb.rdann(path, "atr")
        fs, rhythm, t, ok = float(ann.fs), None, [], []
        for smp, sym, aux in zip(ann.sample, ann.symbol, ann.aux_note):
            if sym == "+":
                rhythm = (aux or "").strip("\x00").strip()
            elif sym in set("NLRBAaJSVrFejnE/fQ?"):
                t.append(smp / fs)
                ok.append(rhythm == "(AFIB" and sym in "N?")
        return features(np.array(t), np.array(ok))
    # MIT-BIH AF database: rhythm labels in .atr, beats in .qrsc (manually corrected) if present, else .qrs
    ra = wfdb.rdann(path, "atr")
    fs = float(ra.fs)
    changes = [(s / fs, (a or "").strip("\x00").strip()) for s, a in zip(ra.sample, ra.aux_note)]
    ext = "qrsc" if os.path.exists(path + ".qrsc") else "qrs"
    qa = wfdb.rdann(path, ext)
    t = qa.sample / fs
    ok = np.zeros(len(t), bool)
    for i, (s, lab) in enumerate(changes):
        e = changes[i + 1][0] if i + 1 < len(changes) else np.inf
        if lab == "(AFIB":
            ok |= (t >= s) & (t < e)
    return features(t, ok)


def one(args):
    dataset, rec = args
    import torch
    torch.set_num_threads(1)
    try:
        import af2
        X, y = load(dataset, rec)
        if len(y) < 2000:
            return dict(rec=rec, skipped=f"only {len(y)} usable AF beats")
        return af2.split_and_run(X, y, rec)
    except Exception:
        return dict(rec=rec, error=traceback.format_exc())


def cliffs_delta(x, y):
    """Paired effect size: P(ours better) - P(other better) over patients."""
    d = np.sign(y - x)
    return float(d.mean())


def boot_ci(diff, n=5000, seed=0):
    r = np.random.default_rng(seed)
    b = np.array([np.median(r.choice(diff, len(diff))) for _ in range(n)])
    return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def summarize(rows, kinds):
    from scipy.stats import wilcoxon
    ok = [r for r in rows if "T1_" + OURS in r]
    out = dict(n_patients=len(ok), n_skipped=len(rows) - len(ok), tasks={})
    for task in ("T1", "T2"):
        T = dict(models={}, tests=[])
        for k in kinds:
            v = lambda m: np.array([r[f"{task}_{k}"][m] for r in ok])
            T["models"][k] = dict(nll_mean=float(v("nll").mean()), nll_median=float(np.median(v("nll"))),
                                  mae_ms=float(v("mae_ms").mean()), cov90=float(v("cov90").mean()),
                                  n_params=int(ok[0][f"{task}_{k}"]["n_params"]))
        others = [k for k in kinds if k != OURS]
        x = np.array([r[f"{task}_{OURS}"]["nll"] for r in ok])
        ps = []
        for k in others:
            z = np.array([r[f"{task}_{k}"]["nll"] for r in ok])
            p = float(wilcoxon(x, z, alternative="less").pvalue) if not np.allclose(x, z) else 1.0
            ps.append(p)
            T["tests"].append(dict(vs=k, median_diff=float(np.median(x - z)), ci95_median_diff=boot_ci(x - z),
                                   cliffs_delta=cliffs_delta(x, z), wins=f"{int((x < z).sum())}/{len(x)}", p=p))
        order = np.argsort(ps)
        run = 0.0
        for rank, i in enumerate(order):
            run = max(run, min(1.0, ps[i] * (len(ps) - rank)))
            T["tests"][i]["p_holm"] = run
            T["tests"][i]["supported"] = bool(run < 0.05 and T["tests"][i]["median_diff"] < 0)
        out["tasks"][task] = T
    return out


def main():
    dataset = sys.argv[1]
    import af2
    kinds = af2.KINDS
    out_dir = os.path.join(ROOT, "runs", f"af2_{dataset}")
    os.makedirs(out_dir, exist_ok=True)
    res = os.path.join(out_dir, "results.jsonl")
    done = {}
    if os.path.exists(res):
        for line in open(res):
            try:
                r = json.loads(line)
                done[r["rec"]] = r
            except json.JSONDecodeError:
                pass
    with open(res, "w") as f:
        for r in done.values():
            f.write(json.dumps(r) + "\n")
    ddir = os.path.join(ROOT, "data", dataset)
    recs = sorted({p.split(".")[0] for p in os.listdir(ddir) if p.endswith(".atr")})
    todo = [r for r in recs if r not in done]
    t0, log = time.time(), []
    n0 = len(done)

    def status(phase):
        el = time.time() - t0
        k = len(done) - n0
        s = dict(tag=f"AF twin v2 on {dataset}", phase=phase, total=len(recs), done=len(done), started=t0,
                 updated=time.time(), elapsed_s=el, eta_s=el / k * (len(recs) - len(done)) if k else None,
                 log=log[-40:], controllers=[], agg={}, ours="", clinical="", n_patients=len(recs), extrap={})
        json.dump(s, open(os.path.join(out_dir, "status.json.tmp"), "w"))
        os.replace(os.path.join(out_dir, "status.json.tmp"), os.path.join(out_dir, "status.json"))
    status("running")
    fo = open(res, "a")
    with get_context("spawn").Pool(max(1, (os.cpu_count() or 4) - 2)) as pool:
        for r in pool.imap_unordered(one, [(dataset, x) for x in todo]):
            done[r["rec"]] = r
            fo.write(json.dumps(r) + "\n")
            fo.flush()
            os.fsync(fo.fileno())
            if "T1_" + OURS in r:
                msg = f"{r['rec']}: T1 NLL ours {r['T1_'+OURS]['nll']:.3f} | exg_mlp {r['T1_exg_mlp']['nll']:.3f} " \
                      f"| haz_mlp {r['T1_haz_mlp']['nll']:.3f}; T2 ours {r['T2_'+OURS]['nll']:.3f} | exg_mlp " \
                      f"{r['T2_exg_mlp']['nll']:.3f}"
            else:
                msg = f"{r['rec']}: " + (r.get("skipped") or r.get("error", "").strip().splitlines()[-1])
            log.append(time.strftime("%H:%M:%S ") + msg)
            print(log[-1], flush=True)
            status("running")
    fo.close()
    s = summarize(list(done.values()), kinds)
    json.dump(s, open(os.path.join(out_dir, "summary.json"), "w"), indent=1)
    for task, T in s["tasks"].items():
        print(f"== {task}  (n={s['n_patients']})")
        for k, m in T["models"].items():
            print(f"   {k:12s} NLL mean {m['nll_mean']:+.3f} median {m['nll_median']:+.3f}  MAE {m['mae_ms']:.0f} ms  "
                  f"90% coverage {m['cov90']:.2f}  params {m['n_params']}")
        for t in T["tests"]:
            print(f"   ours vs {t['vs']:12s} median diff {t['median_diff']:+.3f} CI {t['ci95_median_diff'][0]:+.3f}.."
                  f"{t['ci95_median_diff'][1]:+.3f}  Cliff {t['cliffs_delta']:+.2f}  wins {t['wins']}  "
                  f"p_holm {t['p_holm']:.2g}  {'SUPPORTED' if t['supported'] else '-'}")
    log.append(time.strftime("%H:%M:%S ") + "done")
    status("done")


if __name__ == "__main__":
    main()
