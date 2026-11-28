"""README animations (GIF) built from the study's own data. Run: ~/ml-env/bin/python docs/make_animations.py"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "animations")
os.makedirs(OUT, exist_ok=True)
BLUE, ORANGE, GREEN, RED, GREY, INK = "#257de0", "#f47230", "#0a7d24", "#c62828", "#8a8a8a", "#191919"
plt.rcParams.update({"font.size": 10, "font.family": "sans-serif"})


# ------------------------------------------------------------------ 1. closed loop
def closed_loop():
    fig, ax = plt.subplots(figsize=(8.4, 4.2), dpi=90)
    ax.set_xlim(0, 10); ax.set_ylim(0, 5); ax.axis("off")
    boxes = {"heart": (0.4, 3.0, "Patient's heart", "#fde8e8"), "sense": (3.6, 3.0, "Device sensing\natrial/ventricular events", "#eeeeee"),
             "twin": (6.9, 3.0, "Digital twin\n(censoring-aware)", "#e3effc"), "mpc": (6.9, 0.6, "MPC: test 133\nsettings on the twin", "#e3effc"),
             "pace": (0.4, 0.6, "Pacing pulse\nrate + AV delay", "#eeeeee")}
    for k, (x, y, t, c) in boxes.items():
        ax.add_patch(FancyBboxPatch((x, y), 2.7, 1.25, boxstyle="round,pad=0.06,rounding_size=0.18", fc=c,
                                    ec=BLUE if k in ("twin", "mpc") else GREY, lw=1.6))
        ax.text(x + 1.35, y + (0.38 if k == "heart" else 0.62), t, ha="center", va="center", fontsize=9.5, color=INK)
    path = [(3.1, 3.62), (3.6, 3.62), (6.3, 3.62), (6.9, 3.62), (8.25, 3.0), (8.25, 1.85), (6.9, 1.22),
            (3.1, 1.22), (1.75, 1.85), (1.75, 3.0)]
    for a, b in zip(path[::2], path[1::2]):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=14, color=GREY, lw=1.4))
    segs = [(3.1, 3.62, 6.9, 3.62), (8.25, 3.0, 8.25, 1.85), (6.9, 1.22, 3.1, 1.22), (1.75, 1.85, 1.75, 3.0)]
    caps = ["1. The device senses each beat (some beats are hidden: it paced first)",
            "2. The twin learns this patient's AV node from those events",
            "3. MPC simulates the next beats for 133 candidate settings and picks the best",
            "4. The best setting is applied; the heart responds; repeat every 4 beats"]
    dot = Circle((0, 0), 0.13, color=BLUE, zorder=5); ax.add_patch(dot)
    heart = ax.text(1.75, 3.88, "♥", ha="center", va="center", fontsize=26, color=RED, zorder=6)
    cap = ax.text(5.0, 0.12, "", ha="center", fontsize=9.5, color=INK)
    ax.text(5.0, 4.75, "Closed-loop pacing with a patient-specific digital twin", ha="center", fontsize=12, weight="bold")
    n_per = 22

    def upd(i):
        s, f = divmod(i, n_per)
        x0, y0, x1, y1 = segs[s % 4]
        t = f / (n_per - 1)
        dot.center = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
        cap.set_text(caps[s % 4])
        heart.set_fontsize(30 if (i % 11) < 3 else 24)
        return dot, cap, heart
    FuncAnimation(fig, upd, frames=4 * n_per, interval=70).save(os.path.join(OUT, "closed_loop.gif"), writer=PillowWriter(fps=14))
    plt.close(fig)


# ------------------------------------------------------------------ 2. censoring
def censoring():
    rng = np.random.default_rng(3)
    true_mu, sd, W = 0.21, 0.035, 0.20
    c = rng.normal(true_mu, sd, 60)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.2, 3.8), dpi=90, gridspec_kw=dict(width_ratios=[1.15, 1]))
    fig.suptitle("Why censoring matters: the device hides beats it paces first", fontsize=11.5, weight="bold", x=0.02, ha="left")
    a1.set_xlim(0, 0.36); a1.set_ylim(-0.5, 9.5); a1.set_yticks([])
    a1.axvline(W, color=INK, ls="--", lw=1.2); a1.text(W + 0.004, 9.1, "AV delay W\n(device paces here)", fontsize=8)
    a1.set_xlabel("time after atrial beat (s)"); a1.set_title("Last 10 beats", loc="left", fontsize=9.5)
    a2.set_xlim(0, 60); a2.set_ylim(0.15, 0.25); a2.axhline(true_mu, color=INK, lw=1, ls=":")
    a2.text(1, true_mu + 0.003, "true AV conduction time", fontsize=8)
    a2.set_xlabel("beats observed"); a2.set_ylabel("learned mean conduction (s)")
    a2.set_title("What the twin learns", loc="left", fontsize=9.5)
    ln_naive, = a2.plot([], [], color=ORANGE, lw=2, label="naive: ignore hidden beats")
    ln_cens, = a2.plot([], [], color=BLUE, lw=2, label="ours: censored likelihood")
    a2.legend(frameon=False, fontsize=8, loc="lower right")
    for s in (a1, a2):
        s.spines[["top", "right"]].set_visible(False)
    marks = []
    naive_hist, cens_hist = [], []

    def tobit(obs, n_cens):
        from scipy.optimize import minimize_scalar
        from scipy.stats import norm
        f = lambda m: -(norm.logpdf(obs, m, sd).sum() + n_cens * norm.logsf(W, m, sd))
        return minimize_scalar(f, bounds=(0.1, 0.35), method="bounded").x

    def upd(i):
        for m in marks:
            m.remove()
        marks.clear()
        lo = max(0, i - 9)
        for row, k in enumerate(range(lo, i + 1)):
            y = 9 - row
            seen = c[k] < W
            marks.append(a1.plot([0, min(c[k], W)], [y, y], color=GREEN if seen else RED, lw=3, solid_capstyle="round")[0])
            if seen:
                marks.append(a1.plot([c[k]], [y], "o", color=GREEN, ms=6)[0])
            else:
                marks.append(a1.plot([c[k]], [y], "o", mfc="none", mec=RED, ms=6, alpha=0.5)[0])
                marks.append(a1.text(W + 0.035, y - 0.25, "paced: true time hidden", fontsize=7, color=RED))
        obs = c[:i + 1][c[:i + 1] < W]
        nc = int((c[:i + 1] >= W).sum())
        naive_hist.append(obs.mean() if len(obs) else np.nan)
        cens_hist.append(tobit(obs, nc) if len(obs) else np.nan)
        x = np.arange(1, len(naive_hist) + 1)
        ln_naive.set_data(x, naive_hist); ln_cens.set_data(x, cens_hist)
        return marks + [ln_naive, ln_cens]
    FuncAnimation(fig, upd, frames=len(c), interval=120).save(os.path.join(OUT, "censoring.gif"), writer=PillowWriter(fps=8))
    plt.close(fig)


# ------------------------------------------------------------------ 3. example day (real study trace)
def example_day():
    s = json.load(open(os.path.join(ROOT, "runs", "final_v2", "status.json")))
    tr = s["trace"]["series"]
    keys = [(k, c, lab) for k, c, lab in (("MPC-PINN (ours)", BLUE, "Twin-MPC (ours)"), ("MVP (AVD 350 ms)", GREY, "MVP-style (clinical)"),
                                          ("DDDR", ORANGE, "DDDR (clinical)")) if k in tr]
    data = {k: np.array(tr[k]) for k, _, _ in keys}
    tmax = max(d[:, 0].max() for d in data.values()) / 60
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8.4, 4.8), dpi=90, sharex=True)
    fig.suptitle(f"One virtual patient ({s['trace']['pid']}, sinus node disease), same day, three pacemakers",
                 fontsize=11, weight="bold", x=0.02, ha="left")
    a1.set_ylabel("heart rate (bpm)"); a2.set_ylabel("blood flow / need"); a2.set_xlabel("time (min): rest, walk, exercise, recovery")
    a1.set_xlim(0, tmax); a1.set_ylim(55, 150); a2.set_ylim(0.75, 1.15); a2.axhline(1.0, color=INK, ls="--", lw=0.9)
    lines = {}
    for k, c, lab in keys:
        lines[k] = (a1.plot([], [], color=c, lw=2, label=lab)[0], a2.plot([], [], color=c, lw=2)[0])
    a1.legend(frameon=False, fontsize=8.5, loc="upper left", ncol=3, bbox_to_anchor=(0, 1.02))
    for a in (a1, a2):
        a.spines[["top", "right"]].set_visible(False)
    n = 90

    def upd(i):
        t = tmax * (i + 1) / n
        out = []
        for k, (l1, l2) in lines.items():
            d = data[k][data[k][:, 0] / 60 <= t]
            l1.set_data(d[:, 0] / 60, d[:, 1]); l2.set_data(d[:, 0] / 60, d[:, 2]); out += [l1, l2]
        return out
    FuncAnimation(fig, upd, frames=n, interval=80).save(os.path.join(OUT, "example_day.gif"), writer=PillowWriter(fps=12))
    plt.close(fig)


if __name__ == "__main__":
    closed_loop(); censoring(); example_day()
    for f in sorted(os.listdir(OUT)):
        print(f, f"{os.path.getsize(os.path.join(OUT, f)) / 1e6:.1f} MB")
