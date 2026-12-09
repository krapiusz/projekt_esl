# Prototyp wirtualny: transfer czy obliczenia?

Założenia: magistrala 4 B/takt, narzut hosta 200 taktów na wywołanie, zegar 100 MHz, cechy int8 (1 B), wynik 1 słowo.

| wariant | P | K | transfer wejścia | obliczenia (model) | obliczenia (HLS) | błąd modelu | razem | transfer + host [%] | okna/s |
|---|---|---|---|---|---|---|---|---|---|
| V0 | 1 | 561 | 141 | 36642 | 36441 | +0.6% | 36783 | 0.9 | 2719 |
| V1 | 4 | 561 | 141 | 9474 | 9276 | +2.1% | 9618 | 3.6 | 10397 |
| V2 | 16 | 561 | 141 | 2682 | 2494 | +7.5% | 2836 | 12.1 | 35261 |
| V3 | 1 | 128 | 32 | 8930 | 8727 | +2.3% | 8960 | 2.6 | 11161 |

Transfer cech to 141 taktów, a obliczenia przy 1 MAC to ok. 36642 taktów, więc wąskim gardłem są obliczenia. Nawet przy pełnym rozwinięciu (P = 561) obliczenia zajmują 424 taktów, więcej niż transfer z narzutem hosta (341), bo zostaje rozbieg potoku dla każdego z 64 neuronów.

Surowe okno (9 x 128 próbek x 2 B) to 576 taktów transferu zamiast 141. Przy P = 1 to nadal mało, ale przy P = 16 (2682 taktów obliczeń) transfer z hostem byłby już ok. 30% czasu.

Nowe okno przychodzi co 1.28 s, czyli co 128000000 taktów. Każdy wariant mieści się z ogromnym zapasem, więc o wyborze decyduje energia, nie szybkość.
