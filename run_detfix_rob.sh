#!/bin/bash
# Deterministic re-execution of robustness runs (PREREGISTRATION_DETFIX.md addendum). Resumable.
cd "$(dirname "$0")"
PY=~/ml-env/bin/python
CL='MVP (AVD 350 ms)'
R="--set exp2 --clinical"
caffeinate -dimsu $PY run_experiment.py --tag rob_v2_us10_det  $R "$CL" --n 10 --seeds 24 25 26 --extrap-per-disease 0 --undersense 0.1
caffeinate -dimsu $PY run_experiment.py --tag rob_v2_us30_det  $R "$CL" --n 10 --seeds 24 25 26 --extrap-per-disease 0 --undersense 0.3
caffeinate -dimsu $PY run_experiment.py --tag rob_v2_drift_det $R "$CL" --n 10 --seeds 24 25 26 --extrap-per-disease 0 --drift-at 720
caffeinate -dimsu $PY run_experiment.py --tag rob_v2_base_det  $R "$CL" --n 10 --seeds 24 25 26 --extrap-per-disease 0
echo DETFIX ROB DONE
