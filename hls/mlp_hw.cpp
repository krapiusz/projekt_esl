// Akcelerator MLP – każdy krok odpowiada linijce w python/mlp.py::forward_int8.
#include "mlp_hw.h"
#include "wygenerowane/wagi.h"   // W1, B1, W2, B2, REQ_M, REQ_SHIFT (z krok3_kwantyzacja.py)

// Warstwa gęsta: y[o] = b[o] + sum_i W[o][i] * x[i]
// Pętla INPUT jest potokiem (II=1): co takt wchodzi P nowych iloczynów.
// Dla P=1 to dokładnie jedna jednostka MAC z potokiem (wariant 0).
template <int NI, int NO>
static void warstwa(const int8_t x[NI], const int8_t W[NO][NI],
                    const int32_t b[NO], acc_t y[NO]) {
#pragma HLS INLINE
NEURON:
    for (int o = 0; o < NO; o++) {
        acc_t acc = b[o];
    INPUT:
        for (int i = 0; i < NI; i += P) {
#pragma HLS PIPELINE II=1
            acc_t suma = 0;
        MAC:
            for (int k = 0; k < P; k++) {      // P równoległych mnożarek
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
    // P banków pamięci, żeby P mnożarek mogło czytać wagi w tym samym takcie.
#pragma HLS ARRAY_PARTITION variable=x  cyclic factor=P dim=1
#pragma HLS ARRAY_PARTITION variable=W1 cyclic factor=P dim=2
#pragma HLS ARRAY_PARTITION variable=W2 cyclic factor=P dim=2
#endif

    // --- warstwa 1: 561 -> 64 -------------------------------------------------
    acc_t acc1[N_HID];
    warstwa<N_IN, N_HID>(x, W1, B1, acc1);

    // --- ReLU + przeskalowanie do int8 ---------------------------------------
    int8_t h[N_HID];
#if P > 1
#pragma HLS ARRAY_PARTITION variable=h cyclic factor=P dim=1
#endif
RESKALUJ:
    for (int j = 0; j < N_HID; j++) {
#pragma HLS PIPELINE II=1
        acc_t a = acc1[j] > 0 ? acc1[j] : 0;                           // ReLU
        int64_t t = ((int64_t)a * REQ_M + (1LL << (REQ_SHIFT - 1))) >> REQ_SHIFT;
        h[j] = (int8_t)(t > 127 ? 127 : t);                            // nasycenie
    }

    // --- warstwa 2: 64 -> 6 ---------------------------------------------------
    warstwa<N_HID, N_OUT>(h, W2, B2, logity);

    // --- decyzja: argmax ------------------------------------------------------
    int klasa = 0;
ARGMAX:
    for (int k = 1; k < N_OUT; k++) {
        if (logity[k] > logity[klasa]) klasa = k;
    }
    return klasa;
}
