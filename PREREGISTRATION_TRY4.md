# Try 4: attempt to make the hybrid rank 1 (written 2026-11-26 13:56 UTC, before any try-4 run)
Variants: (A) wider residual 32 units, weaker in-data penalty 0.005, larger caps (0.25 s, 5 logit);
(B) 48 units, 0.002, (0.30 s, 6); (C) PINN v1 + MLP model averaging; (D) wide-A + MLP averaging.
Tuning: calibrated simulator v2, tuning cohort base 5000, n=6/disease, normal and 10% undersensing.
Selection: lowest mean composite over both tuning conditions (automatic, analyze_try4.py).
Confirmation: fresh seeds 27-31 (never used), 20 patients/disease, ALL variants + MLP, GRU, physics, PINN v1, MVP, oracle.
Primary: selected variant better than MLP twin, one-sided paired Wilcoxon p<0.05. Secondary: every variant vs MLP and vs
PINN v1 (Holm). Every outcome is reported, including failures.
Frozen code (SHA-256):
```
7fb02568d094d2d368c91d8556739808ce8c17e6ff8f4757335d2997c640e288  pacing/twin.py
c9f0fdda1ff9e7ad4f1650d5d8f66e245f774e3c3aac08486bf42b7bf462b26c  pacing/controllers.py
1c47ba63401dd98a81cbe5f0a4d4e765d8b8922ca0f8df167ba15d4b737083ec  analyze_try4.py
```
