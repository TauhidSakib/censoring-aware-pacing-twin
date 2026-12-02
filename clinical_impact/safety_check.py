"""3. Guideline-oriented safety check from beat-level replays (see ANALYSIS_PLAN.md)."""
import json, os, sys
import numpy as np
from scipy.stats import wilcoxon
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "clinical_impact", "out")
MVP = "MVP (AVD 350 ms)"


def load(run):
    p = os.path.join(OUT, f"{run}_safety.jsonl")
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def replay_check():
    L = ["Replay reproducibility check (replayed composite vs stored composite of the original run)"]
    for run in ("final_v2", "confirm4", "realanchored"):
        S = {(r["pid"], r["seed"], r["ctrl"]): r["score"] for r in map(json.loads, open(os.path.join(ROOT, "runs", run, "results.jsonl")))}
        rows = load(run)
        if not rows: continue
        d = np.array([abs(r["score"] - S[(r["pid"], r["seed"], r["ctrl"])]) for r in rows])
        L.append(f"{run}: {len(rows)} patient-days, exact matches (|diff|<1e-9): {(d < 1e-9).sum()}, max |diff| = {d.max():.2e}")
    open(os.path.join(OUT, "replay_check.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


M = [  # key, label, how to aggregate, direction better
    ("n_rr_gt_2", "Pauses > 2 s (total)", "sum"), ("n_rr_gt_3", "Pauses > 3 s (total)", "sum"),
    ("max_rr_s", "Longest RR (s), worst patient-day", "max"),
    ("min_rate_10s", "Lowest 10-s ventricular rate (bpm), worst patient-day", "min"),
    ("pct_beats_hr_lt40", "Beats < 40 bpm (%)", "mean"),
    ("max_paced_rate", "Highest paced V rate (bpm) [upper rate 130]", "max"),
    ("max_v_rate_af", "Highest V rate during AF (bpm)", "max"),
    ("pct_time_lowrate_lt50", "Time with programmed lower rate < 50 bpm (%)", "mean"),
    ("pct_time_avd_gt300", "Time with programmed AV delay > 300 ms (%)", "mean"),
    ("pct_beats_avi_gt300", "Beats with AV interval > 300 ms (%)", "mean"),
    ("pct_av_sync", "AV-synchronous beats (AV 60-300 ms) (%)", "mean"),
    ("pct_10s_co_lt80", "10-s windows with output < 80% of need (%)", "mean"),
    ("pct_10s_co_lt90", "10-s windows with output < 90% of need (%)", "mean"),
    ("ex_hr", "Heart rate at peak activity (bpm)", "mean"),
    ("ex_co_ratio", "Output/need at peak activity", "mean"),
    ("rate_jumps_gt10_pm", "Rate jumps > 10 bpm per min", "mean"),
    ("avd_changes_pm", "AV-delay changes per min", "mean"),
]


def agg(rows, key, how):
    v = np.array([r[key] for r in rows if r.get(key) is not None], float)
    if not len(v): return None
    return dict(sum=v.sum(), max=v.max(), min=v.min(), mean=v.mean())[how]


def table(rows, ctrls, groups):
    res = {}
    for gname, dis in groups:
        res[gname] = {}
        for c in ctrls:
            rr = [r for r in rows if r["ctrl"] == c and (dis is None or r["disease"] in dis)]
            if rr:
                res[gname][c] = {k: agg(rr, k, h) for k, _, h in M} | {"n": len(rr)}
    return res


def paired_p(rows, a, b, key, dis=None):
    A = {(r["pid"], r["seed"]): r[key] for r in rows if r["ctrl"] == a and (dis is None or r["disease"] in dis) and r[key] is not None}
    B = {(r["pid"], r["seed"]): r[key] for r in rows if r["ctrl"] == b and (dis is None or r["disease"] in dis) and r[key] is not None}
    k = sorted(set(A) & set(B))
    x, y = np.array([A[i] for i in k]), np.array([B[i] for i in k])
    if len(k) < 5 or np.allclose(x, y): return None
    return float(wilcoxon(x, y).pvalue)


def checklist(rows, ours):
    """ESC-2021-oriented checklist rows: (topic, guideline, metric, ours, MVP, verdict)."""
    def g(c, k, how, dis=None):
        return agg([r for r in rows if r["ctrl"] == c and (dis is None or r["disease"] in dis)], k, how)
    C = []
    def safe(f):
        try: f()
        except TypeError: pass
    v_o, v_m = g(ours, "vpace_pct", "mean", ("SND", "BTS_AF")), g(MVP, "vpace_pct", "mean", ("SND", "BTS_AF"))
    C.append(("SND: minimise unnecessary V pacing", "ESC 2021, Class I, Level A (verified)", "V-pacing in SND + brady-tachy (%)",
              v_o, v_m, "MEETS (better than MVP)" if v_o < v_m else "FAILS"))
    e_o, e_m = g(ours, "ex_hr", "mean", ("SND", "BTS_AF")), g(MVP, "ex_hr", "mean", ("SND", "BTS_AF"))
    c_o, c_m = g(ours, "ex_co_ratio", "mean", ("SND", "BTS_AF")), g(MVP, "ex_co_ratio", "mean", ("SND", "BTS_AF"))
    C.append(("Chronotropic incompetence: rate-adaptive pacing", "ESC 2021 (class to verify)", "Peak-activity HR (bpm) / output-need, SND",
              f"{e_o:.0f} / {c_o:.2f}", f"{e_m:.0f} / {c_m:.2f}", "MEETS" if c_o >= c_m - 0.01 else "WORSE than MVP"))
    if g(ours, "pct_av_sync", "mean", ("AVB1", "MobitzI", "MobitzII", "CHB")) is not None:
      s_o, s_m = g(ours, "pct_av_sync", "mean", ("AVB1", "MobitzI", "MobitzII", "CHB")), g(MVP, "pct_av_sync", "mean", ("AVB1", "MobitzI", "MobitzII", "CHB"))
      C.append(("AV block in sinus rhythm: keep AV synchrony (dual chamber)", "ESC 2021 (class to verify)", "AV-synchronous beats, AV-block groups (%)",
              s_o, s_m, "MEETS" if s_o >= s_m - 1 else "WORSE than MVP"))
    if g(ours, "pct_beats_avi_gt300", "mean", ("AVB1",)) is not None:
      a_o, a_m = g(ours, "pct_beats_avi_gt300", "mean", ("AVB1",)), g(MVP, "pct_beats_avi_gt300", "mean", ("AVB1",))
      C.append(("1st-degree AV block with long PR: avoid AV dyssynchrony", "ESC 2021 (PR > 300 ms; class to verify)", "AVB1 beats with AV > 300 ms (%)",
              a_o, a_m, "MEETS (fewer long AV intervals)" if a_o < a_m else "WORSE than MVP"))
    p_o, p_m = g(ours, "n_rr_gt_2", "sum"), g(MVP, "n_rr_gt_2", "sum")
    q_o, q_m = g(ours, "n_rr_gt_3", "sum"), g(MVP, "n_rr_gt_3", "sum")
    C.append(("Bradycardia protection: no pauses", "ESC 2021 pause thresholds (> 3 s)", "Pauses > 2 s / > 3 s (all patient-days)",
              f"{p_o:.0f} / {q_o:.0f}", f"{p_m:.0f} / {q_m:.0f}", "MEETS" if q_o == 0 and p_o <= p_m else "CHECK"))
    l_o, l_m = g(ours, "min_rate_10s", "min"), g(MVP, "min_rate_10s", "min")
    C.append(("Lower rate floor", "programmed lower rate (device)", "Lowest 10-s V rate, worst day (bpm)", l_o, l_m,
              "MEETS (>= 40)" if l_o >= 39.5 else "BELOW 40 bpm"))
    u_o, u_m = g(ours, "max_paced_rate", "max"), g(MVP, "max_paced_rate", "max")
    C.append(("Upper rate limit respected", "device upper rate 130 bpm", "Highest paced V rate (bpm)", u_o, u_m,
              "MEETS" if u_o <= 130.5 else "EXCEEDS"))
    f_o, f_m = g(ours, "max_v_rate_af", "max", ("BTS_AF",)), g(MVP, "max_v_rate_af", "max", ("BTS_AF",))
    C.append(("Atrial tachyarrhythmia: mode switch (no tracking)", "ESC 2021 (class to verify)", "Highest V rate in AF (bpm)",
              f_o, f_m, "MEETS (same as MVP)" if f_o <= f_m + 5 else "HIGHER than MVP"))
    r_o, r_m = g(ours, "pct_time_lowrate_lt50", "mean"), g(MVP, "pct_time_lowrate_lt50", "mean")
    C.append(("Programmed rate within usual clinical range", "usual lower-rate programming >= 50 bpm", "Time with pacing-rate setting < 50 bpm (%)",
              r_o, r_m, "CAUTION (setting < 50 bpm at times; add a 50-bpm floor)" if r_o > 0 else "MEETS"))
    j_o, j_m = g(ours, "rate_jumps_gt10_pm", "mean"), g(MVP, "rate_jumps_gt10_pm", "mean")
    C.append(("Rate stability", "clinical acceptability (no guideline value)", "Rate-setting jumps > 10 bpm per min",
              j_o, j_m, "CAUTION (more abrupt changes than MVP; add slew limit)" if j_o > j_m + 0.05 else "MEETS"))
    h_o, h_m = g(ours, "pct_10s_co_lt80", "mean"), g(MVP, "pct_10s_co_lt80", "mean")
    C.append(("Haemodynamic adequacy", "simulation endpoint", "10-s windows with output < 80% of need (%)", h_o, h_m,
              "BETTER than MVP" if h_o < h_m else "WORSE than MVP"))
    return C


def fmt(x):
    return "-" if x is None else (x if isinstance(x, str) else f"{x:.1f}")


def main():
    replay_check()
    G = [("All indications", None), ("SND", ("SND",)), ("Brady-tachy+AF", ("BTS_AF",)), ("AVB1", ("AVB1",)),
         ("Mobitz I", ("MobitzI",)), ("Mobitz II", ("MobitzII",)), ("CHB", ("CHB",))]
    L = ["# Guideline-oriented safety check (beat-level replay; see ANALYSIS_PLAN.md)", ""]
    allres = {}
    for run, ours, ctrls in [("final_v2", "MPC-PINN (ours)", ["MPC-PINN (ours)", "Micro MPC-PINN (ours)", MVP, "MVP (AVD 400 ms)", "DDDR+AVsearch", "DDDR", "DDD"]),
                             ("confirm4", "PINN+MLP average", ["PINN+MLP average", MVP]),
                             ("realanchored", "MPC-PINN (ours)", ["MPC-PINN (ours)", MVP, "DDDR+AVsearch"])]:
        rows = load(run)
        if not rows or not any(r["ctrl"] == MVP for r in rows) or not any(r["ctrl"] == ours for r in rows): continue
        present = [c for c in ctrls if any(r["ctrl"] == c for r in rows)]
        res = table(rows, present, G)
        allres[run] = dict(table=res, checklist=[list(map(lambda v: v if isinstance(v, str) or v is None else float(v), c)) for c in checklist(rows, ours)])
        L += [f"## {run}: ESC-2021-oriented checklist ({ours} vs {MVP})", "",
              "| Topic | Guideline anchor | Measure | Ours | MVP | Verdict |", "|---|---|---|---|---|---|"]
        for c in checklist(rows, ours):
            L.append("| " + " | ".join(fmt(v) for v in c) + " |")
        L += ["", f"### {run}: all safety endpoints, all indications", "",
              "| Endpoint | " + " | ".join(present) + " | p (ours vs MVP) |", "|---|" + "---|" * (len(present) + 1)]
        for k, lab, h in M:
            p = paired_p(rows, ours, MVP, k) if h == "mean" else None
            L.append(f"| {lab} | " + " | ".join(fmt(res["All indications"].get(c, {}).get(k)) for c in present) + f" | {'-' if p is None else f'{p:.1e}'} |")
        L += ["", f"### {run}: key endpoints per indication (ours / MVP)", "",
              "| Indication | V-pacing % | AV-sync % | AV > 300 ms % | Output < 80% windows % | Peak HR | Pauses > 2 s | Lowest 10-s rate |", "|---|---|---|---|---|---|---|---|"]
        for gname, _ in G[1:]:
            if ours not in res[gname]: continue
            o, m = res[gname][ours], res[gname][MVP]
            vp = lambda c: agg([r for r in rows if r["ctrl"] == c and r["disease"] in dict(G)[gname]], "vpace_pct", "mean")
            L.append(f"| {gname} | {vp(ours):.1f} / {vp(MVP):.1f} | {o['pct_av_sync']:.1f} / {m['pct_av_sync']:.1f} | {o['pct_beats_avi_gt300']:.1f} / {m['pct_beats_avi_gt300']:.1f} | "
                     f"{o['pct_10s_co_lt80']:.1f} / {m['pct_10s_co_lt80']:.1f} | {o['ex_hr']:.0f} / {m['ex_hr']:.0f} | {o['n_rr_gt_2']:.0f} / {m['n_rr_gt_2']:.0f} | {o['min_rate_10s']:.0f} / {m['min_rate_10s']:.0f} |")
        L.append("")
    json.dump(allres, open(os.path.join(OUT, "safety_check.json"), "w"), indent=1, default=float)
    open(os.path.join(OUT, "safety_check.md"), "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
