"""Independent re-run of the two Monte Carlo checks in Appendix A (written 2026-12-08 for the audit).
The manuscript does not state the switching rule's direction, so both directions are run."""
import numpy as np
from scipy import stats, optimize
q, c, s, W = 0.8, 0.200, 0.040, 0.200
for seed in (0, 1, 2):
    g = np.random.default_rng(seed); n = 400_000
    cond = g.random(n) < q; T = g.normal(c, s, n); sensed = cond & (T < W)
    print(f"[Prop1 seed {seed}] naive mean {1000*T[sensed].mean():.1f} ms, SD {1000*T[sensed].std():.1f} ms")
a = (W - c) / s; lam = stats.norm.pdf(a) / stats.norm.cdf(a)
print(f"[Prop1 theory] mean {1000*(c - s*lam):.1f} ms, SD {1000*s*np.sqrt(1 - a*lam - lam**2):.1f} ms")

def nll(p, W, t, sensed):
    qq = 1 / (1 + np.exp(-p[0])); cc, ss = p[1], np.exp(p[2])
    ls = np.log(qq) + stats.norm.logpdf(t[sensed], cc, ss)
    lp = np.log((1 - qq) + qq * stats.norm.sf((W[~sensed] - cc) / ss))
    return -(ls.sum() + lp.sum())
for rule in ("sensed->150", "sensed->250"):
    for seed in (0, 1, 2):
        g = np.random.default_rng(100 + seed); n = 60_000
        Wk = np.empty(n); t = np.empty(n); sen = np.zeros(n, bool); prev = True
        for k in range(n):
            w = (0.150 if prev else 0.250) if rule == "sensed->150" else (0.250 if prev else 0.150)
            T = g.normal(c, s); cnd = g.random() < q
            sen[k] = cnd and T < w; Wk[k] = w; t[k] = T if sen[k] else np.nan; prev = sen[k]
        r = optimize.minimize(nll, [0.0, 0.18, np.log(0.03)], args=(Wk, t, sen), method="Nelder-Mead",
                              options=dict(xatol=1e-7, fatol=1e-7, maxiter=4000))
        qh, ch, sh = 1 / (1 + np.exp(-r.x[0])), r.x[1], np.exp(r.x[2])
        print(f"[Prop2 {rule} seed {seed}] censored MLE q={qh:.3f} c={1000*ch:.1f} ms sigma={1000*sh:.1f} ms; "
              f"sensed mean {1000*np.nanmean(t):.1f} ms; sensed frac {sen.mean():.2f}")
