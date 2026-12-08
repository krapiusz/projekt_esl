# Raport: rozpoznawanie aktywności (HAR) na FPGA

Zespół: TODO (imiona i nazwiska, 3 osoby). Wersja do oceny: tag `final`.

Liczby w częściach 4–6 pochodzą z `results/` i są generowane przez `python run.py`. Dopóki
nie ma raportów z Vitisa, takty to model kosztu, a moc to założenie. Tabela mówi to przy każdej liczbie.

## I. Specyfikacja i kryteria

Układ dostaje okno 2,56 s z akcelerometru i żyroskopu smartfona, opisane 561 cechami
(zbiór UCI HAR), i zwraca jedną z 6 klas: chodzenie, schody w górę, schody w dół, siedzenie,
stanie, leżenie. Liczy to sieć MLP 561 → 64 → 6 w int8.

Interfejs bloku `mlp_hw`:
- wejście: `x[K]`, int8, pamięć (ap_memory); K = 561 albo 128 w wariancie V3
- wyjście: `logity[6]`, int32, oraz numer klasy jako wartość zwracana
- sterowanie: ap_ctrl_hs (start/done), więc testbench nie zakłada stałego opóźnienia

Kryteria w kolejności ważności:

| # | kryterium | wymaganie | skąd |
|---|---|---|---|
| 1 | dokładność int8 na zbiorze testowym (2947 okien) | ≥ 90%, strata wobec float ≤ 1 p.p. | L06 |
| 2 | czas decyzji | < 1,28 s, bo nowe okno przychodzi co 1,28 s (zakładka 50%) | czas rzeczywisty |
| 3 | energia na decyzję | jak najmniejsza, bo to urządzenie noszone | L01–L02 |
| 4 | zasoby | mieści się w xc7a35t: 90 DSP, 100 BRAM18, 20 800 LUT, 41 600 FF | płytka Basys3/Arty |

Zegar docelowy to 100 MHz. Punktem odniesienia jest wariant V0 (jedna jednostka MAC).
Próg 90% ustaliliśmy sami. Pełna sieć osiąga ok. 95%, więc daliśmy sobie zapas na
warianty, które oszczędzają energię kosztem dokładności.

## 2. Model referencyjny i testy

**Model float** (`model/siec.py`): MLP K → 64 → 6 z ReLU. Trenujemy go raz skryptem
`model/trening.py` w numpy (Adam, 30 epok, ziarno 0, ok. 2 s). Wagi są w repo w `model/wagi/`,
więc wyniki nie zależą od tego, czy trening da się powtórzyć co do bitu na innym komputerze.

**Model bitowy** (`siec.forward_int8`): kwantyzacja symetryczna int8, jedna skala na tensor.

| tensor | skala | typ |
|---|---|---|
| wejście x | 1/127 (cechy UCI są już w [-1, 1]) | int8 |
| W1, W2 | max\|W\| / 127 | int8 |
| b1, b2 | s_x·s_W1, s_h·s_W2 | int32 |
| h (warstwa ukryta) | 99,9 percentyl aktywacji na zbiorze treningowym / 127 | int8, 0..127 po ReLU |

Przejście z akumulatora na h to `h = min((max(acc, 0)·M + 2^23) >> 24, 127)`, gdzie M = 10627 dla K = 561.
Warstwy 2 nie przeskalowujemy, bo argmax działa wprost na logitach int32.

**Pary porównań:**
- model bitowy a float: próg dokładności. Strata ≤ 1 p.p. i wynik ≥ 90%. Tolerancja na logitach
  nie ma tu sensu, bo float i int8 mają inne skale, a liczy się decyzja.
- układ a model bitowy: logity int32 bit w bit. Komparator jest w jednym miejscu,
  w `hw/tb_mlp_hw.cpp`.

**Wektory** (`model/eksport.py`, pliki w `hw/dane/K<K>/`):

| zestaw | liczba | co sprawdza |
|---|---|---|
| ręczny | 1 | x = 0. Wynik liczony osobno pętlami w `test_model.py`, bez kodu modelu |
| brzegowe | 8 | same 127, same -128, naprzemienne ±, impuls na pierwszej i ostatniej cesze, max i min akumulatora (znaki x zgodne ze znakami wag jednego neuronu) |
| losowe | 1000 | cały zakres int8, ziarno 2026 |
| test | 2947 | zbiór testowy UCI HAR, inne osoby niż w treningu |

Ten sam testbench działa w trzech miejscach: g++, csim w Vitisie i kosymulacja RTL. Implementacja
jest parametrem (`-DP`, katalog z danymi). Pusty albo niepełny zestaw kończy się błędem.

Testy modelu (`model/test_model.py`, log w `results/logi/test_model.log`):
wektor ręczny, nasycenie na wektorach brzegowych, szerokość akumulatora, liczba wyników,
int8 a float, próg z punktu 1 i zgodność plików w `hw/dane` z modelem.

**Test regresyjny.** Pierwsza wersja wektorów brzegowych (same ±127) nie wprowadzała żadnego
neuronu w nasycenie, bo wagi o różnych znakach się znosiły. Wykrył to test „brzegowe”.
Dodaliśmy wektory max/min akumulatora i teraz nasycenie jest sprawdzane bit w bit.
Kolejne wektory, które wykryją błąd, dopisujemy do zestawu brzegowego.

## 3. Architektura

```
 host (procesor)                                akcelerator mlp_hw
 ┌────────────┐  x[K] int8   ┌──────────────────────────────────────────────────────┐
 │ cechy okna ├─────────────►│ MAC x P ──► acc1[64] int32 ──► ReLU, (·M)>>24, ≤127   │
 │            │              │ W1 w BRAM                          │                  │
 │            │  klasa       │                                    ▼ h[64] int8       │
 │            │◄─────────────┤ argmax ◄── logity[6] int32 ◄── MAC x P (W2 w BRAM)    │
 └────────────┘  logity[6]   └──────────────────────────────────────────────────────┘
```

- Pętla po wejściach ma `PIPELINE II=1`: co takt wchodzi P par (waga, cecha).
  Po każdym neuronie potok się opróżnia, co daje ok. D = 4 takty straty.
- P > 1: pętla MAC jest rozwinięta, a `ARRAY_PARTITION cyclic factor=P` dzieli W1, W2, x i h
  na P banków. Bez tego P mnożarek nie przeczyta wag w jednym takcie.
- Takty na okno ≈ 64·(⌈K/P⌉ + D) + (64 + D) + 6·(⌈64/P⌉ + D) + 6. Dla V0 to 36 642.
- Akumulator: najgorszy przypadek to K·128·127 = 9 119 616 dla K = 561, czyli 25 bitów ze znakiem.
  Wektory max/min akumulatora dają 881 606 (21 bitów). Używamy int32.

## 4. Zbadane warianty

Prototyp wirtualny (`model/prototyp.py`, `results/prototyp.md`) pokazuje, że wąskim gardłem
są obliczenia: transfer 561 cech to 141 taktów, a obliczenia przy 1 MAC to ok. 36 600 taktów.
Mamy więc dwie dźwignie: więcej MAC-ów albo mniej pracy.

| wariant | jedna zmiana | dlaczego |
|---|---|---|
| V0 | odniesienie: 1 MAC z potokiem, 561 cech | wariant 0 z karty |
| V1 | 4 MAC zamiast 1 | wąskie gardło to liczba mnożarek |
| V2 | 16 MAC zamiast 4 | czy dalej skaluje się liniowo, ile kosztuje BRAM |
| V3 | 128 cech zamiast 561 (ranking ANOVA-F) | mniej MAC na okno, mniej wag, kosztem dokładności |

Rozważone, ale niezrobione:
- surowe okna (9 × 128 próbek) i splot 1D w strumieniu: zabrakło czasu, opis w części 7
- jedna spłaszczona pętla bez opróżniania potoku między neuronami: zysk ok. 64·D = 256 taktów,
  czyli 0,7% dla V0, ale ok. 10% dla V2

## 5. Dowody weryfikacji

Stan na dziś, bez Vitisa:

> `tb_mlp_hw` przechodzi w csim (g++) dla V0, V1, V2 i V3, bit w bit wobec modelu bitowego,
> dla 1000 losowych wektorów (ziarno 2026), 8 brzegowych, 1 ręcznego i 2947 okien testowych.
> Logi: `results/logi/csim_V*.log`.

Po labie (TODO, uzupełnić z `results/hls/V*/`):

> `tb_mlp_hw` przechodzi w csim w Vitis HLS (wszystkie 3956 wektorów) i w kosymulacji RTL
> (po 20 wektorów z każdego zestawu, wszystkie brzegowe) dla V0–V3, bit w bit wobec modelu bitowego.

Zgodnie z regułą trzech: przy 3956 wektorach bez błędu częstość błędu jest na poziomie
ufności 95% mniejsza niż 3/3956 ≈ 0,08%. Rzadszych błędów test nie wyklucza.

## 6. Wyniki wobec odniesienia

Pełna tabela: [results/warianty.md](../results/warianty.md). Skrót (takty z modelu, przed syntezą):

| wariant | takty/okno | wobec V0 | BRAM18 | dokładność int8 |
|---|---|---|---|---|
| V0 | 36 642 | 1× | 19 | 94,71% |
| V1 | 9 474 | 3,9× mniej | 24 | 94,71% |
| V2 | 2 682 | 13,7× mniej | 48 | 94,71% |
| V3 | 8 930 | 4,1× mniej | 5 | 91,18% |

![takty a liczba MAC](../results/wykres_warianty.png)

![dokładność a liczba cech](../results/wykres_mniej_cech.png)

Wnioski (do potwierdzenia raportem syntezy):
- Kwantyzacja do int8 nie kosztuje dokładności: 94,71% w float i w int8, a 99,5% decyzji jest takich samych.
- Więcej MAC skraca czas prawie liniowo. Przy 16 MAC rośnie jednak udział rozbiegu potoku,
  więc zamiast 16× jest 13,7×. BRAM rośnie, bo wagi dzielimy na banki.
- V3 daje podobne przyspieszenie jak V1 bez dodatkowych mnożarek i z 4× mniejszą pamięcią wag,
  ale traci 3,5 p.p. dokładności. Spełnia próg 90% z małym zapasem.
- Wszystkie warianty spełniają wymaganie czasu z zapasem kilku rzędów wielkości. O wyborze decyduje energia (TODO: moc z Vivado).

## 7. Ograniczenia i dalsze kroki

- Takty, zasoby i moc to na razie model i założenia. Po labie zastąpią je raporty z `results/hls/`.
- Moc z Vivado jest liczona bez wektorów aktywności (vectorless), więc to szacunek.
- Energia na okno liczy tylko czas obliczeń. Układ przez resztę z 1,28 s nic nie robi, ale pobiera
  moc statyczną (dla Artix-7 rzędu 0,07 W, czyli ok. 90 mJ na okno). To dużo więcej niż µJ
  na obliczenia. W prawdziwym urządzeniu trzeba by usypiać układ między oknami albo wybrać mniejszy układ.
- 561 cech liczy host (smartfon) i tego kosztu nie liczymy. Wariant z surowymi oknami
  przeniósłby tę pracę do układu, a transfer wzrósłby do 576 taktów na okno.
- Interfejs to ap_memory, a nie AXI. Prototyp zakłada magistralę 32-bit i 200 taktów narzutu hosta;
  to założenia, a nie pomiar.
- Model trenowany z jednym ziarnem. Wynik dla innego ziarna może się różnić o ułamek punktu procentowego.

Dalej: kosymulacja wszystkich wariantów, AXI-Stream + DMA, splot 1D na surowych oknach,
spłaszczona pętla, pokaz na płytce.
