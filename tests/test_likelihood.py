"""Censored likelihood (Eq. 1): term-by-term correctness against a 50-digit reference."""
import math
import mpmath
import pytest
import torch
from pacing.twin import censored_nll

mpmath.mp.dps = 50


class Stub(torch.nn.Module):
    """Twin with fixed predictions (c, log q, sigma) so that only the likelihood is tested."""
    def __init__(self, c, q, sig):
        super().__init__()
        self.c, self.lq, self._s = torch.tensor(c), torch.tensor(math.log(q)), torch.tensor(sig)

    def forward(self, R, d, aP, cp=None, ld=None, ctx=None):
        return self.c.expand_as(R), self.lq.expand_as(R)

    @property
    def sigma(self):
        return self._s


def ll(model, W, c_obs, cens):
    n = len(W)
    one = torch.ones(n)
    return -float(censored_nll(model, one * 0.5, one * 0.3, one * 0, torch.tensor(W, dtype=torch.float32),
                               torch.tensor(c_obs, dtype=torch.float32), torch.tensor(cens))) * n


def exact_sensed(q, c, s, t):
    return float(mpmath.log(q) + mpmath.log(mpmath.npdf(t, c, s)))


def exact_paced(q, c, s, W):
    z = (mpmath.mpf(W) - c) / s
    return float(mpmath.log((1 - mpmath.mpf(q)) + mpmath.mpf(q) * 0.5 * mpmath.erfc(z / mpmath.sqrt(2))))


@pytest.mark.parametrize("q,t", [(0.8, 0.18), (0.95, 0.20), (0.5, 0.25), (0.99, 0.30)])
def test_sensed_term(q, t):
    m = Stub(0.2, q, 0.02)
    assert ll(m, [0.35], [t], [False]) == pytest.approx(exact_sensed(q, 0.2, 0.02, t), abs=2e-4)


@pytest.mark.parametrize("q", [0.3, 0.8, 0.99])
@pytest.mark.parametrize("z", [-6, -3, -1, 0, 1, 3, 5])
def test_paced_term_matches_high_precision(q, z):
    m = Stub(0.2, q, 0.02)
    W = 0.2 + z * 0.02
    assert ll(m, [W], [0.0], [True]) == pytest.approx(exact_paced(q, 0.2, 0.02, W), abs=1e-5)


def test_sensed_and_paced_beats_contribute_their_own_terms():
    m = Stub(0.2, 0.9, 0.02)
    W, t, cens = [0.25, 0.15, 0.30, 0.18], [0.19, 0.0, 0.22, 0.0], [False, True, False, True]
    total = ll(m, W, t, cens)
    parts = sum(exact_paced(0.9, 0.2, 0.02, w) if c else exact_sensed(0.9, 0.2, 0.02, x) for w, x, c in zip(W, t, cens))
    assert total == pytest.approx(parts, abs=1e-3)


def test_paced_term_is_a_log_probability():
    for q in (0.01, 0.5, 0.999):
        for z in range(-8, 9):
            v = ll(Stub(0.2, q, 0.02), [0.2 + z * 0.02], [0.0], [True])
            assert v <= 1e-6 and math.isfinite(v)


def test_probability_floor_bounds_the_paced_term():
    """Documented numerical floor: probability 1e-8 (log -18.42) when a twin is certain a paced beat conducted."""
    v = ll(Stub(0.2, 1.0 - 1e-12, 0.02), [0.2 + 40 * 0.02], [0.0], [True])
    assert v == pytest.approx(math.log(1e-8), abs=0.05)


def test_paced_term_decreases_with_window():
    """A longer window that still saw no conduction is stronger evidence against conduction."""
    vals = [ll(Stub(0.2, 0.9, 0.02), [w], [0.0], [True]) for w in (0.16, 0.20, 0.24, 0.28)]
    assert all(a > b for a, b in zip(vals, vals[1:]))
