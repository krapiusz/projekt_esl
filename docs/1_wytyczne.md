# Wytyczne tematu i gdzie są w repo

> **Temat 12: Rozpoznawanie aktywności z akcelerometru (HAR)**. Zakres: sieć w całości.

## 1. Co budujemy

Mały klasyfikator rozpoznaje 6 czynności z sygnałów smartfona: chodzenie, schody
w górę, schody w dół, siedzenie, stanie i leżenie. Klasyfikator liczy sprzętowy
akcelerator na FPGA.

| Gdzie w repo | Co |
|---|---|
| [hls/mlp_hw.cpp](../hls/mlp_hw.cpp) | akcelerator (sprzęt) |
| [python/mlp.py](../python/mlp.py) | ta sama sieć w Pythonie (float i int8) |

## 2. Gotowy model i dane

- **Dane:** UCI *Human Activity Recognition Using Smartphones*. Każde okno (2,56 s, 128 próbek)
  ma 561 gotowych cech w zakresie [-1, 1]. Jest 7352 okien treningowych i 2947 testowych.
- **Model:** MLP **561 → 64 → 6** z ReLU. Trening trwa kilka sekund.
  Wytyczne pozwalają na scikit-learn albo Keras. Tu trening jest w samym numpy
  (Adam + entropia krzyżowa, ok. 40 linii), więc repo nie ma ciężkich zależności.

| Gdzie w repo | Co |
|---|---|
| [python/krok1_dane.py](../python/krok1_dane.py) | pobranie zbioru |
| [python/krok2_trening.py](../python/krok2_trening.py) | trening, zapis `wyniki/model_float.npz` |

## 3. Wariant 0 (minimum)

**Jedna jednostka MAC z potokiem, MLP na gotowych cechach.**
Co takt jeden iloczyn `waga × cecha` trafia do akumulatora. Na jedno okno przypada
561·64 + 64·6 = 36 288 operacji MAC, czyli ok. 36,6 tys. taktów.

| Gdzie w repo | Co |
|---|---|
| [hls/mlp_hw.cpp](../hls/mlp_hw.cpp) z `P = 1` | wariant 0 |
| [python/krok3_kwantyzacja.py](../python/krok3_kwantyzacja.py) | wagi int8 dla sprzętu |
| [hls/tb_mlp_hw.cpp](../hls/tb_mlp_hw.cpp) | test zgodności z modelem bit w bit |

## 4. Ulepszenia

| # | Ulepszenie | Stan | Gdzie |
|---|---|---|---|
| 1 | **P jednostek MAC** pracujących równolegle | gotowe w C++ i w modelu kosztu | `P` w [hls/mlp_hw.h](../hls/mlp_hw.h), na labie `python krok4_synteza.py 2 4 8 16` |
| 2 | **Surowe okna + mały splot 1D w strumieniu** | do zrobienia | plan w [2_architektura.md](2_architektura.md#ulepszenie-2-surowe-okna--splot-1d-w-strumieniu) |
| 3 | **Mniej cech (wybór) a dokładność** | gotowe | [python/ulepszenie_mniej_cech.py](../python/ulepszenie_mniej_cech.py) |

## 5. Co mierzyć (kryteria)

| Kryterium | Jak liczymy | Gdzie |
|---|---|---|
| **Takty na okno** | wzór w `krok5_ocena.takty()`, potem raport `csynth` z Vitis HLS | `wyniki/wyniki.md` |
| **DSP / BRAM** | szacunek z wzoru, potem raport Vitis HLS lub Vivado | `wyniki/wyniki.md` |
| **Dokładność int8 wobec float** | ten sam zbiór testowy, plus zgodność decyzji i macierz pomyłek | `wyniki/wyniki.md` |
| **Energia na decyzję (szacunek)** | `E = P_moc · takty / f_zegara`, `P_moc` z Vivado `report_power` | `wyniki/wyniki.md`, `MOC_W` w `config.py` |

## 6. Związek z wykładami

| Wykład | Temat | Gdzie w projekcie |
|---|---|---|
| **L01–L02** | kryteria projektowe; urządzenie noszone, więc liczy się energia | energia na decyzję, decyzje/s, wybór P jako kompromis między energią a zasobami ([krok5_ocena.py](../python/krok5_ocena.py)) |
| **L05** | warstwy sieci | warstwa gęsta jako pętla MAC, `warstwa<NI,NO>()` w [mlp_hw.cpp](../hls/mlp_hw.cpp) |
| **L06** | kwantyzacja | int8 symetryczna, przeskalowanie `(acc·M) >> 24`, porównanie int8 i float ([mlp.py](../python/mlp.py)) |
| **L07** | prototyp: od czujnika do decyzji | cały tor: okno z czujnika, cechy, akcelerator, klasa. Demo na płytce jest do zrobienia |
