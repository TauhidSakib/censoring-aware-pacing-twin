# PaceBench: a harmonised multi-source benchmark for pacing digital twins (data card, draft v0.1)

Location: `~/PINN_DigitalTwin_Pacing/pacebench/`

## Principles
1. **Every record is one real person from one source dataset.** Records from different people are never merged into a
   "combined patient". Source dataset and record id are kept for every item.
2. **Synthetic data is labelled synthetic.** Part 5 contains simulated patients whose AV node is *fitted to* a real
   patient; the provenance field says exactly which parameters are real-anchored.
3. **Licenses are respected**: only redistributable sources are included; attribution is listed below.
4. **Development vs confirmation splits are fixed** (LTAFDB = development, AFDB = held-out confirmation).

## Parts
| Part | Content | Sources | Size | Status |
|---|---|---|---|---|
| 1 | Paced-ECG detection (paced vs not paced) + beat-level paced labels | PTB-XL (294 cardiologist-labelled paced + 587 controls), MIMIC-IV-ECG (770 paced + 772 controls, one ECG per patient), MIT-BIH (7,028 paced beats in 4 records) | 2,423 real 12-lead ECGs from 2,361 patients | **done**: baseline AUROC 0.947 (PTB-XL 0.989, MIMIC 0.895) |
| 2 | Pacing-mode labels (atrial / ventricular / dual / demand; weak, from machine reports) | MIMIC-IV-ECG (full table: 30,458 paced ECGs from 6,299 patients indexed) | 770 labelled paced ECGs | **done**: baseline balanced accuracy 0.41 (4 classes; open challenge) |
| 3 | Real AV-node behaviour in AF: beat times, AF flags, tasks T1/T2, leaderboard | LTAFDB (84), MIT-BIH AFDB (25) | 109 patients, 92 usable, 5.59 M AF RR intervals, 24 MB | **done** |
| 4 | Real-world clinical reference values (%VP, outcomes) | BRADYCARE, MOST, meta-analysis, LEADER (published aggregates; cited) | 12 values, 5 publications | **done** |
| 5 | Real-anchored virtual cohort for closed-loop tests | AV-node fits to the 92 usable Part-3 patients + simulator v2 | 276 patient-days | **done** (fit r = 0.999 mean RR, 0.93 SD) |

## Part 3 files (`part3_af_avnode/`)
`records/<source>_<record>.npz` (t: beat times in s, in_af, conducted), `patients.csv`, `tasks.json`, `leaderboard.csv`.
Usable AF interval: both beats inside an `(AFIB` episode, AV-conducted, 0.25 < RR < 2.5 s; a patient is usable with
>= 2,008 such intervals. AFDB beats come from `.qrsc` (manually corrected) where present, otherwise `.qrs`
(automatic): this is recorded per patient.

## Part 5 files (`part5_virtual_cohort/`)
`fits.csv` / `fits.jsonl` (fitted ERP, atrial AF interval, concealed-conduction factor per real patient, with real vs
simulated RR statistics and KS distance), `fit_quality.json`, `cohort.json` (3 simulated days per real patient,
`provenance` field), `fig_fit.png`. Fitting: Nelder-Mead on the squared error of the 10/25/50/75/90th RR percentiles,
started from a 45-point grid; quality checked on a fresh random seed.

## Licenses and attribution
* LTAFDB: Petrutiu S, Sahakian AV, Swiryn S. Abrupt changes in fibrillatory wave characteristics at the termination of
  paroxysmal atrial fibrillation in humans. Europace 2007. Open Data Commons Attribution License v1.0.
* MIT-BIH AFDB: Moody GB, Mark RG. A new method for detecting atrial fibrillation using R-R intervals. Comput Cardiol
  1983. Open Data Commons Attribution License v1.0.
* PhysioNet: Goldberger AL et al. PhysioBank, PhysioToolkit, and PhysioNet. Circulation 2000.
* MIMIC-IV-ECG (Parts 1-2): Gow B et al. MIMIC-IV-ECG. PhysioNet. Open Data Commons Open Database License (ODbL): the
  combined database must be released under ODbL with attribution.

## Known limitations
AFDB rhythm is annotated but most beats are automatic detections; MIMIC labels are machine-report text (weak);
Part 5 anchors only the AV node; hemodynamics, sinus node and pacing response remain simulated.

## Part 1-2 files (`part12_paced_ecg/`)
`index.csv` (source, record path, patient, paced, mode, label quality, patient-level split), `features.npy`
(handcrafted pacing features), `summary.json` (counts, baselines). Waveforms: `data/paced_ecg_waveforms/` (fetched from
PhysioNet; PTB-XL via the AWS open-data mirror). Splits are by patient (70/15/15), so no patient is in two splits.
