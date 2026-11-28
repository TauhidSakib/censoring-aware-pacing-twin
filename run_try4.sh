#!/bin/bash
# Try 4. Power-cut safe: re-run to resume.
cd "$(dirname "$0")"
PY=~/ml-env/bin/python
T="--set tune4 --n 6 --seeds 0 --cohort-base 5000 --extrap-per-disease 0"
caffeinate -dimsu $PY run_experiment.py --tag tune4_base $T                  >> runs_try4.log 2>&1
caffeinate -dimsu $PY run_experiment.py --tag tune4_us10 $T --undersense 0.1 >> runs_try4.log 2>&1
caffeinate -dimsu $PY run_experiment.py --tag confirm4 --set confirm4 --clinical "MVP (AVD 350 ms)" \
    --n 20 --seeds 27 28 29 30 31 --extrap-per-disease 0 >> runs_try4.log 2>&1
$PY analyze_try4.py >> runs_try4.log 2>&1
echo try4 done
