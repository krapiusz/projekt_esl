"""KROK 2: trenuje MLP 561 -> 64 -> 6 (float) i zapisuje wyniki/model_float.npz."""
import time

import numpy as np

import config as C
import mlp


def main():
    X, y = mlp.wczytaj("train")
    Xt, yt = mlp.wczytaj("test")
    print(f"Trening na {len(X)} oknach, test na {len(Xt)} oknach")

    t0 = time.time()
    m = mlp.trenuj(X, y)
    print(f"Czas treningu: {time.time() - t0:.1f} s")

    acc = mlp.dokladnosc(mlp.forward_float(m, Xt)[0], yt)
    print(f"Dokładność float (test): {acc:.4f}")

    C.WYNIKI.mkdir(exist_ok=True)
    np.savez(C.WYNIKI / "model_float.npz", **m)
    print(f"Zapisano {C.WYNIKI / 'model_float.npz'}")


if __name__ == "__main__":
    main()
