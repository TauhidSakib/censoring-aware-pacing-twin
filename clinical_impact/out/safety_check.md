# Guideline-oriented safety check (beat-level replay; see ANALYSIS_PLAN.md)

## final_v2: ESC-2021-oriented checklist (MPC-PINN (ours) vs MVP (AVD 350 ms))

| Topic | Guideline anchor | Measure | Ours | MVP | Verdict |
|---|---|---|---|---|---|
| SND: minimise unnecessary V pacing | ESC 2021, Class I, Level A (verified) | V-pacing in SND + brady-tachy (%) | 7.1 | 21.5 | MEETS (better than MVP) |
| Chronotropic incompetence: rate-adaptive pacing | ESC 2021 (class to verify) | Peak-activity HR (bpm) / output-need, SND | 116 / 0.93 | 126 / 0.89 | MEETS |
| AV block in sinus rhythm: keep AV synchrony (dual chamber) | ESC 2021 (class to verify) | AV-synchronous beats, AV-block groups (%) | 92.8 | 79.2 | MEETS |
| 1st-degree AV block with long PR: avoid AV dyssynchrony | ESC 2021 (PR > 300 ms; class to verify) | AVB1 beats with AV > 300 ms (%) | 10.2 | 32.8 | MEETS (fewer long AV intervals) |
| Bradycardia protection: no pauses | ESC 2021 pause thresholds (> 3 s) | Pauses > 2 s / > 3 s (all patient-days) | 0 / 0 | 0 / 0 | MEETS |
| Lower rate floor | programmed lower rate (device) | Lowest 10-s V rate, worst day (bpm) | 65.7 | 60.4 | MEETS (>= 40) |
| Upper rate limit respected | device upper rate 130 bpm | Highest paced V rate (bpm) | 130.0 | 130.0 | MEETS |
| Atrial tachyarrhythmia: mode switch (no tracking) | ESC 2021 (class to verify) | Highest V rate in AF (bpm) | 188.9 | 193.7 | MEETS (same as MVP) |
| Programmed rate within usual clinical range | usual lower-rate programming >= 50 bpm | Time with pacing-rate setting < 50 bpm (%) | 1.3 | 0.0 | CAUTION (setting < 50 bpm at times; add a 50-bpm floor) |
| Rate stability | clinical acceptability (no guideline value) | Rate-setting jumps > 10 bpm per min | 0.7 | 0.0 | CAUTION (more abrupt changes than MVP; add slew limit) |
| Haemodynamic adequacy | simulation endpoint | 10-s windows with output < 80% of need (%) | 5.1 | 10.0 | BETTER than MVP |

### final_v2: all safety endpoints, all indications

| Endpoint | MPC-PINN (ours) | Micro MPC-PINN (ours) | MVP (AVD 350 ms) | MVP (AVD 400 ms) | DDDR+AVsearch | DDDR | DDD | p (ours vs MVP) |
|---|---|---|---|---|---|---|---|---|
| Pauses > 2 s (total) | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | - |
| Pauses > 3 s (total) | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | - |
| Longest RR (s), worst patient-day | 1.1 | 1.2 | 1.2 | 1.2 | 1.2 | 1.1 | 1.2 | - |
| Lowest 10-s ventricular rate (bpm), worst patient-day | 65.7 | 49.9 | 60.4 | 58.3 | 60.7 | 60.7 | 59.0 | - |
| Beats < 40 bpm (%) | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | - |
| Highest paced V rate (bpm) [upper rate 130] | 130.0 | 130.0 | 130.0 | 130.0 | 130.0 | 130.0 | 130.0 | - |
| Highest V rate during AF (bpm) | 188.9 | 189.8 | 193.7 | 193.7 | 193.7 | 193.7 | 199.7 | - |
| Time with programmed lower rate < 50 bpm (%) | 1.3 | 2.3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.6e-09 |
| Time with programmed AV delay > 300 ms (%) | 1.2 | 0.1 | 48.0 | 48.4 | 0.0 | 0.0 | 0.0 | 5.8e-100 |
| Beats with AV interval > 300 ms (%) | 4.8 | 6.3 | 15.5 | 17.4 | 8.1 | 5.9 | 4.1 | 6.6e-83 |
| AV-synchronous beats (AV 60-300 ms) (%) | 95.2 | 93.7 | 84.5 | 82.6 | 91.9 | 94.1 | 95.9 | 6.6e-83 |
| 10-s windows with output < 80% of need (%) | 5.1 | 9.6 | 10.0 | 10.7 | 9.4 | 9.0 | 29.4 | 2.0e-48 |
| 10-s windows with output < 90% of need (%) | 19.9 | 35.7 | 38.3 | 39.0 | 38.4 | 44.3 | 54.7 | 8.0e-80 |
| Heart rate at peak activity (bpm) | 120.6 | 117.4 | 126.5 | 126.4 | 126.5 | 126.5 | 104.3 | 2.1e-92 |
| Output/need at peak activity | 0.9 | 0.9 | 0.9 | 0.9 | 0.9 | 0.9 | 0.8 | 4.5e-85 |
| Rate jumps > 10 bpm per min | 0.7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.2e-84 |
| AV-delay changes per min | 2.1 | 4.1 | 12.2 | 12.1 | 14.8 | 21.4 | 0.0 | 9.7e-89 |

### final_v2: key endpoints per indication (ours / MVP)

| Indication | V-pacing % | AV-sync % | AV > 300 ms % | Output < 80% windows % | Peak HR | Pauses > 2 s | Lowest 10-s rate |
|---|---|---|---|---|---|---|---|
| SND | 1.1 / 10.3 | 100.0 / 97.8 | 0.0 / 2.2 | 0.5 / 2.4 | 115 / 125 | 0 / 0 | 70 / 60 |
| Brady-tachy+AF | 13.2 / 32.7 | 100.0 / 92.3 | 0.0 / 7.7 | 8.0 / 12.3 | 117 / 126 | 0 / 0 | 70 / 60 |
| AVB1 | 84.7 / 41.0 | 89.8 / 67.2 | 10.2 / 32.8 | 7.2 / 13.4 | 123 / 127 | 0 / 0 | 69 / 64 |
| Mobitz I | 84.3 / 83.4 | 91.9 / 80.6 | 8.1 / 19.4 | 6.8 / 11.5 | 124 / 127 | 0 / 0 | 66 / 61 |
| Mobitz II | 24.7 / 73.2 | 97.9 / 87.3 | 2.1 / 12.7 | 1.2 / 7.5 | 122 / 127 | 0 / 0 | 66 / 62 |
| CHB | 100.0 / 100.0 | 91.6 / 81.6 | 8.4 / 18.4 | 6.8 / 12.8 | 122 / 127 | 0 / 0 | 67 / 63 |

## confirm4: ESC-2021-oriented checklist (PINN+MLP average vs MVP (AVD 350 ms))

| Topic | Guideline anchor | Measure | Ours | MVP | Verdict |
|---|---|---|---|---|---|
| SND: minimise unnecessary V pacing | ESC 2021, Class I, Level A (verified) | V-pacing in SND + brady-tachy (%) | 5.6 | 20.5 | MEETS (better than MVP) |
| Chronotropic incompetence: rate-adaptive pacing | ESC 2021 (class to verify) | Peak-activity HR (bpm) / output-need, SND | 116 / 0.94 | 126 / 0.89 | MEETS |
| AV block in sinus rhythm: keep AV synchrony (dual chamber) | ESC 2021 (class to verify) | AV-synchronous beats, AV-block groups (%) | 91.2 | 78.9 | MEETS |
| 1st-degree AV block with long PR: avoid AV dyssynchrony | ESC 2021 (PR > 300 ms; class to verify) | AVB1 beats with AV > 300 ms (%) | 14.4 | 30.8 | MEETS (fewer long AV intervals) |
| Bradycardia protection: no pauses | ESC 2021 pause thresholds (> 3 s) | Pauses > 2 s / > 3 s (all patient-days) | 0 / 0 | 0 / 0 | MEETS |
| Lower rate floor | programmed lower rate (device) | Lowest 10-s V rate, worst day (bpm) | 65.9 | 60.3 | MEETS (>= 40) |
| Upper rate limit respected | device upper rate 130 bpm | Highest paced V rate (bpm) | 130.0 | 130.0 | MEETS |
| Atrial tachyarrhythmia: mode switch (no tracking) | ESC 2021 (class to verify) | Highest V rate in AF (bpm) | 200.0 | 196.9 | MEETS (same as MVP) |
| Programmed rate within usual clinical range | usual lower-rate programming >= 50 bpm | Time with pacing-rate setting < 50 bpm (%) | 1.4 | 0.0 | CAUTION (setting < 50 bpm at times; add a 50-bpm floor) |
| Rate stability | clinical acceptability (no guideline value) | Rate-setting jumps > 10 bpm per min | 0.5 | 0.0 | CAUTION (more abrupt changes than MVP; add slew limit) |
| Haemodynamic adequacy | simulation endpoint | 10-s windows with output < 80% of need (%) | 5.3 | 10.5 | BETTER than MVP |

### confirm4: all safety endpoints, all indications

| Endpoint | PINN+MLP average | MVP (AVD 350 ms) | p (ours vs MVP) |
|---|---|---|---|
| Pauses > 2 s (total) | 0.0 | 0.0 | - |
| Pauses > 3 s (total) | 0.0 | 0.0 | - |
| Longest RR (s), worst patient-day | 1.1 | 1.2 | - |
| Lowest 10-s ventricular rate (bpm), worst patient-day | 65.9 | 60.3 | - |
| Beats < 40 bpm (%) | 0.0 | 0.0 | - |
| Highest paced V rate (bpm) [upper rate 130] | 130.0 | 130.0 | - |
| Highest V rate during AF (bpm) | 200.0 | 196.9 | - |
| Time with programmed lower rate < 50 bpm (%) | 1.4 | 0.0 | 2.4e-10 |
| Time with programmed AV delay > 300 ms (%) | 2.1 | 48.3 | 5.7e-100 |
| Beats with AV interval > 300 ms (%) | 5.9 | 15.8 | 8.9e-71 |
| AV-synchronous beats (AV 60-300 ms) (%) | 94.1 | 84.2 | 8.9e-71 |
| 10-s windows with output < 80% of need (%) | 5.3 | 10.5 | 2.9e-49 |
| 10-s windows with output < 90% of need (%) | 20.3 | 40.2 | 3.7e-84 |
| Heart rate at peak activity (bpm) | 121.4 | 126.5 | 8.4e-87 |
| Output/need at peak activity | 0.9 | 0.9 | 6.1e-89 |
| Rate jumps > 10 bpm per min | 0.5 | 0.0 | 1.4e-75 |
| AV-delay changes per min | 1.8 | 12.0 | 1.8e-89 |

### confirm4: key endpoints per indication (ours / MVP)

| Indication | V-pacing % | AV-sync % | AV > 300 ms % | Output < 80% windows % | Peak HR | Pauses > 2 s | Lowest 10-s rate |
|---|---|---|---|---|---|---|---|
| SND | 0.1 / 8.7 | 100.0 / 97.9 | 0.0 / 2.1 | 0.4 / 2.3 | 116 / 125 | 0 / 0 | 70 / 60 |
| Brady-tachy+AF | 11.1 / 32.4 | 100.0 / 91.5 | 0.0 / 8.5 | 6.0 / 11.1 | 117 / 126 | 0 / 0 | 70 / 60 |
| AVB1 | 78.2 / 42.7 | 85.6 / 69.2 | 14.4 / 30.8 | 8.4 / 14.7 | 124 / 127 | 0 / 0 | 73 / 64 |
| Mobitz I | 81.5 / 80.9 | 92.5 / 82.9 | 7.5 / 17.1 | 7.3 / 12.2 | 124 / 127 | 0 / 0 | 67 / 65 |
| Mobitz II | 28.1 / 73.4 | 94.8 / 82.6 | 5.2 / 17.4 | 3.0 / 10.4 | 124 / 127 | 0 / 0 | 66 / 61 |
| CHB | 100.0 / 100.0 | 91.8 / 80.9 | 8.2 / 19.1 | 6.8 / 12.3 | 124 / 127 | 0 / 0 | 73 / 64 |

## realanchored: ESC-2021-oriented checklist (MPC-PINN (ours) vs MVP (AVD 350 ms))

| Topic | Guideline anchor | Measure | Ours | MVP | Verdict |
|---|---|---|---|---|---|
| SND: minimise unnecessary V pacing | ESC 2021, Class I, Level A (verified) | V-pacing in SND + brady-tachy (%) | 14.4 | 32.0 | MEETS (better than MVP) |
| Chronotropic incompetence: rate-adaptive pacing | ESC 2021 (class to verify) | Peak-activity HR (bpm) / output-need, SND | 117 / 0.90 | 128 / 0.86 | MEETS |
| Bradycardia protection: no pauses | ESC 2021 pause thresholds (> 3 s) | Pauses > 2 s / > 3 s (all patient-days) | 0 / 0 | 0 / 0 | MEETS |
| Lower rate floor | programmed lower rate (device) | Lowest 10-s V rate, worst day (bpm) | 63.4 | 60.1 | MEETS (>= 40) |
| Upper rate limit respected | device upper rate 130 bpm | Highest paced V rate (bpm) | 130.0 | 130.0 | MEETS |
| Atrial tachyarrhythmia: mode switch (no tracking) | ESC 2021 (class to verify) | Highest V rate in AF (bpm) | 270.1 | 270.1 | MEETS (same as MVP) |
| Programmed rate within usual clinical range | usual lower-rate programming >= 50 bpm | Time with pacing-rate setting < 50 bpm (%) | 0.0 | 0.0 | MEETS |
| Rate stability | clinical acceptability (no guideline value) | Rate-setting jumps > 10 bpm per min | 0.1 | 0.0 | CAUTION (more abrupt changes than MVP; add slew limit) |
| Haemodynamic adequacy | simulation endpoint | 10-s windows with output < 80% of need (%) | 9.6 | 13.3 | BETTER than MVP |

### realanchored: all safety endpoints, all indications

| Endpoint | MPC-PINN (ours) | MVP (AVD 350 ms) | DDDR+AVsearch | p (ours vs MVP) |
|---|---|---|---|---|
| Pauses > 2 s (total) | 0.0 | 0.0 | 0.0 | - |
| Pauses > 3 s (total) | 0.0 | 0.0 | 0.0 | - |
| Longest RR (s), worst patient-day | 1.1 | 1.2 | 1.1 | - |
| Lowest 10-s ventricular rate (bpm), worst patient-day | 63.4 | 60.1 | 60.4 | - |
| Beats < 40 bpm (%) | 0.0 | 0.0 | 0.0 | - |
| Highest paced V rate (bpm) [upper rate 130] | 130.0 | 130.0 | 130.0 | - |
| Highest V rate during AF (bpm) | 270.1 | 270.1 | 270.1 | - |
| Time with programmed lower rate < 50 bpm (%) | 0.0 | 0.0 | 0.0 | - |
| Time with programmed AV delay > 300 ms (%) | 0.0 | 82.3 | 0.0 | 4.5e-47 |
| Beats with AV interval > 300 ms (%) | 0.1 | 7.1 | 0.1 | 1.7e-39 |
| AV-synchronous beats (AV 60-300 ms) (%) | 99.9 | 92.9 | 99.9 | 1.7e-39 |
| 10-s windows with output < 80% of need (%) | 9.6 | 13.3 | 13.9 | 7.1e-23 |
| 10-s windows with output < 90% of need (%) | 24.6 | 38.9 | 44.2 | 1.5e-40 |
| Heart rate at peak activity (bpm) | 117.3 | 127.6 | 127.6 | 5.3e-47 |
| Output/need at peak activity | 0.9 | 0.9 | 0.9 | 2.5e-38 |
| Rate jumps > 10 bpm per min | 0.1 | 0.0 | 0.0 | 6.0e-31 |
| AV-delay changes per min | 1.0 | 4.0 | 8.1 | 1.1e-31 |

### realanchored: key endpoints per indication (ours / MVP)

| Indication | V-pacing % | AV-sync % | AV > 300 ms % | Output < 80% windows % | Peak HR | Pauses > 2 s | Lowest 10-s rate |
|---|---|---|---|---|---|---|---|
| Brady-tachy+AF | 14.4 / 32.0 | 99.9 / 92.9 | 0.1 / 7.1 | 9.6 / 13.3 | 117 / 128 | 0 / 0 | 63 / 60 |
