"""H3: measured-energy power profile of the on-device twin-MPC (EFM32PG1, 13 MHz, 1.8 V, Keithley 2450)."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from style import GAL, OK, ROOT, W2, panel, plt, save, setup, write_report

setup()
rb = json.load(open(os.path.join(ROOT, "embedded", "report", "real_board.json")))["battery_side_13MHz"]
I = np.mean(rb["vdd_current_mA"])                       # mA while active
t_dec = rb["time_ms"] / 1e3                             # s per decision
K = np.array(rb["K_uJ"]); L = np.array(rb["L_uJ"])      # uJ per decision / table
DEC_MIN, TAB_MIN = 23.4, 1.03                           # events per minute (closed-loop operating point)
t_tab = L.mean() * 1e-6 / (1.8 * I * 1e-3)              # s per table rebuild
p_dec, p_tab = K * DEC_MIN / 60, L * TAB_MIN / 60       # uW

fig, (a, b) = plt.subplots(1, 2, figsize=(W2, 58 / 25.4), gridspec_kw=dict(width_ratios=[2.1, 1]))
period = 60 / DEC_MIN
for t in np.arange(0.6, 60, period):
    a.bar(t, I, width=0.12, color=OK["blue"], align="edge", lw=0)
a.bar(31.2, I, width=t_tab, color=OK["orange"], align="edge", lw=0)
a.set_xlim(0, 60); a.set_ylim(0, 0.62)
a.set_xlabel("time (s)"); a.set_ylabel("active supply current (mA)")
a.annotate(f"twin-table rebuild\n{t_tab:.2f} s, {L[0]:.0f}–{L[1]:.0f} µJ", xy=(31.5, I), xytext=(35.5, 0.53),
           fontsize=6.5, color="#9A6A00", arrowprops=dict(arrowstyle="-", lw=0.6, color="#9A6A00"))
a.annotate(f"MPC decision\n{t_dec * 1e3:.2f} ms, {K[0]:.1f}–{K[1]:.1f} µJ", xy=(0.6 + 3 * period, I), xytext=(2.0, 0.50),
           fontsize=6.5, color=OK["blue"], arrowprops=dict(arrowstyle="-", lw=0.6, color=OK["blue"]))
panel(a, "a")

lo = np.array([p_dec[0], p_tab[0]]); hi = np.array([p_dec[1], p_tab[1]]); mid = (lo + hi) / 2
b.barh([0], [mid[0]], color=OK["blue"], height=0.5, label="decisions")
b.barh([0], [mid[1]], left=[mid[0]], color=OK["orange"], height=0.5, label="table rebuilds")
tot = lo.sum(), hi.sum()
b.errorbar([np.mean(tot)], [0], xerr=[[np.mean(tot) - tot[0]], [tot[1] - np.mean(tot)]], color="k", capsize=2, lw=0.7)
b.axvline(10, color="#555555", ls="--", lw=0.7)
b.text(9.8, 1.45, "~10 µW budget", ha="right", va="center", fontsize=6.5, color="#555555")
b.text(np.mean(tot), -0.5, f"{tot[0]:.1f}–{tot[1]:.1f} µW", ha="center", va="center", fontsize=6.5)
b.set_xlim(0, 12); b.set_ylim(-0.8, 1.7); b.set_yticks([])
b.set_xlabel("average power (µW)")
b.spines["left"].set_visible(False)
b.legend(loc="upper left", ncol=1, handlelength=1)
panel(b, "b")
save(fig, "H3_power_profile", "Measured-energy power profile on the EFM32PG1 (13 MHz, 1.8 V supply, Keithley 2450). "
     "(a) One minute of active supply current at the closed-loop operating point (23.4 decisions/min, 1.03 table rebuilds/min); "
     "timeline assembled from the measured per-event current, duration and energy, not an oscilloscope trace; decision bars widened for visibility. "
     "(b) Average power split into decisions and table rebuilds (range over 3-5 repeats); table rebuilds dominate (~83 %).",
     sub="hardware", source="embedded/report/real_board.json")
write_report(os.path.join(GAL, "overlap_report.json"))
print("t_tab", t_tab, "p_dec", p_dec, "p_tab", p_tab, "share tab", mid[1] / mid.sum())
