"""Kwantyzacja int8 i eksport do hw/dane/K<K>/: nagłówki C++ i zestawy wektorów testowych.

Zestawy (każdy: x_<nazwa>.bin int8 N x K, logity_<nazwa>.bin int32 N x 6 z modelu bitowego):
  reczny   - wektor zerowy, wynik sprawdzony ręcznie w test_model.py
  brzegowe - same 127, same -128, naprzemienne, impuls na pierwszej i ostatniej cesze,
             max i min akumulatora (znaki x jak znaki wag jednego neuronu)
  losowe   - N_LOSOWYCH wektorów z całego zakresu int8, ziarno SEED_WEKTORY
  test     - zbiór testowy UCI HAR (+ y_test.bin z etykietami)
"""
import numpy as np

import config as C
import dane
import siec
import trening


def zestawy(q, K, Xtq):
    rng = np.random.default_rng(C.SEED_WEKTORY)
    i = np.arange(K)
    imp_pierwsza = np.zeros(K, np.int8)
    imp_pierwsza[0] = 127
    imp_ostatnia = np.zeros(K, np.int8)
    imp_ostatnia[-1] = 127
    # neuron z największym sum|w|: znaki x zgodne ze znakami wag dają max akumulator, przeciwne min
    j = np.abs(q["W1"].astype(np.int64)).sum(1).argmax()
    max_acc = np.where(q["W1"][j] >= 0, 127, -128)
    min_acc = np.where(q["W1"][j] >= 0, -128, 127)
    brzegowe = np.stack([
        np.full(K, 127), np.full(K, -128),
        np.where(i % 2 == 0, 127, -128), np.where(i % 2 == 0, -128, 127),
        imp_pierwsza, imp_ostatnia, max_acc, min_acc,
    ]).astype(np.int8)
    return {
        "reczny": np.zeros((1, K), np.int8),
        "brzegowe": brzegowe,
        "losowe": rng.integers(-128, 128, (C.N_LOSOWYCH, K)).astype(np.int8),
        "test": Xtq,
    }


def tablica(typ, nazwa, a):
    if a.ndim == 1:
        return f"static const {typ} {nazwa}[{len(a)}] = {{{', '.join(map(str, a))}}};\n"
    wiersze = ",\n    ".join("{" + ", ".join(map(str, r)) + "}" for r in a)
    return f"static const {typ} {nazwa}[{a.shape[0]}][{a.shape[1]}] = {{\n    {wiersze}\n}};\n"


def zapisz_naglowki(q, K, kat):
    (kat / "siec.h").write_text(
        "// wygenerowane przez model/eksport.py\n#pragma once\n"
        f"const int N_IN = {K};\nconst int N_HID = {C.N_HID};\nconst int N_OUT = {C.N_OUT};\n"
        f"const int ZIARNO_WEKTOROW = {C.SEED_WEKTORY};\n"
        f"const int LIMIT_COSIM = {C.LIMIT_COSIM};\n", encoding="utf-8")
    (kat / "wagi.h").write_text(
        "// wygenerowane przez model/eksport.py\n#pragma once\n#include <cstdint>\n\n"
        f"static const int64_t REQ_M = {int(q['M'])};\n"
        f"static const int REQ_SHIFT = {int(q['SHIFT'])};\n\n"
        + tablica("int8_t", "W1", q["W1"]) + tablica("int32_t", "B1", q["b1"])
        + tablica("int8_t", "W2", q["W2"]) + tablica("int32_t", "B2", q["b2"]),
        encoding="utf-8")


def main():
    X, _ = dane.wczytaj("train")
    Xt, yt = dane.wczytaj("test")
    for K in sorted({w["K"] for w in C.WARIANTY.values()}, reverse=True):
        m, cechy = trening.wczytaj_model(K)
        q = siec.kwantyzuj(m, X[:, cechy])
        kat = C.HW_DANE / f"K{K}"
        kat.mkdir(parents=True, exist_ok=True)
        zapisz_naglowki(q, K, kat)
        np.savez(kat / "model_int8.npz", cechy=cechy, **q)
        for nazwa, x in zestawy(q, K, siec.kwantyzuj_wejscie(Xt[:, cechy])).items():
            x.tofile(kat / f"x_{nazwa}.bin")
            siec.forward_int8(q, x).tofile(kat / f"logity_{nazwa}.bin")
        yt.astype(np.uint8).tofile(kat / "y_test.bin")
        print(f"K={K}: eksport do {kat.relative_to(C.ROOT)}, M={int(q['M'])}")


if __name__ == "__main__":
    main()
