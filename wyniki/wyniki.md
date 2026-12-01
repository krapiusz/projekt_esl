# Wyniki (wygenerowane przez python/krok4_ocena.py)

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

## Sprzęt – P jednostek MAC, zegar 100 MHz, moc 0.1 W (szacunek)

| P | takty/okno | opóźnienie [µs] | decyzje/s | energia/decyzję [µJ] | DSP (szac.) | BRAM18 (szac.) | HLS: takty / DSP / BRAM18 / LUT / FF |
|---|---|---|---|---|---|---|---|
| 1 | 36642 | 366.4 | 2729 | 36.64 | 1 | 19 | brak syntezy |
| 2 | 18530 | 185.3 | 5397 | 18.53 | 2 | 20 | brak syntezy |
| 4 | 9474 | 94.7 | 10555 | 9.47 | 4 | 24 | brak syntezy |
| 8 | 4946 | 49.5 | 20218 | 4.95 | 8 | 32 | brak syntezy |
| 16 | 2682 | 26.8 | 37286 | 2.68 | 16 | 48 | brak syntezy |
