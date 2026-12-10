<h1 align="center">PaceTwin</h1>
<p align="center"><b>A pacemaker that learns a digital twin of your heart, and thinks before it paces.</b><br>
Censoring-aware digital twins · model predictive control · running on an Arm Cortex-M4F</p>

<p align="center">
  <a href="https://tauhidsakib.github.io/censoring-aware-pacing-twin/"><b>▶ Open the interactive 3D explainer</b></a>
</p>

<p align="center"><a href="https://tauhidsakib.github.io/censoring-aware-pacing-twin/"><img src="docs/animations/pacetwin_explainer.gif" width="860" alt="PaceTwin 3D explainer: heart, pacemaker, digital twin and MPC"></a></p>

> Research code. Not a medical device; not tested in patients.

---

## The story in four steps

| | What happens | Why it matters |
|---|---|---|
| **1. Sense** | Leads in the right atrium and ventricle record every beat: when the atrium fired, and whether and when the ventricle followed by itself. | The device already has this data; nothing new is implanted. |
| **2. Learn, including hidden beats** | A small **digital twin** of the patient's AV node (physiology equations + a tiny neural network) is updated from those events. When the device paces first, the true conduction time is *hidden*; the twin treats such beats as **censored observations** instead of throwing them away. | Ignoring hidden beats makes a model believe conduction is always fast. Handling them correctly was the single most important ingredient. |
| **3. Think before pacing** | Every 4 beats, **model predictive control** simulates the next beats on the twin for **133 settings** (19 rates × 7 AV delays) and scores blood flow, unnecessary ventricular pacing and pulses. | Settings are tested on the twin first, not on the patient. |
| **4. Pace** | The best setting is applied. The heart responds, and the loop repeats. | The heart can conduct on its own wherever it is able to. |

## Phase 2: the same brain on a microcontroller

<p align="center"><a href="https://tauhidsakib.github.io/censoring-aware-pacing-twin/?ch=6"><img src="docs/animations/pacetwin_chip.gif" width="860" alt="The controller running on an Arm Cortex-M4F chip"></a></p>

A pacemaker-sized version of the controller (15 neighbouring settings, 4-beat look-ahead, learning between
follow-ups) was written in C and taken all the way from the simulation to silicon:

| Step | Result |
|---|---|
| C port vs the Python model (emulated Arm Cortex-M4F, QEMU MPS2-AN386) | **120 / 120 decisions identical** |
| Memory | **5.3 KB** code + twin weights, 2.8 KB twin table in SRAM |
| Physical board (Silicon Labs EFM32PG1, 13 MHz, 1.8 V, Keithley 2450 SourceMeter) | **~5 ms per decision, 7.8–8.4 µW**, inside a pacemaker's ~10 µW power budget |

## Highlights

- **Evaluation designed to be hard to fool:** separate calibration, tuning and confirmation cohorts; success rules and
  code hashes written down *before* each confirmatory run; 600 virtual patient-days never used during development.
- **Against a realistic clinical algorithm** (MVP-style ventricular-pacing minimisation), twin-based control lowered
  the blood-flow deficit by about 40% and reduced ventricular pacing, with no pauses.
- **Physics where it helps:** half of all virtual patients have a deliberately *wrong* AV-node physics, so the
  results cannot come from the twin simply sharing the simulator's equations.
- **PaceBench:** a benchmark assembled from public datasets (PhysioNet), where every record stays one real person.
- **Reproducible:** resumable runs, live monitoring dashboard, pre-registration files and full study log.

## Repository

| Path | Content |
|---|---|
| `docs/index.html` | The interactive 3D explainer (three.js, also served on GitHub Pages) |
| `pacing/` | Simulator (`sim.py`), digital twins (`twin.py`), clinical baselines and MPC (`controllers.py`) |
| `run_experiment.py` | Parallel, resumable experiment runner with live status and pre-declared success rules |
| `realdata/` | Checks on real recordings: QRS sensing (MIT-BIH), AV-node models on atrial fibrillation (LTAFDB, AFDB) |
| `pacebench/` | PaceBench builders and data card (`pacebench/README.md`) |
| `embedded/` | C implementation, QEMU Cortex-M4 benchmark (Docker), test-vector export |
| `monitor/` | Live dashboard for long runs |
| `PREREGISTRATION_*.md`, `docs/STUDY_LOG.md` | Pre-registered plans and the full chronological study log |

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python run_experiment.py --tag pilot --n 4 --seeds 0 --minutes 20   # ~1 minute go/no-go pilot
python monitor/serve.py                                             # live dashboard: http://127.0.0.1:8765/monitor/
```

Run the 3D explainer locally: open `docs/index.html` in a browser (or serve the `docs/` folder).

Cortex-M4 benchmark (Docker):

```bash
cd embedded
docker build -t m4bench .
docker run --rm -v "$PWD":/work m4bench sh -c "make && make run"
```

## Reproduce the paper

```bash
./run_all.sh verify   # ~1 min: 47 tests, rebuild results/final_results.json, check 76 manuscript values
./run_all.sh assets   # ~30 s: every table and figure from the stored runs
./run_all.sh rerun    # ~2.5 h: re-execute all confirmatory runs into runs/*_repro and compare row by row
```

Settings: `configs/experiment.yaml` (tested against the code). Versions, seeds, cohorts, data licences and the
hardware protocol: [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md).

## Data

Raw datasets are not redistributed here. PaceBench scripts download them from PhysioNet under their own licences:
LTAFDB and MIT-BIH AFDB (ODC-By), PTB-XL (CC-BY 4.0), MIMIC-IV-ECG (ODbL).

## Limitations

Closed-loop results are in silico: recorded signals cannot respond to pacing, so real data is used to calibrate and
validate the models rather than to close the loop. Hemodynamics are reduced-order, and the hardware measurement comes
from one development board, not implant-grade silicon.

## Licence and author

Code: MIT (`LICENSE`). Md. Tauhidur Rahman Sakib · [agentsplayground.me](https://agentsplayground.me/)
