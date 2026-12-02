#!/bin/bash
# Beat-level replay for the clinical-impact analyses. Power-cut safe: re-run to resume.
cd "$(dirname "$0")/.."
PY=~/ml-env/bin/python
R=clinical_impact/replay_beats.py
caffeinate -dimsu $PY $R --run final_v2 --set final2 --seeds 19 20 21 22 23 --ctrls \
  "MPC-PINN (ours)" "Micro MPC-PINN (ours)" "MVP (AVD 350 ms)" "MVP (AVD 400 ms)" "DDDR+AVsearch" "DDD" "DDDR"
caffeinate -dimsu $PY $R --run confirm4 --set confirm4 --seeds 27 28 29 30 31 --ctrls "PINN+MLP average" "MVP (AVD 350 ms)"
caffeinate -dimsu $PY $R --run realanchored --set realanchored --cohort-file pacebench/part5_virtual_cohort/cohort.json \
  --ctrls "MPC-PINN (ours)" "MVP (AVD 350 ms)" "DDDR+AVsearch"
echo ALL REPLAYS DONE
# added: reproducibility check of the confirm4 rank-1 claim (MLP twin shares the scheduling-dependent pretrain cache)
caffeinate -dimsu $PY $R --run confirm4 --set confirm4 --seeds 27 28 29 30 31 --ctrls "MPC-MLP twin" "MPC-physics twin"
echo ALL REPLAYS DONE 2
