"""Twin architectures: parameter counts reported in the manuscript, valid outputs, physics constraints."""
import torch
from pacing.twin import BlackBox, GRUTwin, Hybrid, Physics, physics_loss


def n(m):
    return sum(p.numel() for p in m.parameters())


def test_parameter_counts_match_manuscript():
    assert n(Physics()) == 9
    assert n(BlackBox(hist=False)) == 1251
    assert n(Hybrid(width=24, hist=True)) == 803
    assert n(GRUTwin()) == 2283


def grid():
    R = torch.linspace(0.02, 1.8, 200)
    return R, torch.full_like(R, 0.4), torch.zeros_like(R)


def test_outputs_are_valid_probabilities_and_times():
    for m in (Physics(), BlackBox(), Hybrid(hist=True)):
        c, lq = m(*grid())
        q = torch.exp(lq)
        assert torch.all(torch.isfinite(c)) and torch.all((q >= 0) & (q <= 1))
        assert torch.all(c > 0)
        assert float(m.sigma.detach()) >= 0.004


def test_physics_prior_obeys_restitution_and_refractoriness():
    c, lq = Physics()(*grid())
    q = torch.exp(lq)
    assert torch.all(c[1:] <= c[:-1] + 1e-7)          # conduction time non-increasing in R
    assert torch.all(q[1:] >= q[:-1] - 1e-7)          # conduction probability non-decreasing in R
    assert float(q[0]) < 1e-3                          # refractory at R = 20 ms


def test_hybrid_starts_as_pure_physics():
    h = Hybrid(hist=True)
    c, lq = h(*grid())
    c0, lq0 = h.phys(*grid())
    assert torch.allclose(c, c0) and torch.allclose(lq, lq0, atol=1e-6)


def test_hybrid_residual_is_bounded():
    h = Hybrid(hist=True)
    with torch.no_grad():
        for p in h.res.parameters():
            p.add_(torch.randn_like(p) * 50)
    c, _ = h(*grid())
    c0, _ = h.phys(*grid())
    assert float((c - c0).abs().max()) <= 0.15 + 1e-6


def test_physics_loss_is_zero_for_a_lawful_twin():
    g = torch.Generator().manual_seed(0)
    assert float(physics_loss(Hybrid(hist=True), gen=g)) < 1e-3
