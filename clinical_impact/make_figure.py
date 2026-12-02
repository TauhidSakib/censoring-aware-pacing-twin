"""Figure: projected outcome effects and battery longevity by indication (main confirmatory run)."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "clinical_impact", "out")
R = json.load(open(os.path.join(OUT, "risk_projection.json")))["Twin-MPC (main run)"]
Bt = json.load(open(os.path.join(OUT, "battery_life.json")))["rows"]
G = [("All indications", "All", "All"), ("SND", "SND", "SND"), ("Brady-tachy + AF", "Brady-tachy+AF", "Brady-tachy + AF"),
     ("Mobitz II", "Mobitz II", "Mobitz II"), ("Mobitz I", "Mobitz I", "Mobitz I"), ("AVB1", "AVB1", "1st-degree AVB"),
     ("CHB", "CHB", "Complete block")]
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.6), gridspec_kw=dict(width_ratios=[1.1, 1]))
y = np.arange(len(G))[::-1]
for off, key, col, lab in ((0.15, "HF hosp. relative hazard (Sweeney)", "#3366aa", "HF hospitalisation (MOST, VP>40%)"),
                           (-0.15, "AF relative hazard (Sweeney)", "#cc7733", "Atrial fibrillation (MOST, per 25% VP)")):
    v = np.array([R[g[0]][key] for g in G])
    ax[0].errorbar(v[:, 0], y + off, xerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], fmt="o", ms=3.5, color=col, lw=1, capsize=2, label=lab)
ax[0].axvline(1, color="0.5", lw=0.8, ls="--"); ax[0].set_xscale("log")
ax[0].set_xticks([0.25, 0.5, 1, 2, 3]); ax[0].set_xticklabels(["0.25", "0.5", "1", "2", "3"]); ax[0].xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax[0].set_yticks(y); ax[0].set_yticklabels([g[2] for g in G])
ax[0].set_xlabel("Projected relative hazard, twin-MPC vs MVP\n(< 1 favours twin-MPC)")
ax[0].legend(frameon=False, fontsize=6.5, loc="upper center", bbox_to_anchor=(0.45, -0.3)); 
ax[0].set_title("a  Projected outcomes", loc="left", fontsize=9)
lk = {(r["comparison"], r["group"]): r for r in Bt}
for off, comp, col, lab in ((0.22, "Twin-MPC full (pulses only; not implantable)", "#3366aa", "Pulses only"),
                            (0.0, "Micro MPC, optimised forecast", "#88aa44", "Micro MPC, optimised (1.2-2.3 µW)"),
                            (-0.22, "Micro MPC, measured board power", "#aa3333", "Micro MPC, measured (7.8-8.4 µW)")):
    v = np.array([lk[(comp, g[1])]["delta_months"] for g in G])
    ax[1].barh(y + off, v, height=0.21, color=col, label=lab)
ax[1].axvline(0, color="0.3", lw=0.8); ax[1].set_yticks(y); ax[1].set_yticklabels([])
ax[1].set_xlabel("Battery longevity vs MVP (months)\n(> 0 favours twin-MPC)")
ax[1].legend(frameon=False, fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.3)); ax[1].set_title("b  Battery longevity", loc="left", fontsize=9)
fig.tight_layout()
for p in (os.path.join(ROOT, "paper", "figures", "fig_clinical.pdf"), os.path.join(OUT, "fig_clinical.png")):
    fig.savefig(p, dpi=200)
