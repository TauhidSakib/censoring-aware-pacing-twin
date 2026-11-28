# Cortex-M4 measurement sheet: FILLED (QEMU emulation)

Measured with QEMU 7.2 emulating an Arm MPS2-AN386 board (Cortex-M4F), Arm GNU toolchain 12.2 (-O2, hard float), instruction counts from QEMU instruction counting (-icount) and a calibrated 25 MHz timer. Energy assumes 10-100 pJ per cycle and CPI 1.0-1.5 (QEMU counts instructions, not cycles). A physical board should confirm.

| # | Measurement | Unit | Measured | Verdict |
|---|---|---|---|---|
| 1 | MCU core clock (assumed for timing) | MHz | 48 | - |
| 2 | Cycles per MPC decision (CPI 1.0-1.5) | cycles | 0.042-0.063 M | WIN |
| 3 | Time per MPC decision at 48 MHz | ms | 0.88-1.32 | WIN |
| 4 | Energy per MPC decision | µJ | 0.42-6.35 | WIN to OK |
| 5 | Energy per learning update (estimated from measured forward cost) | µJ | 1181-17714 | OK to LOSE |
| 6a | Average power, decisions + tables (learning off-device) | µW | 0.72-10.8 | WIN to LOSE |
| 6b | Average power incl. on-device learning | µW | 2.57-38.5 | OK to LOSE |
| 7 | Flash: controller code + twin weights | KB | 5.3 | WIN |
| 8 | RAM: one twin table (+ cache of 4 tables) | KB | 2.8 (11.2) | WIN |
| 9 | Decisions identical to Python reference | % | 100.0 (120/120) | WIN |
| 10 | Twin table max abs error vs Python (q / c) | - | 4.2e-07 / 3.0e-08 s | WIN |
| 11 | Numeric format | - | float32 (hardware FPU) | - |

Operating point (closed-loop simulation): 93.8 beats/min, 23.4 decisions/min, 1.03 table rebuilds/min, 1 learning update per 1,000 beats.
Instructions per minute: decisions 0.99 M, tables 3.33 M, learning 11.08 M
