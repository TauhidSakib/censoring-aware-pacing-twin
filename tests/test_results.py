"""Statistical aggregation and results tables: recomputed values must match the manuscript."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_final_results_rebuild_and_match_manuscript():
    py = sys.executable
    assert subprocess.run([py, "analysis/build_final_results.py"], cwd=ROOT).returncode == 0
    r = subprocess.run([py, "analysis/check_manuscript_values.py"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:]


def test_main_cohort_is_600_independent_patient_days():
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "runs/final_v2/results.jsonl"))]
    ours = [(r["pid"], r["seed"]) for r in rows if r["ctrl"] == "MPC-PINN (ours)"]
    assert len(ours) == len(set(ours)) == 600
    assert len({s for _, s in ours}) == 600          # one day per distinct virtual patient


def test_real_anchored_has_three_days_per_source_patient():
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "runs/realanchored/results.jsonl"))]
    pids = [r["pid"] for r in rows if r["ctrl"] == "MPC-PINN (ours)"]
    src = {p[3:p.rfind("-d")] for p in pids}
    assert len(pids) == 276 and len(src) == 92
