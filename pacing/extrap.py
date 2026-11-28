"""Extrapolation test: learn each twin from slow pacing at rest only, then
predict the AV node in fast-pacing regimes it never saw (short recovery R)."""
from __future__ import annotations

import numpy as np

from .controllers import Base
from .sim import av_true, run_day
from .twin import Twin

KINDS = {"physics": "Physics only", "mlp": "MLP (black box)",
         "pinn_naive": "PINN no-censoring", "pinn": "PINN (ours)"}


class _Recorder(Base):
    name = "recorder"

    def __init__(self, rate, avd):
        self.rate, self.avd, self.obs = rate, avd, []

    def reset(self, p, day):
        return (self.rate, self.avd)

    def observe(self, o):
        if o is not None:
            self.obs.append(o)

    def decide(self, ctx):
        return (self.rate, self.avd)


def extrap_test(p, seed=0, steps=400):
    rec = _Recorder(60.0, 0.25)
    run_day(p, rec, minutes=5.0)            # first quarter of the day = rest
    obs = rec.obs
    R_seen = np.array([o["R"] for o in obs])
    r_lo = float(np.percentile(R_seen, 5)) if len(R_seen) else 0.6
    grid = np.linspace(0.05, 1.4, 120)
    q_true, c_true = av_true(p, grid, 0.05, 1.0, None)
    q_true = np.broadcast_to(q_true, grid.shape)
    unseen = grid < r_lo
    out = {"r_lo": r_lo, "curves": {"R": grid.round(3).tolist(), "true_q": np.round(q_true, 3).tolist()}}
    for kind in KINDS:
        from .controllers import OURS_KW
        tw = Twin(kind, seed=seed, steps=steps, **(OURS_KW if kind.startswith("pinn") else {}))
        tw.buf = list(obs)
        tw.update()
        tw.m.eval()
        import torch
        with torch.no_grad():
            R = torch.tensor(grid, dtype=torch.float32)
            c, lq = tw.m(R, torch.full_like(R, 0.05), torch.ones_like(R))
        q = np.exp(lq.numpy())
        c = c.numpy()
        both = unseen & (q_true > 0.5)
        out[kind] = dict(
            q_mae_unseen=float(np.abs(q - q_true)[unseen].mean()) if unseen.any() else 0.0,
            q_mae_seen=float(np.abs(q - q_true)[~unseen].mean()),
            c_mae_unseen_ms=float(1000 * np.abs(c - c_true)[both].mean()) if both.any() else float("nan"),
        )
        out["curves"][kind] = np.round(q, 3).tolist()
    return out
