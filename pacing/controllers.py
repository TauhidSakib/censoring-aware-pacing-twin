"""Pacemaker controllers: clinical baselines and twin-based MPC."""
from __future__ import annotations

import numpy as np

from .sim import POP_HEMO, URI, av_true, need, stroke_volume
from .twin import R_GRID, Twin

RATES = np.arange(40, 131, 5, dtype=float)                       # 19
AVDS = np.array([0.10, 0.13, 0.16, 0.20, 0.25, 0.30, 0.35])      # 7
CAND_R = np.repeat(RATES, len(AVDS))                              # 133
CAND_A = np.tile(AVDS, len(RATES))


def sensor_rate(s, lo=60.0, hi=130.0):
    return lo + (hi - lo) * float(np.clip(s / 0.8, 0, 1))


class Base:
    name = "base"
    mode = "DDD"

    def reset(self, p, day):
        return (60.0, 0.15)

    def observe(self, o):
        pass

    def decide(self, ctx):
        return (60.0, 0.15)


class VVI(Base):
    name = "VVI"
    mode = "VVI"

    def decide(self, ctx):
        return (60.0, 0.15)


class DDD(Base):
    name = "DDD"

    def __init__(self, avd=0.15, name=None):
        self.avd = avd
        if name:
            self.name = name

    def decide(self, ctx):
        return (60.0, self.avd)


class DDDR(Base):
    name = "DDDR"

    def decide(self, ctx):
        s = ctx["s"]
        return (sensor_rate(s), 0.15 - 0.03 * float(np.clip(s / 0.8, 0, 1)))


class DDDR_AVSearch(Base):
    """DDDR + periodic AV search / hysteresis (MVP-like minimisation of V pacing)."""
    name = "DDDR+AVsearch"

    def reset(self, p, day):
        self.state, self.n, self.hist, self.search_left = "normal", 0, [], 0
        return (60.0, 0.15)

    def observe(self, o):
        if o is None:
            return
        self.n += 1
        self.hist.append(o["cens"])
        self.hist = self.hist[-8:]
        if self.state == "search":
            self.search_left -= 1
            if self.search_left <= 0:
                intrinsic = 8 - sum(self.hist[-8:])
                self.state = "extended" if intrinsic >= 6 else "normal"
                self.n = 0
        elif self.state == "extended":
            if sum(self.hist[-4:]) >= 2:
                self.state, self.n = "normal", 0
        elif self.state == "normal" and self.n >= 120:
            self.state, self.search_left = "search", 8

    def decide(self, ctx):
        s = ctx["s"]
        rate = sensor_rate(s)
        if self.state in ("search", "extended"):
            return (rate, 0.30)
        return (rate, 0.15 - 0.03 * float(np.clip(s / 0.8, 0, 1)))


class MVP(Base):
    """Managed-Ventricular-Pacing-style algorithm (after Medtronic MVP / AV-hysteresis designs):
    AAI(R) with ventricular backup (long AV delay `avd_max`); switch to DDD(R) after 2 of the last 4 atrial
    events were not conducted; conduction checks after 1, 2, 4, 8, 16 min (doubling, capped) to return to AAI."""

    def __init__(self, avd_max=0.35, name=None):
        self.avd_max = avd_max
        self.name = name or f"MVP (AVD {int(avd_max * 1000)} ms)"

    def reset(self, p, day):
        self.state, self.hist, self.t_ddd, self.wait, self.t = "aai", [], 0.0, 60.0, 0.0
        return (60.0, self.avd_max)

    def observe(self, o):
        if o is None:
            return
        self.hist = (self.hist + [o["cens"]])[-4:]
        if self.state == "aai" and sum(self.hist) >= 2:
            self.state, self.t_ddd, self.hist = "ddd", self.t, []
            self.wait = min(self.wait * 2, 960.0) if getattr(self, "_just_checked", False) else self.wait
        self._just_checked = False

    def decide(self, ctx):
        self.t = ctx["t"]
        s = ctx["s"]
        rate = sensor_rate(s)
        if self.state == "ddd" and self.t - self.t_ddd >= self.wait:
            self.state, self.hist, self._just_checked = "aai", [], True       # conduction check
        if self.state == "aai":
            return (rate, self.avd_max)
        return (rate, 0.15 - 0.03 * float(np.clip(s / 0.8, 0, 1)))


class PID(Base):
    """Tracks a sensor-derived target ventricular rate with a PI loop on pacing rate."""
    name = "PID"

    def reset(self, p, day):
        self.last_tv, self.hr, self.integ = None, 70.0, 0.0
        return (60.0, 0.15)

    def decide(self, ctx):
        s, tv = ctx["s"], ctx["tV"]
        if self.last_tv is not None and tv > self.last_tv:
            self.hr += (4 * 60.0 / (tv - self.last_tv) - self.hr) * 0.5   # 4 beats per decision
        self.last_tv = tv
        target = sensor_rate(s)
        err = target - self.hr
        self.integ = float(np.clip(self.integ + 0.2 * err, -30, 30))
        rate = float(np.clip(target + 0.5 * err + self.integ, 40, 130))
        return (rate, 0.15)


class MPC(Base):
    """Enumerative MPC over 133 (rate, AV delay) candidates using a digital twin.

    twin_kind: pop | physics | mlp | pinn | pinn_naive | oracle
    """

    W_DEF, W_VP, W_PULSE, W_OVER, W_MOVE = 30.0, 1.0, 0.004, 3.0, 0.01

    def __init__(self, twin_kind="pinn", H=8, S=8, name=None, twin_kw=None, local=False, risk=0.0):
        self.kind, self.H, self.S, self.local, self.risk = twin_kind, H, S, local, risk
        self.twin_kw = twin_kw or {}
        self.name = name or f"MPC-{twin_kind}"

    def reset(self, p, day):
        self.p = p
        self.rng = np.random.default_rng(p.seed + 5)
        self.twin = None if self.kind == "oracle" else Twin(self.kind, seed=p.seed, **self.twin_kw)
        self.prev = (60.0, 0.15)
        return self.prev

    def observe(self, o):
        if self.twin is not None:
            self.twin.observe(o)

    def _models(self, ctx):
        s = ctx["s"]
        if self.kind == "oracle":
            p = self.p
            qq, cc = [], []
            for ap in (0.0, 1.0):
                q, c = av_true(p, R_GRID, s, ap, ctx["st"])
                qq.append(np.broadcast_to(q, R_GRID.shape))
                cc.append(np.broadcast_to(c, R_GRID.shape))
            iv = 60.0 / (p.hr_rest + p.hr_gain * s)
            return np.array(qq), np.array(cc), 0.008, iv, p.sinus_cv, p.hemo
        qt, ct, sig = self.twin.table(s, ctx.get("cp", 0.2), ctx.get("ld", 0.0))
        return qt, ct, sig, self.twin.sinus.interval(s), self.twin.sinus.cv, POP_HEMO

    def _cost(self, qt, ct, sig, iv, cv, hemo, s, ctx, CR, CA, zs, u, zc):
        N, S, H = len(CR), self.S, self.H
        rate = CR[:, None]
        avd = CA[:, None]
        tA = np.full((N, S), ctx["tA"])
        tV = np.full((N, S), ctx["tV"])
        sv_sum = np.zeros((N, S))
        t_sum = np.zeros((N, S))
        vp = np.zeros((N, S))
        pulses = np.zeros((N, S))
        for h in range(H):
            ts = tA + iv * np.exp(cv * zs[h])
            tp = tA + 60.0 / rate
            aP = ts >= tp
            tAn = np.where(aP, tp, ts)
            R = tAn - tV
            q = np.where(aP, np.interp(R, R_GRID, qt[1]), np.interp(R, R_GRID, qt[0]))
            c = np.where(aP, np.interp(R, R_GRID, ct[1]), np.interp(R, R_GRID, ct[0])) + sig * zc[h]
            cond = u[h] < q
            window = np.maximum(tAn + avd, tV + URI)
            vs = cond & (tAn + c < window)
            tVn = np.where(vs, tAn + c, window)
            RR = tVn - tV
            sv = stroke_volume(RR, tVn - tAn, ~vs, s, hemo)
            sv_sum += sv
            t_sum += RR
            vp += ~vs
            pulses += (~vs).astype(float) + aP
            tA, tV = tAn, tVn
        ratio = sv_sum * 60.0 / t_sum / float(need(s))
        return (self.W_DEF * np.maximum(0, 1 - ratio) + self.W_VP * vp / H
                + self.W_PULSE * pulses * 60.0 / t_sum + self.W_OVER * np.maximum(0, ratio - 1.10)).mean(1)

    def decide(self, ctx):
        s = ctx["s"]
        if ctx["af"]:
            self.prev = (sensor_rate(s), self.prev[1])
            return self.prev
        qt, ct, sig, iv, cv, hemo = self._models(ctx)
        if self.local:
            # embedded "lite" search: only settings next to the current one (<= 15 candidates)
            ai = int(np.argmin(np.abs(AVDS - self.prev[1])))
            mask = (np.abs(CAND_R - self.prev[0]) <= 10) & (np.abs(np.searchsorted(AVDS, CAND_A) - ai) <= 1)
            CR, CA = CAND_R[mask], CAND_A[mask]
        else:
            CR, CA = CAND_R, CAND_A
        self.n_rollouts = len(CR) * self.S * self.H
        H, S = self.H, self.S
        zs = self.rng.normal(size=(H, S))
        u = self.rng.random((H, S))
        zc = self.rng.normal(size=(H, S))
        if self.risk > 0 and self.twin is not None and self.twin.ens > 1:
            # risk-averse MPC: evaluate every candidate under every ensemble member (same random numbers)
            # and penalise disagreement: J = mean_k J_k + risk * std_k J_k
            qs, cs, sg = self.twin.table(s, ctx.get("cp", 0.2), ctx.get("ld", 0.0), members=True)[1]
            Jk = np.array([self._cost(qs[k], cs[k], sg[k], iv, cv, hemo, s, ctx, CR, CA, zs, u, zc)
                           for k in range(len(qs))])
            self.n_rollouts *= len(qs)
            J = Jk.mean(0) + self.risk * Jk.std(0)
        else:
            J = self._cost(qt, ct, sig, iv, cv, hemo, s, ctx, CR, CA, zs, u, zc)
        J = J + self.W_MOVE * (np.abs(CR - self.prev[0]) / 5 + np.abs(CA - self.prev[1]) / 0.05)
        k = int(np.argmin(J))
        self.prev = (float(CR[k]), float(CA[k]))
        return self.prev


# Final hybrid configuration, chosen by lowest composite on the tuning cohort (runs/tune2)
OURS_KW = dict(hist=True, data_aware=True, res_w=3.0)


def all_controllers():
    return [VVI(), DDD(), DDDR(), DDDR_AVSearch(), PID(),
            MPC("pop", name="MPC-population"), MPC("physics", name="MPC-physics twin"),
            MPC("mlp", name="MPC-MLP twin"), MPC("pinn_naive", name="MPC-PINN no-censoring", twin_kw=OURS_KW),
            MPC("pinn", name="MPC-PINN v1 (no history/data-aware)"),
            MPC("pinn", name="MPC-PINN (ours)", twin_kw=OURS_KW), MPC("oracle", name="Oracle MPC")]


TUNE_GRID = [(0.3, 30.0), (0.05, 30.0), (1.0, 30.0), (0.3, 10.0), (0.3, 100.0), (0.05, 10.0)]


def controller_set(name="main"):
    if name == "main":
        return all_controllers()
    if name == "tune":
        out = [DDDR_AVSearch(), MPC("physics", name="MPC-physics twin"), MPC("mlp", name="MPC-MLP twin")]
        for rw, pn in TUNE_GRID:
            out.append(MPC("pinn", name=f"PINN res_w={rw} prior={pn:g}", twin_kw=dict(res_w=rw, prior_n=pn)))
        return out
    if name == "tune2":
        V = [("MLP", "mlp", {}), ("MLP+history", "mlp", dict(hist=True)),
             ("PINN v1", "pinn", {}), ("PINN+history", "pinn", dict(hist=True)),
             ("PINN+data-aware", "pinn", dict(data_aware=True)),
             ("PINN+history+data-aware", "pinn", dict(hist=True, data_aware=True)),
             ("PINN+hist+DA res_w=3", "pinn", dict(hist=True, data_aware=True, res_w=3.0))]
        return [DDDR_AVSearch(), MPC("physics", name="MPC-physics twin")] + \
            [MPC(k, name=n, twin_kw=kw) for n, k, kw in V]
    if name == "exp":
        return [DDDR_AVSearch(), MPC("physics", name="MPC-physics twin"), MPC("mlp", name="MPC-MLP twin"),
                MPC("pinn_naive", name="MPC-PINN no-censoring", twin_kw=OURS_KW),
                MPC("pinn", name="MPC-PINN (ours)", twin_kw=OURS_KW), MPC("oracle", name="Oracle MPC")]
    if name == "lite":
        LITE = dict(update_every=200, steps=10, window=400)
        MICRO = dict(update_every=1000, steps=5, window=300, coarse=True)
        return [DDDR_AVSearch(), MPC("pinn", name="MPC-PINN (ours)", twin_kw=OURS_KW),
                MPC("physics", name="Lite MPC-physics", H=4, S=2, local=True, twin_kw=LITE),
                MPC("mlp", name="Lite MPC-MLP", H=4, S=2, local=True, twin_kw=LITE),
                MPC("pinn", name="Lite MPC-PINN (ours)", H=4, S=2, local=True, twin_kw={**OURS_KW, **LITE}),
                MPC("physics", name="Micro MPC-physics", H=4, S=2, local=True, twin_kw=MICRO),
                MPC("mlp", name="Micro MPC-MLP", H=4, S=2, local=True, twin_kw=MICRO),
                MPC("pinn", name="Micro MPC-PINN (ours)", H=4, S=2, local=True, twin_kw={**OURS_KW, **MICRO})]
    if name == "final":
        MICRO = dict(update_every=1000, steps=5, window=300, coarse=True)
        return all_controllers() + [
            MPC("physics", name="Micro MPC-physics", H=4, S=2, local=True, twin_kw=MICRO),
            MPC("mlp", name="Micro MPC-MLP", H=4, S=2, local=True, twin_kw=MICRO),
            MPC("pinn", name="Micro MPC-PINN (ours)", H=4, S=2, local=True, twin_kw={**OURS_KW, **MICRO})]
    if name == "clin2":
        return [DDD(), DDDR(), DDDR_AVSearch(), MVP(0.35), MVP(0.40)]
    if name == "tune3":
        R_ = dict(robust=True)
        V = [("ours v1", {}, 0.0), ("ours +robust", R_, 0.0), ("ours +ens3", dict(ens=3), 0.0),
             ("ours +ens3 risk0.5", dict(ens=3), 0.5), ("ours +ens3 risk1", dict(ens=3), 1.0),
             ("ours +robust +ens3 risk0.5", dict(ens=3, robust=True), 0.5),
             ("ours +robust +ens3 risk1", dict(ens=3, robust=True), 1.0)]
        return [DDDR_AVSearch(), MPC("physics", name="MPC-physics twin"), MPC("mlp", name="MPC-MLP twin"),
                MPC("mlp", name="MPC-MLP twin +robust", twin_kw=R_), MPC("gru", name="MPC-GRU twin")] + \
            [MPC("pinn", name=n, twin_kw={**OURS_KW, **kw}, risk=rk) for n, kw, rk in V]
    if name in ("final2", "exp2"):
        import json as _j
        import os as _o
        sel = _j.load(open(_o.path.join(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))),
                                        "runs", "v2_selection.json")))
        kw, risk = {**OURS_KW, **sel["ours_kw"]}, sel["ours_risk"]
        no_rob = {k: v for k, v in kw.items() if k != "robust"}
        no_ens = {k: v for k, v in kw.items() if k != "ens"}
        MICRO = dict(update_every=1000, steps=5, window=300, coarse=True)
        micro_kw = {**{k: v for k, v in kw.items() if k != "ens"}, **MICRO}
        clin = [VVI(), DDD(), DDD(0.18, name="DDD (AVD 180 ms)"), DDDR(), DDDR_AVSearch(), MVP(0.35), MVP(0.40), PID()]
        core = [MPC("physics", name="MPC-physics twin"), MPC("mlp", name="MPC-MLP twin"),
                MPC("mlp", name="MPC-MLP twin +robust", twin_kw=dict(robust=True)), MPC("gru", name="MPC-GRU twin"),
                MPC("pinn", name="MPC-PINN v1", twin_kw=OURS_KW),
                MPC("pinn", name="MPC-PINN (ours)", twin_kw=kw, risk=risk),
                MPC("pinn_naive", name="MPC-PINN no-censoring", twin_kw=kw, risk=risk),
                MPC("oracle", name="Oracle MPC")]
        if name == "exp2":
            return [c for c in clin if c.name in (sel["clinical"],)] + core
        abl = []
        if kw.get("robust"):
            abl.append(MPC("pinn", name="MPC-PINN (ours) w/o robust", twin_kw=no_rob, risk=risk))
        if kw.get("ens", 1) > 1:
            abl.append(MPC("pinn", name="MPC-PINN (ours) w/o ensemble", twin_kw=no_ens, risk=0.0))
        micro = [MPC("physics", name="Micro MPC-physics", H=4, S=2, local=True, twin_kw=MICRO),
                 MPC("mlp", name="Micro MPC-MLP", H=4, S=2, local=True, twin_kw=MICRO),
                 MPC("pinn", name="Micro MPC-PINN (ours)", H=4, S=2, local=True, twin_kw=micro_kw)]
        return clin + [MPC("pop", name="MPC-population")] + core + abl + micro
    if name == "tune4":
        WA = dict(width=32, res_near=0.005, c_cap=0.25, z_cap=5.0)
        WB = dict(width=48, res_near=0.002, c_cap=0.30, z_cap=6.0)
        return [MPC("mlp", name="MPC-MLP twin"), MPC("pinn", name="MPC-PINN v1", twin_kw=OURS_KW),
                MPC("pinn", name="PINN wide-A", twin_kw={**OURS_KW, **WA}),
                MPC("pinn", name="PINN wide-B", twin_kw={**OURS_KW, **WB}),
                MPC("pinn", name="PINN+MLP average", twin_kw={**OURS_KW, "mix": True}),
                MPC("pinn", name="PINN wide-A + MLP average", twin_kw={**OURS_KW, **WA, "mix": True})]
    if name == "confirm4":
        WA = dict(width=32, res_near=0.005, c_cap=0.25, z_cap=5.0)
        WB = dict(width=48, res_near=0.002, c_cap=0.30, z_cap=6.0)
        return [MVP(0.35), MPC("physics", name="MPC-physics twin"), MPC("mlp", name="MPC-MLP twin"),
                MPC("gru", name="MPC-GRU twin"), MPC("pinn", name="MPC-PINN v1", twin_kw=OURS_KW),
                MPC("pinn", name="PINN wide-A", twin_kw={**OURS_KW, **WA}),
                MPC("pinn", name="PINN wide-B", twin_kw={**OURS_KW, **WB}),
                MPC("pinn", name="PINN+MLP average", twin_kw={**OURS_KW, "mix": True}),
                MPC("pinn", name="PINN wide-A + MLP average", twin_kw={**OURS_KW, **WA, "mix": True}),
                MPC("oracle", name="Oracle MPC")]
    if name == "realanchored":
        return [MVP(0.35), DDDR_AVSearch(), MPC("physics", name="MPC-physics twin"), MPC("mlp", name="MPC-MLP twin"),
                MPC("gru", name="MPC-GRU twin"), MPC("pinn", name="MPC-PINN v1", twin_kw=OURS_KW),
                MPC("pinn", name="MPC-PINN (ours)", twin_kw={**OURS_KW, "mix": True}),
                MPC("pinn_naive", name="MPC-PINN no-censoring", twin_kw={**OURS_KW, "mix": True}),
                MPC("oracle", name="Oracle MPC")]
    raise ValueError(name)
