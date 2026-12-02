"""Digital-twin AV-node + sinus-node models learned from device-sensed events.

Every twin predicts, for an atrial event with recovery time R (time since the last
ventricular activation), sensor-estimated demand d and atrial-paced flag aP:
    q(R,d,aP)  probability that the beat conducts through the AV node
    c(R,d,aP)  mean AV conduction time (s), with Gaussian spread sigma
Training uses a *censored* likelihood. When the device paced the ventricle at
window W, we only know "no conduction arrived before W":
    observed  : log q + log N(c_obs; c, sigma)
    censored  : log[(1-q) + q * (1 - Phi((W - c)/sigma))]
"""
from __future__ import annotations

import math

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

R_GRID = np.linspace(0.02, 1.8, 180)
PRIOR_N = 30.0
RES_W = 1.0   # chosen on the separate tuning cohort (runs/tune)
POP = dict(c_min=0.16, c_a=0.20, c_tau=0.18, erp=0.33, erp_w=0.02, p_infra=0.03, auto=0.2, off=0.03)


def _isp(y):  # inverse softplus
    return math.log(math.expm1(max(y, 1e-4)))


def _logit(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


class Physics(nn.Module):
    """Single-pathway exponential recovery + sigmoid refractoriness (8 params)."""

    def __init__(self, prior=POP):
        super().__init__()
        self.th = nn.Parameter(torch.tensor([
            _isp(prior["c_min"] - 0.05), _isp(prior["c_a"]), _isp(prior["c_tau"] - 0.03),
            _isp(prior["erp"] - 0.10), _isp(prior["erp_w"] - 0.005), _logit(prior["p_infra"]),
            _logit(prior["auto"] / 0.6), prior["off"], math.log(0.02)], dtype=torch.float32))

    def forward(self, R, d, aP, cp=None, ld=None, return_res=False, ctx=None):
        t = self.th
        c_min = 0.05 + F.softplus(t[0])
        c_a = F.softplus(t[1])
        c_tau = 0.03 + F.softplus(t[2])
        erp = 0.10 + F.softplus(t[3])
        erp_w = 0.005 + F.softplus(t[4])
        p_inf = torch.sigmoid(t[5])
        auto = 0.6 * torch.sigmoid(t[6])
        c = c_min * (1 - auto * d) + t[7] * aP + c_a * torch.exp(-R / c_tau)
        zq = (R - erp * (1 - 0.5 * auto * d)) / erp_w
        # log q = log sigmoid(z) + log(1-p_inf)
        logq = F.logsigmoid(zq) + torch.log1p(-p_inf)
        return c, logq

    @property
    def sigma(self):
        return torch.exp(self.th[8]).clamp(min=0.004)


def mlp(n_in, width, n_out):
    return nn.Sequential(nn.Linear(n_in, width), nn.Tanh(), nn.Linear(width, width), nn.Tanh(),
                         nn.Linear(width, n_out))


def _feat(R, d, aP, cp=None, ld=None, hist=False):
    f = [(R - 0.6) / 0.4, (d - 0.4) / 0.3, aP * 2 - 1]
    if hist:
        cp = torch.full_like(R, 0.2) if cp is None else cp
        ld = torch.zeros_like(R) if ld is None else ld
        f += [(cp - 0.2) / 0.1, ld / 0.3]
    return torch.stack(f, -1)


class BlackBox(nn.Module):
    """Pure MLP twin: no physics structure, no physics loss."""

    def __init__(self, width=32, hist=False):
        super().__init__()
        self.hist = hist
        self.net = mlp(5 if hist else 3, width, 2)
        self.log_sigma = nn.Parameter(torch.tensor(math.log(0.02)))

    def forward(self, R, d, aP, cp=None, ld=None, return_res=False, ctx=None):
        o = self.net(_feat(R, d, aP, cp, ld, self.hist))
        c = 0.05 + F.softplus(o[..., 0])
        logq = F.logsigmoid(o[..., 1])
        return c, logq

    @property
    def sigma(self):
        return torch.exp(self.log_sigma).clamp(min=0.004)


class Hybrid(nn.Module):
    """PINN twin: physics backbone + small neural residual (ours)."""

    def __init__(self, width=24, hist=False, c_cap=0.15, z_cap=3.0):
        super().__init__()
        self.hist, self.c_cap, self.z_cap = hist, c_cap, z_cap
        self.phys = Physics()
        self.res = mlp(5 if hist else 3, width, 2)
        nn.init.zeros_(self.res[-1].weight)
        nn.init.zeros_(self.res[-1].bias)

    def forward(self, R, d, aP, cp=None, ld=None, return_res=False, ctx=None):
        c0, logq0 = self.phys(R, d, aP)
        r = self.res(_feat(R, d, aP, cp, ld, self.hist))
        c = c0 + self.c_cap * torch.tanh(r[..., 0])
        z0 = logq0 - torch.log1p(-torch.exp(logq0).clamp(max=1 - 1e-6))   # logit q0
        logq = F.logsigmoid(z0 + self.z_cap * torch.tanh(r[..., 1]))
        if return_res:
            return c, logq, r
        return c, logq

    @property
    def sigma(self):
        return self.phys.sigma


def obs_features(B):
    """Per-observation feature vectors for the sequence (GRU) twin."""
    return np.array([[(b["R"] - 0.6) / 0.4, (b["s"] - 0.4) / 0.3, b["aP"] * 2 - 1, (b["W"] - 0.2) / 0.1,
                      1.0 if b["cens"] else -1.0, ((b["W"] if b["cens"] else b["c"]) - 0.2) / 0.1] for b in B],
                    dtype=np.float32)


SEQ = 12


class GRUTwin(nn.Module):
    """Black-box sequence twin: a GRU summarises the last SEQ sensed events; a head predicts (c, q) for the next one."""

    def __init__(self, hidden=16, width=24):
        super().__init__()
        self.gru = nn.GRU(6, hidden, batch_first=True)
        self.head = mlp(3 + hidden, width, 2)
        self.log_sigma = nn.Parameter(torch.tensor(math.log(0.02)))
        self.hidden = hidden

    def context(self, seqs):                      # seqs (N, SEQ, 6) -> (N, hidden)
        return self.gru(seqs)[1][0]

    def forward(self, R, d, aP, cp=None, ld=None, return_res=False, ctx=None):
        if ctx is None:
            ctx = torch.zeros(len(R), self.hidden)
        elif ctx.shape[0] == 1:
            ctx = ctx.expand(len(R), -1)
        o = self.head(torch.cat([_feat(R, d, aP), ctx], -1))
        return 0.05 + F.softplus(o[..., 0]), F.logsigmoid(o[..., 1])

    @property
    def sigma(self):
        return torch.exp(self.log_sigma).clamp(min=0.004)


def censored_nll(model, R, d, aP, W, c_obs, cens, cp=None, ld=None, rho=None, w=None, ctx=None):
    """Censored likelihood. Optional:
       rho : contamination probability (robust version). A fraction rho of sensed events is assumed corrupted
             (e.g. an undersensed atrial beat makes the device mis-time R and the conduction time); those are
             explained by a broad component (uniform conduction time on [0, max(W, 0.4)] / 50:50 for paced beats).
       w   : per-beat weights (Bayesian bootstrap for ensemble members).
    """
    c, logq = model(R, d, aP, cp, ld, ctx=ctx) if ctx is not None else model(R, d, aP, cp, ld)
    sig = model.sigma
    q = torch.exp(logq)
    obs = ~cens
    ll = torch.empty_like(R)
    ll[obs] = logq[obs] - 0.5 * ((c_obs[obs] - c[obs]) / sig) ** 2 - torch.log(sig) - 0.919
    z = (W[cens] - c[cens]) / sig
    surv = 0.5 * torch.erfc(z / math.sqrt(2))
    ll[cens] = torch.log((1 - q[cens]) + q[cens] * surv + 1e-8)
    if rho is not None:
        broad = torch.where(cens, torch.full_like(R, math.log(0.5)), -torch.log(torch.clamp(W, min=0.4)))
        ll = torch.logaddexp(torch.log1p(-rho) + ll, torch.log(rho) + broad)
    if w is None:
        return -ll.mean()
    return -(w * ll).sum() / w.sum()


def physics_loss(model: Hybrid, n=256, gen=None, res_w=None, data_range=None, res_near=0.02):
    """Laws that must hold everywhere, including regimes never observed:
       (1) conduction time is non-increasing in recovery time R (restitution)
       (2) conduction probability is non-decreasing in R
       (3) absolute refractoriness: q -> 0 for R < 0.10 s
       (4) the residual stays small where no data demand it
    """
    R = 0.02 + 1.75 * torch.rand(n, generator=gen)
    d = torch.rand(n, generator=gen)
    aP = (torch.rand(n, generator=gen) < 0.5).float()
    cp = 0.12 + 0.3 * torch.rand(n, generator=gen)
    ld = 0.6 * torch.rand(n, generator=gen)
    dR = 0.02
    c1, lq1, r = model(R, d, aP, cp, ld, return_res=True)
    c2, lq2 = model(R + dR, d, aP, cp, ld)
    mono_c = F.relu(c2 - c1).pow(2).mean() * 400
    mono_q = F.relu(torch.exp(lq1) - torch.exp(lq2)).pow(2).mean() * 100
    Rr = 0.02 + 0.08 * torch.rand(64, generator=gen)
    _, lqr = model(Rr, torch.rand(64, generator=gen), torch.zeros(64))
    refr = torch.exp(lqr).pow(2).mean() * 10
    rw = RES_W if res_w is None else res_w
    if data_range is None:
        small = rw * (r ** 2).mean()
    else:
        # data-aware: residual is nearly free inside the observed R range and pulled to
        # zero (pure physics) as we move away from the data
        lo, hi = data_range
        far = torch.clamp((lo - R) / 0.1, 0, 1) + torch.clamp((R - hi) / 0.1, 0, 1)
        small = ((res_near + rw * far.clamp(max=1))[:, None] * r ** 2).mean()
    return mono_c + mono_q + refr + small


# --------------------------------------------------------------------------
# Sinus-node twin (shared by every MPC twin): censored log-normal intervals
# --------------------------------------------------------------------------
class SinusTwin:
    def __init__(self, r0=60.0, g=50.0, cv=0.05):
        self.r0, self.g, self.cv = r0, g, cv

    def fit(self, s, iv, cens, LRI):
        if len(s) < 20:
            return
        r0 = torch.tensor(float(self.r0), requires_grad=True)
        g = torch.tensor(float(self.g), requires_grad=True)
        lcv = torch.tensor(math.log(max(self.cv, 0.01)), requires_grad=True)
        S = torch.tensor(s, dtype=torch.float32)
        IV = torch.tensor(iv, dtype=torch.float32)
        C = torch.tensor(cens, dtype=torch.bool)
        L = torch.tensor(LRI, dtype=torch.float32)
        opt = torch.optim.Adam([r0, g, lcv], lr=0.5)
        for _ in range(60):
            opt.zero_grad()
            rate = (r0 + g * S).clamp(min=20)
            mu = torch.log(60.0 / rate)
            sd = torch.exp(lcv).clamp(min=0.01, max=0.6)
            # censoring: paced atrium -> intrinsic interval >= LRI
            ll_o = -0.5 * ((torch.log(IV[~C].clamp(min=0.2)) - mu[~C]) / sd) ** 2 - torch.log(sd)
            z = (torch.log(L[C]) - mu[C]) / sd
            ll_c = torch.log(0.5 * torch.erfc(z / math.sqrt(2)) + 1e-8)
            prior = 1e-4 * ((r0 - 60) ** 2 + 0.25 * (g - 50) ** 2)
            loss = -(ll_o.sum() + ll_c.sum()) / len(S) + prior
            loss.backward()
            opt.step()
        self.r0, self.g = float(r0.detach()), float(g.detach())
        self.cv = float(torch.exp(lcv.detach()).clamp(0.01, 0.6))

    def interval(self, d):
        return 60.0 / max(self.r0 + self.g * d, 20.0)


# --------------------------------------------------------------------------
# Twin wrapper: online learning + lookup table for the MPC
# --------------------------------------------------------------------------
_PRETRAIN_CACHE = {}
PRETRAIN_SEED = 20261202


def _fixed_init(model):
    """Deterministic pretraining start (fix 2026-12-02): the cached population pretraining must not depend on which
    patient a worker process happened to see first. Re-initialise a copy of the model with a fixed seed, without
    touching the global torch RNG stream."""
    import copy
    m = copy.deepcopy(model)
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(PRETRAIN_SEED)
        for mod in m.modules():
            if mod is not m and hasattr(mod, "reset_parameters"):
                mod.reset_parameters()
    return m


def _pretrain_to_population(model, key):
    """Initialise any NN twin so it starts at the population physics curves."""
    if key in _PRETRAIN_CACHE:
        model.load_state_dict(_PRETRAIN_CACHE[key])
        return
    target, model = model, _fixed_init(model)
    ref = Physics()
    gen = torch.Generator().manual_seed(0)
    opt = torch.optim.Adam(model.parameters(), lr=0.01)
    for _ in range(600):
        R = 0.02 + 1.75 * torch.rand(512, generator=gen)
        d = torch.rand(512, generator=gen)
        aP = (torch.rand(512, generator=gen) < 0.5).float()
        with torch.no_grad():
            c_t, lq_t = ref(R, d, aP)
        c, lq = model(R, d, aP)
        loss = ((c - c_t) ** 2).mean() * 100 + F.binary_cross_entropy(torch.exp(lq).clamp(1e-5, 1 - 1e-5),
                                                                       torch.exp(lq_t).clamp(0, 1))
        opt.zero_grad()
        loss.backward()
        opt.step()
    _PRETRAIN_CACHE[key] = {k: v.clone() for k, v in model.state_dict().items()}
    target.load_state_dict(_PRETRAIN_CACHE[key])


class Twin:
    """kind in {pop, physics, mlp, gru, pinn, pinn_naive}

    v2 options:
      ens    : number of ensemble members (Bayesian-bootstrap weighted data, different collocation streams)
      robust : contamination-robust censored likelihood with a learned corruption rate rho
    """

    def __init__(self, kind: str, seed: int = 0, update_every=50, steps=40, window=1500,
                 res_w=None, prior_n=None, hist=False, data_aware=False, coarse=False, ens=1, robust=False,
                 width=24, c_cap=0.15, z_cap=3.0, res_near=0.02, mix=False):
        self.res_near, self.mix = res_near, mix
        self.coarse, self._mcache = coarse, {}
        self.hist, self.data_aware = hist, data_aware
        self.res_w = RES_W if res_w is None else res_w
        self.prior_n = PRIOR_N if prior_n is None else prior_n
        self.brier, self.n_brier = 0.0, 0
        self.brier_hist = []
        self.kind, self.ens, self.robust = kind, max(1, int(ens)), robust
        self.update_every, self.steps, self.window = update_every, steps, window
        if kind == "gru":
            self.steps, self.window = min(steps, 20), min(window, 600)
        torch.manual_seed(seed)
        self.ms, self.opts, self.rhos = [], [], []
        n_members = 2 if mix else self.ens
        for k in range(n_members):
            torch.manual_seed(seed * 101 + k)
            if kind in ("pop", "physics"):
                m = Physics()
            elif kind == "mlp":
                m = BlackBox(hist=hist)
                _pretrain_to_population(m, f"mlp{hist}")
            elif kind == "gru":
                m = GRUTwin()
                _pretrain_gru(m)
            elif mix and k == 1:
                m = BlackBox(hist=False)                 # model averaging: hybrid PINN + MLP twin
                _pretrain_to_population(m, "mlpFalse")
            else:
                m = Hybrid(width=width, hist=hist, c_cap=c_cap, z_cap=z_cap)
            rho = nn.Parameter(torch.tensor(-3.5)) if robust else None     # sigmoid(-3.5) ~ 3%
            params = list(m.parameters()) + ([rho] if rho is not None else [])
            self.ms.append(m)
            self.rhos.append(rho)
            self.opts.append(torch.optim.Adam(params, lr=0.01))
        self.m = self.ms[0]
        phys = self.m if isinstance(self.m, Physics) else getattr(self.m, "phys", None)
        self.th0 = phys.th[:8].detach().clone() if phys is not None else None
        self.sinus = SinusTwin()
        self.buf = []
        self.n_since = 0
        self.gens = [torch.Generator().manual_seed(seed * 7 + k) for k in range(len(self.ms))]
        self.bgen = np.random.default_rng(seed + 12345)
        self._cache = None
        self._ctx_key = None

    # ------------------------------------------------------------------ online
    def observe(self, o):
        if o is None:
            return
        qt, ct, sig = self.table(o["s"], o.get("cp", 0.2), o.get("ld", 0.0))
        k = int(o["aP"])
        q = float(np.interp(o["R"], R_GRID, qt[k]))
        c = float(np.interp(o["R"], R_GRID, ct[k]))
        # one-step-ahead (prequential) prediction, scored before the twin learns from this beat
        p_sense = q * 0.5 * (1 + math.erf((o["W"] - c) / (sig * math.sqrt(2))))
        e2 = (p_sense - (0.0 if o["cens"] else 1.0)) ** 2
        self.brier += e2
        self.brier_hist.append(e2)
        self.n_brier += 1
        self.buf.append(o)
        self.n_since += 1
        self._ctx_key = None
        if self.n_since >= self.update_every and self.kind != "pop":
            self.n_since = 0
            self.update()

    def _seqs(self, B, start_idx):
        """(N, SEQ, 6) sequences of the SEQ events preceding each training event."""
        Fall = obs_features(self.buf)
        pad = np.zeros((SEQ, 6), np.float32)
        Fp = np.concatenate([pad, Fall], 0)
        idx = np.arange(start_idx, start_idx + len(B))
        win = np.lib.stride_tricks.sliding_window_view(Fp, (SEQ, 6))[:, 0]    # (len+1, SEQ, 6)
        return torch.tensor(win[idx])

    def update(self):
        start = max(0, len(self.buf) - self.window)
        B = self.buf[start:]
        R = torch.tensor([b["R"] for b in B], dtype=torch.float32)
        d = torch.tensor([b["s"] for b in B], dtype=torch.float32)
        aP = torch.tensor([b["aP"] for b in B], dtype=torch.float32)
        W = torch.tensor([b["W"] for b in B], dtype=torch.float32)
        c = torch.tensor([0.0 if b["cens"] else b["c"] for b in B], dtype=torch.float32)
        cens = torch.tensor([b["cens"] for b in B], dtype=torch.bool)
        cp = torch.tensor([b.get("cp", 0.2) for b in B], dtype=torch.float32)
        ld = torch.tensor([b.get("ld", 0.0) for b in B], dtype=torch.float32)
        seqs = self._seqs(B, start) if self.kind == "gru" else None
        if self.kind == "pinn_naive":       # ablation: ignore censoring (drop paced beats)
            keep = ~cens
            if keep.sum() < 5:
                return
            R, d, aP, W, c, cens, cp, ld = R[keep], d[keep], aP[keep], W[keep], c[keep], cens[keep], cp[keep], ld[keep]
        dr = (float(np.percentile(R.numpy(), 2)), float(np.percentile(R.numpy(), 98))) if self.data_aware else None
        for k, (m, opt, rho_p) in enumerate(zip(self.ms, self.opts, self.rhos)):
            w = torch.tensor(self.bgen.exponential(size=len(R)), dtype=torch.float32) if self.ens > 1 else None
            m.train()
            for _ in range(self.steps):
                opt.zero_grad()
                rho = torch.sigmoid(rho_p).clamp(1e-3, 0.4) if rho_p is not None else None
                ctx = m.context(seqs) if seqs is not None else None
                loss = censored_nll(m, R, d, aP, W, c, cens, cp, ld, rho=rho, w=w, ctx=ctx)
                phys = m if isinstance(m, Physics) else getattr(m, "phys", None)
                if phys is not None and self.th0 is not None:
                    # MAP: weak population prior on the 8 physiological parameters
                    loss = loss + (self.prior_n / len(R)) * 0.5 * ((phys.th[:8] - self.th0) ** 2).sum()
                if isinstance(m, Hybrid):
                    loss = loss + physics_loss(m, gen=self.gens[k], res_w=self.res_w, data_range=dr,
                                               res_near=self.res_near)
                loss.backward()
                opt.step()
        self.sinus.fit(np.array([b["s"] for b in B]), np.array([b["sinus_iv"] for b in B]),
                       np.array([b["sinus_cens"] for b in B]), np.array([b["LRI"] for b in B]))
        self._cache = None
        self._mcache = {}

    # ------------------------------------------------------------------ prediction tables for the MPC
    @torch.no_grad()
    def _member_tables(self, d, cp, ld):
        G = len(R_GRID)
        R = torch.tensor(np.tile(R_GRID, 2), dtype=torch.float32)
        aP = torch.cat([torch.zeros(G), torch.ones(G)])
        dd = torch.full((2 * G,), float(d))
        cpt, ldt = torch.full((2 * G,), float(cp)), torch.full((2 * G,), float(ld))
        qs, cs, sg = [], [], []
        for m in self.ms:
            m.eval()
            if self.kind == "gru":
                last = obs_features(self.buf[-SEQ:]) if self.buf else np.zeros((0, 6), np.float32)
                seq = np.concatenate([np.zeros((SEQ - len(last), 6), np.float32), last], 0)[None]
                c, lq = m(R, dd, aP, ctx=m.context(torch.tensor(seq)))
            else:
                c, lq = m(R, dd, aP, cpt, ldt)
            qs.append(torch.exp(lq).numpy().reshape(2, G))
            cs.append(c.numpy().reshape(2, G))
            sg.append(float(m.sigma))
        return np.array(qs), np.array(cs), np.array(sg)

    def table(self, d, cp=0.2, ld=0.0, members=False):
        """Mean (q, c, sigma) on R_GRID for aP=0/1 -> arrays (2, G); members=True also returns per-member arrays."""
        if self.coarse:
            # micro mode: quantised inputs + multi-entry cache, rebuilt only after a twin update
            d, cp, ld = round(d * 5) / 5, round(cp * 20) / 20, round(ld * 5) / 5
            key = (d, cp, ld)
            hit = self._mcache.get(key)
        else:
            key = (round(d, 2), round(cp, 3), round(ld, 2)) if self.hist else round(d, 2)
            if self.kind == "gru":
                key = (key, len(self.buf))
            hit = self._cache[1] if self._cache is not None and self._cache[0] == key else None
        if hit is None:
            qs, cs, sg = self._member_tables(d, cp, ld)
            hit = ((qs.mean(0), cs.mean(0), float(sg.mean())), (qs, cs, sg))
            self._cache = (key, hit)
            if self.coarse:
                self._mcache[key] = hit
        return hit if members else hit[0]

    def n_params(self):
        return sum(p.numel() for p in self.m.parameters())

    @property
    def rho(self):
        return float(np.mean([torch.sigmoid(r).item() for r in self.rhos])) if self.robust else 0.0


def _pretrain_gru(model):
    """Start the GRU twin at the population curves (with an empty history), like the MLP twin."""
    if "gru" in _PRETRAIN_CACHE:
        model.load_state_dict(_PRETRAIN_CACHE["gru"])
        return
    target, model = model, _fixed_init(model)
    ref = Physics()
    gen = torch.Generator().manual_seed(0)
    opt = torch.optim.Adam(model.parameters(), lr=0.01)
    for _ in range(400):
        R = 0.02 + 1.75 * torch.rand(512, generator=gen)
        d = torch.rand(512, generator=gen)
        aP = (torch.rand(512, generator=gen) < 0.5).float()
        seq = torch.randn(512, SEQ, 6, generator=gen) * 0.5
        with torch.no_grad():
            c_t, lq_t = ref(R, d, aP)
        c, lq = model(R, d, aP, ctx=model.context(seq))
        loss = ((c - c_t) ** 2).mean() * 100 + F.binary_cross_entropy(torch.exp(lq).clamp(1e-5, 1 - 1e-5),
                                                                       torch.exp(lq_t).clamp(0, 1))
        opt.zero_grad()
        loss.backward()
        opt.step()
    _PRETRAIN_CACHE["gru"] = {k: v.clone() for k, v in model.state_dict().items()}
    target.load_state_dict(_PRETRAIN_CACHE["gru"])
