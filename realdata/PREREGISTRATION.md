# Real-data cross-check: pre-declared plan (written 2026-11-26, before any real-data model was run)

## R1 Sensing on MIT-BIH Arrhythmia (48 records)
GQRS detector (wfdb) on channel 0, compared with the cardiologist beat annotations, 150 ms window.
Report sensitivity, positive predictive value and timing jitter, separately for the 4 paced records (102, 104, 107, 217).
Purpose: show that the undersensing levels in the robustness study (10% / 30% of beats missed) bracket or exceed real detector errors.

## R2 Real AV-node prediction in atrial fibrillation (LTAFDB, 84 patients)
In AF the ventricular RR intervals are produced by the AV node filtering chaotic atrial input, so the
RR series is a real, non-paced observation of AV-node behaviour.
Task: predict the distribution of the next RR interval from device-available history
`[RR(n-1), RR(n-2), mean of last 8, SD of last 8]`. Output: an ex-Gaussian (shift mu, spread sigma, wait tau).

Models, all patient-specific, all trained identically (Adam lr 0.01, max 600 steps, early stopping on a
chronologically held-out validation part of the TRAINING data only):
* **Physics**: AV-node renewal model. Shift = refractory + conduction with restitution
  mu = m0 + softplus(m1)*RR(n-1); constant spread; wait tau modulated by recent rate (5 parameters).
* **MLP (black box)**: 4 -> 32 -> 32 -> 3, no constraints.
* **Hybrid (ours)**: physics + residual MLP (4 -> 24 -> 24 -> 3); physics loss = monotone restitution
  (mean RR non-decreasing in RR(n-1)) on collocation points that cover unseen regimes; data-aware residual
  penalty (res_w = 3, near = 0.02, the SAME values chosen on the simulated tuning cohort; not re-tuned here).

Splits:
* **T1 chronological**: first 50% of a patient's AF beats -> train, last 50% -> test.
* **T2 unseen regime**: train on beats whose recent mean RR is >= the patient's median (slower AF);
  test on beats with recent mean RR <= the patient's 20th percentile (the fastest AF, never seen in training).

Metric: mean test negative log-likelihood per beat (primary) and MAE of the predicted mean RR (ms).
Statistics: paired Wilcoxon over patients, Holm correction within each task.

Hypotheses:
* H1 (T2): Hybrid has lower NLL than MLP.
* H2 (T2): Hybrid has lower NLL than Physics.
* H3 (T1): Hybrid has lower NLL than MLP.
* H4 (T1): Hybrid has lower NLL than Physics.
All results are reported whether or not they support the hypotheses.

## R3 Simulator realism
Compare mean RR and RR coefficient of variation during AF in the simulated brady-tachy patients against the 84 real LTAFDB patients.
