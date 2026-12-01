"""KROK 3: kwantyzacja int8 + eksport do HLS.

Tworzy w hls/wygenerowane/:
  wagi.h               – wagi i biasy int8/int32 jako stałe C++ (trafią do BRAM/ROM)
  x_test_q.bin         – okna testowe int8, N x 561
  y_test.bin           – prawdziwe etykiety, N x uint8
  logity_wzorzec.bin   – logity z modelu wzorcowego int8, N x 6 x int32
"""
import numpy as np

import config as C
import mlp


def tablica_c(typ, nazwa, a):
    if a.ndim == 1:
        return f"static const {typ} {nazwa}[{len(a)}] = {{{', '.join(map(str, a))}}};\n"
    wiersze = ",\n    ".join("{" + ", ".join(map(str, r)) + "}" for r in a)
    return f"static const {typ} {nazwa}[{a.shape[0]}][{a.shape[1]}] = {{\n    {wiersze}\n}};\n"


def zapisz_naglowek(q, sciezka):
    n_hid, n_in = q["W1"].shape
    tekst = (
        "// WYGENEROWANE przez python/krok3_kwantyzacja.py – nie edytuj ręcznie.\n"
        "#pragma once\n#include <cstdint>\n\n"
        f"// Wymiary sieci: {n_in} -> {n_hid} -> {q['W2'].shape[0]}\n"
        f"static const int64_t REQ_M = {int(q['M'])};      // mnożnik przeskalowania\n"
        f"static const int     REQ_SHIFT = {int(q['SHIFT'])}; // przesunięcie przeskalowania\n\n"
        + tablica_c("int8_t", "W1", q["W1"]) + "\n"
        + tablica_c("int32_t", "B1", q["b1"]) + "\n"
        + tablica_c("int8_t", "W2", q["W2"]) + "\n"
        + tablica_c("int32_t", "B2", q["b2"])
    )
    sciezka.write_text(tekst, encoding="utf-8")


def main():
    m = dict(np.load(C.WYNIKI / "model_float.npz"))
    X, _ = mlp.wczytaj("train")
    Xt, yt = mlp.wczytaj("test")

    q = mlp.kwantyzuj(m, X)
    Xtq = mlp.kwantyzuj_wejscie(Xt)
    logity = mlp.forward_int8(q, Xtq)
    print(f"Mnożnik przeskalowania M = {int(q['M'])}, SHIFT = {int(q['SHIFT'])}")
    print(f"Dokładność int8 (test): {mlp.dokladnosc(logity, yt):.4f}")

    np.savez(C.WYNIKI / "model_int8.npz", **q)

    C.HLS_GEN.mkdir(parents=True, exist_ok=True)
    zapisz_naglowek(q, C.HLS_GEN / "wagi.h")
    Xtq.tofile(C.HLS_GEN / "x_test_q.bin")
    yt.astype(np.uint8).tofile(C.HLS_GEN / "y_test.bin")
    logity.astype(np.int32).tofile(C.HLS_GEN / "logity_wzorzec.bin")
    print(f"Eksport do HLS: {C.HLS_GEN}")


if __name__ == "__main__":
    main()
