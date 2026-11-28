#!/bin/bash
# v2 confirmatory runs. Power-cut safe: just run this script again and it resumes.
cd "$(dirname "$0")"
PY=~/ml-env/bin/python
CL='MVP (AVD 350 ms)'
caffeinate -dimsu $PY run_experiment.py --tag final_v2 --set final2 --clinical "$CL" \
    --n 20 --seeds 19 20 21 22 23 --extrap-per-disease 20 >> runs_final_v2.log 2>&1
R="--set exp2 --clinical"
caffeinate -dimsu $PY run_experiment.py --tag rob_v2_us10  $R "$CL" --n 10 --seeds 24 25 26 --extrap-per-disease 0 --undersense 0.1 >> runs_rob_v2.log 2>&1
caffeinate -dimsu $PY run_experiment.py --tag rob_v2_us30  $R "$CL" --n 10 --seeds 24 25 26 --extrap-per-disease 0 --undersense 0.3 >> runs_rob_v2.log 2>&1
caffeinate -dimsu $PY run_experiment.py --tag rob_v2_drift $R "$CL" --n 10 --seeds 24 25 26 --extrap-per-disease 0 --drift-at 720 >> runs_rob_v2.log 2>&1
caffeinate -dimsu $PY run_experiment.py --tag rob_v2_base  $R "$CL" --n 10 --seeds 24 25 26 --extrap-per-disease 0 >> runs_rob_v2.log 2>&1
echo v2 all done
