### A1. Average rank over 600 patient-days (Friedman + Nemenyi)

| Controller | Average rank | Gap to ours | Significantly different from ours? |
|---|---|---|---|
| Hybrid ensemble (ours) | 3.84 | +0.00 | - |
| Wide-A ensemble | 4.11 | +0.27 | no |
| MLP twin | 4.64 | +0.80 | yes |
| Physics twin | 4.73 | +0.89 | yes |
| PINN wide-A | 4.77 | +0.93 | yes |
| PINN v1 | 4.83 | +0.99 | yes |
| GRU twin | 4.84 | +1.01 | yes |
| PINN wide-B | 5.07 | +1.23 | yes |
| MVP (clinical) | 8.18 | +4.34 | yes |

Friedman chi2=1005.4, p=<1e-10; Nemenyi critical difference CD=0.49 (alpha 0.05, k=9).

### A2. Bayesian signed-rank test with ROPE ±0.05 composite (posterior probabilities for ours)

| Comparator | Mean diff | P(ours better) | P(practically equivalent) | P(ours worse) |
|---|---|---|---|---|
| Wide-A ensemble | -0.011 | 0.000 | 1.000 | 0.000 |
| MLP twin | -0.034 | 0.000 | 1.000 | 0.000 |
| Physics twin | -0.041 | 0.004 | 0.996 | 0.000 |
| PINN wide-A | -0.024 | 0.000 | 1.000 | 0.000 |
| PINN v1 | -0.027 | 0.000 | 1.000 | 0.000 |
| GRU twin | -0.055 | 0.000 | 1.000 | 0.000 |
| PINN wide-B | -0.030 | 0.000 | 1.000 | 0.000 |
| MVP (clinical) | -1.088 | 1.000 | 0.000 | 0.000 |

Benavoli et al. 2017. ROPE = region of practical equivalence (about 2% of the composite).

### A3. Linear mixed-effects model: composite ~ controller + (1 | patient-day); reference = MLP twin

| Controller | Effect vs MLP twin | 95% CI | p |
|---|---|---|---|
| Hybrid ensemble (ours) | -0.0338 | [-0.0694, +0.0019] | 0.063 |
| Wide-A ensemble | -0.0225 | [-0.0581, +0.0132] | 0.22 |
| PINN wide-A | -0.0096 | [-0.0453, +0.0260] | 0.6 |
| PINN v1 | -0.0066 | [-0.0423, +0.0290] | 0.72 |
| PINN wide-B | -0.0040 | [-0.0396, +0.0317] | 0.83 |
| Physics twin | +0.0071 | [-0.0285, +0.0427] | 0.7 |
| GRU twin | +0.0214 | [-0.0142, +0.0571] | 0.24 |
| MVP (clinical) | +1.0538 | [+1.0182, +1.0894] | <1e-10 |

Random intercept per patient-day (ICC = 0.96: most variance is between patients, which the paired design removes).

### A4. Subgroup effects (ours minus comparator, composite; negative = ours better)

| Subgroup | n | vs MLP twin [95% CI] | Patient-days ours better vs MLP | vs MVP (clinical) |
|---|---|---|---|---|
| SND | 100 | -0.017 [-0.023, -0.011] | 67% | -0.903 |
| AVB1 | 100 | -0.080 [-0.128, -0.038] | 54% | -0.684 |
| MobitzI | 100 | +0.002 [-0.021, +0.022] | 50% | -0.723 |
| MobitzII | 100 | -0.089 [-0.153, -0.029] | 58% | -1.861 |
| CHB | 100 | -0.001 [-0.006, +0.006] | 57% | -1.029 |
| BTS_AF | 100 | -0.017 [-0.046, +0.022] | 77% | -1.325 |
| matched physics | 300 | -0.039 [-0.062, -0.019] | 63% | -1.112 |
| wrong physics | 300 | -0.029 [-0.049, -0.008] | 58% | -1.063 |

Heterogeneity of the effect vs MLP across diseases: Kruskal-Wallis p=7e-05.

### A5. Sensitivity of the ranking to the composite weights (100 weightings)

| Statistic | Value |
|---|---|
| Weightings tested (deficit 10-80, V-pacing 0.25-4, pulses 0-0.008) | 100 |
| Ours ranked 1st (of 9 real controllers) | 85% |
| Ours ranked in the top 3 | 95% |
| Ours better than MLP twin | 100% |
| Ours better than the clinical MVP algorithm | 100% |
| Median rank of ours | 1 |

### A8. Component ablation ladder (composite, lower is better)

| Configuration | Composite | Step change |
|---|---|---|
| Clinical MVP algorithm (no twin) | 3.725 | - |
| + twin learned WITHOUT censoring (final_v2 cohort) | 3.399 | different cohort (seeds 19-23) |
| + censoring-aware physics twin | 2.679 | -1.047 vs MVP |
| + neural residual (hybrid PINN v1) | 2.665 | -0.014 |
| + averaging with an MLP twin (ours) | 2.638 | -0.027 |
| Oracle (true patient model) | 2.288 | upper bound |

### A6-A7. Rank stability and statistical power

| Statistic | Value |
|---|---|
| Kendall's W, agreement of the ranking across the 5 seeds | 0.71 |
| Kendall's W, agreement across the 6 diseases | 0.48 |
| Rank of ours in each seed | 1, 1, 2, 1, 1 |
| SD of paired difference ours - MLP | 0.184 |
| Minimum detectable effect (80% power, alpha 0.05, n=600) | 0.022 |
| Observed effect ours - MLP | -0.034 |

Kendall's W: 0 = no agreement, 1 = identical rankings.
