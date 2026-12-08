# Prototyp wirtualny: transfer czy obliczenia?

Założenia: magistrala 4 B/takt, narzut hosta 200 taktów na wywołanie, zegar 100 MHz, cechy int8 (1 B), wynik 1 słowo.

| wariant | P | K | transfer wejścia | obliczenia (model) | obliczenia (HLS) | błąd modelu | razem | transfer + host [%] | okna/s |
|---|---|---|---|---|---|---|---|---|---|
| V0 | 1 | 561 | 141 | 36642 | - | - | 36984 | 0.9 | 2704 |
| V1 | 4 | 561 | 141 | 9474 | - | - | 9816 | 3.5 | 10187 |
| V2 | 16 | 561 | 141 | 2682 | - | - | 3024 | 11.3 | 33069 |
| V3 | 1 | 128 | 32 | 8930 | - | - | 9163 | 2.5 | 10913 |

Transfer cech to 141 taktów, a obliczenia przy 1 MAC to ok. 36642 taktów, więc wąskim gardłem są obliczenia. Nawet przy pełnym rozwinięciu (P = 561) obliczenia zajmują 424 taktów, więcej niż transfer z narzutem hosta (341), bo zostaje rozbieg potoku dla każdego z 64 neuronów.

Surowe okno (9 x 128 próbek x 2 B) to 576 taktów transferu zamiast 141. Przy P = 1 to nadal mało, ale przy P = 16 (2682 taktów obliczeń) transfer z hostem byłby już ok. 30% czasu.

Nowe okno przychodzi co 1.28 s, czyli co 128000000 taktów. Każdy wariant mieści się z ogromnym zapasem, więc o wyborze decyduje energia, nie szybkość.

