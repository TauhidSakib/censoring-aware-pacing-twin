# Battery longevity: ours vs MVP 350 ms (model-based)

Base case 2.5 V / 0.4 ms / 500 Ohm, output efficiency 0.7, housekeeping 7 uA, 1.0 Ah. MVP algorithm cost assumed inside housekeeping.
Sensitivity range = min..max of the paired difference over 3^5 x 2 device/lead/battery/algorithm-power settings.

| Comparison | Group | Pulses/min ours vs MVP | Years ours vs MVP | Difference (months) | Sensitivity (years) | Patient-days longer |
|---|---|---|---|---|---|---|
| Twin-MPC full (pulses only; not implantable) | All | 113 vs 99 | 9.6 vs 9.9 | -3.4 | -0.52 to -0.07 | 45% |
| Twin-MPC full (pulses only; not implantable) | SND | 92 vs 98 | 10.0 vs 9.8 | +2.8 | +0.05 to +0.41 | 52% |
| Twin-MPC full (pulses only; not implantable) | Brady-tachy+AF | 81 vs 97 | 10.5 vs 9.8 | +8.1 | +0.13 to +1.21 | 94% |
| Twin-MPC full (pulses only; not implantable) | AVB1 | 150 vs 66 | 8.3 vs 11.3 | -36.9 | -5.37 to -0.67 | 5% |
| Twin-MPC full (pulses only; not implantable) | Mobitz I | 139 vs 106 | 8.6 vs 9.5 | -11.4 | -1.59 to -0.25 | 23% |
| Twin-MPC full (pulses only; not implantable) | Mobitz II | 47 vs 99 | 12.5 vs 9.8 | +31.9 | +0.45 to +5.34 | 98% |
| Twin-MPC full (pulses only; not implantable) | CHB | 171 vs 126 | 7.5 vs 8.8 | -15.1 | -2.11 to -0.33 | 0% |
| Micro MPC, measured board power | All | 109 vs 99 | 7.4 vs 9.9 | -29.4 | -8.42 to -0.73 | 1% |
| Micro MPC, measured board power | SND | 92 vs 98 | 7.7 vs 9.8 | -25.0 | -8.16 to -0.47 | 0% |
| Micro MPC, measured board power | Brady-tachy+AF | 79 vs 97 | 8.1 vs 9.8 | -21.4 | -7.99 to -0.24 | 0% |
| Micro MPC, measured board power | AVB1 | 138 vs 66 | 6.7 vs 11.3 | -55.2 | -10.29 to -2.12 | 0% |
| Micro MPC, measured board power | Mobitz I | 133 vs 106 | 6.8 vs 9.5 | -32.2 | -8.50 to -0.93 | 0% |
| Micro MPC, measured board power | Mobitz II | 65 vs 99 | 8.5 vs 9.8 | -16.5 | -7.69 to +0.17 | 4% |
| Micro MPC, measured board power | CHB | 144 vs 126 | 6.6 vs 8.8 | -26.2 | -7.88 to -0.67 | 0% |
| Micro MPC, optimised forecast | All | 109 vs 99 | 9.0 vs 9.9 | -10.5 | -3.37 to -0.27 | 28% |
| Micro MPC, optimised forecast | SND | 92 vs 98 | 9.4 vs 9.8 | -4.7 | -2.91 to +0.05 | 25% |
| Micro MPC, optimised forecast | Brady-tachy+AF | 79 vs 97 | 9.9 vs 9.8 | +1.0 | -2.54 to +0.88 | 56% |
| Micro MPC, optimised forecast | AVB1 | 138 vs 66 | 8.0 vs 11.3 | -40.1 | -6.17 to -0.92 | 0% |
| Micro MPC, optimised forecast | Mobitz I | 133 vs 106 | 8.1 vs 9.5 | -16.6 | -3.79 to -0.55 | 2% |
| Micro MPC, optimised forecast | Mobitz II | 65 vs 99 | 10.6 vs 9.8 | +8.7 | -2.02 to +2.08 | 80% |
| Micro MPC, optimised forecast | CHB | 144 vs 126 | 7.8 vs 8.8 | -11.7 | -3.30 to -0.36 | 7% |
| DDDR+AV search | All | 109 vs 99 | 9.5 vs 9.9 | -4.8 | -0.72 to -0.08 | 16% |
| DDDR+AV search | SND | 106 vs 98 | 9.5 vs 9.8 | -3.5 | -0.51 to -0.06 | 6% |
| DDDR+AV search | Brady-tachy+AF | 108 vs 97 | 9.4 vs 9.8 | -5.0 | -0.72 to -0.09 | 0% |
| DDDR+AV search | AVB1 | 101 vs 66 | 9.8 vs 11.3 | -18.2 | -2.78 to -0.29 | 1% |
| DDDR+AV search | Mobitz I | 110 vs 106 | 9.3 vs 9.5 | -2.0 | -0.29 to -0.04 | 8% |
| DDDR+AV search | Mobitz II | 100 vs 99 | 9.8 vs 9.8 | -0.3 | -0.04 to -0.01 | 33% |
| DDDR+AV search | CHB | 126 vs 126 | 8.8 vs 8.8 | -0.0 | -0.00 to -0.00 | 47% |
| Final model (pulses only) | All | 114 vs 98 | 9.5 vs 9.9 | -4.3 | -0.63 to -0.12 | 42% |
| Final model (pulses only) | SND | 91 vs 97 | 10.1 vs 9.9 | +2.4 | +0.04 to +0.35 | 45% |
| Final model (pulses only) | Brady-tachy+AF | 80 vs 98 | 10.6 vs 9.8 | +9.3 | +0.15 to +1.38 | 93% |
| Final model (pulses only) | AVB1 | 149 vs 69 | 8.3 vs 11.3 | -35.7 | -5.22 to -0.64 | 3% |
| Final model (pulses only) | Mobitz I | 135 vs 105 | 8.7 vs 9.5 | -9.9 | -1.38 to -0.22 | 24% |
| Final model (pulses only) | Mobitz II | 53 vs 95 | 12.1 vs 10.0 | +25.3 | +0.36 to +4.23 | 87% |
| Final model (pulses only) | CHB | 178 vs 125 | 7.4 vs 8.8 | -17.5 | -2.45 to -0.39 | 0% |
| Real-anchored twin-MPC (pulses only) | All | 82 vs 97 | 10.5 vs 9.9 | +7.5 | +0.13 to +1.11 | 79% |
| Real-anchored twin-MPC (pulses only) | Brady-tachy+AF | 82 vs 97 | 10.5 vs 9.9 | +7.5 | +0.13 to +1.11 | 79% |