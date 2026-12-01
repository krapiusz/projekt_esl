"""KROK 5: liczy kryteria projektu i zapisuje wyniki/wyniki.md (+ .json).

  * dokładność float vs int8 i zgodność decyzji,
  * takty na okno, opóźnienie, decyzje/s, energia na decyzję – dla P jednostek MAC,
  * DSP/BRAM/LUT/FF i moc: jeśli są raporty z labu (raporty/P<P>/) – liczby z raportów,
    w przeciwnym razie szacunek z wzoru.
"""
import json
import math
import re
import xml.etree.ElementTree as ET

import numpy as np

import config as C
import mlp

RAPORTY = C.REPO / "raporty"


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


# ----------------------------------------------------------------------------
# Raporty z labu (kopiuje je tam hls/run_hls.tcl i hls/moc.tcl)
# ----------------------------------------------------------------------------
def raport_hls(P):
    """raporty/P<P>/csynth.xml -> takty i zasoby po syntezie HLS (albo None)."""
    plik = RAPORTY / f"P{P}" / "csynth.xml"
    if not plik.exists():
        return None
    r = ET.parse(plik).getroot()

    def liczba(*sciezki):
        for s in sciezki:
            t = r.findtext(s)
            if t and t.strip().isdigit():
                return int(t)
        return None

    return {
        "takty": liczba(".//SummaryOfOverallLatency/Worst-caseLatency"),
        "DSP": liczba(".//AreaEstimates/Resources/DSP", ".//AreaEstimates/Resources/DSP48E"),
        "BRAM18": liczba(".//AreaEstimates/Resources/BRAM_18K"),
        "LUT": liczba(".//AreaEstimates/Resources/LUT"),
        "FF": liczba(".//AreaEstimates/Resources/FF"),
    }


def raport_mocy(P):
    """raporty/P<P>/moc.rpt (Vivado report_power) -> (moc całkowita, dynamiczna) w W."""
    plik = RAPORTY / f"P{P}" / "moc.rpt"
    if not plik.exists():
        return None
    tekst = plik.read_text(errors="ignore")
    wartosc = lambda nazwa: float(re.search(nazwa + r"\s*\(W\)\s*\|\s*([\d.]+)", tekst).group(1))
    return {"calkowita": wartosc("Total On-Chip Power"), "dynamiczna": wartosc("Dynamic")}


def sprzet(P):
    """Jeden wiersz tabeli: liczby z raportów, a gdy ich brak – szacunki."""
    hls, moc = raport_hls(P), raport_mocy(P)
    cyk = hls["takty"] if hls and hls["takty"] else takty(P)
    moc_w = moc["calkowita"] if moc else C.MOC_W
    t_s = cyk / (C.F_CLK_MHZ * 1e6)
    return {
        "P": P,
        "takty_szac": takty(P),
        "takty": cyk, "takty_zrodlo": "HLS" if hls else "szac.",
        "DSP": hls["DSP"] if hls else P,
        "BRAM18": hls["BRAM18"] if hls else bram18(P),
        "LUT": hls["LUT"] if hls else None, "FF": hls["FF"] if hls else None,
        "zasoby_zrodlo": "HLS" if hls else "szac.",
        "moc_W": moc_w, "moc_dyn_W": moc["dynamiczna"] if moc else None,
        "moc_zrodlo": "Vivado" if moc else "szac.",
        "opoznienie_us": t_s * 1e6,
        "decyzje_na_s": 1 / t_s,
        "energia_uJ": moc_w * t_s * 1e6,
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

    lista_P = sorted(set(C.P_DO_SPRAWDZENIA) |
                     {int(d.name[1:]) for d in RAPORTY.glob("P*") if d.name[1:].isdigit()})
    wiersze = [sprzet(P) for P in lista_P]

    # --- zapis ---------------------------------------------------------------
    wyniki = {"dokladnosc_float": acc_f, "dokladnosc_int8": acc_q,
              "zgodnosc_float_int8": zgodnosc, "sprzet": wiersze}
    (C.WYNIKI / "wyniki.json").write_text(json.dumps(wyniki, indent=2), encoding="utf-8")

    L = ["# Wyniki (wygenerowane przez python/krok5_ocena.py)\n",
         "## Dokładność (zbiór testowy UCI HAR, 2947 okien)\n",
         "| model | dokładność |", "|---|---|",
         f"| float32 | {acc_f:.4f} |", f"| int8 (= sprzęt) | {acc_q:.4f} |",
         f"| zgodność decyzji float vs int8 | {zgodnosc:.4f} |\n",
         "## Macierz pomyłek int8 (wiersz = prawda, kolumna = decyzja)\n",
         "| | " + " | ".join(C.KLASY) + " |", "|---" * (C.N_OUT + 1) + "|"]
    for nazwa, w in zip(C.KLASY, mlp.macierz_pomylek(pred_q, yt)):
        L.append(f"| **{nazwa}** | " + " | ".join(map(str, w)) + " |")
    L += ["", f"## Sprzęt – P jednostek MAC, zegar {C.F_CLK_MHZ} MHz\n",
          "W nawiasach źródło liczby: **HLS** / **Vivado** = raport z labu (`raporty/`), "
          "**szac.** = wzór z `krok5_ocena.py`.\n",
          "| P | takty/okno | takty (wzór) | opóźnienie [µs] | decyzje/s | DSP | BRAM18 | LUT | FF "
          "| moc [W] | energia/decyzję [µJ] |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    pusty = lambda v: "-" if v is None else v
    for s in wiersze:
        L.append(f"| {s['P']} | {s['takty']} ({s['takty_zrodlo']}) | {s['takty_szac']} | "
                 f"{s['opoznienie_us']:.1f} | {s['decyzje_na_s']:.0f} | "
                 f"{s['DSP']} ({s['zasoby_zrodlo']}) | {s['BRAM18']} | {pusty(s['LUT'])} | "
                 f"{pusty(s['FF'])} | {s['moc_W']:.3f} ({s['moc_zrodlo']}) | {s['energia_uJ']:.2f} |")
    (C.WYNIKI / "wyniki.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    print("\n".join(L))
    print(f"\nZapisano {C.WYNIKI / 'wyniki.md'}")


if __name__ == "__main__":
    main()
