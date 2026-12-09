# Tabela wariantów

Wygenerowane przez `python run.py tabela`, 2026-12-09, commit f123d2f. Python 3.15.1, numpy 2.5.4, Vitis HLS 2026.2. Układ xc7a35tcpg236-1, zegar 100 MHz, ziarno wektorów 2026.

| wariant | zmiana | test | LUT | FF | DSP | BRAM18 | f_max [MHz] | takty/okno | okna/s | opóźnienie [µs] | moc [W] | energia/okno [µJ] | dokładność float / int8 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V0 | odniesienie: 1 MAC z potokiem, 561 cech | OK csim+cosim | 1012 | 731 | 4 | 34 | 143 | 36441 (HLS) | 2744 | 364.4 | 0.101 (Vivado) | 36.81 | 0.9471 / 0.9471 |
| V1 | 4 MAC zamiast 1 (V0) | OK csim+cosim | 1512 | 1195 | 7 | 33 | 130 | 9276 (HLS) | 10781 | 92.8 | 0.123 (Vivado) | 11.41 | 0.9471 / 0.9471 |
| V2 | 16 MAC zamiast 4 (V1) | OK csim+cosim | 3387 | 3040 | 24 | 33 | 130 | 2494 (HLS) | 40096 | 24.9 | 0.159 (Vivado) | 3.97 | 0.9471 / 0.9471 |
| V3 | 128 cech zamiast 561 (V0) | OK csim+cosim | 981 | 659 | 3 | 6 | 146 | 8727 (HLS) | 11459 | 87.3 | 0.080 (Vivado) | 6.98 | 0.9097 / 0.9118 |

Wobec V0:

- V1: 3.9× mniej taktów, energia 0.31× V0, BRAM 33 zamiast 34, dokładność int8 +0.0000
- V2: 14.6× mniej taktów, energia 0.11× V0, BRAM 33 zamiast 34, dokładność int8 +0.0000
- V3: 4.2× mniej taktów, energia 0.19× V0, BRAM 6 zamiast 34, dokładność int8 -0.0353

Źródła: (HLS) i (Vivado) to raporty z labu w `results/hls/`, (model) to `prototyp.py`, (założenie) to MOC_W = 0.1 W z `config.py`. Bez raportów BRAM18 jest szacunkiem z modelu, a LUT, FF i DSP są puste. Dopóki moc jest założeniem, energia zależy tylko od taktów i nie widać w niej, że więcej MAC pobiera więcej mocy.

![wykres](wykres_warianty.png)
