# Reproducibility

This file says what can be reproduced, with which command, and how long it takes. It also lists what cannot be
reproduced from this repository alone.

## 1. Environment used for the reported results

| Item | Value |
|---|---|
| OS | macOS 27.2.1 (Darwin 27.2.0, arm64) |
| Machine | Mac mini, Apple M6, 12 cores, 16 GB RAM, no GPU (all runs on CPU) |
| Python | 3.12.16 |
| Core packages | torch 2.15.0, numpy 2.5.5, scipy 1.18.1 |
| Analysis packages | pandas 3.1.1, scikit-learn 1.9.1, statsmodels 0.15.0, matplotlib 3.11.2, wfdb 5.3.0 |
| Test packages | pytest 9.2.0, PyYAML 6.0.4, mpmath 1.4.1 |
| Embedded | arm-none-eabi-gcc 12.2 (`-O2`, hard float), QEMU 7.2 (MPS2-AN386), Docker image built from `embedded/Dockerfile` |

`requirements.txt` gives minimum versions. A clean-room check (fresh virtual environment built from `requirements.txt`
and a fresh clone of the public repository) reproduced the stored runs bit for bit for cohort seeds 19 (2,520/2,520
rows) and 27 (1,200/1,200 rows). See `audit_presubmission/`. Bit-identical results are expected only with the
same package versions and CPU architecture. Other versions may change floating-point results in the last digits.

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pytest pyyaml mpmath
```

## 2. Commands

| Command | Time (this machine) | What it does | Writes |
|---|---|---|---|
| `./run_all.sh verify` | about 1 min | Runs the test suite (`tests/`), rebuilds `results/final_results.json` from the raw runs, and checks 76 numbers quoted in the manuscript against it. Exits non-zero on any mismatch. | `results/final_results.json` |
| `./run_all.sh assets` | about 30 s | Rebuilds every table and figure from the stored `runs/*/results.jsonl`. Also runs the audit scripts (leakage, independent recomputation, Monte Carlo checks of the propositions). | `paper_assets/`, `results/realanchored_clustered.json`, `audit_presubmission/*.txt` |
| `./run_all.sh rerun` | about 2.5 h on 10 workers | Re-executes all seven confirmatory runs under new tags (`runs/<tag>_repro`) and compares them row by row with the stored runs. | `runs/*_repro/` |

Stored results are never overwritten. Re-executions go to `*_repro` tags. `run_experiment.py` is resumable, so an
interrupted run continues when the same command is run again. Set `PY=/path/to/python` to use a different interpreter.

The historical launch scripts (`run_final_v2.sh`, `run_detfix.sh`, `run_detfix_rob.sh`) are kept as they were run.
They point to the author's interpreter (`~/ml-env/bin/python`). `run_all.sh` replaces them for reproduction.

## 3. Seeds and cohorts

All randomness comes from explicit seeds. Patient `i` of disease `di` in cohort seed `s` uses
`patient_seed = (base + s) * 10007 + di * 101 + i`. The same seed drives the patient's day, the sensor noise and the
twin initialisation. Twin pre-training uses the fixed seed 20261202. Bootstrap resampling uses fixed generators
(`default_rng(0)` or `default_rng(1)`).

| Cohort | Base | Cohort seeds | Patients per disease per seed | Patient-days | Length | Run (`runs/`) |
|---|---|---|---|---|---|---|
| Simulator calibration | 7000 | 0 | 20 SND + 5 each of AVB1, Mobitz I, Mobitz II, CHB | 40 | 20 min | `runs/sim_calibration.json` (`calibrate_sim.py`) |
| Tuning (development) | 5000 | 0 | 6 | 36 | – | `v2tune_*` |
| Main confirmation | 1000 | 19–23 | 20 | 600 | 20 min | `final_v2` |
| Robustness (4 conditions) | 1000 | 24–26 | 10 | 180 per condition | 20 min | `rob_v2_{base,us10,us30,drift}` |
| Final-model confirmation | 1000 | 27–31 | 20 | 600 | 20 min | `confirm4` |
| Real-anchored | from `pacebench/part5_virtual_cohort/cohort.json` | – | 92 source patients × 3 days | 276 | 20 min | `realanchored` |

No seed is shared between cohorts (`tests/test_simulator.py::test_cohorts_do_not_share_patients`,
`audit_presubmission/leakage_check.py`). Every simulated cohort has one day per distinct virtual patient. The
real-anchored cohort has three days per source recording, so `analysis/realanchored_clustered.py` also reports a
patient-level analysis (92 units).

Settings used in the runs are mirrored in `configs/experiment.yaml`. The study code (`pacing/sim.py`, `pacing/twin.py`,
`pacing/controllers.py`, `run_experiment.py`) is frozen under the hashes in `PREREGISTRATION_DETFIX.md`, so it was not
refactored to read the YAML file. Instead `tests/test_config.py` fails if the YAML file and the code disagree.

## 4. Results provenance

`results/final_results.json` is built by `analysis/build_final_results.py` from the raw per-patient-day files. For
each section (main, final model, robustness, real-anchored) it records the source file, its SHA-256 hash, the row
count, the run log, the cohort seeds, the SHA-256 of the frozen code and the git commit. 
`analysis/check_manuscript_values.py` compares 76 numbers quoted in the manuscript with this file. Current status:
76/76 match.

The runner prints a generic GO/NO-GO line at the end of every run. For `confirm4` this line reads NO-GO with n = 0
for every check. This is because that controller set has no controller labelled "MPC-PINN (ours)", so the generic
checks do not apply. The final-model comparison is analysed by `advanced_stats.py` and `analysis/build_final_results.py`.

## 5. Tests (`tests/`, 47 tests, about 6 s)

| File | Checks |
|---|---|
| `test_likelihood.py` | Sensed beats contribute log q + log N(t; c, σ) and paced beats contribute log(1 − q + q·S(W)). Both are checked against a 50-digit mpmath reference for z from −6 to 5. Also checks the sum over mixed beats, that the paced term is a log-probability, the 10⁻⁸ probability floor, and that the paced term decreases with window length. |
| `test_models.py` | Parameter counts (physics 9, MLP 1,251, hybrid 803, GRU 2,283). Outputs are finite and q lies in [0, 1]. Checks the physics prior's monotonicity and refractoriness, that the hybrid equals the physics model at initialisation, the residual bound, and that the physics loss is close to 0 for a lawful twin. |
| `test_simulator.py` | Patient generation and a closed-loop day are deterministic. Half of each cohort is misspecified. Cohorts do not overlap. MPC settings stay inside the rate/AV-delay grid with no pauses. Controller sets build. |
| `test_results.py` | `final_results.json` rebuilds and matches the manuscript. The main cohort has 600 distinct patient-days. The real-anchored cohort has 92 patients × 3 days. |
| `test_config.py` | `configs/experiment.yaml` equals the code constants (simulator, twins, online updates, MPC grid, weights, horizon, samples). |

## 6. Data and licences

Raw recordings are not redistributed. They are downloaded from PhysioNet by the PaceBench scripts (`pacebench/`).

| Dataset | Use | Licence |
|---|---|---|
| Long-Term AF Database (LTAFDB) | AV-node fitting, real-anchored cohort | ODC-By 1.0 |
| MIT-BIH AF Database (AFDB) | Held-out AV-node validation, real-anchored cohort | ODC-By 1.0 |
| MIT-BIH Arrhythmia Database | QRS sensing check | ODC-By 1.0 |
| PTB-XL | Paced-ECG benchmark (PaceBench Part 1–2) | CC BY 4.0 |
| MIMIC-IV-ECG | Paced-ECG benchmark (PaceBench Part 1–2) | ODbL 1.0 |

The closed-loop results are simulated. A recording cannot respond to pacing, so real data are used to calibrate and
check models, never to close the loop.

## 7. Embedded and hardware protocol

**Reproducible from the repository (emulator).** Build `embedded/` in Docker and run it on QEMU. The run checks the C
controller against the Python reference: 120/120 decisions identical, maximum table error 4.2 × 10⁻⁷ (q) and
3.0 × 10⁻⁸ s (c).

```bash
cd embedded && docker build -t m4bench . && docker run --rm -v "$PWD":/work m4bench sh -c "make && make run"
```

**Physical board (not reproducible from the repository).** The measurement record is
`embedded/report/real_board.json`. The setup was:

- Board: Silicon Labs SLSTK3401A starter kit with EFM32PG1B200F256GM48 (Cortex-M4F, FPU).
- Clock and memory: 13 MHz internal oscillator, zero flash wait states, instruction cache on, on-chip DC-DC
  converter enabled.
- Firmware: compiled with `-O2` and hard float.
- Cycle counts: read from the DWT cycle counter.
- Supply: a Keithley 2450 SourceMeter supplied 1.8 V to the MCU domain and measured supply current while the
  controller computed. Each value was repeated 3–5 times, with a spread of ±2–5 %.
- Recorded supply current: 0.39–0.42 mA.
- Derived results: energy = voltage × current × time; average power = event energies weighted by their rates at the
  simulated operating point. This gives 7.8–8.4 µW (`FINAL_RESULT`).

Only the summary ranges above are kept. Individual meter readings and screenshots are not in the repository. One
board was measured, and it is not implant-grade silicon. Two earlier values in the same file are superseded and marked
as such: a 3 µW figure (formula error) and core-referred estimates.

## 8. Known limitations

- Bit-identical reproduction needs the package versions above. Small differences may appear on other platforms.
- The `rerun` stage needs about 2.5 hours on 10 CPU workers.
- PaceBench downloads depend on PhysioNet being available. MIMIC-IV-ECG terms must be accepted by the user.
- Physical power measurements cannot be repeated without the board and a SourceMeter.
- The manuscript source is not part of this repository. `analysis/check_manuscript_values.py` holds the quoted values.

Check performed on 2026-12-11: `./run_all.sh assets` regenerated `paper_assets/tables.md`, `tables.tex`,
`advanced/tables.md`, `advanced/stats.json`, `results/realanchored_clustered.json` and the three audit outputs
byte-identically.
