"""Ile cech jest naprawdę potrzebne? Trening K -> 64 -> 6 dla kilku K.

Cechy wybierane rankingiem ANOVA-F na zbiorze treningowym.
Wynik: results/mniej_cech.md i results/wykres_mniej_cech.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config as C
import dane
import prototyp
import siec

K_LISTA = [561, 256, 128, 64, 32, 16]


def main():
    X, y = dane.wczytaj("train")
    Xt, yt = dane.wczytaj("test")
    L = ["# Mniej cech a dokładność\n",
         "| K | dokładność float | dokładność int8 | takty/okno (P=1, model) | BRAM18 (model) |",
         "|---|---|---|---|---|"]
    wyniki = []
    for K in K_LISTA:
        cechy = siec.wybrane_cechy(X, y, K)
        m = siec.trenuj(X[:, cechy], y)
        q = siec.kwantyzuj(m, X[:, cechy])
        f = (siec.forward_float(m, Xt[:, cechy])[0].argmax(1) == yt).mean()
        i = (siec.forward_int8(q, siec.kwantyzuj_wejscie(Xt[:, cechy])).argmax(1) == yt).mean()
        wyniki.append((K, f, i, prototyp.takty_obliczen(1, K)))
        L.append(f"| {K} | {f:.4f} | {i:.4f} | {prototyp.takty_obliczen(1, K)} | {prototyp.bram18(1, K)} |")
        print(L[-1])

    (C.RESULTS / "mniej_cech.md").write_text("\n".join(L) + "\n\n![wykres](wykres_mniej_cech.png)\n",
                                             encoding="utf-8")

    pelne = wyniki[0]
    k128 = next(w for w in wyniki if w[0] == 128)
    fig, ax = plt.subplots(figsize=(6.4, 4), dpi=150)
    ax.plot([w[3] for w in wyniki], [w[2] * 100 for w in wyniki], "o", ms=8, color="#257de0",
            markeredgecolor="white", markeredgewidth=2)
    for K, _, i, t in wyniki:
        ax.annotate(f"K={K}", (t, i * 100), textcoords="offset points", xytext=(-10, 8),
                    fontsize=9, color="#191919", ha="right")
    ax.axhline(C.MIN_DOKLADNOSC * 100, color="#666666", lw=1, ls="--")
    ax.annotate(f"wymaganie {C.MIN_DOKLADNOSC:.0%}", (wyniki[0][3], C.MIN_DOKLADNOSC * 100),
                textcoords="offset points", xytext=(0, -12), fontsize=8, color="#666666", ha="right")
    ax.set_xscale("log")
    ax.set_xticks([w[3] for w in wyniki], [str(w[3]) for w in wyniki], fontsize=8)
    ax.set_xticks([], minor=True)
    ax.set_xlim(wyniki[-1][3] / 1.6, wyniki[0][3] * 1.3)
    ax.set_xlabel("takty na okno przy 1 MAC (skala log.)")
    ax.set_ylabel("dokładność int8 na zbiorze testowym [%]")
    ax.set_title(f"128 cech: {pelne[3] / k128[3]:.1f}× mniej taktów za "
                 f"{(pelne[2] - k128[2]) * 100:.1f} p.p. dokładności", fontsize=10, loc="left")
    ax.grid(True, color="#e6e6e6", lw=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(C.RESULTS / "wykres_mniej_cech.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
