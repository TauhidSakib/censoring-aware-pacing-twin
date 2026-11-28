# Censoring-aware digital twins for closed-loop cardiac pacing

A pacemaker that **learns a small model of each patient's heart from the beats it senses**, tests candidate settings
on that model, and only then paces. This repository contains the full simulation study, the real-data benchmark
(PaceBench) and an embedded C implementation measured on an Arm Cortex-M4F board.

<p align="center"><img src="docs/animations/closed_loop.gif" width="760" alt="Closed-loop pacing with a patient-specific digital twin"></p>

> Research code only. This is not a medical device and has not been tested in patients.

---

## The idea in 30 seconds

Pacemakers use fixed rules (for example 60 bpm and a fixed AV delay) that are the same for every patient. Pacing the
ventricle when the heart could conduct on its own desynchronises it, and a high share of ventricular pacing is linked
to heart failure.

This project gives the device a **digital twin of the patient's AV node**, learned online from the events the device
already senses. Every four beats a **model predictive controller (MPC)** asks the twin *"if I choose this rate and AV
delay, what happens over the next beats?"* for 133 candidate settings, and applies the best one.

### The key trick: learning from beats the device hides

When the pacemaker paces the ventricle before the heart's own impulse arrives, the true conduction time of that beat
is **never observed**. A naive learner throws those beats away and concludes that conduction is always fast. The twin
treats them as **censored observations** (as in survival analysis), and this turned out to be the decisive ingredient.

<p align="center"><img src="docs/animations/censoring.gif" width="800" alt="Censored likelihood vs naive learning"></p>

### One patient, one day, three pacemakers

<p align="center"><img src="docs/animations/example_day.gif" width="760" alt="Example day: heart rate and blood flow under three pacemakers"></p>

The twin-based controller keeps blood flow closer to the body's need while letting the heart conduct on its own.

---

## Results at a glance

Evaluated on **600 virtual patient-days that were never used during development** (6 indications, half of the
patients with deliberately misspecified AV-node physics), with pre-registered success rules.

| Comparison | Result |
|---|---|
| Twin-MPC vs a realistic MVP-style clinical algorithm | composite score 3.62 → **2.56**; blood-flow deficit **−40%**; ventricular pacing 56.8% → 51.3%; no pauses; all 5 seeds |
| Effect of the censored likelihood | removing it costs **+0.84** composite and gives a 5× worse beat-by-beat prediction |
| Best digital twin (hybrid PINN + MLP ensemble) | rank 1 in a second pre-registered comparison (−0.034 vs MLP twin, p = 9×10⁻¹², 5/5 seeds); the margin over other twins is small |
| Pacemaker-sized controller on a real Cortex-M4F (EFM32PG1, 13 MHz, 1.8 V) | 64,317 cycles per decision (4.95 ms); **7.8–8.4 µW**, within a pacemaker's ~10 µW budget |

<p align="center">
<img src="docs/figures/fig8_forest.png" width="520" alt="Paired differences with bootstrap CI">
<img src="docs/figures/figA1_cd_diagram.png" width="520" alt="Critical-difference diagram">
</p>

Statistics include paired Wilcoxon tests with Holm correction, bootstrap CIs, effect sizes, equivalence tests,
Friedman/Nemenyi critical differences, a Bayesian signed-rank test, mixed-effects models, tail risk (CVaR) and a
100-weighting sensitivity analysis. Negative and null results are reported in `docs/STUDY_LOG.md`.

---

## What is in the repository

| Path | Content |
|---|---|
| `pacing/sim.py` | Beat-level virtual-patient simulator: sinus node disease, 1st-degree AV block, Mobitz I and II, complete block, brady-tachy with AF; reduced-order hemodynamics; calibrated to real-world pacing data |
| `pacing/twin.py` | Digital twins: physics, MLP, GRU and hybrid PINN, with the censored likelihood, physics loss and ensembles |
| `pacing/controllers.py` | Clinical baselines (VVI, DDD, DDDR, AV search, MVP-style, PID) and the MPC (full and pacemaker-sized "micro") |
| `run_experiment.py` | Parallel, resumable experiment runner with live status and pre-declared success rules |
| `realdata/` | Real-data checks: QRS sensing on MIT-BIH, AV-node models on LTAFDB (development) and MIT-BIH AFDB (confirmation) |
| `pacebench/` | **PaceBench**, a harmonised benchmark built from public datasets (see below) |
| `embedded/` | C port of the micro controller, QEMU Cortex-M4 benchmark (Docker), test vectors and hardware report |
| `monitor/` | Live dashboard (browser) for long runs |
| `PREREGISTRATION_*.md` | Pre-registered plans with frozen code hashes |
| `runs/` | Saved results of every experiment |
| `docs/` | Animations, figures and the full study log |

## PaceBench

A benchmark assembled from public datasets, where every record remains one real person from one source.

| Part | Content | Sources |
|---|---|---|
| 1 | Paced vs non-paced 12-lead ECGs (2,423 ECGs, 2,361 patients) | PTB-XL, MIMIC-IV-ECG, MIT-BIH Arrhythmia |
| 2 | Pacing-mode labels (weak, from machine reports) | MIMIC-IV-ECG |
| 3 | AV-node behaviour in atrial fibrillation (92 patients, 5.6 M beats) | Long-Term AF Database, MIT-BIH AF Database |
| 4 | Real-world clinical reference values | published studies (cited) |
| 5 | Real-anchored virtual cohort (AV node fitted to each real AF patient, r = 0.999) | built from Part 3 |

Raw datasets are **not** redistributed here; the build scripts download them from PhysioNet. Licences: ODC-By
(LTAFDB, AFDB), CC-BY 4.0 (PTB-XL), ODbL (MIMIC-IV-ECG). See `pacebench/README.md`.

## Embedded implementation

<p align="center"><img src="docs/figures/fig_m4_summary.png" width="720" alt="Micro controller on Cortex-M4"></p>

The micro controller was ported to C (float32) and checked against the Python reference: **120/120 decisions
identical** on an emulated Cortex-M4F (QEMU, Arm MPS2-AN386), 5.3 KB of code and weights. On a physical
Silicon Labs EFM32PG1 board, supplied and measured with a Keithley 2450 SourceMeter, it draws 7.8–8.4 µW at the
study's operating point. Reaching the 2 µW "net battery saving" threshold needs faster `exp`/`tanh` in the twin-table
rebuild, which takes about 83% of the power.

---

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# small go/no-go pilot (about a minute on a laptop)
python run_experiment.py --tag pilot --n 4 --seeds 0 --minutes 20

# live dashboard while it runs
python monitor/serve.py      # then open http://127.0.0.1:8765/monitor/
```

Main study (resumable; re-run the same command after an interruption):

```bash
./run_final_v2.sh       # 600 patient-days x 21 pacemakers + robustness
./run_try4.sh           # final twin comparison
```

Cortex-M4 benchmark (needs Docker):

```bash
cd embedded
docker build -t m4bench .
docker run --rm -v "$PWD":/work m4bench sh -c "make && make run"
```

## Limitations

All closed-loop results are in silico: a recorded signal cannot respond to pacing, so real data is used to calibrate
and validate the models, not to close the loop. Hemodynamics are reduced-order. The hardware measurement is from one
development board, not implant-grade silicon. Animal or clinical studies would be required before any clinical use.

## Licence

Code: MIT (see `LICENSE`). Data derived from public datasets keep their original licences.

## Author

Md. Tauhidur Rahman Sakib · [agentsplayground.me](https://agentsplayground.me/)
