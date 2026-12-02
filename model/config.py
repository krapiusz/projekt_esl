from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DANE = ROOT / "dane"                      # UCI HAR, pobierane, poza gitem
UCI = DANE / "UCI HAR Dataset"
WAGI = ROOT / "model" / "wagi"            # wytrenowane modele float
HW_DANE = ROOT / "hw" / "dane"            # wagi int8 i wektory testowe dla HLS
RESULTS = ROOT / "results"
LOGI = RESULTS / "logi"
HLS_RAPORTY = RESULTS / "hls"             # raporty z labu, po jednym katalogu na wariant

URL = ("https://archive.ics.uci.edu/static/public/240/"
       "human+activity+recognition+using+smartphones.zip")

N_HID = 64
N_OUT = 6
KLASY = ["chodzenie", "schody w górę", "schody w dół", "siedzenie", "stanie", "leżenie"]

# trening
SEED = 0
EPOKI = 30
BATCH = 64
LR = 1e-3
L2 = 1e-4

# kwantyzacja i testy
REQ_SHIFT = 24
SEED_WEKTORY = 2026
N_LOSOWYCH = 1000
LIMIT_COSIM = 20          # tyle wektorów z każdego zestawu idzie przez kosymulację RTL

# sprzęt
PART = "xc7a35tcpg236-1"
F_CLK_MHZ = 100
GLEBOKOSC_POTOKU = 4      # szacunek, poprawiany po raporcie syntezy
MOC_W = 0.10              # używane tylko gdy nie ma raportu mocy z Vivado

# specyfikacja (docs/raport.md, część 1)
OKNO_S = 1.28             # nowe okno co 1,28 s
MIN_DOKLADNOSC = 0.90
TOLERANCJA_INT8 = 0.01    # int8 może stracić najwyżej 1 p.p. wobec float

# prototyp wirtualny
BAJTY_NA_TAKT = 4         # AXI 32 bit, jedno słowo na takt
NARZUT_HOSTA = 200        # takty na wywołanie po stronie hosta (założenie)

# warianty: każdy różni się od poprzedniego jedną zmianą
WARIANTY = {
    "V0": dict(P=1, K=561, zmiana="odniesienie: 1 MAC z potokiem, 561 cech"),
    "V1": dict(P=4, K=561, zmiana="4 MAC zamiast 1 (V0)"),
    "V2": dict(P=16, K=561, zmiana="16 MAC zamiast 4 (V1)"),
    "V3": dict(P=1, K=128, zmiana="128 cech zamiast 561 (V0)"),
}
