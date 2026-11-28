#!/bin/bash
# Closed loop on the PaceBench Part 5 real-anchored cohort. Power-cut safe: re-run to resume.
cd "$(dirname "$0")"
caffeinate -dimsu ~/ml-env/bin/python run_experiment.py --tag realanchored --set realanchored \
  --clinical "MVP (AVD 350 ms)" --cohort-file pacebench/part5_virtual_cohort/cohort.json --extrap-per-disease 0 \
  >> runs_realanchored.log 2>&1
echo part5 done
