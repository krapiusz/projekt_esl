# Wyniki

Liczby pochodzą z plików generowanych przez skrypty:
[wyniki/wyniki.md](../wyniki/wyniki.md) (`krok5_ocena.py`) oraz
[wyniki/mniej_cech.md](../wyniki/mniej_cech.md) (`ulepszenie_mniej_cech.py`).
Ten plik zbiera je w jednym miejscu do sprawozdania. Agent `raport` może go zaktualizować.

## Dokładność int8 wobec float (L06)

| model | dokładność (test, 2947 okien) |
|---|---|
| float32 | 0,9471 |
| int8 (sprzęt) | 0,9471 |
| zgodność decyzji float vs int8 | 0,9952 |

Kwantyzacja nie obniżyła dokładności. Najczęstsze pomyłki to siedzenie mylone ze staniem
oraz schody w górę mylone z chodzeniem.

## Wariant 0 i ulepszenie 1: P jednostek MAC (100 MHz)

| P | takty/okno (szac.) | takty (Vitis HLS) | DSP | BRAM18 | energia/decyzję [µJ] |
|---|---|---|---|---|---|
| 1 | 36 642 | *TODO* | *TODO* | *TODO* | *TODO, potrzebna moc z Vivado* |
| 4 | 9 474 | *TODO* | *TODO* | *TODO* | *TODO* |
| 16 | 2 682 | *TODO* | *TODO* | *TODO* | *TODO* |

## Ulepszenie 3: mniej cech a dokładność

| K cech | dokładność float | dokładność int8 | takty/okno (P=1) | BRAM18 (szac.) |
|---|---|---|---|---|
| 561 | 0,9488 | 0,9494 | 36 642 | 19 |
| 256 | 0,9172 | 0,9169 | 17 122 | 9 |
| 128 | 0,9158 | 0,9162 | 8 930 | 5 |
| 64 | 0,8456 | 0,8459 | 4 834 | 3 |
| 32 | 0,8195 | 0,8164 | 2 786 | 2 |
| 16 | 0,7981 | 0,7967 | 1 762 | 2 |

128 cech daje ok. 4× mniej taktów i pamięci za cenę ok. 3 p.p. dokładności.
Wiersz 561 różni się nieco od wariantu 0, bo kolumny są w innej kolejności,
a więc i inicjalizacja wag jest inna.

## Wnioski

*TODO po syntezie*
