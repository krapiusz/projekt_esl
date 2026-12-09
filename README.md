# HAR na FPGA – rozpoznawanie aktywności

Projekt na ESL (2026/27). Rozpoznajemy 6 czynności (chodzenie, wchodzenie po schodach,
schodzenie po schodach, siedzenie, stanie, leżenie) na podstawie cech z akcelerometru
i żyroskopu w telefonie, korzystając ze zbioru UCI HAR. Klasyfikatorem jest mała sieć MLP
561-64-6 skwantowana do int8, a akcelerator do niej napisaliśmy w Vitis HLS (jedna albo kilka
jednostek MAC z potokiem).

Raport jest w [docs/raport.md](docs/raport.md), porównanie wariantów w [results/warianty.md](results/warianty.md).

## Co jest w repo

```
model/            model referencyjny i testy (Python)
  config.py       parametry i lista wariantów V0-V3
  siec.py         sieć float, kwantyzacja i model bitowy int8
  trening.py      trening (robiony raz), wagi lądują w model/wagi/
  eksport.py      eksport wag int8 i wektorów testowych do hw/dane/
  test_model.py   testy modelu bitowego
  prototyp.py     prototyp wirtualny (host + transfer + akcelerator)
  tabela.py       tabela wariantów i wykres
  mniej_cech.py   dokładność w zależności od liczby cech
  raporty.py      czytanie raportów z Vitisa/Vivado z results/hls/
hw/               akcelerator w HLS C++ i testbench
  mlp_hw.cpp      akcelerator, P = liczba MAC
  tb_mlp_hw.cpp   testbench (ten sam dla g++, csim i kosymulacji)
  run_hls.tcl     Vitis HLS dla jednego wariantu
  moc.tcl         Vivado: moc, zasoby i timing po implementacji
  dane/K561, K128 wagi i wektory (są w repo, żeby na labie nie trzeba było trenować)
results/          tabela wariantów, wykresy, logi z testów, raporty z labu (results/hls/V*/)
docs/raport.md    raport (7 części według L07)
run.py            uruchamia wszystko od początku do tabeli
```

## Jak uruchomić

Wystarczy Python 3.9+ z numpy i matplotlib. g++ przydaje się do testbencha, ale nie jest konieczny.

```bash
pip install -r requirements.txt
python run.py
```

Skrypt najpierw ściąga UCI HAR do `dane/` (ok. 60 MB, tylko za pierwszym razem), trenuje sieć,
jeśli w `model/wagi/` nie ma jeszcze wag, eksportuje wagi i wektory do `hw/dane/` i odpala testy
modelu. Potem kompiluje testbench g++ dla każdego wariantu i na koniec generuje tabelę wariantów
i wykresy w `results/`. Jak nie ma g++, testbench jest pomijany. Inny kompilator można ustawić
przez `CXX`, np. `CXX="clang++"`.
Na Windowsie bez g++ działa ten z instalacji Vitisa, wystarczy dodać go do PATH w cmd:
`set PATH=C:\AMDDesignTools\2026.2\tps\mingw\10.0.0\win64.o\nt\bin;%PATH%`.

Można też odpalić tylko jeden etap: `python run.py model`, `python run.py csim` albo `python run.py tabela`.

## Na labie (Vitis HLS)

1. Ściągnąć repo (`git clone ...` albo `git pull`).
2. Załadować środowisko Vitisa. Ścieżka zależy od tego, jaka wersja jest zainstalowana:
   ```bash
   source /tools/Xilinx/Vitis/2023.2/settings64.sh      # Linux, starsze wersje
   source /tools/Xilinx/2025.1/Vitis/settings64.sh      # Linux, nowsze
   ```
   Na Windowsie w zwykłym cmd: `call C:\AMDDesignTools\2026.2\Vitis\settings64.bat` (ścieżka zależy od
   instalacji). Czy działa, można sprawdzić przez `vitis_hls -version` albo `vitis-run --help`.
3. Csim i synteza wszystkich wariantów (kilka minut na każdy):
   ```bash
   python run.py hls
   ```
   Tylko wybrane warianty: `python run.py hls V0 V1`.
4. Kosymulacja RTL. Testbench ogranicza ją do 20 wektorów z każdego zestawu, ale w Vitisie 2026.2
   ten limit nie działa i idą wszystkie 3956 wektorów (V0 ok. 20 min, reszta po kilka minut):
   ```bash
   python run.py hls --cosim
   ```
5. Implementacja w Vivado, z której bierzemy moc i zasoby. Trwa ok. 10 min na wariant
   (my zrobiliśmy wszystkie cztery):
   ```bash
   python run.py hls --impl
   ```
   Jeśli `moc.tcl` się wysypie, można to zrobić ręcznie: otworzyć w Vivado
   `hw/proj_V0/V0/impl/verilog/project.xpr`, dalej Open Implemented Design i Report Power,
   a wynik zapisać jako `results/hls/V0/moc.rpt`.
6. Wrzucić raporty do repo:
   ```bash
   git add results && git commit -m "raporty z labu" && git push
   ```

Na końcu skrypt wypisuje podsumowanie. Przy każdym wariancie powinno być `test OK csim`
(albo `OK csim+cosim`) i `synteza jest`. Raporty lądują w `results/hls/<wariant>/`, a w nich
warto sprawdzić:

| plik | na co patrzeć |
|---|---|
| `mlp_hw_csim.log` | `WYNIK: OK, bit w bit` |
| `mlp_hw_csynth.rpt` | latency (takty), szacowany zegar < 10 ns, BRAM_18K, DSP, FF, LUT |
| `mlp_hw_cosim.rpt` | status Pass |
| `moc.rpt`, `timing.rpt` | Total On-Chip Power, WNS ≥ 0 |

Jeśli na labie nie ma Pythona, HLS da się odpalić ręcznie z katalogu `hw/`:
`WARIANT=V1 P=4 K=561 vitis_hls -f run_hls.tcl`, a w Vitis 2025.1 i nowszych
`vitis-run --mode hls --tcl run_hls.tcl`. Parametry wariantów są w `model/config.py`.

W domu po `git pull` wystarczy `python run.py tabela`. Tabela sama weźmie liczby z raportów
i przy każdej zaznaczy, skąd pochodzi (HLS / Vivado / model).

## Testy

Model bitowy testuje `model/test_model.py`. Sprawdza wektor policzony ręcznie, nasycenie
i szerokość akumulatora na wektorach brzegowych, różnicę między int8 a float (najwyżej 1 p.p.)
i to, czy dokładność przekracza 90%.

Testbench `hw/tb_mlp_hw.cpp` porównuje logity z akceleratora z modelem bitowym. Muszą się
zgadzać co do bitu na czterech zestawach: 1 wektor ręczny, 8 brzegowych, 1000 losowych
(ziarno 2026) i 2947 okien ze zbioru testowego UCI. Ten sam plik działa w g++, w csim
i w kosymulacji RTL.

Logi z testów są w `results/logi/`.

## Warianty

V0 to wersja odniesienia: 1 MAC z potokiem i wszystkie 561 cech. W każdym kolejnym wariancie
zmieniamy tylko jedną rzecz:

- V1: 4 MAC zamiast 1,
- V2: 16 MAC zamiast 4,
- V3: 128 cech zamiast 561.

Wyniki są w [results/warianty.md](results/warianty.md), prototyp wirtualny w
[results/prototyp.md](results/prototyp.md), a zależność od liczby cech w
[results/mniej_cech.md](results/mniej_cech.md).

## Użycie narzędzi AI

Używaliśmy Claude (Anthropic). Pomagał przy szkielecie repozytorium i przy bardziej
zaawansowanych fragmentach kodu w Pythonie.
