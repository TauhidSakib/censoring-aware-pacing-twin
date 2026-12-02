# Clinical-impact analyses: declared plan (written 2026-12-02)

Post-hoc analyses of EXISTING confirmatory runs (final_v2 seeds 19-23, confirm4 seeds 27-31, realanchored Part 5).
No retraining, no tuning, no new controllers. Beat-level data come from an exact replay with the frozen code
(replay reproduces the stored composite score exactly; check in `out/replay_check.txt`).

Honesty note: the plan was written AFTER the per-disease mean V-pacing and pulse rates of the stored runs were seen
(they are in the manuscript already). The literature effect sizes and thresholds below were fixed before computing any
projection or safety number, and every result is reported whichever way it goes.

## 1. Projected heart-failure / AF risk (model-based, hypothesis-generating)
Input: per-patient-day V-pacing % (VP), taken as a stand-in for chronic cumulative %VP (strong assumption).
Effect sizes (all verified against the published abstracts via Europe PMC on 2026-12-02):
| ID | Source | Effect used |
|---|---|---|
| S-HF | Sweeney 2003, Circulation 107:2932 (MOST, SND, QRS<120, DDDR) | HF hospitalisation HR 2.99 (1.15-7.75) for Cum%VP > 40% |
| S-AF | same | AF HR 1.36 (1.09-1.69) per +25% Cum%VP, linear 0-85% (VP capped at 85) |
| B-HF / B-AF | Arnold 2023, Europace 25:euad065 (BRADYCARE I+II, n=2592) | 1-y HFH 3.1% vs 1.3%, persistent AF 7.7% vs 5.3% at median VP 75% vs 7% (linear interpolation, absolute risk) |
| M-AF / M-CVH | Mei 2024, Europace 26:euae212 (meta-analysis, 7229 pts) | persistent AF OR 0.74 (0.57-0.97), CV hospitalisation OR 0.77 (0.61-0.97) for VP 45.1% -> 8.0% (log-linear per % VP) |
Populations: PRIMARY = SND + brady-tachy (SND indications; matches MOST). SECONDARY = all indications, reported per disease
(AVB1 is expected to go the other way because our controller deliberately paces more there; complete heart block = 100% VP in both).
Comparisons: ours (MPC-PINN, final_v2) vs MVP 350 ms; final model (PINN+MLP average, confirm4) vs MVP; real-anchored (Part 5).
Uncertainty: 2,000 bootstrap draws resampling patient-days AND drawing the literature effect from its CI (log-normal).

## 2. Battery longevity (model-based)
Battery current = housekeeping + pacing pulses + algorithm. Base case: 2.5 V, 0.4 ms, 500 Ohm (2 uC per pulse), output
efficiency 0.7, housekeeping 7 uA, 1.0 Ah usable, 2.8 V cell. Algorithm: MVP = 0 extra; micro MPC = measured 7.8-8.4 uW
(EFM32PG1 board, supply side) -> battery side via 85% converter; optimised forecast 1.2-2.3 uW. Full MPC is not implantable
(shown as "pulses only" upper bound). Sensitivity: amplitude 1.5-3.5 V, impedance 400-1000 Ohm, housekeeping 5-10 uA, capacity 0.8-1.2 Ah.

## 3. Guideline-oriented safety check (beat level)
Safety endpoints, fixed in advance: pauses RR>2 s and >3 s; max RR; min 10-s ventricular rate; % beats < 40 bpm;
max paced rate <= upper rate 130; max ventricular rate in AF (mode switch); % time programmed AV delay > 300 ms;
% conducted beats with AV interval > 300 ms (long PR / AV dyssynchrony); % AV-synchronous beats; % 10-s windows with
cardiac output < 80% of need; exercise heart rate and output; setting changes per minute.
Checklist rows are mapped to ESC 2021 pacing guideline topics. Only "SND: minimise unnecessary V pacing = Class I, A" was verified
from an accessible source (Dan 2021, Eur Cardiol Rev 16:e55); other classes/levels must be checked in the full guideline text.

## 4. Blinded clinician review kit
24 patient-days (4 per indication, seed 19, idx 0,1,10,11), two 30-s marker-channel strips each (rest and peak activity) for
ours vs MVP, randomly labelled A/B (key stored separately). Rating form: safety acceptable (Y/N), appropriateness (1-5), preference (A/B/none).
Analysis: sign test on preference, Wilcoxon on appropriateness, kappa between raters.
