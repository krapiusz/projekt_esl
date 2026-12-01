// Akcelerator MLP 561 -> 64 -> 6 (int8) dla rozpoznawania aktywności (UCI HAR).
#pragma once
#include <cstdint>

// P = liczba jednostek MAC pracujących równolegle.
//   P = 1  -> WARIANT 0 (jedna jednostka MAC z potokiem)
//   P > 1  -> ULEPSZENIE 1 (ustawiane w run_hls.tcl albo -DP=4 przy kompilacji)
#ifndef P
#define P 1
#endif

const int N_IN  = 561;  // cechy na okno
const int N_HID = 64;   // neurony warstwy ukrytej
const int N_OUT = 6;    // klasy aktywności

typedef int32_t acc_t;  // akumulator MAC (max |acc| ~ 561*127*127 < 2^24)

// Funkcja szczytowa (top) – z niej Vitis HLS robi układ.
//   x      – wejście: okno 561 cech int8
//   logity – wyjście: 6 logitów int32 (do weryfikacji)
//   zwraca – numer klasy 0..5
int mlp_hw(const int8_t x[N_IN], acc_t logity[N_OUT]);
