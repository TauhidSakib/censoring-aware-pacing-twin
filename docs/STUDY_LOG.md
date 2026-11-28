# PINN digital twin for closed-loop adaptive pacing (rebuilt from scratch, Nov 2026)

## Layout
| File | What it is |
|---|---|
| `pacing/sim.py` | Beat-level virtual patient + pacemaker plant, 6 diseases, reduced-order hemodynamics |
| `pacing/twin.py` | Twins: physics, MLP black box, hybrid PINN; censored likelihood; physics loss; sinus twin |
| `pacing/controllers.py` | VVI, DDD, DDDR, DDDR+AV search (MVP-like), PID, enumerative MPC (133 candidates) |
| `pacing/extrap.py` | Unseen-regime test (learn at slow rest pacing, predict fast pacing) |
| `run_experiment.py` | Parallel runner, live status, pre-declared go/no-go rule |
| `monitor/` | Live dashboard (`python monitor/serve.py`, then http://127.0.0.1:8765/monitor/) |
| `~/SwiftBarPlugins/pacing.3s.py` | Menu-bar overlay |

## Key design choices (for the Methods section)
- **Wrong-physics patients**: half of each cohort uses a dual-pathway AV node with beat-to-beat
  memory and rate-dependent ERP fatigue, which is **not** in the twin's physics. This answers the
  "inverse crime" objection.
- **Censored likelihood**: a V-paced beat only says "no conduction before window W";
  likelihood `(1-q) + q*S(W)`. The ablation `MPC-PINN no-censoring` drops paced beats.
- **Physics loss**: monotone restitution (dc/dR <= 0), monotone conduction probability,
  absolute refractoriness, small residual. Weak population prior on the 8 physiological parameters (MAP).
- **Same patient day for every controller**: identical demand, activity-sensor noise and AF schedule.
- **Strongest clinical baseline**: DDDR with periodic AV search / hysteresis (MVP-like).
- **Composite score** = 30*deficit + %Vpaced/100 + 0.004*pulses/min (equal to the MPC objective; fixed before any run).

## Study history (honest log)
1. `runs/pilot` (seed-0 cohort, 36 patient-days): twin-MPC >> clinical; censoring essential;
   PINN extrapolation broke (ERP parameter drift).
2. Fix: MAP prior on physics parameters + stronger residual penalty. `runs/pilot_v2`: PINN best in the
   unseen-regime test (|q| error 0.049 vs MLP 0.118), but not better than the MLP twin in closed loop.
3. `runs/tune` (separate tuning cohort, base 5000): PINN settings barely matter (score 2.87-2.89);
   picked res_w=1.0, prior_n=30 by lowest tuning score. Physics-only twin worse in the first 5 min.
4. Success rule written down (see `verdict()` in run_experiment.py), then the confirmatory run
   `runs/full_5seed` on fresh cohorts (seeds 1-5, 20 patients/disease).

## Recommended paper framing
Censoring-aware online digital twin + MPC for pacing. The hybrid PINN is the recommended twin:
it is non-inferior in closed loop and is the only twin that is both data-efficient early and safe in unseen
regimes, with clinically interpretable parameters (ERP, AV conduction).

## Not yet done
Real-data parts (MIT-BIH sensing, LTAFDB AF fit, PhysioLite), GRU baseline, ensemble uncertainty + safety
fallback, atrial undersensing robustness (10% / 30%), on-chip energy estimate.

## Extra experiments (fresh cohorts, seeds 11-13, 180 patient-days each) — `run_extra_experiments.sh`
| Condition | Ours vs MLP twin | Ours vs physics twin | Ours vs DDDR+AVsearch |
|---|---|---|---|
| E0 baseline | +0.004 (ns) | -0.003 (ns) | -1.25 (p<1e-29) |
| E1 10% atrial undersensing | +0.040 (p=0.006, MLP better) | -0.020 (ns) | -1.11 |
| E1 30% atrial undersensing | +0.127 (p<1e-6, MLP better) | +0.001 (ns) | -1.01 |
| E2 AV node worsens at min 12 | +0.012 (p=0.04) | **-0.055 (p<1e-5)** | -1.02 |
| E3 micro MPC (energy-feasible) | **-0.033 (p=0.007)** | **-0.222 (p<1e-17)** | -0.30 (p=0.01) |
Censoring ablation is worse by ~1.0 composite in every condition.
Energy (`energy_budget.py`): full MPC ~270-2700 uW, lite ~12-124 uW, micro ~0.9-8.6 uW, vs ~1.3 uW of
pulse energy saved -> only the micro configuration is plausible on a pacemaker; do not claim battery savings for full MPC.

## FINAL run `runs/final_5seed` (seeds 14-18, 600 patient-days x 15 pacemakers, 9,120 jobs, 0 errors) — GO
Full MPC: PINN 2.657 = MLP 2.657 (tie) < physics 2.663 < PINN v1 2.670; clinical DDDR+AVsearch 3.901.
Micro (pacemaker-budget) MPC: PINN 3.545 < MLP 3.578 (p=0.03) < physics 3.738 (p<1e-10); beats clinical (p<1e-10).
Censoring ablation +1.04 worse (p<1e-90). Unseen-regime |q| error PINN 0.066 vs MLP 0.101, conduction time 43 vs 181 ms.

## Real data (`realdata/`, plan fixed beforehand in PREREGISTRATION.md)
* R1 MIT-BIH (48 records, 109,494 beats): GQRS Se 99.72%, PPV 99.59%, missed 0.28% (worst record 1.6%), jitter SD 6 ms.
* R2 LTAFDB (71 of 84 patients usable): hybrid beats physics on chronological prediction (58/71 patients, p=7e-9),
  but the MLP beats the hybrid (T1 won 15/71; T2 unseen fast AF: MLP NLL -0.39 vs hybrid -0.05). H1, H3 NOT supported;
  the simple AF renewal physics is too crude for real AF. Report honestly.
* R3 simulator realism: simulated AF median mean-RR 0.67 s, CV 0.24 = real medians (0.67 s, 0.26); 99% of simulated
  patients inside the real range, but the simulated spread is narrower (0.61-0.72 s vs real 0.46-1.03 s).

## AF twin v3 (realdata/af2.py): development on LTAFDB, pre-registered confirmation on MIT-BIH AFDB
* Dev 1 (runs/af2_ltafdb_dev1): hazard (Cohen-type renewal) physics alone did NOT fix unseen fast AF.
* Dev 2 (runs/af2_ltafdb): scale-equivariant physics (refractoriness and recovery scale with recent cycle length) +
  dimensionless inputs fixed it on LTAFDB: unseen fast AF MAE 98 ms vs 135 ms (black-box MLP), coverage 0.92 vs 0.80;
  even the 5-parameter physics beat the 1,315-parameter MLP.
* Confirmation (runs/af2_afdb, 19 usable patients, plan + code hashes frozen BEFORE download):
  only H6 replicated (hybrid > pure physics, 16/19, p_holm=0.01). Scale-equivariant models again had the lowest point
  error (98 vs 112 ms, 14/19 patients, p_holm=0.077) and best calibration (0.89-0.90 vs 0.85), but NOT a better
  likelihood (black-box MLP better NLL in 14/19). Report as a partial replication.
* Extended statistics for the pacing study: paper_assets Table 10 (bootstrap CIs, Cliff's delta, seed agreement,
  TOST equivalence, Friedman).

## PIPELINE v2 (current; see PREREGISTRATION_V2.md and paper_assets/RESULTS_FOR_DRAFT.md)
* Simulator v2 calibrated to BRADYCARE real-world %VP (calibrate_sim.py -> runs/sim_calibration.json); v1 kept for old runs.
* New baselines: MVP-style (primary clinical comparator, chosen on tuning), DDD 180 ms, GRU twin, MLP+robust twin.
* New method options: ensemble twin, robust likelihood, risk-averse MPC (tuned in runs/v2tune_*; ensemble selected).
* Final: runs/final_v2 (seeds 19-23, 12,720 runs, 0 errors, GO). Robustness: runs/rob_v2_* (seeds 24-26).
* Re-run everything: ./run_tune_v2.sh then ./run_final_v2.sh (both resumable); assets: ASSETS=v2 python make_paper_assets.py

## TRY 4 (PREREGISTRATION_TRY4.md; runs/tune4_*, runs/confirm4, runs/try4_result.json)
Selected on tuning: PINN+MLP model averaging (hybrid PINN + MLP twin, predictions averaged).
Confirmation on fresh seeds 27-31 (600 patient-days, 0 errors): RANK 1 of all real controllers (2.638).
vs MLP twin -0.034 (95% CI -0.049 to -0.019, p=9e-12, 5/5 seeds); vs PINN v1 -0.027 (p_holm 1e-13, 5/5 seeds);
vs GRU 5/5 seeds; best Brier (0.0377). Wider-residual variants (wide-A, wide-B) did NOT beat MLP (ns) - reported.

## PaceBench (pacebench/README.md) + closed loop on the real-anchored cohort (runs/realanchored)
Part 3: 109 real AF patients (92 usable), 5.59 M AF RR. Part 5: AV node fitted to each real patient (r=0.999 mean RR,
0.93 SD), 276 patient-days. Pre-registered (pacebench/PREREGISTRATION_PART5.md) results, ours = PINN+MLP average:
vs MVP -1.075 (p_holm 9e-47) SUPPORTED; deficit -0.028 SUPPORTED; vs no-censoring -0.245 SUPPORTED;
vs MLP -0.027 (p 8e-16) and vs GRU -0.038 (p 9e-16) SUPPORTED; vs physics +0.016 NOT supported (physics twin best here:
the cohort's AV nodes were fitted with the same physics family, so the physics twin is correctly specified);
vs PINN v1 n.s. Ranking: physics 2.402, ours 2.418, PINN v1 2.428, MLP 2.445, GRU 2.456, MVP 3.493.

## Cortex-M4 emulation + final documents (2026-11-27)
embedded/ (C port, QEMU MPS2-AN386): 120/120 decisions identical, 42k instructions/decision, 5.3 KB, 0.7-10.8 µW with
learning at follow-up. Compendium (43 p) includes the hardware section. Full context: SESSION_HANDOFF.md.
