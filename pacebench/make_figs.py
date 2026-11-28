"""PaceBench figures: ROC of paced-ECG detection (patient-level test split) and Part-5 fit (already made)."""
import csv, json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, roc_curve
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "pacebench", "part12_paced_ecg")
idx = list(csv.DictReader(open(os.path.join(P, "index.csv"))))
X = np.load(os.path.join(P, "features.npy"))
y = np.array([r["paced"] == "True" for r in idx], int)
sp = np.array([r["split"] for r in idx]); src = np.array([r["source"] for r in idx])
m = HistGradientBoostingClassifier(max_iter=300, random_state=0).fit(X[sp == "train"], y[sp == "train"])
pr = m.predict_proba(X)[:, 1]
fig, ax = plt.subplots(figsize=(4.2, 3.6))
for s, col, lab in (("ptbxl", "#257de0", "PTB-XL (cardiologist labels)"), ("mimic", "#f47230", "MIMIC-IV-ECG (report labels)")):
    k = (sp == "test") & (src == s)
    f, t, _ = roc_curve(y[k], pr[k]); ax.plot(f, t, color=col, lw=1.8, label=f"{lab}: AUROC {roc_auc_score(y[k], pr[k]):.3f}")
ax.plot([0, 1], [0, 1], color="#999", ls="--", lw=0.8)
ax.set_xlabel("False-positive rate"); ax.set_ylabel("True-positive rate")
ax.set_title("Paced-ECG detection, unseen test patients", loc="left", fontsize=9.5)
ax.legend(frameon=False, fontsize=7.5, loc="lower right"); ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
for e in ("pdf", "png"): fig.savefig(os.path.join(P, f"fig_roc.{e}"), dpi=300, bbox_inches="tight")
print("ok")
