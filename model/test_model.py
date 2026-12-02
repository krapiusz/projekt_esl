"""Testy modelu bitowego. Uruchamiane przez run.py, log w results/logi/test_model.log.

1. wektor ręczny: wynik dla x = 0 liczony pętlami, niezależnie od forward_int8
2. brzegowe: przechodzą przez nasycenie (h = 127), akumulator mieści się w int32
3. int8 a float: dokładność różni się o najwyżej TOLERANCJA_INT8, liczba wyników się zgadza
4. specyfikacja: dokładność int8 >= MIN_DOKLADNOSC
5. eksport: pliki w hw/dane zgadzają się z modelem (to z nimi porównuje się układ)
"""
import numpy as np

import config as C
import dane
import siec
import trening


def wynik_recznie(q):
    """x = 0, więc acc1 = b1. Wszystko na int-ach Pythona, bez numpy."""
    h = []
    for b in q["b1"]:
        a = max(int(b), 0)
        h.append(min((a * int(q["M"]) + (1 << (int(q["SHIFT"]) - 1))) >> int(q["SHIFT"]), 127))
    return [sum(int(w) * hj for w, hj in zip(q["W2"][k], h)) + int(q["b2"][k])
            for k in range(C.N_OUT)]


def wczytaj_bin(kat, nazwa, typ, kolumny):
    return np.fromfile(kat / nazwa, dtype=typ).reshape(-1, kolumny)


def testuj_wariant(K, X, y, Xt, yt):
    m, cechy = trening.wczytaj_model(K)
    q = siec.kwantyzuj(m, X[:, cechy])
    kat = C.HW_DANE / f"K{K}"
    wyniki = []

    def sprawdz(nazwa, warunek, opis):
        wyniki.append(bool(warunek))
        print(f"  [{'OK ' if warunek else 'BŁĄD'}] K={K} {nazwa}: {opis}")

    x0 = np.zeros((1, K), np.int8)
    sprawdz("ręczny", siec.forward_int8(q, x0)[0].tolist() == wynik_recznie(q),
            "x=0, logity zgodne z rachunkiem ręcznym")

    xb = wczytaj_bin(kat, "x_brzegowe.bin", np.int8, K)
    nasycone = int((siec.warstwa_ukryta(q, xb) == 127).sum())
    sprawdz("brzegowe", nasycone > 0, f"{len(xb)} wektorów, {nasycone} neuronów w nasyceniu")
    acc_max = int(np.abs(xb.astype(np.int64) @ q["W1"].astype(np.int64).T + q["b1"]).max())
    sprawdz("akumulator", acc_max < 2 ** 31,
            f"max |acc1| = {acc_max} ({acc_max.bit_length() + 1} bitów ze znakiem, mamy 32)")

    pred_f = siec.forward_float(m, Xt[:, cechy])[0].argmax(1)
    pred_q = siec.forward_int8(q, siec.kwantyzuj_wejscie(Xt[:, cechy])).argmax(1)
    acc_f, acc_q = (pred_f == yt).mean(), (pred_q == yt).mean()
    sprawdz("liczba wyników", len(pred_q) == len(yt) == 2947, f"{len(pred_q)} decyzji")
    sprawdz("int8 a float", abs(acc_f - acc_q) <= C.TOLERANCJA_INT8,
            f"float {acc_f:.4f}, int8 {acc_q:.4f}, zgodność decyzji {(pred_f == pred_q).mean():.4f}")
    sprawdz("specyfikacja", acc_q >= C.MIN_DOKLADNOSC, f"int8 {acc_q:.4f} >= {C.MIN_DOKLADNOSC}")

    zgodne = all(
        np.array_equal(siec.forward_int8(q, wczytaj_bin(kat, f"x_{z}.bin", np.int8, K)),
                       wczytaj_bin(kat, f"logity_{z}.bin", np.int32, C.N_OUT))
        for z in ["reczny", "brzegowe", "losowe", "test"])
    sprawdz("eksport", zgodne, f"hw/dane/K{K} zgodne z modelem (ziarno {C.SEED_WEKTORY})")
    return all(wyniki)


def main():
    X, y = dane.wczytaj("train")
    Xt, yt = dane.wczytaj("test")
    ok = all([testuj_wariant(K, X, y, Xt, yt)
              for K in sorted({w["K"] for w in C.WARIANTY.values()}, reverse=True)])
    print("TESTY MODELU:", "OK" if ok else "BŁĄD")
    return ok


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
