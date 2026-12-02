"""4. Blinded clinician review kit: marker-channel strips, ours vs MVP, randomly labelled A/B.

Outputs (clinical_impact/review_kit/):
  review_packet.pdf      -> give to raters (no controller names)
  rating_form.csv        -> raters fill in
  INSTRUCTIONS.md        -> for raters
  KEY_DO_NOT_SHARE.csv   -> unblinding key (keep with the study team only)
"""
import csv, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEATS = os.path.join(ROOT, "clinical_impact", "out", "beats", "final_v2")
KIT = os.path.join(ROOT, "clinical_impact", "review_kit"); os.makedirs(KIT, exist_ok=True)
OURS, MVP = "MPC-PINN_(ours)", "MVP_(AVD_350_ms)"
NAMES = {"SND": "Sinus node dysfunction", "AVB1": "First-degree AV block", "MobitzI": "2nd-degree AV block, Mobitz I",
         "MobitzII": "2nd-degree AV block, Mobitz II", "CHB": "Complete heart block", "BTS_AF": "Brady-tachy syndrome with paroxysmal AF"}
WIN = 30.0
WINDOWS = [("Rest", 60.0), ("Peak activity", 720.0)]


def strip(ax, B, t0, title):
    t, RR, vp, ap, af, avi = B["t"], B["RR"], B["vp"], B["ap"], B["af"], B["avi"]
    m = (t >= t0) & (t < t0 + WIN)
    ax.set_xlim(t0, t0 + WIN); ax.set_ylim(-0.2, 3.4); ax.set_yticks([0.5, 1.5, 2.7]); ax.set_yticklabels(["V", "A", "Rate"])
    for spine in ("top", "right"): ax.spines[spine].set_visible(False)
    for k in np.where(m)[0]:
        tv = t[k]
        if af[k]:
            ax.axvspan(tv - RR[k], tv, ymin=0.33, ymax=0.62, color="0.85", lw=0)
        elif avi[k] > 0:
            ta = tv - avi[k]
            ax.plot([ta, ta], [1.1, 1.9], color="tab:red" if ap[k] else "tab:blue", lw=2.2 if ap[k] else 1.2)
            ax.text(ta, 2.0, "AP" if ap[k] else "AS", fontsize=5.5, ha="center", color="tab:red" if ap[k] else "tab:blue")
            ax.plot([ta, tv], [1.1, 0.9], color="0.6", lw=0.6)
            ax.text((ta + tv) / 2, 1.0, f"{avi[k] * 1000:.0f}", fontsize=4.5, ha="center", color="0.35")
        ax.plot([tv, tv], [0.1, 0.9], color="tab:red" if vp[k] else "tab:blue", lw=2.2 if vp[k] else 1.2)
        ax.text(tv, -0.15, "VP" if vp[k] else "VS", fontsize=5.5, ha="center", color="tab:red" if vp[k] else "tab:blue")
    hr = 60.0 / RR[m]
    ax.plot(t[m], 2.4 + (hr - 40) / 100 * 0.9, color="k", lw=1)
    ax.text(t0 + WIN + 0.3, 2.4, f"V rate {hr.min():.0f}-{hr.max():.0f} bpm", fontsize=6, va="center")
    afm = af[m].any()
    ax.set_title(title + ("   (grey band = AF, device mode-switched)" if afm else ""), fontsize=8, loc="left")
    s = (f"V paced {100 * vp[m].mean():.0f}%   A paced {100 * ap[m].mean():.0f}%   "
         f"mean output/need {np.average(B['ratio'][m], weights=RR[m]):.2f}   "
         f"pacing-rate setting {B['rate_set'][m].min():.0f}-{B['rate_set'][m].max():.0f} bpm, AV delay "
         f"{B['avd_set'][m].min() * 1000:.0f}-{B['avd_set'][m].max() * 1000:.0f} ms")
    ax.text(t0, 3.25, s, fontsize=6)
    ax.set_xlabel("time (s)", fontsize=6); ax.tick_params(labelsize=6)


def main():
    rng = np.random.default_rng(20261202)
    files = sorted(os.listdir(os.path.join(BEATS, OURS)))
    cases = []
    for f in files:
        pid = f.rsplit("_", 1)[0]; dis = pid.split("-")[0]
        for wname, t0 in WINDOWS:
            cases.append((pid, f, dis, wname, t0))
    order = rng.permutation(len(cases))
    key, form = [], []
    with PdfPages(os.path.join(KIT, "review_packet.pdf")) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69)); fig.text(0.1, 0.9, "Blinded rhythm-strip review", fontsize=16)
        fig.text(0.1, 0.55, open(os.path.join(KIT, "INSTRUCTIONS.md")).read() if os.path.exists(os.path.join(KIT, "INSTRUCTIONS.md")) else "",
                 fontsize=7.5, va="bottom", family="monospace", wrap=True)
        pdf.savefig(fig); plt.close(fig)
        for n, ci in enumerate(order, 1):
            pid, f, dis, wname, t0 = cases[ci]
            BO = np.load(os.path.join(BEATS, OURS, f)); BM = np.load(os.path.join(BEATS, MVP, f))
            a_is_ours = bool(rng.random() < 0.5)
            A, Bb = (BO, BM) if a_is_ours else (BM, BO)
            fig, axs = plt.subplots(2, 1, figsize=(11.69, 8.27))
            d = BO["d"][(BO["t"] >= t0) & (BO["t"] < t0 + WIN)].mean()
            fig.suptitle(f"Case {n:02d}   Indication: {NAMES[dis]}   Situation: {wname} (activity level {d:.2f} of max)   "
                         f"Same patient, same 30 s, two pacing algorithms", fontsize=9)
            strip(axs[0], A, t0, "Strip A"); strip(axs[1], Bb, t0, "Strip B")
            fig.text(0.01, 0.01, "Red = paced (AP/VP), blue = sensed (AS/VS); grey numbers = AV interval (ms). Upper rate 130 bpm.", fontsize=6)
            fig.tight_layout(rect=(0, 0.02, 1, 0.96)); pdf.savefig(fig); plt.close(fig)
            key.append(dict(case=n, patient=pid, indication=dis, situation=wname, A="ours" if a_is_ours else "MVP", B="MVP" if a_is_ours else "ours"))
            form.append(dict(case=n, rater_id="", A_safe_YN="", B_safe_YN="", A_appropriate_1to5="", B_appropriate_1to5="",
                             prefer_A_B_none="", comment=""))
    with open(os.path.join(KIT, "KEY_DO_NOT_SHARE.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(key[0])); w.writeheader(); w.writerows(key)
    with open(os.path.join(KIT, "rating_form.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(form[0])); w.writeheader(); w.writerows(form)
    print(len(cases), "cases;", sum(k["A"] == "ours" for k in key), "with ours as A")


if __name__ == "__main__":
    main()
