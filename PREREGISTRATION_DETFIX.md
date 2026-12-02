# Pre-registration: deterministic re-execution after the pretrain-cache fix (written 2026-12-02, BEFORE any run)

## Why
The population pre-training of neural twins (MLP, GRU, MLP member of the PINN+MLP average) was cached per worker process
and started from the weights of whichever patient a worker saw first. Results of those twins therefore depended on job
scheduling (per-patient-day SD 0.12-0.17 between two executions; physics twins and clinical algorithms were exact).
Fix: pacing/twin.py `_fixed_init` -- pretraining always starts from a fixed seed (20261202) without touching the global
RNG stream. Verified: the same patient gives identical scores after different job histories.

## What will be run (same cohorts, seeds, controllers, rules as the originals; nothing else changed)
| New tag | Original | Cohort |
|---|---|---|
| confirm4_det | confirm4 | seeds 27-31, 600 patient-days, set confirm4 |
| realanchored_det | realanchored | PaceBench Part 5, 276 patient-days |
| final_v2_det | final_v2 | seeds 19-23, 600 patient-days, set final2 |

## Hypotheses (unchanged from the original pre-registrations)
- confirm4: PINN+MLP average better than the MLP twin (one-sided paired Wilcoxon, p < 0.05) = rank-1 claim; all
  secondary statistics as before.
- final_v2: primary rules P1-P5 and secondaries of run_experiment.verdict (unchanged code).
- realanchored: as in pacebench/PREREGISTRATION_PART5.md.

## Commitment
The deterministic runs become the primary numbers in the manuscript WHATEVER they show. The original runs are reported
as a reproducibility note. Determinism will be checked by re-executing a subset in a different job order.

## Code hashes (SHA-256)
```
89694c550100ef0439cfdbd50a5e4242872f9e7eb6c62e1b2ff9b574499c0aca  pacing/sim.py
ed56d6645e527c82cee3f411c734841e194d2384c62a1037b82ca1f1a4450640  pacing/twin.py
b3b8c020f035986427bcd16fec1e82e9d5efecc7a89c1b8c0a95eaf7d20f4ccb  pacing/controllers.py
d1fb8a45b26ed91ff91eb4c497b62a5429a3a87fb615242af935a1031937ee22  run_experiment.py
f6b9d5014e2c35677fecff007c446c017ac2e3784db5c33c1e55ffad1a234055  runs/v2_selection.json
```

## Addendum (2026-12-02, before running): robustness runs rob_v2_{us10,us30,drift,base} are re-executed the same way (tags *_det), same rules.
