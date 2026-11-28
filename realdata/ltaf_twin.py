"""R2: real AV-node prediction in atrial fibrillation (LTAFDB). See PREREGISTRATION.md.

Resumable: results are appended (fsync) to runs/realdata/ltaf_results.jsonl after every patient.
Run:  .venv/bin/python -I realdata/ltaf_twin.py
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
import traceback
from multiprocessing import get_context

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "ltafdb")
OUT = os.path.join(ROOT, "runs", "realdata")
CONDUCTED = set("N?")          # beats conducted through the AV node during AF
RES_W, RES_NEAR = 3.0, 0.02    # same values as the simulated study (not re-tuned)


# ----------------------------------------------------------------------------- data
def load_af(rec):
    import wfdb
    ann = wfdb.rdann(os.path.join(DATA, rec), "atr")
    fs = float(ann.fs)
    rhythm, t, ok = None, [], []
    beat_syms = set("NLRBAaJSVrFejnE/fQ?")
    for smp, sym, aux in zip(ann.sample, ann.symbol, ann.aux_note):
        if sym == "+":
            rhythm = (aux or "").strip("\x00").strip()
        elif sym in beat_syms:
            t.append(smp / fs)
            ok.append(rhythm == "(AFIB" and sym in CONDUCTED)
    t, ok = np.array(t), np.array(ok)
    rr = np.diff(t)
    valid = ok[1:] & ok[:-1] & (rr > 0.25) & (rr < 2.5)
    X, y, tt = [], [], []
    for k in range(8, len(rr)):
        if valid[k - 8:k + 1].all():
            h = rr[k - 8:k]
            X.append([h[-1], h[-2], h.mean(), h.std()])
            y.append(rr[k])
            tt.append(t[k + 1])
    return np.array(X, np.float32), np.array(y, np.float32), np.array(tt)


# ----------------------------------------------------------------------------- models
def build(kind, y_train):
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    q10 = float(np.quantile(y_train, 0.10))
    mean = float(y_train.mean())
    isp = lambda v: math.log(math.expm1(max(v, 1e-4)))

    def feats(X):
        return torch.stack([(X[:, 0] - 0.7) / 0.25, (X[:, 1] - 0.7) / 0.25,
                            (X[:, 2] - 0.7) / 0.25, (X[:, 3] - 0.15) / 0.1], -1)

    def net(n_in, w, n_out):
        m = nn.Sequential(nn.Linear(n_in, w), nn.Tanh(), nn.Linear(w, w), nn.Tanh(), nn.Linear(w, n_out))
        nn.init.zeros_(m[-1].weight)
        nn.init.zeros_(m[-1].bias)
        return m

    class Physics(nn.Module):
        """AV-node renewal model in AF: refractory shift with restitution + waiting time."""

        def __init__(self):
            super().__init__()
            self.p = nn.Parameter(torch.tensor([max(q10 - 0.1 * 0.7, 0.15), isp(0.1), math.log(0.05),
                                                math.log(max(mean - q10, 0.05)), 0.0]))

        def forward(self, X, return_res=False):
            m0, m1, s0, t0, t1 = self.p
            mu = m0 + F.softplus(m1) * X[:, 0]
            lsig = s0 + 0 * X[:, 0]
            ltau = t0 + t1 * (X[:, 2] - 0.7)
            return mu, lsig, ltau

    class MLP(nn.Module):
        def __init__(self):
            super().__init__()
            self.n = net(4, 32, 3)
            self.b = torch.tensor([isp(q10 - 0.1), math.log(0.05), math.log(max(mean - q10, 0.05))])

        def forward(self, X, return_res=False):
            o = self.n(feats(X)) + self.b
            return 0.1 + F.softplus(o[:, 0]), o[:, 1], o[:, 2]

    class Hybrid(nn.Module):
        def __init__(self):
            super().__init__()
            self.ph = Physics()
            self.res = net(4, 24, 3)

        def forward(self, X, return_res=False):
            mu, lsig, ltau = self.ph(X)
            r = self.res(feats(X))
            out = (mu + 0.15 * torch.tanh(r[:, 0]), lsig + torch.tanh(r[:, 1]), ltau + torch.tanh(r[:, 2]))
            return (*out, r) if return_res else out

    return {"physics": Physics, "mlp": MLP, "hybrid": Hybrid}[kind]()


def nll(model, X, y):
    import torch
    mu, lsig, ltau = model(X)
    sig, tau = lsig.exp().clamp(0.003, 1.0), ltau.exp().clamp(0.005, 3.0)
    z = (y - mu) / sig - sig / tau
    ll = -torch.log(tau) + (mu - y) / tau + sig ** 2 / (2 * tau ** 2) + torch.special.log_ndtr(z)
    return -ll, mu + tau


def physics_loss(model, gen, rng_lo_hi):
    import torch
    import torch.nn.functional as F
    n = 256
    U = lambda a, b: a + (b - a) * torch.rand(n, generator=gen)
    X = torch.stack([U(0.25, 2.0), U(0.25, 2.0), U(0.3, 1.6), U(0.02, 0.4)], -1)
    X2 = X.clone()
    X2[:, 0] += 0.03
    mu1, ls1, lt1, r = model(X, return_res=True)
    mu2, ls2, lt2 = model(X2)
    mean1, mean2 = mu1 + lt1.exp(), mu2 + lt2.exp()
    mono = F.relu(mean1 - mean2).pow(2).mean() * 400          # restitution: mean RR non-decreasing in RR(n-1)
    (lo0, hi0), (lo2, hi2) = rng_lo_hi
    far = (torch.clamp((lo0 - X[:, 0]) / 0.1, 0, 1) + torch.clamp((X[:, 0] - hi0) / 0.1, 0, 1) +
           torch.clamp((lo2 - X[:, 2]) / 0.1, 0, 1) + torch.clamp((X[:, 2] - hi2) / 0.1, 0, 1)).clamp(max=1)
    small = ((RES_NEAR + RES_W * far)[:, None] * r ** 2).mean()
    return mono + small


def fit(kind, Xtr, ytr, Xva, yva, seed=0, steps=600):
    import torch
    torch.manual_seed(seed)
    m = build(kind, ytr)
    opt = torch.optim.Adam(m.parameters(), lr=0.01)
    Xt, yt, Xv, yv = map(torch.tensor, (Xtr, ytr, Xva, yva))
    gen = torch.Generator().manual_seed(seed)
    rng = ((float(np.quantile(Xtr[:, 0], .02)), float(np.quantile(Xtr[:, 0], .98))),
           (float(np.quantile(Xtr[:, 2], .02)), float(np.quantile(Xtr[:, 2], .98))))
    best, best_state, bad = float("inf"), None, 0
    for it in range(steps):
        opt.zero_grad()
        loss = nll(m, Xt, yt)[0].mean()
        if kind == "hybrid":
            loss = loss + physics_loss(m, gen, rng)
        loss.backward()
        opt.step()
        if it % 20 == 19:
            with torch.no_grad():
                v = float(nll(m, Xv, yv)[0].mean())
            if v < best - 1e-4:
                best, bad = v, 0
                best_state = {k: x.detach().clone() for k, x in m.state_dict().items()}
            else:
                bad += 1
                if bad >= 5:
                    break
    if best_state is not None:
        m.load_state_dict(best_state)
    return m


def evaluate(m, X, y):
    import torch
    with torch.no_grad():
        l, mean = nll(m, torch.tensor(X), torch.tensor(y))
    return dict(nll=float(l.mean()), mae_ms=float(1000 * np.abs(mean.numpy() - y).mean()))


def _cap(idx, n, rng):
    return np.sort(rng.choice(idx, n, replace=False)) if len(idx) > n else idx


def run_patient(rec):
    import torch
    torch.set_num_threads(1)
    try:
        X, y, tt = load_af(rec)
        if len(y) < 2000:
            return dict(rec=rec, skipped=f"only {len(y)} usable AF beats")
        rng = np.random.default_rng(int(rec) if rec.isdigit() else 0)
        out = dict(rec=rec, n_af_beats=int(len(y)), mean_rr=float(y.mean()), cv_rr=float(y.std() / y.mean()))
        # T1 chronological
        half = len(y) // 2
        tr = np.arange(half)
        va = tr[int(0.8 * len(tr)):]
        tr = tr[:int(0.8 * len(tr))]
        tr, va = _cap(tr, 15000, rng), _cap(va, 4000, rng)
        te = _cap(np.arange(half, len(y)), 20000, rng)
        # T2 unseen regime (fastest AF never in training)
        med, p20 = np.median(X[:, 2]), np.quantile(X[:, 2], 0.20)
        slow = np.where(X[:, 2] >= med)[0]
        fast = np.where(X[:, 2] <= p20)[0]
        va2 = slow[int(0.8 * len(slow)):]
        tr2 = slow[:int(0.8 * len(slow))]
        tr2, va2, te2 = _cap(tr2, 15000, rng), _cap(va2, 4000, rng), _cap(fast, 20000, rng)
        for task, (a, b, c) in (("T1", (tr, va, te)), ("T2", (tr2, va2, te2))):
            for kind in ("physics", "mlp", "hybrid"):
                m = fit(kind, X[a], y[a], X[b], y[b])
                out[f"{task}_{kind}"] = evaluate(m, X[c], y[c])
            out[f"{task}_n"] = [int(len(a)), int(len(c))]
        return out
    except Exception:
        return dict(rec=rec, error=traceback.format_exc())


def main():
    import wfdb  # noqa: F401  (fail early if missing)
    from scipy.stats import wilcoxon
    os.makedirs(OUT, exist_ok=True)
    res_path = os.path.join(OUT, "ltaf_results.jsonl")
    done = {}
    if os.path.exists(res_path):
        for line in open(res_path):
            try:
                r = json.loads(line)
                done[r["rec"]] = r
            except json.JSONDecodeError:
                pass
    with open(res_path, "w") as f:                 # drop any torn last line
        for r in done.values():
            f.write(json.dumps(r) + "\n")
    recs = [l.strip() for l in open(os.path.join(DATA, "RECORDS")) if l.strip()] \
        if os.path.exists(os.path.join(DATA, "RECORDS")) else \
        sorted(p[:-4] for p in os.listdir(DATA) if p.endswith(".atr"))
    todo = [r for r in recs if r not in done]
    status_path = os.path.join(OUT, "status.json")
    t0 = time.time()
    log = []

    def status(phase, extra=None):
        s = dict(tag="realdata (LTAFDB AF)", phase=phase, total=len(recs), done=len(done), started=t0,
                 updated=time.time(), elapsed_s=time.time() - t0,
                 eta_s=(time.time() - t0) / max(len(done) - (len(recs) - len(todo)), 1) * (len(recs) - len(done))
                 if len(done) > len(recs) - len(todo) else None,
                 log=log[-40:], controllers=[], agg={}, ours="", clinical="", n_patients=len(recs), extrap={})
        if extra:
            s.update(extra)
        json.dump(s, open(status_path + ".tmp", "w"))
        os.replace(status_path + ".tmp", status_path)

    if done:
        log.append(time.strftime("%H:%M:%S ") + f"RESUMING: {len(done)} patients already saved")
    status("training per-patient twins on real AF")
    fo = open(res_path, "a")
    with get_context("spawn").Pool(max(1, (os.cpu_count() or 4) - 2)) as pool:
        for r in pool.imap_unordered(run_patient, todo):
            done[r["rec"]] = r
            fo.write(json.dumps(r) + "\n")
            fo.flush()
            os.fsync(fo.fileno())
            if "T2_hybrid" in r:
                msg = (f"{r['rec']}: T2 unseen NLL hybrid {r['T2_hybrid']['nll']:.3f} | MLP {r['T2_mlp']['nll']:.3f}"
                       f" | physics {r['T2_physics']['nll']:.3f}")
            else:
                msg = f"{r['rec']}: " + (r.get("skipped") or r.get("error", "").strip().splitlines()[-1])
            log.append(time.strftime("%H:%M:%S ") + msg)
            print(log[-1], flush=True)
            status("training per-patient twins on real AF")
    fo.close()

    ok = [r for r in done.values() if "T1_hybrid" in r]
    summ = dict(n_patients=len(ok), n_skipped=len(done) - len(ok))
    tests = {}
    for task in ("T1", "T2"):
        for m in ("physics", "mlp", "hybrid"):
            for met in ("nll", "mae_ms"):
                v = np.array([r[f"{task}_{m}"][met] for r in ok])
                summ[f"{task}_{m}_{met}"] = [float(v.mean()), float(v.std())]
        hyps = []
        for other in ("mlp", "physics"):
            x = np.array([r[f"{task}_hybrid"]["nll"] for r in ok])
            z = np.array([r[f"{task}_{other}"]["nll"] for r in ok])
            p = float(wilcoxon(x, z, alternative="less").pvalue)
            wins = int((x < z).sum())
            hyps.append([f"{task}: hybrid NLL < {other}", float((x - z).mean()), p, wins])
        # Holm within task
        order = sorted(range(2), key=lambda i: hyps[i][2])
        passed = [False, False]
        for rank, i in enumerate(order):
            if hyps[i][2] * (2 - rank) < 0.05:
                passed[i] = True
            else:
                break
        tests[task] = [dict(name=h[0], mean_diff=h[1], p=h[2], patients_won=f"{h[3]}/{len(ok)}", supported=passed[i])
                       for i, h in enumerate(hyps)]
    summ["tests"] = tests
    json.dump(summ, open(os.path.join(OUT, "ltaf_summary.json"), "w"), indent=1)
    log.append(time.strftime("%H:%M:%S ") + "done: " + "; ".join(
        f"{t['name']}: {'SUPPORTED' if t['supported'] else 'not supported'} (p={t['p']:.2g}, won {t['patients_won']})"
        for task in tests.values() for t in task))
    print(log[-1])
    status("done")


if __name__ == "__main__":
    sys.path.insert(0, ROOT)
    main()
