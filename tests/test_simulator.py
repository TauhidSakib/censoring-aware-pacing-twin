"""Seed reproducibility, cohort separation, misspecification and MPC safety limits."""
import numpy as np
from pacing.controllers import AVDS, MPC, MVP, RATES, controller_set
from pacing.sim import DISEASES, URI, make_cohort, make_patient, run_day


def test_patient_generation_is_deterministic():
    a = make_patient("SND", 0, 12345, True, 20.0).to_dict()
    b = make_patient("SND", 0, 12345, True, 20.0).to_dict()
    assert a == b


def test_half_of_each_cohort_is_misspecified():
    c = make_cohort(20, 1019, 20.0)
    for dis in DISEASES:
        sub = [p for p in c if p.disease == dis]
        assert sum(p.misspec for p in sub) == 10
        assert all((p.slow_jump > 0) == p.misspec for p in sub)


def seeds(base, seeds, n):
    return {(base + s) * 10007 + di * 101 + i for s in seeds for di in range(6) for i in range(n)}


def test_cohorts_do_not_share_patients():
    sets = [seeds(7000, [0], 40), seeds(5000, [0], 6), seeds(1000, range(19), 20),
            seeds(1000, range(19, 24), 20), seeds(1000, range(24, 27), 10), seeds(1000, range(27, 32), 20)]
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            assert not sets[i] & sets[j]


def test_closed_loop_day_is_reproducible():
    p = make_patient("AVB1", 0, 1019 * 10007 + 101, False, 3.0)
    r1 = run_day(p, MVP(0.35), minutes=3.0)
    p = make_patient("AVB1", 0, 1019 * 10007 + 101, False, 3.0)
    r2 = run_day(p, MVP(0.35), minutes=3.0)
    assert {k: v for k, v in r1.items() if k not in ("trace", "dec_ms")} == {k: v for k, v in r2.items() if k not in ("trace", "dec_ms")}


class Spy:
    """Wrap an MPC and record every setting it chooses."""
    def __init__(self, inner):
        self.inner, self.name, self.mode, self.settings = inner, inner.name, "DDD", []

    def reset(self, p, day):
        return self.inner.reset(p, day)

    def observe(self, o):
        self.inner.observe(o)

    def decide(self, ctx):
        s = self.inner.decide(ctx)
        self.settings.append(s)
        return s


def test_mpc_settings_stay_inside_the_safety_grid():
    p = make_patient("SND", 1, 1019 * 10007 + 1, False, 3.0)
    spy = Spy(MPC("physics", name="MPC-physics twin"))
    res = run_day(p, spy, minutes=3.0)
    assert spy.settings
    for rate, avd in spy.settings:
        assert RATES.min() <= rate <= RATES.max() and AVDS.min() - 1e-9 <= avd <= AVDS.max() + 1e-9
    assert res["pauses"] == 0
    assert abs(URI - 60.0 / 130.0) < 1e-12


def test_confirmation_sets_build():
    for name in ("confirm4", "realanchored"):
        assert len(controller_set(name)) >= 9
