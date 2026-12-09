"""Compare clean-room re-execution (fresh venv + public GitHub clone) with the stored results, row by row."""
import json, sys, numpy as np
new_f, old_f = sys.argv[1], sys.argv[2]
key = lambda r: (r["ctrl"], r["pid"], r["seed"])
new = {key(r): r for r in map(json.loads, open(new_f))}
old = {key(r): r for r in map(json.loads, open(old_f)) if key(r) in new}
metrics = ["score", "deficit", "vpace_pct", "pulses_pm", "pauses", "early_score", "brier"]
exact = 0; maxdiff = {m: 0.0 for m in metrics}; bad = []
for k, r in new.items():
    o = old.get(k)
    if o is None: bad.append(("missing", k)); continue
    same = True
    for m in metrics:
        a, b = r.get(m), o.get(m)
        if a is None and b is None: continue
        if isinstance(a, float) and isinstance(b, float) and np.isnan(a) and np.isnan(b): continue
        d = abs(float(a) - float(b)); maxdiff[m] = max(maxdiff[m], d)
        if d != 0: same = False
    exact += same
    if not same: bad.append(("diff", k))
print(f"{new_f.split('/')[-2]}: {len(new)} rows, matched {len(old)}, bit-identical {exact}/{len(new)}")
print("  max abs diff per metric:", {m: f"{v:.2e}" for m, v in maxdiff.items()})
if bad: print("  first mismatches:", bad[:5])
