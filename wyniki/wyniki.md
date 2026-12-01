# Wyniki (wygenerowane przez python/krok5_ocena.py)

## Dokładność (zbiór testowy UCI HAR, 2947 okien)

| model | dokładność |
|---|---|
| float32 | 0.9471 |
| int8 (= sprzęt) | 0.9471 |
| zgodność decyzji float vs int8 | 0.9952 |

## Macierz pomyłek int8 (wiersz = prawda, kolumna = decyzja)

| | chodzenie | schody w górę | schody w dół | siedzenie | stanie | leżenie |
|---|---|---|---|---|---|---|
| **chodzenie** | 485 | 2 | 9 | 0 | 0 | 0 |
| **schody w górę** | 24 | 445 | 2 | 0 | 0 | 0 |
| **schody w dół** | 3 | 18 | 399 | 0 | 0 | 0 |
| **siedzenie** | 0 | 3 | 0 | 421 | 67 | 0 |
| **stanie** | 0 | 0 | 0 | 15 | 517 | 0 |
| **leżenie** | 0 | 0 | 0 | 0 | 13 | 524 |

## Sprzęt – P jednostek MAC, zegar 100 MHz

W nawiasach źródło liczby: **HLS** / **Vivado** = raport z labu (`raporty/`), **szac.** = wzór z `krok5_ocena.py`.

| P | takty/okno | takty (wzór) | opóźnienie [µs] | decyzje/s | DSP | BRAM18 | LUT | FF | moc [W] | energia/decyzję [µJ] |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 36642 (szac.) | 36642 | 366.4 | 2729 | 1 (szac.) | 19 | - | - | 0.100 (szac.) | 36.64 |
| 2 | 18530 (szac.) | 18530 | 185.3 | 5397 | 2 (szac.) | 20 | - | - | 0.100 (szac.) | 18.53 |
| 4 | 9474 (szac.) | 9474 | 94.7 | 10555 | 4 (szac.) | 24 | - | - | 0.100 (szac.) | 9.47 |
| 8 | 4946 (szac.) | 4946 | 49.5 | 20218 | 8 (szac.) | 32 | - | - | 0.100 (szac.) | 4.95 |
| 16 | 2682 (szac.) | 2682 | 26.8 | 37286 | 16 (szac.) | 48 | - | - | 0.100 (szac.) | 2.68 |
