#!/bin/bash
# v2 tuning on the calibrated simulator, tuning cohort base 5000. Resumable: re-run to continue.
cd "$(dirname "$0")"
PY=~/ml-env/bin/python
C="--n 6 --seeds 0 --cohort-base 5000 --extrap-per-disease 0"
caffeinate -i $PY run_experiment.py --tag v2tune_clin  --set clin2 $C                  >> runs_v2tune_clin.log 2>&1
caffeinate -i $PY run_experiment.py --tag v2tune_base  --set tune3 $C                  >> runs_v2tune_base.log 2>&1
caffeinate -i $PY run_experiment.py --tag v2tune_us10  --set tune3 $C --undersense 0.1 >> runs_v2tune_us10.log 2>&1
echo v2 tuning done
