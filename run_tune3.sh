#!/bin/bash
# v2 tuning on the separate tuning cohort (base 5000). Resumable: re-run to continue.
cd "$(dirname "$0")"
PY=~/ml-env/bin/python
C="--set tune3 --n 6 --seeds 0 --cohort-base 5000 --extrap-per-disease 0"
caffeinate -i $PY run_experiment.py --tag tune3_base $C                   >> runs_tune3_base.log 2>&1
caffeinate -i $PY run_experiment.py --tag tune3_us10 $C --undersense 0.1  >> runs_tune3_us10.log 2>&1
echo tune3 done
