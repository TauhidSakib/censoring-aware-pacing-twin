#!/bin/bash
# Determinism check + beat-level replay with fixed code (resumable).
cd "$(dirname "$0")/.."
PY=~/ml-env/bin/python
R=clinical_impact/replay_beats.py
caffeinate -dimsu $PY $R --run confirm4 --set confirm4 --seeds 27 28 29 30 31 --ctrls "PINN+MLP average" "MVP (AVD 350 ms)" "MPC-MLP twin" "MPC-physics twin"
caffeinate -dimsu $PY $R --run realanchored --set realanchored --cohort-file pacebench/part5_virtual_cohort/cohort.json \
  --ctrls "MPC-PINN (ours)" "MVP (AVD 350 ms)" "DDDR+AVsearch"
echo DET REPLAYS DONE
