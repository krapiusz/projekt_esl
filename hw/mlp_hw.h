#pragma once
#include <cstdint>
#include "siec.h"   // N_IN, N_HID, N_OUT z hw/dane/K<K>/ (ścieżka przez -I)

// liczba jednostek MAC, ustawiana z run.py / run_hls.tcl
#ifndef P
#define P 1
#endif

typedef int32_t acc_t;

int mlp_hw(const int8_t x[N_IN], acc_t logity[N_OUT]);
