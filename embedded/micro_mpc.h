#pragma once
int micro_decide(const float *qt, const float *ct, float sig, float iv, float cv, float s, float tA0, float tV0,
                 float prev_r, float prev_a, const float *CR, const float *CA, int nc,
                 const float *zs, const float *u, const float *zc, float r0, float step, int g, const float *hemo);
void hybrid_table(float d, float cp, float ld, const float *TH, const float *W1, const float *B1, const float *W2,
                  const float *B2, const float *W3, const float *B3, float r0, float step, int g,
                  float *q_out, float *c_out);
