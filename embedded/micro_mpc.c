/* Micro twin-MPC for an implantable pacemaker: C port of pacing/controllers.py (MPC, H=4, S=2, local=True)
 * and of the hybrid PINN twin's prediction table (pacing/twin.py, Hybrid with history inputs). float32 only. */
#include <math.h>
#include "micro_mpc.h"

#define H 4
#define S 2
static const float URI_S = 60.0f / 130.0f;

static inline float interp(const float *tab, float R, float r0, float step, int g) {
    float x = (R - r0) / step;
    if (x <= 0.0f) return tab[0];
    if (x >= (float)(g - 1)) return tab[g - 1];
    int i = (int)x;
    float f = x - (float)i;
    return tab[i] + (tab[i + 1] - tab[i]) * f;
}

static inline float stroke_volume(float RR, float AV, int vpaced, float d, const float *hemo) {
    float syst = 0.32f - 0.10f * d;
    float tf = RR - syst;
    if (tf < 0.02f) tf = 0.02f;
    float fill = 1.0f - expf(-tf / hemo[3]);
    float kick = 0.0f;
    if (AV > 0.04f && AV < 0.45f) { float z = (AV - 0.15f) / 0.10f; kick = hemo[1] * expf(-z * z); }
    float sync = vpaced ? 1.0f - hemo[2] : 1.0f;
    return hemo[0] * fill * (1.0f + kick) * sync * (1.0f + 0.3f * d);
}

int micro_decide(const float *qt, const float *ct, float sig, float iv, float cv, float s, float tA0, float tV0,
                 float prev_r, float prev_a, const float *CR, const float *CA, int nc,
                 const float *zs, const float *u, const float *zc, float r0, float step, int g, const float *hemo) {
    const float need = 76.0f * (1.0f + s);
    int best = 0;
    float bestJ = 1e30f;
    for (int k = 0; k < nc; k++) {
        float J = 0.0f;
        for (int j = 0; j < S; j++) {
            float tA = tA0, tV = tV0, sv_sum = 0.0f, t_sum = 0.0f, vp = 0.0f, pulses = 0.0f;
            for (int h = 0; h < H; h++) {
                int ix = h * S + j;
                float ts = tA + iv * expf(cv * zs[ix]);
                float tp = tA + 60.0f / CR[k];
                int aP = ts >= tp;
                float tAn = aP ? tp : ts;
                float R = tAn - tV;
                float q = interp(qt + (aP ? g : 0), R, r0, step, g);
                float c = interp(ct + (aP ? g : 0), R, r0, step, g) + sig * zc[ix];
                int cond = u[ix] < q;
                float window = tAn + CA[k];
                if (tV + URI_S > window) window = tV + URI_S;
                int vs = cond && (tAn + c < window);
                float tVn = vs ? tAn + c : window;
                float RR = tVn - tV;
                sv_sum += stroke_volume(RR, tVn - tAn, !vs, s, hemo);
                t_sum += RR;
                vp += vs ? 0.0f : 1.0f;
                pulses += (vs ? 0.0f : 1.0f) + (aP ? 1.0f : 0.0f);
                tA = tAn; tV = tVn;
            }
            float ratio = sv_sum * 60.0f / t_sum / need;
            float Jj = 30.0f * fmaxf(0.0f, 1.0f - ratio) + vp / H + 0.004f * pulses * 60.0f / t_sum
                     + 3.0f * fmaxf(0.0f, ratio - 1.10f);
            J += Jj / S;
        }
        J += 0.01f * (fabsf(CR[k] - prev_r) / 5.0f + fabsf(CA[k] - prev_a) / 0.05f);
        if (J < bestJ) { bestJ = J; best = k; }
    }
    return best;
}

static inline float softplusf(float x) { return x > 20.0f ? x : log1pf(expf(x)); }
static inline float sigmoidf(float x) { return 1.0f / (1.0f + expf(-x)); }
static inline float logsigmoidf(float x) { return x > 0.0f ? -log1pf(expf(-x)) : x - log1pf(expf(x)); }

void hybrid_table(float d, float cp, float ld, const float *TH, const float *W1, const float *B1, const float *W2,
                  const float *B2, const float *W3, const float *B3, float r0, float step, int g,
                  float *q_out, float *c_out) {
    float c_min = 0.05f + softplusf(TH[0]), c_a = softplusf(TH[1]), c_tau = 0.03f + softplusf(TH[2]);
    float erp = 0.10f + softplusf(TH[3]), erp_w = 0.005f + softplusf(TH[4]);
    float lp = log1pf(-sigmoidf(TH[5])), aut = 0.6f * sigmoidf(TH[6]), off = TH[7];
    float h1[24], h2[24];
    for (int a = 0; a < 2; a++) {
        for (int i = 0; i < g; i++) {
            float R = r0 + step * (float)i;
            float c0 = c_min * (1.0f - aut * d) + off * (float)a + c_a * expf(-R / c_tau);
            float lq0 = logsigmoidf((R - erp * (1.0f - 0.5f * aut * d)) / erp_w) + lp;
            float f[5] = {(R - 0.6f) / 0.4f, (d - 0.4f) / 0.3f, 2.0f * (float)a - 1.0f, (cp - 0.2f) / 0.1f, ld / 0.3f};
            for (int n = 0; n < 24; n++) {
                float z = B1[n];
                for (int m = 0; m < 5; m++) z += W1[n * 5 + m] * f[m];
                h1[n] = tanhf(z);
            }
            for (int n = 0; n < 24; n++) {
                float z = B2[n];
                for (int m = 0; m < 24; m++) z += W2[n * 24 + m] * h1[m];
                h2[n] = tanhf(z);
            }
            float r[2];
            for (int n = 0; n < 2; n++) {
                float z = B3[n];
                for (int m = 0; m < 24; m++) z += W3[n * 24 + m] * h2[m];
                r[n] = z;
            }
            float q0 = expf(lq0);
            if (q0 > 1.0f - 1e-6f) q0 = 1.0f - 1e-6f;
            float z0 = lq0 - log1pf(-q0);
            c_out[a * g + i] = c0 + 0.15f * tanhf(r[0]);
            q_out[a * g + i] = expf(logsigmoidf(z0 + 3.0f * tanhf(r[1])));
        }
    }
}
