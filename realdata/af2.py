"""AF twin v2: hazard-based AV-node physics backbone (development on LTAFDB, confirmation on MIT-BIH AFDB).

Physics (AV-node renewal model of the ventricular response in AF, after Cohen et al. 1983 and later
AV-node refractoriness models):
  RR(n) = ERP(n) + W
  ERP(n) = e0 + e1 * (1 - exp(-RR(n-1)/tau_e))          refractory period with restitution (non-decreasing)
  W ~ hazard h(w) = lam * (1 - exp(-w/tau_r))            atrial impulses bombard the node at rate lam; the node
                                                         recovers from relative refractoriness / concealed
                                                         conduction with time constant tau_r
  => f(w) = h(w) * exp(-lam * (w - tau_r * (1 - exp(-w/tau_r))))   (closed form)
  plus a small broad component (ectopy / annotation noise), weight eps.
Hybrid: same backbone + residual network on (ERP shift, log lam, log tau_r) from beat history, with the
physics loss (restitution monotonicity) and the data-aware residual penalty used everywhere else in the paper.
Baselines: ex-Gaussian physics (v1), ex-Gaussian MLP (pre-registered comparator), hazard-family MLP
(same output family as ours, no physics: controls for "better distribution" vs "better physics").
"""
from __future__ import annotations

import math

import numpy as np

RES_W, RES_NEAR = 3.0, 0.02


def _torch():
    import torch
    return torch


def make_model(kind, y_train):
    torch = _torch()
    import torch.nn as nn
    import torch.nn.functional as F

    q05 = float(np.quantile(y_train, 0.05))
    q10 = float(np.quantile(y_train, 0.10))
    mean = float(y_train.mean())
    isp = lambda v: math.log(math.expm1(max(v, 1e-4)))
    lg = lambda p: math.log(p / (1 - p))
    ly = np.log(y_train)
    broad = (float(ly.mean()), float(max(ly.std() * 2.0, 0.2)))

    def feats(X):
        return torch.stack([(X[:, 0] - 0.7) / 0.25, (X[:, 1] - 0.7) / 0.25,
                            (X[:, 2] - 0.7) / 0.25, (X[:, 3] - 0.15) / 0.1], -1)

    def net(n_in, w, n_out):
        m = nn.Sequential(nn.Linear(n_in, w), nn.Tanh(), nn.Linear(w, w), nn.Tanh(), nn.Linear(w, n_out))
        nn.init.zeros_(m[-1].weight)
        nn.init.zeros_(m[-1].bias)
        return m

    # ------------------------------------------------------------ ex-Gaussian family (v1)
    class ExgPhysics(nn.Module):
        family = "exg"

        def __init__(self):
            super().__init__()
            self.p = nn.Parameter(torch.tensor([max(q10 - 0.07, 0.15), isp(0.1), math.log(0.05),
                                                math.log(max(mean - q10, 0.05)), 0.0]))

        def forward(self, X, return_res=False):
            m0, m1, s0, t0, t1 = self.p
            return m0 + F.softplus(m1) * X[:, 0], s0 + 0 * X[:, 0], t0 + t1 * (X[:, 2] - 0.7)

    class ExgMLP(nn.Module):
        family = "exg"

        def __init__(self):
            super().__init__()
            self.n = net(4, 32, 3)
            self.b = torch.tensor([isp(q10 - 0.1), math.log(0.05), math.log(max(mean - q10, 0.05))])

        def forward(self, X, return_res=False):
            o = self.n(feats(X)) + self.b
            return 0.1 + F.softplus(o[:, 0]), o[:, 1], o[:, 2]

    # ------------------------------------------------------------ hazard family (v2)
    erp0 = max(0.6 * q05, 0.15)
    lam0 = 1.0 / max(mean - erp0, 0.05) * 1.5

    class HazPhysics(nn.Module):
        family = "haz"

        def __init__(self):
            super().__init__()
            # e0, e1, tau_e, log lam, lam context slope, log tau_r, eps
            self.p = nn.Parameter(torch.tensor([isp(erp0 - 0.1), isp(0.05), isp(0.5), math.log(lam0), 0.0,
                                                math.log(0.1), lg(0.02)]))
            self.broad = broad

        def core(self, X):
            e0, e1, te, ll, l1, ltr, _ = self.p
            erp = 0.1 + F.softplus(e0) + F.softplus(e1) * (1 - torch.exp(-X[:, 0] / (0.05 + F.softplus(te))))
            return erp, ll + l1 * (X[:, 2] - 0.7), ltr + 0 * X[:, 0]

        def forward(self, X, return_res=False):
            return self.core(X)

        @property
        def eps(self):
            return torch.sigmoid(self.p[6]).clamp(1e-4, 0.3)

    class HazHybrid(nn.Module):
        family = "haz"

        def __init__(self):
            super().__init__()
            self.ph = HazPhysics()
            self.res = net(4, 24, 3)
            self.broad = broad

        def forward(self, X, return_res=False):
            erp, llam, ltr = self.ph.core(X)
            r = self.res(feats(X))
            out = (erp + 0.1 * torch.tanh(r[:, 0]), llam + torch.tanh(r[:, 1]), ltr + torch.tanh(r[:, 2]))
            return (*out, r) if return_res else out

        @property
        def eps(self):
            return self.ph.eps

    class HazMLP(nn.Module):
        family = "haz"

        def __init__(self):
            super().__init__()
            self.n = net(4, 32, 3)
            self.b = torch.tensor([isp(erp0 - 0.1), math.log(lam0), math.log(0.1)])
            self.e = nn.Parameter(torch.tensor(lg(0.02)))
            self.broad = broad

        def forward(self, X, return_res=False):
            o = self.n(feats(X)) + self.b
            return 0.1 + F.softplus(o[:, 0]), o[:, 1], o[:, 2]

        @property
        def eps(self):
            return torch.sigmoid(self.e).clamp(1e-4, 0.3)

    class ExgHybrid(nn.Module):
        family = "exg"

        def __init__(self):
            super().__init__()
            self.ph = ExgPhysics()
            self.res = net(4, 24, 3)

        def forward(self, X, return_res=False):
            mu, lsig, ltau = self.ph(X)
            r = self.res(feats(X))
            out = (mu + 0.15 * torch.tanh(r[:, 0]), lsig + torch.tanh(r[:, 1]), ltau + torch.tanh(r[:, 2]))
            return (*out, r) if return_res else out

    # ------------------------------------------------------------ scale-equivariant hazard family (v3)
    def dimless(X):
        m8 = X[:, 2]
        return torch.stack([(X[:, 0] / m8 - 1) / 0.3, (X[:, 1] / m8 - 1) / 0.3, (X[:, 3] / m8 - 0.2) / 0.1], -1)

    r_erp = min(max(erp0 / mean, 0.2), 0.9)

    class HazSPhysics(nn.Module):
        """AV-node refractoriness and recovery scale with the recent cycle length m8 (rate dependence)."""
        family = "haz"

        def __init__(self):
            super().__init__()
            # erp ratio, restitution slope, log(lam*m8), log(tau_r/m8), eps
            self.p = nn.Parameter(torch.tensor([lg(r_erp), isp(0.1), math.log(lam0 * mean), math.log(0.1 / mean),
                                                lg(0.02)]))
            self.broad = broad

        def core(self, X):
            a0, a1, ll, ltr, _ = self.p
            m8 = X[:, 2]
            erp = m8 * (torch.sigmoid(a0) + F.softplus(a1) * (X[:, 0] / m8 - 1).clamp(-0.8, 3.0))
            return erp.clamp(min=0.1), ll - torch.log(m8), ltr + torch.log(m8)

        def forward(self, X, return_res=False):
            return self.core(X)

        @property
        def eps(self):
            return torch.sigmoid(self.p[4]).clamp(1e-4, 0.3)

    class HazSHybrid(nn.Module):
        family = "haz"

        def __init__(self):
            super().__init__()
            self.ph = HazSPhysics()
            self.res = net(3, 24, 3)
            self.broad = broad

        def forward(self, X, return_res=False):
            erp, llam, ltr = self.ph.core(X)
            r = self.res(dimless(X))
            out = (erp * (1 + 0.3 * torch.tanh(r[:, 0])), llam + torch.tanh(r[:, 1]), ltr + torch.tanh(r[:, 2]))
            return (*out, r) if return_res else out

        @property
        def eps(self):
            return self.ph.eps

    class HazMLPDimless(nn.Module):
        """Ablation: same dimensionless inputs and output family, no physics backbone."""
        family = "haz"

        def __init__(self):
            super().__init__()
            self.n = net(3, 32, 3)
            self.b = torch.tensor([lg(r_erp), math.log(lam0 * mean), math.log(0.1 / mean)])
            self.e = nn.Parameter(torch.tensor(lg(0.02)))
            self.broad = broad

        def forward(self, X, return_res=False):
            o = self.n(dimless(X)) + self.b
            m8 = X[:, 2]
            return (m8 * torch.sigmoid(o[:, 0])).clamp(min=0.1), o[:, 1] - torch.log(m8), o[:, 2] + torch.log(m8)

        @property
        def eps(self):
            return torch.sigmoid(self.e).clamp(1e-4, 0.3)

    return {"hazs_physics": HazSPhysics, "hazs_hybrid": HazSHybrid, "hazs_mlp": HazMLPDimless,
            "exg_physics": ExgPhysics, "exg_mlp": ExgMLP, "exg_hybrid": ExgHybrid,
            "haz_physics": HazPhysics, "haz_mlp": HazMLP, "haz_hybrid": HazHybrid}[kind]()


# ---------------------------------------------------------------------------- likelihoods
W_GRID = None


def logpdf(m, X, y):
    """Per-beat log density of the observed RR, and the predicted mean RR."""
    torch = _torch()
    if m.family == "exg":
        mu, lsig, ltau = m(X)
        sig, tau = lsig.exp().clamp(0.003, 1.0), ltau.exp().clamp(0.005, 3.0)
        z = (y - mu) / sig - sig / tau
        ll = -torch.log(tau) + (mu - y) / tau + sig ** 2 / (2 * tau ** 2) + torch.special.log_ndtr(z)
        return ll, mu + tau
    erp, llam, ltr = m(X)
    lam, tr = llam.exp().clamp(0.05, 200.0), ltr.exp().clamp(0.003, 3.0)
    w = (y - erp).clamp(min=1e-5)
    e = torch.exp(-w / tr)
    logh = torch.log(lam) + torch.log((1 - e).clamp(min=1e-12))
    H = lam * (w - tr * (1 - e))
    lf = torch.where(y - erp > 1e-5, logh - H, torch.full_like(y, -40.0))
    mb, sb = m.broad
    lb = -torch.log(y) - math.log(sb) - 0.919 - 0.5 * ((torch.log(y) - mb) / sb) ** 2
    eps = m.eps
    ll = torch.logaddexp(torch.log1p(-eps) + lf, torch.log(eps) + lb)
    return ll, None


def predictive_mean_and_cdf(m, X, y, grid=np.linspace(0.0, 3.0, 301)):
    """Mean RR and PIT value F(y) for calibration; numerical on a grid for the hazard family."""
    torch = _torch()
    with torch.no_grad():
        if m.family == "exg":
            mu, lsig, ltau = m(X)
            sig, tau = lsig.exp().clamp(0.003, 1.0), ltau.exp().clamp(0.005, 3.0)
            # ex-Gaussian CDF
            u = (y - mu) / sig
            cdf = torch.special.ndtr(u) - torch.exp(-(y - mu) / tau + sig ** 2 / (2 * tau ** 2)
                                                  + torch.special.log_ndtr(u - sig / tau))
            return (mu + tau).numpy(), cdf.clamp(0, 1).numpy()
        erp, llam, ltr = m(X)
        lam, tr = llam.exp().clamp(0.05, 200.0), ltr.exp().clamp(0.003, 3.0)
        g = torch.tensor(grid, dtype=torch.float32)[None, :]
        S = torch.exp(-lam[:, None] * (g - tr[:, None] * (1 - torch.exp(-g / tr[:, None]))))
        Ew = torch.trapezoid(S, g, dim=1)
        eps = float(m.eps)
        mb, sb = m.broad
        mean_h = erp + Ew
        mean_b = math.exp(mb + sb ** 2 / 2)
        w = (y - erp).clamp(min=0)
        Sy = torch.exp(-lam * (w - tr * (1 - torch.exp(-w / tr))))
        cdf_h = 1 - Sy
        cdf_b = torch.special.ndtr((torch.log(y) - mb) / sb)
        return ((1 - eps) * mean_h + eps * mean_b).numpy(), ((1 - eps) * cdf_h + eps * cdf_b).numpy()


def physics_loss(m, gen, ranges):
    torch = _torch()
    import torch.nn.functional as F
    n = 256
    U = lambda a, b: a + (b - a) * torch.rand(n, generator=gen)
    X = torch.stack([U(0.25, 2.0), U(0.25, 2.0), U(0.3, 1.6), U(0.02, 0.4)], -1)
    X2 = X.clone()
    X2[:, 0] += 0.03
    o1 = m(X, return_res=True)
    o2 = m(X2)
    r = o1[-1]
    if m.family == "haz":
        mono = F.relu(o1[0] - o2[0]).pow(2).mean() * 400          # ERP non-decreasing in RR(n-1)
    else:
        mono = F.relu((o1[0] + o1[2].exp()) - (o2[0] + o2[2].exp())).pow(2).mean() * 400
    (lo0, hi0), (lo2, hi2) = ranges
    far = (torch.clamp((lo0 - X[:, 0]) / 0.1, 0, 1) + torch.clamp((X[:, 0] - hi0) / 0.1, 0, 1) +
           torch.clamp((lo2 - X[:, 2]) / 0.1, 0, 1) + torch.clamp((X[:, 2] - hi2) / 0.1, 0, 1)).clamp(max=1)
    return mono + ((RES_NEAR + RES_W * far)[:, None] * r ** 2).mean()


def fit(kind, Xtr, ytr, Xva, yva, seed=0, steps=600):
    torch = _torch()
    torch.manual_seed(seed)
    m = make_model(kind, ytr)
    opt = torch.optim.Adam(m.parameters(), lr=0.01)
    Xt, yt, Xv, yv = map(torch.tensor, (Xtr, ytr, Xva, yva))
    gen = torch.Generator().manual_seed(seed)
    rng = ((float(np.quantile(Xtr[:, 0], .02)), float(np.quantile(Xtr[:, 0], .98))),
           (float(np.quantile(Xtr[:, 2], .02)), float(np.quantile(Xtr[:, 2], .98))))
    hybrid = kind.endswith("hybrid")
    best, best_state, bad = float("inf"), None, 0
    for it in range(steps):
        opt.zero_grad()
        loss = -logpdf(m, Xt, yt)[0].mean()
        if hybrid:
            loss = loss + physics_loss(m, gen, rng)
        loss.backward()
        opt.step()
        if it % 20 == 19:
            with torch.no_grad():
                v = float(-logpdf(m, Xv, yv)[0].mean())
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
    torch = _torch()
    Xt, yt = torch.tensor(X), torch.tensor(y)
    with torch.no_grad():
        ll, _ = logpdf(m, Xt, yt)
    mean, pit = predictive_mean_and_cdf(m, Xt, yt)
    cov90 = float(np.mean((pit > 0.05) & (pit < 0.95)))
    return dict(nll=float(-ll.mean()), mae_ms=float(1000 * np.abs(mean - y).mean()), cov90=cov90,
                n_params=int(sum(p.numel() for p in m.parameters())))


KINDS = ["exg_physics", "exg_mlp", "exg_hybrid", "haz_physics", "haz_mlp", "haz_hybrid",
         "hazs_physics", "hazs_mlp", "hazs_hybrid"]


def split_and_run(X, y, rec, kinds=KINDS):
    """Same T1 (chronological) / T2 (unseen fastest AF) protocol as the pre-registered LTAFDB study."""
    rng = np.random.default_rng(abs(hash(rec)) % (2 ** 32))

    def cap(idx, n):
        return np.sort(rng.choice(idx, n, replace=False)) if len(idx) > n else idx
    half = len(y) // 2
    tr = np.arange(half)
    va, tr = tr[int(0.8 * len(tr)):], tr[:int(0.8 * len(tr))]
    tr, va, te = cap(tr, 15000), cap(va, 4000), cap(np.arange(half, len(y)), 20000)
    med, p20 = np.median(X[:, 2]), np.quantile(X[:, 2], 0.20)
    slow, fast = np.where(X[:, 2] >= med)[0], np.where(X[:, 2] <= p20)[0]
    va2, tr2 = slow[int(0.8 * len(slow)):], slow[:int(0.8 * len(slow))]
    tr2, va2, te2 = cap(tr2, 15000), cap(va2, 4000), cap(fast, 20000)
    out = dict(rec=rec, n_af_beats=int(len(y)), mean_rr=float(y.mean()), cv_rr=float(y.std() / y.mean()))
    for task, (a, b, c) in (("T1", (tr, va, te)), ("T2", (tr2, va2, te2))):
        for kind in kinds:
            m = fit(kind, X[a], y[a], X[b], y[b])
            out[f"{task}_{kind}"] = evaluate(m, X[c], y[c])
        out[f"{task}_n"] = [int(len(a)), int(len(c))]
    return out
