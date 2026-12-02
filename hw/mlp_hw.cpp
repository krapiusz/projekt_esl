#include "mlp_hw.h"
#include "wagi.h"

template <int NI, int NO>
static void warstwa(const int8_t x[NI], const int8_t W[NO][NI],
                    const int32_t b[NO], acc_t y[NO]) {
#pragma HLS INLINE
NEURON:
    for (int o = 0; o < NO; o++) {
        acc_t acc = b[o];
    WEJSCIE:
        for (int i = 0; i < NI; i += P) {
#pragma HLS PIPELINE II=1
            acc_t suma = 0;
        MAC:
            for (int k = 0; k < P; k++) {
#pragma HLS UNROLL
                if (i + k < NI) suma += (acc_t)W[o][i + k] * (acc_t)x[i + k];
            }
            acc += suma;
        }
        y[o] = acc;
    }
}

int mlp_hw(const int8_t x[N_IN], acc_t logity[N_OUT]) {
#if P > 1
#pragma HLS ARRAY_PARTITION variable=x  cyclic factor=P dim=1
#pragma HLS ARRAY_PARTITION variable=W1 cyclic factor=P dim=2
#pragma HLS ARRAY_PARTITION variable=W2 cyclic factor=P dim=2
#endif
    acc_t acc1[N_HID];
    warstwa<N_IN, N_HID>(x, W1, B1, acc1);

    int8_t h[N_HID];
#if P > 1
#pragma HLS ARRAY_PARTITION variable=h cyclic factor=P dim=1
#endif
SKALOWANIE:
    for (int j = 0; j < N_HID; j++) {
#pragma HLS PIPELINE II=1
        acc_t a = acc1[j] > 0 ? acc1[j] : 0;   // ReLU
        int64_t t = ((int64_t)a * REQ_M + (1LL << (REQ_SHIFT - 1))) >> REQ_SHIFT;
        h[j] = (int8_t)(t > 127 ? 127 : t);
    }

    warstwa<N_HID, N_OUT>(h, W2, B2, logity);

    int klasa = 0;
ARGMAX:
    for (int k = 1; k < N_OUT; k++) {
        if (logity[k] > logity[klasa]) klasa = k;
    }
    return klasa;
}
