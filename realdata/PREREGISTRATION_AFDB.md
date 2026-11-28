# Confirmatory plan: AF twin v3 on the MIT-BIH Atrial Fibrillation Database (AFDB)

Written 2026-11-26 01:03 UTC, **before AFDB was downloaded**. AFDB has never been used in development.
Development (exploratory) used only LTAFDB: runs/af2_ltafdb_dev1 (hazard physics, failed on unseen fast AF) and
runs/af2_ltafdb (scale-equivariant variants, which fixed it). The model designs were chosen on LTAFDB only.

## Frozen code (SHA-256)
```
6fa683e1a0f399fb2c1af0424826c637bae4a8af66b356d19e629aa9936d2fb3  af2.py
bf3486fb7cf86df50e44b3cd2d1adfd20c6e537c073f7313c15bf329c45f8b74  af2_run.py
3e0b0a82e983fe756cdd89751fdf38bda9555f0aba45485f3a92a1d642a023e4  confirm_afdb.py
```
Any change to these files after this point invalidates the confirmation.

## Data
AFDB: rhythm labels from .atr; beats from .qrsc (manually corrected) when present, otherwise .qrs (automatic).
All beats inside "(AFIB" episodes are treated as AV-conducted (AFDB has no beat-type labels). Same feature, filter
(RR 0.25-2.5 s, 8-beat history) and minimum (>= 2000 usable AF beats) rules as LTAFDB.

## Models and protocol
Unchanged from realdata/af2.py: 9 models (ex-Gaussian / hazard / scale-equivariant hazard x physics / MLP / hybrid),
same training (Adam 0.01, <= 600 steps, early stopping on a chronological validation part of TRAINING data only),
same splits (T1 chronological 50/50, T2 train on slower-than-median AF, test on fastest 20%).

## Confirmatory hypotheses (one-sided paired Wilcoxon over patients, Holm across all 7)
| ID | Task | Metric | Claim |
|---|---|---|---|
| H1 | T2 | NLL | scale-equivariant hybrid < original black-box MLP (exg_mlp) |
| H2 | T2 | NLL | scale-equivariant hybrid < hazard-family MLP (same output family, no physics) |
| H3 | T2 | NLL | scale-equivariant MLP (physics-structured outputs + dimensionless inputs) < exg_mlp |
| H4 | T2 | NLL | 5-parameter scale-equivariant physics < exg_mlp |
| H5 | T2 | NLL | scale-equivariant hybrid < non-scaled hazard hybrid (scale equivariance is what helps) |
| H6 | T1 | NLL | scale-equivariant hybrid < scale-equivariant physics (the neural residual adds value) |
| H7 | T2 | MAE | scale-equivariant hybrid < exg_mlp |
Descriptive only (no hypothesis): hybrid vs scale-equivariant MLP (T1, T2); hybrid vs exg_mlp on T1; 90% coverage.
Effect sizes: median paired difference with bootstrap 95% CI, Cliff's delta, patients won.
All results will be reported whether or not they support the hypotheses.
