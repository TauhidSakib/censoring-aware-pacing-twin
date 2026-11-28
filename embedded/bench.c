/* Cortex-M4 benchmark of the micro twin-MPC under QEMU (mps2-an386) with -icount: instruction counts are
 * measured with SysTick, calibrated against a loop of known instruction count. Output via semihosting. */
#include <stdio.h>
#include <math.h>
#include <stdint.h>
#include "micro_mpc.h"
#include "vectors.h"
/* CMSDK APB timer 0 on the MPS2 board: 32-bit down counter clocked by PCLK */
#define T0_CTRL   (*(volatile uint32_t *)0x40000000)
#define T0_VALUE  (*(volatile uint32_t *)0x40000004)
#define T0_RELOAD (*(volatile uint32_t *)0x40000008)
void SysTick_Handler(void) {}
static uint64_t ticks(void) { return (uint64_t)(0xFFFFFFFFu - T0_VALUE); }
static void loop_known(uint32_t n) {           /* exactly 2 instructions per iteration */
    __asm volatile("1: subs %0, %0, #1\n bne 1b\n" : "+r"(n) :: "cc");
}
static float qbuf[360], cbuf[360];
int main(void) {
    T0_RELOAD = 0xFFFFFFFFu; T0_VALUE = 0xFFFFFFFFu; T0_CTRL = 1;   /* free-running 32-bit timer */
    uint64_t t0 = ticks(); loop_known(1000000); uint64_t t1 = ticks();
    double ins_per_tick = 2000000.0 / (double)(t1 - t0);
    printf("calibration: 2,000,000 instructions = %llu timer ticks -> %.3f instructions/tick\n",
           (unsigned long long)(t1 - t0), ins_per_tick);
    /* hybrid twin table (360 points) vs Python reference */
    double tab_ins = 0; float qerr = 0, cerr = 0;
    for (int t = 0; t < 3; t++) {
        uint64_t a = ticks();
        hybrid_table(TIN[t][0], TIN[t][1], TIN[t][2], TH, W1, B1, W2, B2, W3, B3, R0, RSTEP, G, qbuf, cbuf);
        uint64_t b = ticks();
        tab_ins += (double)(b - a) * ins_per_tick;
        for (int i = 0; i < 360; i++) {
            float e1 = fabsf(qbuf[i] - TREF_Q[t][i]), e2 = fabsf(cbuf[i] - TREF_C[t][i]);
            if (e1 > qerr) qerr = e1;
            if (e2 > cerr) cerr = e2;
        }
    }
    printf("twin table: %.0f instructions per 360-point table; max |q err| %.2e, max |c err| %.2e s\n",
           tab_ins / 3, (double)qerr, (double)cerr);
    /* micro MPC decisions vs Python reference */
    int match = 0; double sum = 0, mx = 0;
    for (int n = 0; n < NDEC; n++) {
        uint64_t a = ticks();
        int k = micro_decide(QT[n], CT[n], SC[n][0], SC[n][1], SC[n][2], SC[n][3], SC[n][4], SC[n][5], SC[n][6],
                             SC[n][7], CRR[n], CAA[n], NC[n], ZS[n], UU[n], ZC[n], R0, RSTEP, G, HEMO);
        uint64_t b = ticks();
        double ins = (double)(b - a) * ins_per_tick;
        sum += ins; if (ins > mx) mx = ins;
        printf("DEC %d ins=%.0f nc=%d k=%d kref=%d\n", n, ins, NC[n], k, KREF[n]);
        match += (k == KREF[n]);
    }
    printf("micro MPC: %d decisions, mean %.0f instructions, max %.0f instructions per decision\n", NDEC, sum / NDEC, mx);
    printf("decision agreement with Python reference: %d / %d (%.1f%%)\n", match, NDEC, 100.0 * match / NDEC);
    printf("RESULT tab_ins=%.0f dec_mean=%.0f dec_max=%.0f match=%d n=%d qerr=%.3e cerr=%.3e\n",
           tab_ins / 3, sum / NDEC, mx, match, NDEC, (double)qerr, (double)cerr);
    return 0;
}
