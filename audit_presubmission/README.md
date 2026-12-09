# Pre-submission audit (2026-12-08)

Read-only checks of the study pipeline. No experiment was re-tuned and no stored result was changed.

| File | What it does | Output |
|---|---|---|
| `leakage_check.py` | Patient-level split of PaceBench Part 1/2, LTAFDB vs AFDB separation, overlap of simulator cohort seeds, run start times vs pre-registrations | `leakage_check.txt` (no leakage found) |
| `recompute_tables.py` | Recomputes the closed-loop tables and paired statistics from raw `runs/*/results.jsonl` with independent code | `recompute_tables.txt` |
| (inline, see report) | Pre-registered one-sided Wilcoxon + Holm on the real-anchored cohort, deterministic vs first execution | `realanchored_prereg_stats.txt` |
| `theory_mc_check.py` | Monte Carlo checks of Propositions 1 and 2 (naive truncation bias; censored MLE under a closed-loop window policy) | `theory_mc_check.txt` |
| `compare_cleanroom.py` | Row-by-row comparison of a clean-room re-execution (fresh venv from `requirements.txt`, fresh clone of commit 1c5b990) with the stored runs | `cleanroom_final_v2_s19.txt` (2,520/2,520 bit-identical), `cleanroom_confirm4_s27.txt` (1,200/1,200 bit-identical) |
| QEMU re-run of `embedded/` from the clean clone (Docker `m4bench`) | 120/120 decisions identical to Python | `qemu_cleanroom_log.txt` |

Clean-room environment: Python 3.12.16, torch 2.15.0, numpy 2.5.5, scipy 1.18.1, pandas 3.1.2, scikit-learn 1.9.1, statsmodels 0.15.0.
Re-run: `python audit_presubmission/<script>.py` from the repository root.
