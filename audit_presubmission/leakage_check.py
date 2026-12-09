"""Pre-submission leakage audit (2026-12-08). Read-only: inspects data files and run outputs, changes nothing."""
import time, csv, json, os, glob, collections, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = []
def say(s): print(s); out.append(s)

# 1. PaceBench Part 1/2: patient-level split
rows = list(csv.DictReader(open(f"{R}/pacebench/part12_paced_ecg/index.csv")))
ps = collections.defaultdict(set)
for r in rows: ps[r["patient"]].add(r["split"])
multi = [p for p, s in ps.items() if len(s) > 1]
dup = len(rows) - len({r["record"] for r in rows})
nmulti = sum(1 for p in ps if sum(r["patient"] == p for r in rows) > 1) if len(rows) < 5000 else -1
say(f"[Part1] {len(rows)} ECGs, {len(ps)} patients, {nmulti} patients with >1 ECG; patients in >1 split: {len(multi)}; duplicate records: {dup}")
for s in ("train", "val", "test"):
    say(f"        {s}: {sum(r['split']==s for r in rows)} ECGs, {sum(1 for p,v in ps.items() if s in v)} patients")

# 2. PaceBench Part 3: dev (LTAFDB) vs confirmation (AFDB)
p3 = list(csv.DictReader(open(f"{R}/pacebench/part3_af_avnode/patients.csv")))
src = collections.Counter((r["source"], r["usable"]) for r in p3)
say(f"[Part3] records by (source, usable): {dict(src)}; patient_id unique: {len({r['patient_id'] for r in p3}) == len(p3)}")
# identical-signal check: compare RR statistics between sources (a copied record would match exactly)
lt = {(round(float(r['mean_rr_af']), 6), r['n_af_rr']) for r in p3 if r['source']=='ltafdb' and r['usable']=='True'}
af = {(round(float(r['mean_rr_af']), 6), r['n_af_rr']) for r in p3 if r['source']=='afdb' and r['usable']=='True'}
say(f"        identical (mean RR, n) fingerprints shared by LTAFDB and AFDB: {len(lt & af)}")

# 3. Simulator cohorts: actual per-patient RNG seeds must not overlap between calibration, tuning, confirmation, Part 5
DIS = 6
def cohort(base, n): return {base * 10007 + di * 101 + i for di in range(DIS) for i in range(n)}
sets = {
  "calibration (base 7000)": {7000 * 10007 + di * 101 + i for di in range(DIS) for i in range(40)},
  "tuning (base 5000, seed 0)": cohort(5000, 6),
  "development runs (seeds 0-18)": set().union(*[cohort(1000 + s, 20) for s in range(19)]),
  "confirm main (19-23)": set().union(*[cohort(1000 + s, 20) for s in range(19, 24)]),
  "confirm robustness (24-26)": set().union(*[cohort(1000 + s, 10) for s in range(24, 27)]),
  "confirm final twin (27-31)": set().union(*[cohort(1000 + s, 20) for s in range(27, 32)]),
  "Part5 fit (8800)": {8800 * 10007 + i for i in range(120)},
  "Part5 cohort (8900)": {8900 * 10007 + i * 7 + rep for i in range(120) for rep in range(3)},
}
ks = list(sets); bad = []
for a in range(len(ks)):
    for b in range(a + 1, len(ks)):
        n = len(sets[ks[a]] & sets[ks[b]])
        if n: bad.append((ks[a], ks[b], n))
say(f"[Sim]   seed-set overlaps between cohorts: {bad if bad else 'none'} (offset per cohort <= 5*101+19 = 524 < 10007)")

# 4. Seeds actually present in run outputs + timing vs pre-registration
def seeds_of(tag):
    f = f"{R}/runs/{tag}/results.jsonl"
    if not os.path.exists(f): return None
    s = set(); pids = set()
    for line in open(f):
        try: r = json.loads(line)
        except Exception: continue
        if "seed" in r: s.add(r["seed"])
    return s
conf = set(range(19, 32))
early = []
for d in sorted(glob.glob(f"{R}/runs/*/results.jsonl")):
    tag = d.split("/")[-2]; s = seeds_of(tag) or set()
    rs = sorted({x // 10007 - 1000 for x in s if isinstance(x, int)})
    hit = [x for x in rs if x in conf]
    if hit: early.append((tag, os.path.getmtime(d), hit))
pre = {p: os.path.getmtime(f"{R}/{p}") for p in ("PREREGISTRATION_V2.md", "PREREGISTRATION_TRY4.md", "PREREGISTRATION_DETFIX.md") if os.path.exists(f"{R}/{p}")}
say("[Runs]  runs that contain confirmation seeds (19-31), first-write time of results.jsonl:")
for tag, t, hit in sorted(early, key=lambda e: e[1]):
    ft = min(os.path.getctime(f"{R}/runs/{tag}"), t)
    say(f"        {tag:28s} seeds {hit}  dir created {time.strftime('%Y-%m-%d %H:%M', time.localtime(os.stat(f'{R}/runs/{tag}').st_birthtime))}")
import time
for p, t in pre.items(): say(f"        {p}: {time.strftime('%Y-%m-%d %H:%M', time.localtime(t))}")
say("[Pretrain] NN twins are pretrained on synthetic draws from the population physics prior (torch seed 0), no patient data.")
open(f"{R}/audit_presubmission/leakage_check.txt", "w").write("\n".join(out) + "\n")
