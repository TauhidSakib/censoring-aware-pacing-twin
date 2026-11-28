#!/bin/bash
# FINAL paper run. Crash/power-cut safe: just run this script again and it resumes
# from the last saved job (results.jsonl / extrap.jsonl are fsync'ed after every job).
cd "$(dirname "$0")"
exec caffeinate -dimsu ~/ml-env/bin/python run_experiment.py --tag final_5seed --set final \
     --n 20 --seeds 14 15 16 17 18 --extrap-per-disease 20 >> runs_final.log 2>&1
