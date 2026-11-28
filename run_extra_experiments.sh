#!/bin/bash
# E0-E3 on fresh cohorts (seeds 11-13, 10 patients/disease)
cd "$(dirname "$0")"
PY=~/ml-env/bin/python
COMMON="--n 10 --seeds 11 12 13 --extrap-per-disease 0"
$PY run_experiment.py --tag e0_base         --set exp  $COMMON                    > runs_e0_base.log 2>&1
$PY run_experiment.py --tag e1_undersense10 --set exp  $COMMON --undersense 0.1   > runs_e1_undersense10.log 2>&1
$PY run_experiment.py --tag e1_undersense30 --set exp  $COMMON --undersense 0.3   > runs_e1_undersense30.log 2>&1
$PY run_experiment.py --tag e2_drift        --set exp  $COMMON --drift-at 720     > runs_e2_drift.log 2>&1
$PY run_experiment.py --tag e3_lite         --set lite $COMMON                    > runs_e3_lite.log 2>&1
echo all done
