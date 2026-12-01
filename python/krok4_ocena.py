"""KROK 4: liczy kryteria projektu i zapisuje wyniki/wyniki.md (+ .json).

  * dokładność float vs int8 i zgodność decyzji,
  * takty na okno, opóźnienie, decyzje/s, energia na decyzję – dla P jednostek MAC,
  * DSP/BRAM: szacunek z wzoru, a jeśli jest raport Vitis HLS – liczby z raportu.
"""
import json
import math
import xml.etree.ElementTree as ET

import numpy as np

import config as C
import mlp


# ----------------------------------------------------------------------------
# Model kosztu sprzętu (szacunek przed syntezą)
# ----------------------------------------------------------------------------
def takty(P, n_in=C.N_IN):
    """Jeden potok MAC liczy P iloczynów na takt; między neuronami potok się opróżnia."""
    D = C.GLEBOKOSC_POTOKU
    warstwa1 = C.N_HID * (math.ceil(n_in / P) + D)
    reskalowanie = C.N_HID + D
    warstwa2 = C.N_OUT * (math.ceil(C.N_HID / P) + D)
    argmax = C.N_OUT
    return warstwa1 + reskalowanie + warstwa2 + argmax


def bram18(P, n_in=C.N_IN):
    """Wagi W1 i W2 (int8) dzielone na P banków; BRAM18 mieści 2048 słów 8-bit."""
    w1 = P * math.ceil(C.N_HID * n_in / P / 2048)
    w2 = P * math.ceil(C.N_OUT * C.N_HID / P / 2048)
    return w1 + w2


def energia_uj(cykle):
    t_s = cykle / (C.F_CLK_MHZ * 1e6)
    return C.MOC_W * t_s * 1e6


def raport_hls(P):
    """Czyta hls/proj_mlp/P<P>/syn/report/csynth.xml, jeśli synteza była zrobiona."""
    plik = C.REPO / "hls" / "proj_mlp" / f"P{P}" / "syn" / "report" / "csynth.xml"
    if not plik.exists():
        return None
    r = ET.parse(plik).getroot()
    tekst = lambda *tagi: next((r.findtext(t) for t in tagi if r.findtext(t)), "?")
    return {
        "takty": tekst(".//SummaryOfOverallLatency/Worst-caseLatency"),
        "DSP": tekst(".//AreaEstimates/Resources/DSP", ".//AreaEstimates/Resources/DSP48E"),
        "BRAM18": tekst(".//AreaEstimates/Resources/BRAM_18K"),
        "LUT": tekst(".//AreaEstimates/Resources/LUT"),
        "FF": tekst(".//AreaEstimates/Resources/FF"),
    }


# ----------------------------------------------------------------------------
def main():
    m = dict(np.load(C.WYNIKI / "model_float.npz"))
    q = dict(np.load(C.WYNIKI / "model_int8.npz"))
    Xt, yt = mlp.wczytaj("test")

    pred_f = mlp.forward_float(m, Xt)[0].argmax(1)
    pred_q = mlp.forward_int8(q, mlp.kwantyzuj_wejscie(Xt)).argmax(1)
    acc_f, acc_q = float((pred_f == yt).mean()), float((pred_q == yt).mean())
    zgodnosc = float((pred_f == pred_q).mean())

    sprzet = []
    for P in C.P_DO_SPRAWDZENIA:
        cyk = takty(P)
        sprzet.append({
            "P": P, "takty": cyk,
            "opoznienie_us": cyk / C.F_CLK_MHZ,
            "decyzje_na_s": C.F_CLK_MHZ * 1e6 / cyk,
            "energia_uJ": energia_uj(cyk),
            "DSP_szac": P, "BRAM18_szac": bram18(P),
            "hls": raport_hls(P),
        })

    # --- zapis ---------------------------------------------------------------
    wyniki = {"dokladnosc_float": acc_f, "dokladnosc_int8": acc_q,
              "zgodnosc_float_int8": zgodnosc, "sprzet": sprzet}
    (C.WYNIKI / "wyniki.json").write_text(json.dumps(wyniki, indent=2), encoding="utf-8")

    L = ["# Wyniki (wygenerowane przez python/krok4_ocena.py)\n",
         "## Dokładność (zbiór testowy UCI HAR, 2947 okien)\n",
         "| model | dokładność |", "|---|---|",
         f"| float32 | {acc_f:.4f} |", f"| int8 (= sprzęt) | {acc_q:.4f} |",
         f"| zgodność decyzji float vs int8 | {zgodnosc:.4f} |\n",
         "## Macierz pomyłek int8 (wiersz = prawda, kolumna = decyzja)\n",
         "| | " + " | ".join(C.KLASY) + " |", "|---" * (C.N_OUT + 1) + "|"]
    for nazwa, w in zip(C.KLASY, mlp.macierz_pomylek(pred_q, yt)):
        L.append(f"| **{nazwa}** | " + " | ".join(map(str, w)) + " |")
    L += ["", f"## Sprzęt – P jednostek MAC, zegar {C.F_CLK_MHZ} MHz, "
              f"moc {C.MOC_W} W (szacunek)\n",
          "| P | takty/okno | opóźnienie [µs] | decyzje/s | energia/decyzję [µJ] "
          "| DSP (szac.) | BRAM18 (szac.) | HLS: takty / DSP / BRAM18 / LUT / FF |",
          "|---|---|---|---|---|---|---|---|"]
    for s in sprzet:
        h = s["hls"]
        h_txt = "brak syntezy" if h is None else \
            f"{h['takty']} / {h['DSP']} / {h['BRAM18']} / {h['LUT']} / {h['FF']}"
        L.append(f"| {s['P']} | {s['takty']} | {s['opoznienie_us']:.1f} | "
                 f"{s['decyzje_na_s']:.0f} | {s['energia_uJ']:.2f} | "
                 f"{s['DSP_szac']} | {s['BRAM18_szac']} | {h_txt} |")
    (C.WYNIKI / "wyniki.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    print("\n".join(L))
    print(f"\nZapisano {C.WYNIKI / 'wyniki.md'}")


if __name__ == "__main__":
    main()
