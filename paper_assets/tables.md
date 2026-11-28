### Table 1. Closed-loop results, 600 virtual patient-days (5 seeds x 6 diseases x 20 patients)

| Pacemaker | Flow deficit | V-paced % | AV sync % | Pulses/min | Composite | p vs MVP (AVD 350 ms) (Holm) |
|---|---|---|---|---|---|---|
| Oracle MPC | 0.045 ± 0.001 | 45.9 ± 2.1 | 88.7 ± 1.3 | 99.6 ± 3.8 | 2.203 ± 0.043 | <1e-10 |
| MPC-MLP twin | 0.051 ± 0.002 | 51.3 ± 1.7 | 90.3 ± 0.8 | 118.3 ± 2.4 | 2.528 ± 0.073 | <1e-10 |
| MPC-PINN v1 | 0.053 ± 0.002 | 51.4 ± 1.4 | 90.8 ± 0.7 | 113.4 ± 1.7 | 2.553 ± 0.065 | <1e-10 |
| MPC-PINN (ours) w/o ensemble | 0.053 ± 0.002 | 51.4 ± 1.4 | 90.8 ± 0.7 | 113.4 ± 1.7 | 2.553 ± 0.065 | <1e-10 |
| MPC-PINN (ours) | 0.053 ± 0.002 | 51.3 ± 1.4 | 90.7 ± 0.8 | 113.1 ± 1.5 | 2.556 ± 0.060 | <1e-10 |
| MPC-physics twin | 0.053 ± 0.002 | 52.3 ± 0.9 | 91.1 ± 0.7 | 114.1 ± 1.8 | 2.562 ± 0.068 | <1e-10 |
| MPC-GRU twin | 0.052 ± 0.002 | 52.9 ± 1.5 | 90.4 ± 0.5 | 121.3 ± 2.5 | 2.567 ± 0.069 | <1e-10 |
| MPC-MLP twin +robust | 0.052 ± 0.002 | 59.4 ± 2.7 | 90.6 ± 0.9 | 129.7 ± 3.4 | 2.662 ± 0.101 | <1e-10 |
| MPC-PINN no-censoring | 0.083 ± 0.003 | 50.5 ± 1.6 | 87.0 ± 1.0 | 100.1 ± 2.1 | 3.399 ± 0.088 | 0.00064 |
| Micro MPC-PINN (ours) | 0.082 ± 0.002 | 53.7 ± 1.1 | 89.2 ± 0.7 | 108.6 ± 2.4 | 3.420 ± 0.066 | 0.0012 |
| Micro MPC-MLP | 0.082 ± 0.002 | 54.5 ± 1.0 | 88.7 ± 0.6 | 109.5 ± 2.0 | 3.433 ± 0.077 | 0.0027 |
| Micro MPC-physics | 0.089 ± 0.002 | 53.1 ± 1.0 | 88.5 ± 0.7 | 104.2 ± 1.5 | 3.611 ± 0.085 | 1 |
| MVP (AVD 350 ms) | 0.089 ± 0.005 | 56.8 ± 1.7 | 80.3 ± 0.8 | 98.7 ± 2.6 | 3.624 ± 0.165 | – |
| MVP (AVD 400 ms) | 0.091 ± 0.005 | 56.5 ± 1.5 | 78.5 ± 1.1 | 98.4 ± 2.4 | 3.679 ± 0.168 | <1e-10 |
| DDDR+AVsearch | 0.088 ± 0.004 | 67.4 ± 2.2 | 87.4 ± 1.0 | 108.5 ± 3.1 | 3.749 ± 0.138 | <1e-10 |
| MPC-population | 0.101 ± 0.002 | 52.4 ± 1.0 | 87.8 ± 0.8 | 105.9 ± 2.2 | 3.984 ± 0.070 | 8.4e-10 |
| PID | 0.092 ± 0.003 | 89.1 ± 1.5 | 91.1 ± 0.8 | 118.4 ± 2.1 | 4.128 ± 0.100 | 8.3e-07 |
| DDDR | 0.096 ± 0.003 | 93.3 ± 0.8 | 89.6 ± 1.0 | 132.1 ± 1.8 | 4.338 ± 0.090 | <1e-10 |
| DDD (AVD 180 ms) | 0.132 ± 0.004 | 61.2 ± 2.1 | 90.5 ± 0.8 | 70.7 ± 1.5 | 4.865 ± 0.142 | <1e-10 |
| DDD | 0.141 ± 0.004 | 81.2 ± 1.4 | 90.6 ± 0.7 | 85.0 ± 1.3 | 5.369 ± 0.127 | 1.6e-07 |
| VVI | 0.246 ± 0.003 | 42.9 ± 0.3 | 54.4 ± 2.0 | 28.7 ± 0.2 | 7.909 ± 0.103 | <1e-10 |

Mean ± SD over the 5 cohort seeds; lower is better except AV sync. No controller produced a pause > 2 s. Composite = 30*deficit + V-paced fraction + 0.004*pulses/min (fixed before any run).

### Table 2. Twin comparison inside the same MPC

| Twin | Params | Composite | First 5 min | Brier (1-step) | Unseen |q| err | Unseen c err (ms) |
|---|---|---|---|---|---|---|
| MPC-physics twin | 9 | 2.562 ± 0.068 | 1.841 ± 0.077 | 0.0479 ± 0.0032 | 0.102 | 26 |
| MPC-MLP twin | 1251 | 2.528 ± 0.073 | 1.751 ± 0.098 | 0.0396 ± 0.0017 | 0.130 | 223 |
| MPC-MLP twin +robust | 1251 | 2.662 ± 0.101 | 1.868 ± 0.114 | 0.0362 ± 0.0011 | – | – |
| MPC-GRU twin | 2283 | 2.567 ± 0.069 | 1.761 ± 0.089 | 0.0423 ± 0.0009 | – | – |
| MPC-PINN v1 | 803 | 2.553 ± 0.065 | 1.769 ± 0.089 | 0.0473 ± 0.0021 | – | – |
| MPC-PINN (ours) w/o ensemble | 803 | 2.553 ± 0.065 | 1.769 ± 0.089 | 0.0473 ± 0.0021 | – | – |
| MPC-PINN no-censoring | 803 | 3.399 ± 0.088 | 2.801 ± 0.097 | 0.2450 ± 0.0189 | 0.099 | 42 |
| MPC-PINN (ours) | 803 | 2.556 ± 0.060 | 1.774 ± 0.082 | 0.0470 ± 0.0021 | 0.098 | 36 |

Unseen-regime test: twins learned from 5 min of slow pacing at rest, evaluated at shorter recovery times never observed (120 patients). Paired tests (mean diff, p, n): Composite: ours vs MLP twin: +0.0286, p=3.5e-05, n=600; Composite: ours vs physics twin: -0.0060, p=0.44, n=600; First 5 min: ours vs physics twin: -0.0664, p=1.9e-06, n=600; Composite: ours vs no-censoring: -0.8430, p=<1e-10, n=600; Unseen |q| error: ours vs MLP: -0.0316, p=6.9e-06, n=120.

### Table 3. Results by disease (flow deficit / % V-paced), 100 patient-days each

| Disease | DDDR+AVsearch | MLP twin | PINN (ours) | Oracle | p ours vs clinical |
|---|---|---|---|---|---|
| SND | 0.054 / 10% | 0.027 / 1% | 0.028 / 1% | 0.017 / 1% | <1e-10 |
| AVB1 | 0.112 / 41% | 0.061 / 84% | 0.063 / 85% | 0.056 / 60% | 2.1e-10 |
| MobitzI | 0.092 / 83% | 0.063 / 85% | 0.064 / 84% | 0.057 / 78% | <1e-10 |
| MobitzII | 0.082 / 73% | 0.042 / 26% | 0.043 / 25% | 0.039 / 25% | <1e-10 |
| CHB | 0.102 / 100% | 0.057 / 100% | 0.061 / 100% | 0.048 / 100% | <1e-10 |
| BTS_AF | 0.091 / 33% | 0.059 / 13% | 0.059 / 13% | 0.051 / 12% | <1e-10 |

In 1st-degree AV block the MPC chooses to pace more because atrial kick at a 150 ms AV delay outweighs the dyssynchrony penalty; this trade-off must be discussed.

### Table 4. Pacemaker-budget (micro) MPC: 15 local candidates, horizon 4, 2 samples, learning every 1000 beats

| Controller | Composite | V-paced % | Pulses/min |
|---|---|---|---|
| Micro MPC-physics | 3.611 ± 0.085 | 53.1 | 104.2 |
| Micro MPC-MLP | 3.433 ± 0.077 | 54.5 | 109.5 |
| Micro MPC-PINN (ours) | 3.420 ± 0.066 | 53.7 | 108.6 |
| MVP (AVD 350 ms) | 3.624 ± 0.165 | 56.8 | 98.7 |
| MPC-PINN (ours) | 2.556 ± 0.060 | 51.3 | 113.1 |

Micro PINN vs: Micro MPC-MLP: -0.013, p=0.68; Micro MPC-physics: -0.191, p=<1e-10; MVP (AVD 350 ms): -0.204, p=0.0003.

### Table 5. Analytical energy budget (order of magnitude)

| Configuration | Rollouts/decision | Mcycles/min | Power at 10 pJ/cycle (uW) | Power at 100 pJ/cycle (uW) |
|---|---|---|---|---|
| Full MPC (paper experiments) | 8512 | 1640.0 | 273.33 | 2733.3 |
| Lite MPC (local search, sparse learning) | 120 | 74.4 | 12.40 | 124.1 |
| Micro MPC (lite + cached tables, nightly-style learning) | 120 | 5.2 | 0.86 | 8.6 |

Pulse energy saved by micro PINN vs DDDR: 23.5 pulses/min = 1.96 uW (5 uJ/pulse). A pacemaker draws about 10 uW in total. Only the micro configuration is compatible with an implant.

### Table 6. Robustness (separate cohorts, seeds 11-13, 180 patient-days per condition): composite score

| Condition | DDDR+AVsearch | Physics twin | MLP twin | PINN (ours) | Ours - MLP | Ours - physics |
|---|---|---|---|---|---|---|
| No sensing errors | 3.444 | 2.480 | 2.469 | 2.465 | -0.004 (p=0.07) | -0.015 (p=0.83) |
| 10% atrial undersensing | 3.483 | 2.679 | 2.635 | 2.652 | +0.017 (p=0.0041) | -0.027 (p=0.41) |
| 30% atrial undersensing | 3.608 | 2.927 | 2.793 | 2.929 | +0.136 (p=0.00025) | +0.002 (p=0.11) |
| AV node worsens at min 12 | 3.730 | 2.827 | 2.785 | 2.738 | -0.047 (p=0.061) | -0.089 (p=<1e-10) |

Real QRS detection misses 0.28% of beats (MIT-BIH), so 10% and 30% undersensing are deliberate stress tests.

### Table 7. Sensing on MIT-BIH Arrhythmia (GQRS vs cardiologist annotations, 150 ms window)

| Records | n | Beats | Se % | PPV % | Worst record missed % | Jitter SD (ms) |
|---|---|---|---|---|---|---|
| non_paced | 44 | 100733 | 99.71 | 99.58 | 1.6 | 5.8 |
| paced | 4 | 8761 | 99.78 | 99.79 | 0.5 | 7.9 |
| all | 48 | 109494 | 99.72 | 99.59 | 1.6 | 6.0 |

### Table 8. Real AV-node prediction in AF, LTAFDB (71 patients; NLL per beat / MAE ms, lower is better)

| Split | Physics | MLP | Hybrid (ours) | Hybrid vs MLP | Hybrid vs physics |
|---|---|---|---|---|---|
| T1 chronological (first half -> second half) | -0.427 / 137 | -0.486 / 129 | -0.501 / 132 | -0.015, p=1, won 15/71 | -0.074, p=6.6e-09, won 58/71 |
| T2 unseen fastest AF | -0.027 / 161 | -0.387 / 135 | -0.052 / 163 | +0.336, p=1, won 20/71 | -0.025, p=0.21, won 43/71 |

Pre-registered (realdata/PREREGISTRATION.md). Hypotheses H1 and H3 (hybrid beats MLP) were NOT supported; H4 (hybrid beats physics, chronological) was supported.

### Table 9. Simulator realism: AF in simulated brady-tachy patients vs real LTAFDB AF

| Source | n | Mean RR p5 / p50 / p95 (s) | RR CV p5 / p50 / p95 |
|---|---|---|---|
| real | 71 | 0.46 / 0.67 / 1.03 | 0.18 / 0.26 / 0.34 |
| sim | 100 | 0.58 / 0.64 / 0.69 | 0.21 / 0.25 / 0.31 |

### Table 10. Statistical robustness of the key comparisons (600 paired patient-days)

| Comparison | Mean diff | Bootstrap 95% CI | Cliff's delta | Seeds favouring ours | Wilcoxon p | Equivalence |
|---|---|---|---|---|---|---|
| Ours vs MVP (AVD 350 ms) (composite) | -1.068 | [-1.137, -1.000] | +0.82 | 5/5 | <1e-10 |  |
| Ours vs MVP (AVD 350 ms) (flow deficit) | -0.036 | [-0.038, -0.034] | +0.97 | 5/5 | <1e-10 |  |
| Ours vs MVP (AVD 350 ms) (% V-paced) | -5.462 | [-7.984, -2.912] | +0.19 | 5/5 | 1.2e-07 |  |
| Ours vs no-censoring ablation | -0.843 | [-0.932, -0.752] | +0.61 | 5/5 | <1e-10 |  |
| Ours vs MLP twin | +0.029 | [+0.012, +0.047] | -0.13 | 0/5 | 3.5e-05 | equivalent within ±0.1 (TOST p=<1e-10) |
| Ours vs physics twin | -0.006 | [-0.022, +0.011] | -0.01 | 4/5 | 0.44 | equivalent within ±0.1 (TOST p=<1e-10) |
| Ours vs physics twin (first 5 min) | -0.066 | [-0.088, -0.045] | +0.14 | 5/5 | 1.9e-06 |  |
| Micro ours vs micro MLP | -0.013 | [-0.032, +0.007] | -0.03 | 4/5 | 0.68 |  |
| Micro ours vs micro physics | -0.191 | [-0.217, -0.165] | +0.61 | 5/5 | <1e-10 |  |
| Ours vs GRU twin | -0.011 | [-0.028, +0.007] | +0.06 | 4/5 | 0.4 | equivalent within ±0.1 (TOST p=<1e-10) |
| Ours (v2 ensemble) vs PINN v1 | +0.003 | [-0.007, +0.016] | +0.04 | 3/5 | 0.34 | equivalent within ±0.1 (TOST p=<1e-10) |

Negative difference / positive Cliff's delta = ours better. Equivalence margin 0.10 was fixed before the confirmatory run (non-inferiority rule S1/S2). Friedman test across the 5 full-MPC twins (MPC-physics twin, MPC-MLP twin, MPC-GRU twin, MPC-PINN v1, MPC-PINN (ours)): chi2=28.1, p=1.2e-05.

### Table 11. AF twin on unseen fastest AF (T2): development on LTAFDB (n=71) vs confirmation on AFDB (n=19); median NLL / MAE ms / 90% interval coverage

| Model | Params | LTAFDB (development) | AFDB (confirmation, never seen) |
|---|---|---|---|
| Ex-Gaussian physics | 5 | -0.212 / 162 / 0.68 | -0.686 / 125 / 0.83 |
| Black-box MLP | 1315 | -0.591 / 135 / 0.80 | -0.648 / 112 / 0.85 |
| Hazard physics | 7 | -0.088 / 166 / 0.68 | -0.676 / 125 / 0.80 |
| Hazard MLP | 1316 | -0.664 / 140 / 0.87 | -0.703 / 115 / 0.88 |
| Hazard hybrid | 802 | +0.093 / 176 / 0.65 | -0.502 / 125 / 0.80 |
| Scale-equivariant physics | 5 | -0.690 / 98 / 0.92 | -0.661 / 98 / 0.90 |
| Scale-equivariant MLP | 1284 | -0.700 / 99 / 0.92 | -0.689 / 98 / 0.89 |
| Scale-equivariant hybrid (ours) | 776 | -0.721 / 98 / 0.92 | -0.689 / 98 / 0.89 |

Designs were chosen on LTAFDB only; AFDB was downloaded after the plan and code hashes were frozen (realdata/PREREGISTRATION_AFDB.md).

### Table 12. Pre-registered confirmatory hypotheses on AFDB (one-sided paired Wilcoxon, Holm across 7)

| ID | Claim | Median diff [95% CI] | Cliff's delta | Patients won | p (Holm) | Result |
|---|---|---|---|---|---|---|
| H1 | T2 nll: hazs_hybrid < exg_mlp | +0.108 [+0.031, +0.158] | -0.47 | 5/19 | 1 | not supported |
| H2 | T2 nll: hazs_hybrid < haz_mlp | +0.114 [+0.063, +0.146] | -0.79 | 2/19 | 1 | not supported |
| H3 | T2 nll: hazs_mlp < exg_mlp | +0.039 [+0.013, +0.134] | -0.47 | 5/19 | 1 | not supported |
| H4 | T2 nll: hazs_physics < exg_mlp | +0.133 [+0.054, +0.176] | -0.47 | 5/19 | 1 | not supported |
| H5 | T2 nll: hazs_hybrid < haz_hybrid | -0.059 [-0.226, +0.088] | +0.26 | 12/19 | 0.42 | not supported |
| H6 | T1 nll: hazs_hybrid < hazs_physics | -0.009 [-0.015, -0.001] | +0.68 | 16/19 | 0.0099 | supported |
| H7 | T2 mae_ms: hazs_hybrid < exg_mlp | -4.722 [-21.828, -2.117] | +0.47 | 14/19 | 0.077 | not supported |

Only H6 (the neural residual improves on pure physics) replicated. Scale equivariance gave the lowest point error and best calibration on AFDB, but not a better likelihood; the black-box MLP had better NLL in 14/19 patients.

### Table 13. Simulator calibration against real-world ventricular pacing (BRADYCARE I+II, Arnold et al. 2023)

| Sinus node disease, median % V-paced | Real world (n=1,177) | Calibration cohort | Final v2 cohort (unseen) |
|---|---|---|---|
| Standard fixed AV delay | 44 | 36.8 | 15.8 |
| AV hysteresis / MVP-style | 3 | 0.0 | 6.9 |
| Twin-MPC (ours) | - | - | 0.1 |

Calibrated parameters: healthy AV-node ERP 200-280 ms, cycle-length dependence 0.5. AV-block targets were not fitted (case mix differs: our AV-block scenarios include 25% complete heart block).

### Table 14. Tail risk: worst-case patients (lower is better)

| Pacemaker | Mean composite | CVaR10 (mean of worst 10% patient-days) | 99th-percentile flow deficit |
|---|---|---|---|
| Oracle MPC | 2.203 | 5.090 | 0.167 |
| MPC-MLP twin | 2.528 | 5.680 | 0.172 |
| MPC-PINN v1 | 2.553 | 5.727 | 0.177 |
| MPC-PINN (ours) w/o ensemble | 2.553 | 5.727 | 0.177 |
| MPC-PINN (ours) | 2.556 | 5.718 | 0.177 |
| MPC-physics twin | 2.562 | 5.750 | 0.184 |
| MPC-GRU twin | 2.567 | 5.710 | 0.176 |
| MPC-MLP twin +robust | 2.662 | 5.861 | 0.177 |
| MPC-PINN no-censoring | 3.399 | 7.885 | 0.250 |
| Micro MPC-PINN (ours) | 3.420 | 7.255 | 0.232 |
| Micro MPC-MLP | 3.433 | 7.213 | 0.228 |
| Micro MPC-physics | 3.611 | 7.732 | 0.245 |
| MVP (AVD 350 ms) | 3.624 | 6.846 | 0.227 |
| MVP (AVD 400 ms) | 3.679 | 6.925 | 0.229 |
| DDDR+AVsearch | 3.749 | 6.956 | 0.217 |
| MPC-population | 3.984 | 8.259 | 0.261 |
| PID | 4.128 | 7.489 | 0.223 |
| DDDR | 4.338 | 7.596 | 0.226 |
| DDD (AVD 180 ms) | 4.865 | 9.633 | 0.331 |
| DDD | 5.369 | 10.930 | 0.357 |
| VVI | 7.909 | 13.355 | 0.441 |
