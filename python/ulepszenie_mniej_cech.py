"""ULEPSZENIE 3: mniej cech (wybór) a dokładność.

Cechy sortujemy testem ANOVA-F (jak bardzo średnia cechy różni się między
klasami), bierzemy K najlepszych, trenujemy MLP K -> 64 -> 6 od nowa
i patrzymy na dokładność float/int8 oraz zysk w taktach i pamięci.
Wynik: wyniki/mniej_cech.md
"""
import numpy as np

import config as C
import krok4_ocena as ocena
import mlp

K_DO_SPRAWDZENIA = [561, 256, 128, 64, 32, 16]


def anova_f(X, y):
    srednia = X.mean(0)
    miedzy = sum((y == k).sum() * (X[y == k].mean(0) - srednia) ** 2 for k in range(C.N_OUT))
    wewnatrz = sum(((X[y == k] - X[y == k].mean(0)) ** 2).sum(0) for k in range(C.N_OUT))
    return (miedzy / (C.N_OUT - 1)) / (wewnatrz / (len(X) - C.N_OUT) + 1e-12)


def main():
    X, y = mlp.wczytaj("train")
    Xt, yt = mlp.wczytaj("test")
    ranking = np.argsort(-anova_f(X, y))

    L = ["# Mniej cech a dokładność (python/ulepszenie_mniej_cech.py)\n",
         "| K cech | dokładność float | dokładność int8 | takty/okno (P=1) | BRAM18 (szac.) |",
         "|---|---|---|---|---|"]
    for K in K_DO_SPRAWDZENIA:
        wybrane = ranking[:K]
        m = mlp.trenuj(X[:, wybrane], y, log=False)
        q = mlp.kwantyzuj(m, X[:, wybrane])
        acc_f = mlp.dokladnosc(mlp.forward_float(m, Xt[:, wybrane])[0], yt)
        acc_q = mlp.dokladnosc(mlp.forward_int8(q, mlp.kwantyzuj_wejscie(Xt[:, wybrane])), yt)
        wiersz = f"| {K} | {acc_f:.4f} | {acc_q:.4f} | {ocena.takty(1, K)} | {ocena.bram18(1, K)} |"
        print(wiersz)
        L.append(wiersz)

    C.WYNIKI.mkdir(exist_ok=True)
    (C.WYNIKI / "mniej_cech.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Zapisano {C.WYNIKI / 'mniej_cech.md'}")


if __name__ == "__main__":
    main()
