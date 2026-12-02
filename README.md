# HAR na FPGA: rozpoznawanie aktywności z akcelerometru

Projekt z ESL (2026/27). Sieć MLP 561 → 64 → 6 w int8 rozpoznaje 6 czynności
(chodzenie, schody w górę, schody w dół, siedzenie, stanie, leżenie) na podstawie cech
z akcelerometru i żyroskopu smartfona (zbiór UCI HAR). Sieć liczy akcelerator w HLS
(Vitis): jedna albo kilka jednostek MAC z potokiem.

Raport: [docs/raport.md](docs/raport.md). Tabela wariantów: [results/warianty.md](results/warianty.md).

## Struktura

```
model/            model referencyjny i testy (Python)
  config.py       wszystkie parametry i lista wariantów V0–V3
  siec.py         sieć float, kwantyzacja, model bitowy int8
  trening.py      trening (raz), wagi w model/wagi/
  eksport.py      wagi int8 i wektory testowe do hw/dane/
  test_model.py   testy modelu bitowego
  prototyp.py     prototyp wirtualny: model kosztu host + transfer + akcelerator
  tabela.py       tabela wariantów i wykres
  mniej_cech.py   dokładność w funkcji liczby cech
  raporty.py      odczyt raportów Vitisa/Vivado z results/hls/
hw/               opis sprzętu (HLS C++) i testbench
  mlp_hw.cpp      akcelerator, parametr P = liczba MAC
  tb_mlp_hw.cpp   testbench (ten sam dla g++, csim i kosymulacji)
  run_hls.tcl     Vitis HLS dla jednego wariantu
  moc.tcl         Vivado: moc, zasoby, timing po implementacji
  dane/K561, K128 wygenerowane wagi i wektory (w repo, żeby na labie nie trzeba było trenować)
results/          tabela wariantów, wykresy, logi testów, raporty z labu (results/hls/V*/)
docs/raport.md    raport (7 części według L07)
run.py            jedno polecenie od źródeł do tabeli
```

## Uruchomienie

Potrzebny Python 3.9+ z numpy i matplotlib. g++ jest opcjonalny.

```bash
pip install -r requirements.txt
python run.py
```

To polecenie:
1. pobiera zbiór UCI HAR do `dane/` (raz, ok. 60 MB);
2. trenuje sieć, tylko jeśli w `model/wagi/` nie ma wag;
3. eksportuje wagi i wektory do `hw/dane/`;
4. uruchamia testy modelu;
5. puszcza testbench przez g++ dla każdego wariantu;
6. odtwarza tabelę wariantów i wykresy w `results/`.

Bez g++ krok 5 jest pomijany. Można też ustawić inny kompilator, np. `CXX="clang++"`.

Pojedyncze kroki: `python run.py model | csim | tabela`.

## Na labie (Vitis HLS)

1. Pobierz repo (`git clone ...` albo `git pull`).
2. Włącz środowisko Vitis. Ścieżka zależy od wersji na labie:
   ```bash
   source /tools/Xilinx/Vitis/2023.2/settings64.sh      # Linux, starsze wersje
   source /tools/Xilinx/2025.1/Vitis/settings64.sh      # Linux, nowsze
   ```
   Na Windowsie: „Vitis HLS Command Prompt” z menu Start. Sprawdź, czy działa `vitis_hls -version` albo `vitis-run --help`.
3. Synteza wszystkich wariantów (csim + csynth, kilka minut na wariant):
   ```bash
   python run.py hls
   ```
   Pojedyncze warianty: `python run.py hls V0 V1`.
4. Kosymulacja RTL, po 20 wektorów z każdego zestawu:
   ```bash
   python run.py hls --cosim
   ```
5. Moc i zasoby po implementacji. To ok. 10 min na wariant, więc zrób przynajmniej V0 i V1:
   ```bash
   python run.py hls V0 V1 --impl
   ```
   Jeśli `moc.tcl` nie zadziała, otwórz w Vivado `hw/proj_V0/V0/impl/verilog/project.xpr`,
   wybierz Open Implemented Design, potem Report Power, i zapisz wynik jako `results/hls/V0/moc.rpt`.
6. Wyślij raporty:
   ```bash
   git add results && git commit -m "raporty z labu" && git push
   ```

Skrypt na końcu wypisuje podsumowanie. Dla każdego wariantu powinno być `test OK csim`
(albo `OK csim+cosim`) i `synteza jest`. Raporty trafiają do `results/hls/<wariant>/`:

| plik | co sprawdzić |
|---|---|
| `mlp_hw_csim.log` | `WYNIK: OK, bit w bit` |
| `mlp_hw_csynth.rpt` | latency (takty), zegar szacowany < 10 ns, BRAM_18K, DSP, FF, LUT |
| `mlp_hw_cosim.rpt` | status Pass |
| `moc.rpt`, `timing.rpt` | Total On-Chip Power, WNS ≥ 0 |

Bez Pythona na labie z katalogu `hw/` uruchom ręcznie
`WARIANT=V1 P=4 K=561 vitis_hls -f run_hls.tcl`. W Vitis 2025.1+ zamiast tego:
`vitis-run --mode hls --tcl run_hls.tcl`. Parametry wariantów są w `model/config.py`.

Po labie, w domu: `git pull`, a potem `python run.py tabela`. Tabela weźmie liczby z raportów
i przy każdej wpisze źródło (HLS / Vivado / model).

## Testy

- `model/test_model.py` sprawdza model bitowy:
  - wektor ręczny,
  - nasycenie i szerokość akumulatora na wektorach brzegowych,
  - int8 a float (strata ≤ 1 p.p.),
  - próg 90%.
- `hw/tb_mlp_hw.cpp` porównuje logity układu z modelem bitowym bit w bit na 4 zestawach:
  - ręczny: 1 wektor,
  - brzegowe: 8 wektorów,
  - losowe: 1000 wektorów, ziarno 2026,
  - testowy UCI: 2947 okien.

  Działa tak samo w g++, w csim i w kosymulacji RTL.
- Logi: `results/logi/`.

## Warianty

| | zmiana |
|---|---|
| V0 | 1 MAC z potokiem, 561 cech (odniesienie) |
| V1 | 4 MAC zamiast 1 |
| V2 | 16 MAC zamiast 4 |
| V3 | 128 cech zamiast 561 |

Wyniki: [results/warianty.md](results/warianty.md), prototyp wirtualny: [results/prototyp.md](results/prototyp.md),
liczba cech: [results/mniej_cech.md](results/mniej_cech.md).

## Oddanie

Termin: 12.12, godz. 23:59, w zadaniu w Teams (link do repo + nazwa tagu). Prezentacja: 9.12.

- [ ] `python run.py` przechodzi na czystym klonie
- [ ] raporty z labu w `results/hls/V0..V3`, tabela przeliczona
- [ ] raport: TODO uzupełnione (zespół, wyniki z syntezy, moc)
- [ ] `git tag final && git push --tags`

## Użycie narzędzi AI

Używaliśmy Claude (Anthropic). Pomagał przy szkielecie kodu w Pythonie i HLS, przy skryptach Tcl
i przy pierwszej wersji dokumentacji. Każdy fragment przejrzeliśmy i uruchomiliśmy.
Poprawność sprawdzamy testami opartymi na modelu referencyjnym, który rozumiemy,
i na rachunku ręcznym (wektor zerowy w `test_model.py`), a nie na samym wygenerowanym kodzie.
Za wszystkie decyzje projektowe i wyniki odpowiada zespół.
