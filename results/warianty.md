# Tabela wariantów

Wygenerowane przez `python run.py tabela`, 2026-12-02, commit 5e23171. Python 3.15.1, numpy 2.5.4, Vitis HLS brak raportów. Układ xc7a35tcpg236-1, zegar 100 MHz, ziarno wektorów 2026.

| wariant | zmiana | test | LUT | FF | DSP | BRAM18 | f_max [MHz] | takty/okno | okna/s | opóźnienie [µs] | moc [W] | energia/okno [µJ] | dokładność float / int8 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V0 | odniesienie: 1 MAC z potokiem, 561 cech | OK g++ | - | - | - | 19 | - | 36642 (model) | 2729 | 366.4 | 0.100 (założenie) | 36.64 | 0.9471 / 0.9471 |
| V1 | 4 MAC zamiast 1 (V0) | OK g++ | - | - | - | 24 | - | 9474 (model) | 10555 | 94.7 | 0.100 (założenie) | 9.47 | 0.9471 / 0.9471 |
| V2 | 16 MAC zamiast 4 (V1) | OK g++ | - | - | - | 48 | - | 2682 (model) | 37286 | 26.8 | 0.100 (założenie) | 2.68 | 0.9471 / 0.9471 |
| V3 | 128 cech zamiast 561 (V0) | OK g++ | - | - | - | 5 | - | 8930 (model) | 11198 | 89.3 | 0.100 (założenie) | 8.93 | 0.9097 / 0.9118 |

Wobec V0:

- V1: 3.9× mniej taktów, energia 0.26× V0, BRAM 24 zamiast 19, dokładność int8 +0.0000
- V2: 13.7× mniej taktów, energia 0.07× V0, BRAM 48 zamiast 19, dokładność int8 +0.0000
- V3: 4.1× mniej taktów, energia 0.24× V0, BRAM 5 zamiast 19, dokładność int8 -0.0353

Źródła: (HLS) i (Vivado) to raporty z labu w `results/hls/`, (model) to `prototyp.py`, (założenie) to MOC_W = 0.1 W z `config.py`. Bez raportów BRAM18 jest szacunkiem z modelu, a LUT, FF i DSP są puste. Dopóki moc jest założeniem, energia zależy tylko od taktów i nie widać w niej, że więcej MAC pobiera więcej mocy.

![wykres](wykres_warianty.png)
