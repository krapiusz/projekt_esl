"""Tabela wariantów (results/warianty.md) i wykres (results/wykres_warianty.png).

Liczba z raportu z labu ma przewagę nad szacunkiem. Źródło każdej liczby jest w tabeli.
"""
import platform
import subprocess
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import config as C
import dane
import prototyp
import raporty
import siec
import trening


def dokladnosci():
    X, y = dane.wczytaj("train")
    Xt, yt = dane.wczytaj("test")
    wynik = {}
    for K in {w["K"] for w in C.WARIANTY.values()}:
        m, cechy = trening.wczytaj_model(K)
        q = siec.kwantyzuj(m, X[:, cechy])
        f = (siec.forward_float(m, Xt[:, cechy])[0].argmax(1) == yt).mean()
        i = (siec.forward_int8(q, siec.kwantyzuj_wejscie(Xt[:, cechy])).argmax(1) == yt).mean()
        wynik[K] = (f, i)
    return wynik


def wiersz(W, w):
    h, p = raporty.hls(W), raporty.moc(W)
    takty = h["takty"] if h and h["takty"] else prototyp.takty_obliczen(w["P"], w["K"])
    t_s = takty / (C.F_CLK_MHZ * 1e6)
    moc_w = p["calkowita"] if p else C.MOC_W
    fmax = raporty.fmax_impl(W) or (h["fmax"] if h else None)
    return {
        "W": W, "P": w["P"], "K": w["K"], "zmiana": w["zmiana"], "test": raporty.test(W),
        "LUT": h["LUT"] if h else None, "FF": h["FF"] if h else None,
        "DSP": h["DSP"] if h else None,
        "BRAM18": h["BRAM18"] if h else prototyp.bram18(w["P"], w["K"]),
        "fmax": fmax, "takty": takty, "takty_zr": "HLS" if h else "model",
        "okna_s": 1 / t_s, "us": t_s * 1e6,
        "moc": moc_w, "moc_zr": "Vivado" if p else "założenie", "uJ": moc_w * t_s * 1e6,
        "wersja": h["wersja"] if h else None,
    }


def wykres(wiersze):
    pw = [r for r in wiersze if r["K"] == 561]
    P_os = np.arange(1, 33)
    fig, ax = plt.subplots(figsize=(6.4, 4), dpi=150)
    ax.plot(P_os, [prototyp.takty_obliczen(P, 561) for P in P_os], color="#257de0", lw=2,
            label="model kosztu (prototyp.py)")
    hls = [r for r in pw if r["takty_zr"] == "HLS"]
    model = [r for r in pw if r["takty_zr"] != "HLS"]
    if model:
        ax.plot([r["P"] for r in model], [r["takty"] for r in model], "o", ms=8, color="#257de0",
                markeredgecolor="white", markeredgewidth=2)
    if hls:
        ax.plot([r["P"] for r in hls], [r["takty"] for r in hls], "o", ms=8, color="#f47230",
                markeredgecolor="white", markeredgewidth=2, label="raport syntezy HLS")
    for r in pw:
        ax.annotate(f"{r['W']}: {r['takty']}", (r["P"], r["takty"]), textcoords="offset points",
                    xytext=(8, 4), color="#191919", fontsize=9)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks([r["P"] for r in pw], [str(r["P"]) for r in pw])
    ax.set_xticks([], minor=True)
    ax.set_yticks([r["takty"] for r in pw], [str(r["takty"]) for r in pw])
    ax.set_yticks([], minor=True)
    ax.set_xlabel("liczba jednostek MAC P (skala log.)")
    ax.set_ylabel("takty na okno (skala log.)")
    odn, naj = pw[0], pw[-1]
    zrodlo = "raport HLS" if naj["takty_zr"] == "HLS" else "model, przed syntezą"
    ax.set_title(f"{naj['P']} MAC: {odn['takty'] / naj['takty']:.1f}× mniej taktów niż 1 MAC ({zrodlo})",
                 fontsize=10, color="#191919", loc="left")
    ax.grid(True, which="major", color="#e6e6e6", lw=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(C.RESULTS / "wykres_warianty.png")
    plt.close(fig)


def main():
    acc = dokladnosci()
    wiersze = [wiersz(W, w) for W, w in C.WARIANTY.items()]
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True,
                                text=True, cwd=C.ROOT).stdout.strip() or "brak"
    except OSError:
        commit = "brak"
    vitis = next((r["wersja"] for r in wiersze if r["wersja"]), "brak raportów")
    n = lambda v, f="{}": "-" if v is None else f.format(v)

    L = ["# Tabela wariantów\n",
         f"Wygenerowane przez `python run.py tabela`, {date.today()}, commit {commit}. "
         f"Python {platform.python_version()}, numpy {np.__version__}, Vitis HLS {vitis}. "
         f"Układ {C.PART}, zegar {C.F_CLK_MHZ} MHz, ziarno wektorów {C.SEED_WEKTORY}.\n",
         "| wariant | zmiana | test | LUT | FF | DSP | BRAM18 | f_max [MHz] | takty/okno "
         "| okna/s | opóźnienie [µs] | moc [W] | energia/okno [µJ] | dokładność float / int8 |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in wiersze:
        f, i = acc[r["K"]]
        L.append(f"| {r['W']} | {r['zmiana']} | {r['test']} | {n(r['LUT'])} | {n(r['FF'])} "
                 f"| {n(r['DSP'])} | {r['BRAM18']} | {n(r['fmax'], '{:.0f}')} "
                 f"| {r['takty']} ({r['takty_zr']}) | {r['okna_s']:.0f} | {r['us']:.1f} "
                 f"| {r['moc']:.3f} ({r['moc_zr']}) | {r['uJ']:.2f} | {f:.4f} / {i:.4f} |")
    odn = wiersze[0]
    L += ["", "Wobec V0:", ""]
    for r in wiersze[1:]:
        L.append(f"- {r['W']}: {odn['takty'] / r['takty']:.1f}× mniej taktów, "
                 f"energia {r['uJ'] / odn['uJ']:.2f}× V0, BRAM {r['BRAM18']} zamiast {odn['BRAM18']}, "
                 f"dokładność int8 {acc[r['K']][1] - acc[odn['K']][1]:+.4f}")
    L += ["",
          "Źródła: (HLS) i (Vivado) to raporty z labu w `results/hls/`, (model) to `prototyp.py`, "
          f"(założenie) to MOC_W = {C.MOC_W} W z `config.py`. Bez raportów BRAM18 jest szacunkiem z modelu, "
          "a LUT, FF i DSP są puste. Dopóki moc jest założeniem, energia zależy tylko od taktów "
          "i nie widać w niej, że więcej MAC pobiera więcej mocy.",
          "", "![wykres](wykres_warianty.png)"]
    (C.RESULTS / "warianty.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    wykres(wiersze)
    print("\n".join(L))


if __name__ == "__main__":
    main()
