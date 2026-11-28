"""Analytical on-chip energy budget: computation of the twin-MPC vs pacing-pulse energy saved.

All numbers are order-of-magnitude estimates with explicit assumptions (to be stated in the paper):
  * MCU energy per cycle: 10 pJ (ultra-low-power subthreshold class) .. 100 pJ (standard low-power class)
  * cycles: 2 per multiply-accumulate / arithmetic op, 30 per exp/erf/tanh
  * pacing pulse: 2.5 V, 0.4 ms into 500 ohm = 5 uJ delivered (battery cost higher; 5 uJ is conservative)
  * heart rate 100 bpm, decision every 4 beats
"""
import json

HR = 100.0
DEC_PER_MIN = HR / 4
PULSE_UJ = 5.0
PJ = (10.0, 100.0)

# per twin evaluation (hybrid, 5->24->24->2 residual + physics): ~750 MAC + ~52 transcendental
CYC_TWIN_FWD = 750 * 2 + 52 * 30
# per rollout element (candidate x sample x step): ~120 ops + 3 transcendentals
CYC_ROLLOUT = 120 * 2 + 3 * 30


def config(name, n_cand, S, H, table_pts, table_every_dec, upd_every, steps, window, colloc=600):
    roll = n_cand * S * H * CYC_ROLLOUT
    table = table_pts * CYC_TWIN_FWD
    dec_cyc_min = DEC_PER_MIN * (roll + (table if table_every_dec else 0))
    train_per_update = steps * (window + colloc) * 3 * CYC_TWIN_FWD          # fwd + bwd ~ 3x fwd
    train_cyc_min = HR / upd_every * (train_per_update + (0 if table_every_dec else table))
    tot = dec_cyc_min + train_cyc_min
    return dict(name=name, rollouts_per_decision=n_cand * S * H,
                Mcycles_per_min=tot / 1e6, decision_share=dec_cyc_min / tot,
                uW_at_10pJ=tot * PJ[0] * 1e-12 / 60 * 1e6, uW_at_100pJ=tot * PJ[1] * 1e-12 / 60 * 1e6)


def main(pulses_saved_per_min=None):
    rows = [
        config("Full MPC (paper experiments)", 133, 8, 8, 360, True, 50, 40, 1500),
        config("Lite MPC (local search, sparse learning)", 15, 2, 4, 360, True, 200, 10, 400),
        config("Micro MPC (lite + cached tables, nightly-style learning)", 15, 2, 4, 192, False, 1000, 5, 300),
    ]
    out = dict(assumptions=__doc__, configs=rows)
    if pulses_saved_per_min is not None:
        saved = pulses_saved_per_min * PULSE_UJ / 60          # uW
        out["pulse_energy_saved_uW"] = saved
        for r in rows:
            r["net_uW_best"] = saved - r["uW_at_10pJ"]
            r["net_uW_worst"] = saved - r["uW_at_100pJ"]
    return out


if __name__ == "__main__":
    import sys
    saved = float(sys.argv[1]) if len(sys.argv) > 1 else None
    print(json.dumps(main(saved), indent=1))
