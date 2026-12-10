#!/bin/bash
# One entry point for reproducing the study. See REPRODUCIBILITY.md.
#   ./run_all.sh verify   (default, ~1 min)  tests + rebuild results/final_results.json + check manuscript values
#   ./run_all.sh assets   (~30 s)            rebuild every table/figure from the stored runs/*/results.jsonl
#   ./run_all.sh rerun    (~2.5 h, 10 cores) re-execute all confirmatory runs into runs/*_repro and compare row by row
# Stored results are never overwritten: re-executions use new tags.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-.venv/bin/python}"
STAGE="${1:-verify}"
CL='MVP (AVD 350 ms)'

verify() {
  $PY -m pytest -q tests
  $PY analysis/build_final_results.py
  $PY analysis/check_manuscript_values.py
}

assets() {
  $PY make_paper_assets.py                 # paper_assets/tables.md, tables.tex, fig1-7
  $PY advanced_stats.py                    # paper_assets/advanced/ (Friedman/Nemenyi, LMM, CVaR, ...)
  $PY analysis/realanchored_clustered.py   # results/realanchored_clustered.json (patient-level, 92 patients)
  $PY audit_presubmission/leakage_check.py
  $PY audit_presubmission/recompute_tables.py
  $PY audit_presubmission/theory_mc_check.py
}

run() {  # tag, then runner arguments
  local tag=$1; shift
  $PY run_experiment.py --tag "${tag}_repro" --clinical "$CL" "$@"
  $PY audit_presubmission/compare_cleanroom.py "runs/${tag}_repro/results.jsonl" "runs/${tag}/results.jsonl"
}

rerun() {
  run final_v2     --set final2   --n 20 --seeds 19 20 21 22 23 --extrap-per-disease 20
  run confirm4     --set confirm4 --n 20 --seeds 27 28 29 30 31 --extrap-per-disease 0
  run realanchored --set realanchored --cohort-file pacebench/part5_virtual_cohort/cohort.json --extrap-per-disease 0
  run rob_v2_base  --set exp2 --n 10 --seeds 24 25 26 --extrap-per-disease 0
  run rob_v2_us10  --set exp2 --n 10 --seeds 24 25 26 --extrap-per-disease 0 --undersense 0.1
  run rob_v2_us30  --set exp2 --n 10 --seeds 24 25 26 --extrap-per-disease 0 --undersense 0.3
  run rob_v2_drift --set exp2 --n 10 --seeds 24 25 26 --extrap-per-disease 0 --drift-at 720
}

case "$STAGE" in
  verify) verify ;;
  assets) assets ;;
  rerun)  rerun ;;
  all)    verify; assets; rerun ;;
  *) echo "usage: $0 [verify|assets|rerun|all]"; exit 2 ;;
esac
