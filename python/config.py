"""Wszystkie parametry projektu w jednym miejscu."""
from pathlib import Path

# --- Ścieżki --------------------------------------------------------------
REPO = Path(__file__).resolve().parent.parent
DANE = REPO / "dane"                       # surowy zbiór UCI HAR (pobierany)
UCI_DIR = DANE / "UCI HAR Dataset"
WYNIKI = REPO / "wyniki"                   # modele, tabele, wykresy
HLS_GEN = REPO / "hls" / "wygenerowane"    # wagi.h + wektory testowe dla HLS

UCI_URL = ("https://archive.ics.uci.edu/static/public/240/"
           "human+activity+recognition+using+smartphones.zip")

# --- Sieć: MLP 561 -> 64 -> 6 ---------------------------------------------
N_IN = 561
N_HID = 64
N_OUT = 6
KLASY = ["chodzenie", "schody w górę", "schody w dół",
         "siedzenie", "stanie", "leżenie"]

# --- Trening (numpy, kilka sekund) -----------------------------------------
SEED = 0
EPOKI = 30
BATCH = 64
LR = 1e-3
L2 = 1e-4

# --- Kwantyzacja int8 -------------------------------------------------------
REQ_SHIFT = 24          # przeskalowanie warstwy ukrytej: (acc * M) >> REQ_SHIFT

# --- Sprzęt (szacunki; prawdziwe liczby bierzemy z raportów Vitis/Vivado) ---
F_CLK_MHZ = 100         # zegar = create_clock w hls/run_hls.tcl
MOC_W = 0.10            # moc układu [W] – PODMIEŃ na wynik report_power z Vivado
GLEBOKOSC_POTOKU = 4    # ile taktów potok MAC potrzebuje na "rozbieg" (szacunek)
P_DO_SPRAWDZENIA = [1, 2, 4, 8, 16]   # liczba jednostek MAC (ulepszenie 1)
