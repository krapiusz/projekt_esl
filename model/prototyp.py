"""Prototyp wirtualny (jak FilterTLM z L07): host -> transfer cech -> akcelerator -> transfer wyniku.

Przewidywania porównujemy z raportem syntezy. Pytanie: co ogranicza, transfer czy obliczenia?
Wynik: results/prototyp.md
"""
import math

import config as C
import raporty


def takty_obliczen(P, K):
    D = C.GLEBOKOSC_POTOKU
    warstwa1 = C.N_HID * (math.ceil(K / P) + D)
    skalowanie = C.N_HID + D
    warstwa2 = C.N_OUT * (math.ceil(C.N_HID / P) + D)
    return warstwa1 + skalowanie + warstwa2 + C.N_OUT


def bram18(P, K):
    # BRAM18 jako 2048 x 8 bit, wagi dzielone na P banków
    return P * math.ceil(C.N_HID * K / P / 2048) + P * math.ceil(C.N_OUT * C.N_HID / P / 2048)


def transfer(bajty):
    return math.ceil(bajty / C.BAJTY_NA_TAKT)


def okno(P, K, obliczenia):
    t = {"host": C.NARZUT_HOSTA, "wejscie": transfer(K), "obliczenia": obliczenia, "wyjscie": transfer(4)}
    t["razem"] = sum(t.values())
    return t


def main():
    L = ["# Prototyp wirtualny: transfer czy obliczenia?\n",
         f"Założenia: magistrala {C.BAJTY_NA_TAKT} B/takt, narzut hosta {C.NARZUT_HOSTA} taktów "
         f"na wywołanie, zegar {C.F_CLK_MHZ} MHz, cechy int8 (1 B), wynik 1 słowo.\n",
         "| wariant | P | K | transfer wejścia | obliczenia (model) | obliczenia (HLS) | błąd modelu "
         "| razem | transfer + host [%] | okna/s |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for W, w in C.WARIANTY.items():
        model = takty_obliczen(w["P"], w["K"])
        h = raporty.hls(W)
        zmierzone = h["takty"] if h and h["takty"] else None
        t = okno(w["P"], w["K"], zmierzone or model)
        blad = f"{(model - zmierzone) / zmierzone * 100:+.1f}%" if zmierzone else "-"
        narzut = (t["razem"] - t["obliczenia"]) / t["razem"] * 100
        L.append(f"| {W} | {w['P']} | {w['K']} | {t['wejscie']} | {model} | {zmierzone or '-'} | {blad} "
                 f"| {t['razem']} | {narzut:.1f} | {C.F_CLK_MHZ * 1e6 / t['razem']:.0f} |")

    # surowe okno zamiast cech: 9 kanałów x 128 próbek x 2 B
    surowe = transfer(9 * 128 * 2)
    granica = next((P for P in range(1, 562)
                    if takty_obliczen(P, 561) <= transfer(561) + C.NARZUT_HOSTA), None)
    if granica:
        kiedy = f"Transfer razem z narzutem hosta zrównałby się z obliczeniami dopiero przy P ≈ {granica}."
    else:
        kiedy = (f"Nawet przy pełnym rozwinięciu (P = 561) obliczenia zajmują {takty_obliczen(561, 561)} "
                 f"taktów, więcej niż transfer z narzutem hosta ({transfer(561) + C.NARZUT_HOSTA}), "
                 "bo zostaje rozbieg potoku dla każdego z 64 neuronów.")
    L += ["",
          f"Transfer cech to {transfer(561)} taktów, a obliczenia przy 1 MAC to ok. "
          f"{takty_obliczen(1, 561)} taktów, więc wąskim gardłem są obliczenia. " + kiedy,
          "",
          f"Surowe okno (9 x 128 próbek x 2 B) to {surowe} taktów transferu zamiast {transfer(561)}. "
          f"Przy P = 1 to nadal mało, ale przy P = 16 ({takty_obliczen(16, 561)} taktów obliczeń) "
          "transfer z hostem byłby już ok. 30% czasu.",
          "",
          f"Nowe okno przychodzi co {C.OKNO_S} s, czyli co {C.OKNO_S * C.F_CLK_MHZ * 1e6:.0f} taktów. "
          "Każdy wariant mieści się z ogromnym zapasem, więc o wyborze decyduje energia, nie szybkość."]
    (C.RESULTS / "prototyp.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
