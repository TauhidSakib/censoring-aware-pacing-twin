"""configs/experiment.yaml must agree with the frozen code (detects silent drift)."""
import os
import numpy as np
import yaml
from pacing import controllers as C, sim as S, twin as T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = yaml.safe_load(open(os.path.join(ROOT, "configs", "experiment.yaml")))


def test_simulator_settings():
    s = cfg["simulator"]
    assert s["calibration"] == S.CAL_DEFAULT and s["max_rate_bpm"] == S.MAX_RATE
    assert s["need_rest"] == S.NEED_REST and s["need_gain"] == S.NEED_GAIN
    assert s["diseases"] == S.DISEASES
    assert s["cal_v2"]["erp"] == list(S.CAL["v2"]["erp"]) and s["cal_v2"]["kcl"] == S.CAL["v2"]["kcl"]


def test_twin_settings():
    t = cfg["twins"]
    assert t["prior_strength_n"] == T.PRIOR_N and t["pretrain_seed"] == T.PRETRAIN_SEED
    assert t["grid"]["n_recovery_times"] == len(T.R_GRID)
    assert t["hybrid"]["res_w"] == C.OURS_KW["res_w"]
    tw = T.Twin("pinn", seed=1, **C.OURS_KW)
    assert (tw.update_every, tw.steps, tw.window) == (t["online_update"]["update_every_beats"],
                                                      t["online_update"]["adam_steps"], t["online_update"]["window_events"])
    g = T.Twin("gru", seed=1)
    assert (g.steps, g.window) == (t["gru_online_update"]["adam_steps"], t["gru_online_update"]["window_events"])


def test_mpc_settings():
    m = cfg["mpc"]
    assert len(C.CAND_R) == m["n_candidates"] == 133
    assert list(np.round(C.AVDS, 2)) == m["av_delays_s"]
    w = m["weights"]
    assert (C.MPC.W_DEF, C.MPC.W_VP, C.MPC.W_PULSE, C.MPC.W_OVER, C.MPC.W_MOVE) == \
        (w["deficit"], w["vpace"], w["pulses_per_min"], w["oversupply"], w["switching"])
    mpc = C.MPC("pinn")
    assert (mpc.H, mpc.S) == (m["horizon_beats"], m["mc_samples"])
