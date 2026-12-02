"""Trening float dla każdego K z WARIANTY. Wagi lądują w model/wagi/ i są w repo."""
import numpy as np

import config as C
import dane
import siec


def sciezka(K):
    return C.WAGI / f"float_K{K}.npz"


def wczytaj_model(K):
    m = dict(np.load(sciezka(K)))
    return m, m.pop("cechy")


def main(od_nowa=False):
    X, y = dane.wczytaj("train")
    Xt, yt = dane.wczytaj("test")
    C.WAGI.mkdir(parents=True, exist_ok=True)
    for K in sorted({w["K"] for w in C.WARIANTY.values()}, reverse=True):
        if sciezka(K).exists() and not od_nowa:
            print(f"K={K}: jest {sciezka(K).name}, pomijam trening")
            continue
        cechy = siec.wybrane_cechy(X, y, K)
        m = siec.trenuj(X[:, cechy], y)
        acc = (siec.forward_float(m, Xt[:, cechy])[0].argmax(1) == yt).mean()
        print(f"K={K}: dokładność float (test) {acc:.4f}")
        np.savez(sciezka(K), cechy=cechy, **m)


if __name__ == "__main__":
    main(od_nowa=True)
