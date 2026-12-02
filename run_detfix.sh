#!/bin/bash
# Deterministic re-execution (PREREGISTRATION_DETFIX.md). Power-cut safe: re-run to resume.
cd "$(dirname "$0")"
PY=~/ml-env/bin/python
CL='MVP (AVD 350 ms)'
caffeinate -dimsu $PY run_experiment.py --tag confirm4_det --set confirm4 --clinical "$CL" \
    --n 20 --seeds 27 28 29 30 31 --extrap-per-disease 0
caffeinate -dimsu $PY run_experiment.py --tag realanchored_det --set realanchored --clinical "$CL" \
    --cohort-file pacebench/part5_virtual_cohort/cohort.json --extrap-per-disease 0
caffeinate -dimsu $PY run_experiment.py --tag final_v2_det --set final2 --clinical "$CL" \
    --n 20 --seeds 19 20 21 22 23 --extrap-per-disease 20
echo DETFIX ALL DONE
