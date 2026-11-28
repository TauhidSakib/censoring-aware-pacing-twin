# Pipeline v2: confirmatory plan (written 2026-11-26 10:04 UTC, before any v2 confirmatory run)

## What changed from v1
1. Simulator v2, calibrated against BRADYCARE real-world %VP (calibrate_sim.py, runs/sim_calibration.json):
   cycle-length-dependent AV-nodal refractoriness; healthy ERP 200-280 ms. SND: standard pacing 36.8 % VP (real 44 %),
   AV hysteresis 0 % (real 3 %).
2. Stronger, realistic clinical baselines: MVP-style algorithm (AAI with backup, conduction checks 1-16 min) and DDD with
   180 ms AV delay. Primary clinical comparator chosen on the tuning cohort: **MVP (AVD 350 ms)** (beat DDDR+AVsearch).
3. New twin baselines: GRU sequence twin, MLP twin with robust likelihood.
4. Our v2 twin chosen on the tuning cohort by the declared rule: **hybrid PINN + 3-member Bayesian-bootstrap ensemble**
   (robust likelihood and risk-averse MPC were tested and NOT selected; they did not help on tuning data).
5. Tail-risk statistics (CVaR10, 99th-percentile deficit).

## Confirmatory runs (fresh cohorts never used before)
* final_v2: seeds 19-23, 20 patients/disease (600 patient-days) x all pacemakers + 120 unseen-regime tests.
* robustness_v2: seeds 24-26, 10 patients/disease, conditions 10 % / 30 % atrial undersensing and AV-node drift at min 12.

## Success rule (verdict() in run_experiment.py, frozen below)
PRIMARY (all must pass, Holm): vs MVP (AVD 350 ms): P1 lower deficit, P2 lower %VP, P3 no more pauses,
P4 better composite; P5 better than the same twin without censoring.
SECONDARY (reported): S1/S2 non-inferior to MLP / physics twins (margin 0.10); S3 better first-5-min than physics;
S4 lower unseen-regime error than MLP; S5/S6 superiority vs MLP / physics; S7 micro superiority; S8 lower CVaR10 than MLP
and GRU twins (bootstrap CI); S9 non-inferior to / better than GRU twin; S10 better than PINN v1; S11 non-inferior to MLP
with margin 0.05.

## Frozen code (SHA-256; re-frozen after a label-only fix, before any confirmatory run)
```
409754a0e03ab75a50b63a2142a57396afbbe04e867bac4d438ebebf86b8b679  pacing/sim.py
9b06eef8f834aaada1ea099b5b8d2ab13a529ac64f2a67575402c68ec9d77ea0  pacing/twin.py
645adefc7316557c212bd411f950a5f7a75d2330d170d49b9e64ce030470c88f  pacing/controllers.py
5f246a76554160d03b9d8c6ceb5e603b1fefb83f3aa0ce9b351f08c353abd09d  run_experiment.py
f6b9d5014e2c35677fecff007c446c017ac2e3784db5c33c1e55ffad1a234055  runs/v2_selection.json
```
