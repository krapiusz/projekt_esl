# Raport: rozpoznawanie aktywności (HAR) na FPGA

Zespół: Kamil Szulc, Piotr Krawczyk. Oceniana wersja: tag `final`.

Wszystkie liczby w częściach 4–6 są brane z `results/`. Tabelę generuje `python run.py tabela`
z raportów w `results/hls/V*/`, a przy każdej liczbie jest zaznaczone, skąd pochodzi (HLS,
Vivado albo model). Narzędzia: Vitis HLS i Vivado 2026.2 na Windows 10, układ xc7a35tcpg236-1,
zegar docelowy 10 ns.

## 1. Specyfikacja i kryteria

Na wejściu układ dostaje jedno okno pomiarowe (2,56 s danych z akcelerometru i żyroskopu
telefonu) opisane 561 cechami ze zbioru UCI HAR. Na wyjściu ma podać jedną z 6 klas:
chodzenie, schody w górę, schody w dół, siedzenie, stanie albo leżenie. Klasyfikację robi
sieć MLP 561-64-6 w int8.

Blok `mlp_hw` ma taki interfejs:
- wejście `x[K]` (int8, ap_memory), gdzie K = 561, a w wariancie V3 K = 128,
- wyjście `logity[6]` (int32), a numer klasy jest zwracany jako wartość funkcji,
- sterowanie ap_ctrl_hs (start/done), dzięki czemu testbench nie musi zakładać stałego opóźnienia.

Kryteria, od najważniejszego:

| # | kryterium | wymaganie | skąd |
|---|---|---|---|
| 1 | dokładność int8 na zbiorze testowym (2947 okien) | ≥ 90%, strata wobec float ≤ 1 p.p. | L06 |
| 2 | czas decyzji | < 1,28 s, bo nowe okno przychodzi co 1,28 s (zakładka 50%) | czas rzeczywisty |
| 3 | energia na decyzję | jak najmniejsza, bo to urządzenie noszone | L01–L02 |
| 4 | zasoby | musi się zmieścić w xc7a35t: 90 DSP, 100 BRAM18, 20 800 LUT, 41 600 FF | płytka Basys3/Arty |

Celujemy w zegar 100 MHz, a punktem odniesienia jest wariant V0 z jedną jednostką MAC.
Próg 90% wybraliśmy sami. Pełna sieć ma ok. 95%, więc zostaje trochę miejsca na warianty,
które oszczędzają energię kosztem dokładności.

## 2. Model referencyjny i testy

### Model float

Model float (`model/siec.py`) to MLP K-64-6 z ReLU. Trenujemy go jednorazowo skryptem
`model/trening.py` napisanym w samym numpy (Adam, 30 epok, ziarno 0, trwa ok. 2 s). Wagi
trzymamy w repo w `model/wagi/`, żeby wyniki nie zależały od tego, czy trening na innym
komputerze wyjdzie identyczny co do bitu.

### Model bitowy

W modelu bitowym (`siec.forward_int8`) używamy symetrycznej kwantyzacji int8 z jedną skalą
na cały tensor:

| tensor | skala | typ |
|---|---|---|
| wejście x | 1/127 (cechy UCI są już w [-1, 1]) | int8 |
| W1, W2 | max\|W\| / 127 | int8 |
| b1, b2 | s_x·s_W1, s_h·s_W2 | int32 |
| h (warstwa ukryta) | 99,9 percentyl aktywacji na zbiorze treningowym / 127 | int8, 0..127 po ReLU |

Z akumulatora do h przechodzimy wzorem `h = min((max(acc, 0)·M + 2^23) >> 24, 127)`, gdzie
dla K = 561 M = 10627. Drugiej warstwy nie przeskalowujemy, bo argmax można policzyć
bezpośrednio na logitach int32.

### Co z czym porównujemy

Model bitowy porównujemy z modelem float tylko na poziomie dokładności: int8 może stracić
najwyżej 1 p.p. i musi mieć co najmniej 90%. Porównywanie samych logitów z jakąś tolerancją
nic by nie dało, bo float i int8 mają inne skale, a dla nas liczy się decyzja.

Układ porównujemy z modelem bitowym dokładnie, bit w bit na logitach int32. Porównanie jest
zrobione tylko w jednym miejscu, w `hw/tb_mlp_hw.cpp`.

### Wektory testowe

Wektory generuje `model/eksport.py`, pliki są w `hw/dane/K<K>/`:

| zestaw | liczba | co sprawdza |
|---|---|---|
| ręczny | 1 | x = 0, wynik policzony osobno pętlami w `test_model.py`, bez użycia kodu modelu |
| brzegowe | 8 | same 127, same -128, naprzemienne ±, impuls na pierwszej i ostatniej cesze, max i min akumulatora (znaki x zgodne ze znakami wag jednego neuronu) |
| losowe | 1000 | cały zakres int8, ziarno 2026 |
| test | 2947 | zbiór testowy UCI HAR (inne osoby niż w treningu) |

Testbench jest jeden i używamy go w g++, w csim w Vitisie i w kosymulacji RTL. Implementację
wybiera się parametrem (`-DP` i katalog z danymi). Jeśli któryś zestaw jest pusty albo
niepełny, test kończy się błędem.

W `model/test_model.py` (log w `results/logi/test_model.log`) sprawdzamy wektor ręczny,
nasycenie na wektorach brzegowych, szerokość akumulatora, liczbę wyników, int8 a float, próg
z punktu 1 i to, czy pliki w `hw/dane` zgadzają się z modelem.

### Test regresyjny

Pierwsza wersja wektorów brzegowych miała same wartości ±127 i, jak się okazało, nie
wprowadzała w nasycenie żadnego neuronu, bo wagi o różnych znakach się znosiły. Wyszło to na
teście „brzegowe”. Dodaliśmy wtedy wektory, które dają maksymalny i minimalny akumulator, i od
tej pory nasycenie też jest sprawdzane bit w bit. Każdy kolejny wektor, który znajdzie jakiś
błąd, dopisujemy do zestawu brzegowego.

## 3. Architektura

```
   host                         akcelerator mlp_hw
 +------------+              +----------------------------------------------------+
 | cechy okna |--x[K] int8-->| MAC x P -> acc1[64] int32 -> ReLU, (*M)>>24, <=127 |
 |            |              | (W1 w BRAM)                   |                    |
 |            |              |                               v h[64] int8         |
 |            |<--klasa,-----| argmax <- logity[6] int32 <- MAC x P (W2 w BRAM)   |
 +------------+   logity[6]  +----------------------------------------------------+
```

- Pętla po wejściach ma `PIPELINE II=1`, czyli w każdym takcie wchodzi P par (waga, cecha).
  Zakładaliśmy, że po każdym neuronie potok się opróżnia i tracimy na tym ok. D = 4 takty.
  Synteza pokazała, że w warstwie 1 HLS sam spłaszczył pętle po neuronach i wejściach
  (V0: 35 913 = 64·561 + 9 taktów), więc tej straty tam nie ma. W warstwie 2 zostaje.
- Przy P > 1 pętla MAC jest rozwinięta, a W1, W2, x i h są podzielone na P banków przez
  `ARRAY_PARTITION cyclic factor=P`. Bez tego P mnożarek nie dałoby rady odczytać wag
  w jednym takcie.
- Nasz model kosztu liczy takty na okno jako 64·(⌈K/P⌉ + D) + (64 + D) + 6·(⌈64/P⌉ + D) + 6.
  Dla V0 wychodzi 36 642, a synteza daje 36 441 (błąd modelu +0,6%, szczegóły w części 6).
- Zasoby (synteza V0): 4 DSP, czyli MAC warstwy 1, MAC warstwy 2, liczenie adresu wagi
  i przeskalowanie przez M. Wagi W1 (35 904 B) zajmują 32 BRAM18, a nie 18, bo HLS zaokrągla
  głębokość pamięci w górę do potęgi dwójki.
- Akumulator w najgorszym przypadku dochodzi do K·128·127 = 9 119 616 (dla K = 561), co
  wymaga 25 bitów ze znakiem. Wektory max/min z zestawu brzegowego dają 881 606 (21 bitów).
  Używamy int32, więc zapas jest.

## 4. Zbadane warianty

Z prototypu wirtualnego (`model/prototyp.py`, wyniki w `results/prototyp.md`) wynika, że
ograniczają nas obliczenia, a nie transfer. Przesłanie 561 cech to 141 taktów, a same
obliczenia przy 1 MAC to ok. 36 600 taktów. Czas można więc skrócić na dwa sposoby: dodać
MAC-i albo zmniejszyć ilość pracy.

| wariant | co zmieniamy | po co |
|---|---|---|
| V0 | odniesienie: 1 MAC z potokiem, 561 cech | wariant 0 z karty |
| V1 | 4 MAC zamiast 1 | wąskim gardłem jest liczba mnożarek |
| V2 | 16 MAC zamiast 4 | czy dalej skaluje się liniowo i ile to kosztuje w BRAM |
| V3 | 128 cech zamiast 561 (ranking ANOVA-F) | mniej MAC na okno i mniej wag, kosztem dokładności |

Rozważaliśmy też dwie inne rzeczy, ale ich nie zrobiliśmy:
- przetwarzanie surowych okien (9 × 128 próbek) splotem 1D w strumieniu – nie starczyło
  czasu, więcej w części 7,
- spłaszczenie pętli, tak żeby potok nie opróżniał się między neuronami. Okazało się, że
  w warstwie 1 HLS zrobił to sam (część 3). Zostaje warstwa 2, czyli ok. 6·D = 24 takty,
  więc osobny wariant nie jest wart zachodu.

## 5. Dowody weryfikacji

> `tb_mlp_hw` przechodzi w kosymulacji RTL (Vitis HLS 2026.2, xsim) dla V0, V1, V2 i V3,
> bit w bit wobec modelu bitowego, na wszystkich 3956 wektorach: 1 ręcznym, 8 brzegowych,
> 1000 losowych (ziarno 2026) i 2947 oknach testowych. Ten sam test przechodzi wcześniej w csim
> w Vitisie i w g++. Raporty: `results/hls/V*/mlp_hw_cosim.rpt` (status Pass),
> `mlp_hw_csim.log` i `results/logi/csim_V*.log`.

Kosymulacja miała iść tylko po 20 wektorów z każdego zestawu (`LIMIT_COSIM`), ale w Vitisie
2026.2 ten limit nie zadziałał (najpewniej testbench nie dostał makra `__RTL_SIMULATION__`),
więc przez RTL przeszły wszystkie wektory. Trwało to ok. 20 min dla V0 i kilka minut dla pozostałych. Opóźnienie zmierzone
w RTL jest stałe dla każdego wektora (V0: 36 424 takty), bo pętle nie zależą od danych.

Z reguły trzech wynika, że skoro 3956 wektorów przeszło bez błędu, to z ufnością 95%
częstość błędów jest mniejsza niż 3/3956 ≈ 0,08%. Rzadszych błędów ten test nie wyklucza.

## 6. Wyniki wobec odniesienia

Pełna tabela jest w [results/warianty.md](../results/warianty.md). Poniżej skrót. Takty
i zasoby są z syntezy HLS, f_max i moc z Vivado po implementacji, energia na okno to
moc · takty / 100 MHz (szacunek).

| wariant | takty/okno | czas [µs] | wobec V0 | DSP | BRAM18 | f_max [MHz] | moc [W] | energia/okno [µJ] | dokładność int8 |
|---|---|---|---|---|---|---|---|---|---|
| V0 | 36 441 | 364 | 1× | 4 | 34 | 143 | 0,101 | 36,8 | 94,71% |
| V1 | 9 276 | 93 | 3,9× mniej | 7 | 33 | 130 | 0,123 | 11,4 | 94,71% |
| V2 | 2 494 | 25 | 14,6× mniej | 24 | 33 | 130 | 0,159 | 4,0 | 94,71% |
| V3 | 8 727 | 87 | 4,2× mniej | 3 | 6 | 146 | 0,080 | 7,0 | 91,18% |

Model kosztu z prototypu wirtualnego wobec syntezy (`results/prototyp.md`):

| wariant | model | HLS | błąd modelu |
|---|---|---|---|
| V0 | 36 642 | 36 441 | +0,6% |
| V1 | 9 474 | 9 276 | +2,1% |
| V2 | 2 682 | 2 494 | +7,5% |
| V3 | 8 930 | 8 727 | +2,3% |

Model przeszacowuje, bo zakładał opróżnianie potoku po każdym neuronie warstwy 1, a HLS
spłaszczył te pętle. Strata, której nie ma, to ok. 200 taktów, a przy 16 MAC to już 7,5%
całości. Z BRAM pomyliliśmy się bardziej: model przewidywał wzrost z 19 do 48 BRAM18 przy
16 MAC, a synteza daje 33–34 dla V0, V1 i V2. Każdy bank wag i tak jest zaokrąglany do potęgi
dwójki, więc podział na banki prawie nic nie dokłada.

![takty a liczba MAC](../results/wykres_warianty.png)

![dokładność a liczba cech](../results/wykres_mniej_cech.png)

Wnioski:
- Kwantyzacja do int8 nic nas nie kosztuje. Dokładność w float i w int8 to 94,71%, a 99,5%
  decyzji jest identycznych.
- Dodawanie MAC-ów skraca czas prawie liniowo: 3,9× dla 4 MAC i 14,6× dla 16 MAC. Do 16× brakuje,
  bo ⌈561/16⌉ = 36 zamiast 35,06 i zostaje stały koszt przeskalowania i warstwy 2.
  BRAM prawie się nie zmienia (33–34), za to DSP rośnie z 4 do 24.
- Więcej MAC to większa moc (0,101 → 0,159 W), ale czas spada szybciej, więc energia na okno
  maleje: V2 zużywa 4,0 µJ, czyli 9 razy mniej niż V0.
- V3 przyspiesza tak jak V1, ale bez dodatkowych mnożarek, z 6 BRAM18 zamiast 34 i z najmniejszą
  mocą (0,080 W). Płacimy za to 3,5 p.p. dokładności – próg 90% jest spełniony, ale
  z niewielkim zapasem.
- Wymaganie czasowe spełniają wszystkie warianty, i to z zapasem kilku rzędów wielkości
  (najwolniejszy V0 liczy okno w 364 µs, a okno przychodzi co 1,28 s). Wszystkie mieszczą się
  w xc7a35t z dużym zapasem i spełniają 100 MHz (f_max ≥ 130 MHz).
- Jeśli liczyć tylko energię obliczeń, wybralibyśmy V2. Ale moc statyczna (0,069 W) to ok. 2/3
  mocy V0 i płynie cały czas, także gdy układ czeka na kolejne okno (część 7). Dlatego
  w praktyce o energii decyduje usypianie układu, a nie liczba MAC.

## 7. Ograniczenia i dalsze kroki

- Takty i zasoby w tabeli są z raportu syntezy HLS. Po implementacji LUT i FF wychodzi 3–4 razy
  mniej (V0: 248 LUT i 262 FF zamiast 1012 i 731, `results/hls/V*/zasoby_impl.rpt`), więc
  szacunek HLS jest ostrożny.
- Moc z Vivado liczymy bez wektorów aktywności (vectorless, Confidence Medium), więc to tylko
  szacunek. Energia na okno to ta moc razy czas obliczeń.
- Energia na okno uwzględnia tylko czas obliczeń. Przez resztę z 1,28 s układ nic nie liczy,
  ale dalej pobiera moc statyczną. Vivado podaje dla xc7a35t 0,069 W, czyli ok. 88 mJ na okno,
  dużo więcej niż µJ zużywane na same obliczenia. W prawdziwym urządzeniu trzeba by usypiać
  układ między oknami albo wziąć mniejszy układ.
- Nie liczymy kosztu wyznaczenia 561 cech, które liczy host (telefon). Wariant na surowych
  oknach przeniósłby tę pracę do układu, a transfer urósłby do 576 taktów na okno.
- Interfejs to ap_memory, a nie AXI. W prototypie zakładamy magistralę 32-bitową i 200 taktów
  narzutu po stronie hosta. To założenia, a nie pomiary.
- Sieć była trenowana tylko z jednym ziarnem. Dla innego ziarna wynik może się różnić
  o ułamek punktu procentowego.

- Testy na płytce nie były robione. Wszystkie wyniki pochodzą z symulacji i raportów narzędzi.

Co dalej: AXI-Stream z DMA, pomiar mocy z prawdziwą aktywnością (plik SAIF z kosymulacji),
spłaszczenie pętli warstwy 2, splot 1D na surowych oknach i pokaz na płytce.
