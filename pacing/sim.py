"""Beat-level virtual patient + pacemaker plant.

Each atrial event is resolved in order. The AV node decides whether and when the
beat conducts. The pacemaker paces the atrium at the lower-rate interval and the
ventricle at the AV delay. Stroke volume comes from a reduced-order filling /
atrial-kick / synchrony model.

Two AV-node "truths":
  * matched  : single-pathway exponential recovery + sigmoid refractoriness
               (the same family as the twin's physics prior)
  * misspec  : dual-pathway AV node (fast/slow pathway with a conduction-time
               jump), beat-to-beat memory and rate-dependent fatigue of the
               refractory period. The twin's physics does NOT contain these.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict

import numpy as np

DISEASES = ["SND", "AVB1", "MobitzI", "MobitzII", "CHB", "BTS_AF"]
NEED_REST = 76.0      # CO units/min needed at rest (healthy 70 bpm gives ~1.05)
NEED_GAIN = 1.0       # need = NEED_REST * (1 + NEED_GAIN * demand)
MAX_RATE = 130.0
URI = 60.0 / MAX_RATE


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -50, 50)))


@dataclass
class Hemo:
    sv_scale: float = 1.0
    kick_gain: float = 0.20
    dyssync: float = 0.10
    tau_fill: float = 0.18


POP_HEMO = Hemo()


def stroke_volume(RR, AVint, vpaced, d, hp: Hemo, af=False):
    """Vectorised stroke volume (arbitrary units, ~1 at rest)."""
    RR = np.asarray(RR, float)
    syst = 0.32 - 0.10 * d
    tf = np.maximum(RR - syst, 0.02)
    fill = 1.0 - np.exp(-tf / hp.tau_fill)
    AVint = np.asarray(AVint, float)
    kick = np.where((AVint > 0.04) & (AVint < 0.45),
                    hp.kick_gain * np.exp(-((AVint - 0.15) / 0.10) ** 2), 0.0)
    if af:
        kick = kick * 0.0
    sync = np.where(vpaced, 1.0 - hp.dyssync, 1.0)
    return hp.sv_scale * fill * (1.0 + kick) * sync * (1.0 + 0.3 * d)


def need(d):
    return NEED_REST * (1.0 + NEED_GAIN * np.asarray(d))


@dataclass
class Patient:
    pid: str
    disease: str
    misspec: bool
    seed: int
    # sinus node
    hr_rest: float
    hr_gain: float
    sinus_cv: float
    pause_rate: float
    # AV node (matched family)
    c_min: float
    c_a: float
    c_tau: float
    erp: float
    erp_w: float
    p_infra: float
    chb: bool
    auto: float
    # misspec extras
    slow_jump: float = 0.0
    slow_erp: float = 0.0
    mem: float = 0.0
    fatigue: float = 0.0
    af_episodes: list = field(default_factory=list)
    kcl: float = 0.0
    af_mu: float = 0.17       # mean atrial impulse interval in AF (s)
    af_sd: float = 0.04
    af_conceal: float = 0.6   # fraction of recovered-node impulses that conduct (concealed conduction)
    hemo: Hemo = field(default_factory=Hemo)

    def to_dict(self):
        d = asdict(self)
        return d


class AVState:
    __slots__ = ("cprev", "load", "rr_prev")

    def __init__(self, c0):
        self.cprev = c0
        self.load = 0.0
        self.rr_prev = 0.857


def av_true(p: Patient, R, d, aP, st: AVState | None):
    """True conduction probability q and mean conduction time c (s)."""
    R = np.asarray(R, float)
    aP = np.asarray(aP, float)
    auto = 1.0 - p.auto * d
    cmin = p.c_min * auto + 0.03 * aP
    erp = p.erp * (1.0 - 0.5 * p.auto * d)
    if p.kcl:
        # cycle-length dependence of AV-nodal refractoriness: ERP shortens after shorter cycles (v2 simulator)
        rr = st.rr_prev if st is not None else 0.857
        erp = erp * (1.0 - p.kcl * (1.0 - min(rr, 1.2) / 0.857))
    c_fast = cmin + p.c_a * np.exp(-R / p.c_tau)
    if not p.misspec:
        c = c_fast
        q = sigmoid((R - erp) / p.erp_w)
    else:
        load = st.load if st is not None else 0.0
        cprev = st.cprev if st is not None else p.c_min
        erp_f = erp + p.fatigue * load
        fast = sigmoid((R - erp_f) / 0.008)
        slow_erp = p.slow_erp * (1.0 - 0.5 * p.auto * d)
        slow = sigmoid((R - slow_erp) / p.erp_w)
        c_slow = c_fast + p.slow_jump
        c = fast * c_fast + (1 - fast) * c_slow + p.mem * max(cprev - p.c_min, 0.0)
        q = np.maximum(fast, slow)
    q = q * (1.0 - p.p_infra)
    if p.chb:
        q = q * 0.0
    return q, c


# --------------------------------------------------------------------------
# Cohort generation
# --------------------------------------------------------------------------
# Simulator calibration. v1 = original (all runs up to final_5seed / e*_ / af2_*).
# v2 = calibrated against BRADYCARE real-world ventricular-pacing percentages (calibrate_sim.py).
CAL = {"v1": dict(erp=(0.25, 0.35), kcl=0.0),
       # chosen by calibrate_sim.py (runs/sim_calibration.json): SND standard 36.8 % VP (real 44 %), AVH 0.0 % (real 3 %)
       "v2": dict(erp=(0.20, 0.28), kcl=0.5, cmin=(0.12, 0.17))}
CAL_DEFAULT = "v2"


def make_patient(disease: str, idx: int, seed: int, misspec: bool, minutes: float, cal=None) -> Patient:
    cal = CAL[cal or CAL_DEFAULT] if not isinstance(cal, dict) else cal
    r = np.random.default_rng(seed)
    U = r.uniform
    hr_rest, hr_gain = U(62, 76), U(60, 85)
    pause = 0.0
    c_min, c_a, c_tau = U(*cal.get("cmin", (0.12, 0.17))), U(0.10, 0.25), U(0.10, 0.25)
    erp, p_infra, chb = U(*cal["erp"]), 0.0, False
    af = []
    if disease in ("SND", "BTS_AF"):
        hr_rest, hr_gain, pause = U(38, 48), U(10, 30), U(0.003, 0.012)
    if disease == "AVB1":
        c_min = U(0.24, 0.32)
    if disease == "MobitzI":
        c_a, c_tau, erp = U(0.25, 0.45), U(0.25, 0.40), U(0.45, 0.58)
    if disease == "MobitzII":
        p_infra = U(0.10, 0.30)
    if disease == "CHB":
        chb = True
    if disease == "BTS_AF":
        erp = U(0.30, 0.40)
        T = minutes * 60
        n_ep = 2
        starts = np.sort(r.uniform(0.05 * T, 0.85 * T, n_ep))
        for s in starts:
            af.append((float(s), float(min(T, s + r.uniform(90, 200)))))
    p = Patient(
        pid=f"{disease}-{idx:02d}{'-M' if misspec else ''}", disease=disease, misspec=misspec, seed=seed,
        hr_rest=hr_rest, hr_gain=hr_gain, sinus_cv=U(0.02, 0.05), pause_rate=pause,
        c_min=c_min, c_a=c_a, c_tau=c_tau, erp=erp, erp_w=U(0.012, 0.025),
        p_infra=p_infra, chb=chb, auto=U(0.15, 0.30), af_episodes=af,
        hemo=Hemo(U(0.9, 1.1), U(0.15, 0.25), U(0.06, 0.14), U(0.15, 0.21)), kcl=cal["kcl"],
    )
    if misspec:
        p.slow_jump = U(0.08, 0.16)
        p.slow_erp = max(0.15, erp - U(0.08, 0.15))
        p.mem = U(0.15, 0.35)
        p.fatigue = U(0.03, 0.08)
    return p


def make_cohort(n_per_disease: int, seed: int, minutes: float, misspec_frac=0.5, cal=None):
    out = []
    k = 0
    for di, dis in enumerate(DISEASES):
        n_m = int(round(n_per_disease * misspec_frac))
        for i in range(n_per_disease):
            ms = i >= n_per_disease - n_m
            out.append(make_patient(dis, i, seed * 10007 + di * 101 + i, ms, minutes, cal=cal))
            k += 1
    return out


# --------------------------------------------------------------------------
# Patient day: demand, sensor, AF schedule (identical for every controller)
# --------------------------------------------------------------------------
class Day:
    def __init__(self, p: Patient, minutes: float):
        r = np.random.default_rng(p.seed + 7)
        T = int(minutes * 60) + 60
        q = int(minutes * 60) // 4
        levels = [r.uniform(0.03, 0.10), r.uniform(0.30, 0.40), r.uniform(0.70, 0.85), r.uniform(0.10, 0.18)]
        lv = np.full(T, levels[-1])
        for i, l in enumerate(levels):
            lv[i * q:(i + 1) * q] = l
        dd = np.empty(T)
        dd[0] = lv[0]
        for k in range(1, T):
            dd[k] = dd[k - 1] + (lv[k] - dd[k - 1]) / 20.0
        noise = np.convolve(r.normal(0, 0.02, T), np.ones(30) / 30, mode="same")
        self.demand = np.clip(dd + noise, 0, 1)
        raw = np.clip(self.demand + r.normal(0, 0.06, T), 0, 1)
        s = np.empty(T)
        s[0] = raw[0]
        for k in range(1, T):
            s[k] = s[k - 1] + (raw[k] - s[k - 1]) / 10.0
        self.sensor = s
        self.af = p.af_episodes
        self.T = T

    def d(self, t):
        return float(self.demand[min(max(int(t), 0), self.T - 1)])

    def s(self, t):
        return float(self.sensor[min(max(int(t), 0), self.T - 1)])

    def in_af(self, t):
        for a, b in self.af:
            if a <= t < b:
                return True
        return False


# --------------------------------------------------------------------------
# Closed-loop simulation
# --------------------------------------------------------------------------
def run_day(p: Patient, controller, minutes: float = 20.0, decide_every: int = 4,
            atrial_undersense: float = 0.0, trace_dt: float = 5.0, drift_at: float | None = None,
            drift: tuple = (1.3, 1.25), beats_out: list | None = None):
    """Run one patient day under one controller. Returns metrics dict + trace."""
    day = Day(p, minutes)
    rng = np.random.default_rng(p.seed + 99)
    t_end = minutes * 60.0
    st = AVState(p.c_min)

    def sinus_interval(d):
        iv = 60.0 / (p.hr_rest + p.hr_gain * d) * math.exp(p.sinus_cv * rng.normal())
        if rng.random() < p.pause_rate:
            iv += rng.uniform(1.5, 3.0)
        return iv

    tA, tV = 0.0, 0.16
    dev_cp = 0.2   # last AV conduction time the DEVICE observed (history input)
    last_atrial = 0.0
    next_sinus = sinus_interval(day.d(0))
    next_af = None
    beat = 0
    setting = controller.reset(p, day)
    # accumulators
    sum_rr = sum_def = sum_ratio = 0.0
    n_v = n_vp = n_ap = n_sync = n_pause = 0
    dec_ms = []
    trace = []
    next_trace = 0.0
    tr_acc = [0.0, 0.0, 0]   # rr, ratio*rr, beats
    early = [0.0, 0.0, 0, 0, 0]  # rr, def*rr, beats, vpaced, pulses (first 5 min)
    drifted = False
    while tV < t_end:
        if drift_at is not None and not drifted and tV >= drift_at:
            # non-stationary patient: AV node worsens (e.g. drug effect / ischaemia);
            # mutate in place so the oracle sees the change too
            p.erp *= drift[0]
            p.c_min *= drift[1]
            p.slow_erp *= drift[0]
            drifted = True
        d = day.d(tV)
        s = day.s(tV)
        af = day.in_af(tV)
        if beat % decide_every == 0:
            import time as _t
            t0 = _t.perf_counter()
            setting = controller.decide(dict(t=tV, tA=tA, tV=tV, s=s, af=af, st=st, cp=dev_cp, ld=st.load))
            dec_ms.append((_t.perf_counter() - t0) * 1e3)
        rate, avd = setting
        LRI = 60.0 / rate
        vp = False
        ap = False
        if af:
            # device mode-switched: VVI(R) at `rate`; chaotic atrial impulses
            if next_af is None or next_af < tV:
                next_af = tV + 0.05
            t_vpace = tV + LRI
            tV_new = None
            while True:
                ta = next_af
                if ta >= t_vpace:
                    break
                next_af = ta + max(0.09, rng.normal(p.af_mu, p.af_sd))
                R = ta - tV
                q, c = av_true(p, R, d, 0.0, st)
                if rng.random() < p.af_conceal * float(q):
                    cs = float(c) + rng.normal(0, 0.008)
                    if ta + cs < t_vpace:
                        tV_new = ta + cs
                        st.cprev = cs
                    break
            if tV_new is None:
                tV_new, vp = t_vpace, True
            AVint = -1.0
            next_sinus = tV_new + sinus_interval(d)
            tA = tV_new
            controller.observe(None)
        elif getattr(controller, "mode", "DDD") == "VVI":
            # single-chamber: atrium runs on its own, V paced at LRI after last V
            t_vpace = tV + LRI
            tV_new = None
            while True:
                ta = next_sinus
                if ta >= t_vpace:
                    break
                last_atrial = ta
                next_sinus = ta + sinus_interval(d)
                R = ta - tV
                q, c = av_true(p, R, d, 0.0, st)
                if R > 0 and rng.random() < float(q):
                    cs = float(c) + rng.normal(0, 0.008)
                    if ta + cs < t_vpace:
                        tV_new = ta + cs
                        st.cprev = cs
                    break
            if tV_new is None:
                tV_new, vp = t_vpace, True
            AVint = tV_new - last_atrial
            tA = last_atrial
            controller.observe(None)
        else:
            ts = next_sinus
            tp = tA + LRI
            missed = False
            if ts < tp and rng.random() < atrial_undersense:
                # undersensed sinus beat: the atrium really fires at ts, but the device
                # does not see it and paces at tp (non-capture: atrium refractory).
                missed = True
                tA_real, tA_dev, ap = ts, tp, True
            elif ts < tp:
                tA_real = tA_dev = ts
                ap = False
            else:
                tA_real = tA_dev = tp
                ap = True
            sens_iv = tA_dev - tA
            next_sinus = tA_real + sinus_interval(d)
            R = tA_real - tV
            q, c = av_true(p, R, d, float(ap and not missed), st)
            cond = rng.random() < float(q)
            cs = float(c) + rng.normal(0, 0.008)
            window = max(tA_dev + avd, tV + URI)
            R_dev = tA_dev - tV
            if cond and tA_real + cs < window:
                tV_new = tA_real + cs
                st.cprev = cs
                c_dev = max(tV_new - tA_dev, 0.02)   # what the device measures (corrupted if missed)
                obs = dict(R=R_dev, s=s, aP=float(ap), W=window - tA_dev, c=c_dev, cens=False, cp=dev_cp, ld=st.load)
                dev_cp = c_dev
            else:
                tV_new, vp = window, True
                obs = dict(R=R_dev, s=s, aP=float(ap), W=window - tA_dev, c=float("nan"), cens=True, cp=dev_cp, ld=st.load)
            obs["sinus_iv"] = sens_iv
            obs["sinus_cens"] = bool(ap)
            obs["LRI"] = LRI
            AVint = tV_new - tA_real
            tA = tA_dev
            last_atrial = tA_real
            controller.observe(obs)
        RR = tV_new - tV
        if beats_out is not None:
            beats_out.append((tV_new, RR, af, vp))
        sv = float(stroke_volume(RR, AVint, vp, d, p.hemo, af=af))
        ratio = sv * 60.0 / RR / float(need(d))
        hr_now = 60.0 / RR
        st.load += (max(hr_now - 70.0, 0.0) / 100.0 - st.load) / 20.0
        st.rr_prev = RR
        sum_rr += RR
        sum_def += RR * max(0.0, 1.0 - ratio)
        sum_ratio += RR * ratio
        n_v += 1
        n_vp += vp
        n_ap += ap
        n_sync += (0.06 < AVint < 0.30)
        n_pause += RR > 2.0
        if tV < 300.0:
            early[0] += RR; early[1] += RR * max(0.0, 1.0 - ratio); early[2] += 1
            early[3] += vp; early[4] += vp + ap
        tr_acc[0] += RR
        tr_acc[1] += RR * ratio
        tr_acc[2] += 1
        tV = tV_new
        beat += 1
        if tV >= next_trace:
            trace.append([round(tV, 1), round(60.0 * tr_acc[2] / max(tr_acc[0], 1e-6), 1),
                          round(tr_acc[1] / max(tr_acc[0], 1e-6), 3), round(rate, 1),
                          round(avd * 1000), round(d, 3)])
            tr_acc = [0.0, 0.0, 0]
            next_trace = tV + trace_dt
    mins = sum_rr / 60.0
    return dict(
        deficit=sum_def / sum_rr,
        co_ratio=sum_ratio / sum_rr,
        vpace_pct=100.0 * n_vp / n_v,
        sync_pct=100.0 * n_sync / n_v,
        pulses_pm=(n_vp + n_ap) / mins,
        pauses=n_pause,
        beats=n_v,
        dec_ms=float(np.mean(dec_ms)) if dec_ms else 0.0,
        early_deficit=early[1] / max(early[0], 1e-6),
        early_vpace_pct=100.0 * early[3] / max(early[2], 1),
        early_pulses_pm=early[4] / max(early[0] / 60.0, 1e-6),
        trace=trace,
    )
