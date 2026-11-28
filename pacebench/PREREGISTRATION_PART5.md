# Closed-loop test on the real-anchored cohort (PaceBench Part 5), written 2026-11-26 18:51 UTC before the run
Cohort: 276 virtual brady-tachy patient-days; AV-node ERP, atrial AF interval and concealed conduction fitted to 92 real
AF patients (LTAFDB 73 + AFDB 19); everything else synthetic. Our model = hybrid PINN + MLP averaging (selected in try 4).
Primary (paired Wilcoxon over patient-days, Holm): P1 ours better composite than MVP (AVD 350 ms); P2 lower deficit than MVP;
P3 better than the same twin without censoring. Secondary: ours vs MLP, GRU, physics, PINN v1 (superiority, Holm);
equivalence vs MLP (TOST, margin 0.10). All outcomes reported.
Frozen code (SHA-256; re-frozen after a start-up crash fix in run_experiment.py, before any result existed):
```
89694c550100ef0439cfdbd50a5e4242872f9e7eb6c62e1b2ff9b574499c0aca  pacing/sim.py
7fb02568d094d2d368c91d8556739808ce8c17e6ff8f4757335d2997c640e288  pacing/twin.py
b3b8c020f035986427bcd16fec1e82e9d5efecc7a89c1b8c0a95eaf7d20f4ccb  pacing/controllers.py
d1fb8a45b26ed91ff91eb4c497b62a5429a3a87fb615242af935a1031937ee22  run_experiment.py
0ff2dd322bea99cbab80fb93448c62548f5ba70cbfac669e0a150764a9019bfb  pacebench/part5_virtual_cohort/cohort.json
```
