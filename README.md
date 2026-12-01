# HAR na FPGA: rozpoznawanie aktywności z akcelerometru

**Temat 12.** Mała sieć MLP rozpoznaje 6 czynności (chodzenie, schody w górę i w dół,
siedzenie, stanie, leżenie) z sygnałów smartfona. Liczy ją sprzętowy akcelerator
(jednostka MAC z potokiem) napisany w HLS C++ dla FPGA.

```
 smartfon        561 cech        akcelerator FPGA (int8)             decyzja
 (akcel.+żyro) ─► na okno 2,56 s ─► MAC: 561→64 ─► ReLU ─► MAC: 64→6 ─► argmax ─► "chodzenie"
```

Wytyczne tematu i to, gdzie każdy punkt jest w repo, opisuje **[docs/1_wytyczne.md](docs/1_wytyczne.md)**.

---

## Jak to uruchomić: od zera do sprawozdania

Praca dzieli się na trzy miejsca:

| | Gdzie | Co potrzeba | Co powstaje |
|---|---|---|---|
| **A** | w domu, przed labem | Python + `numpy` | model, wagi int8, wektory testowe (`hls/wygenerowane/`, są w gicie) |
| **B** | **na labie** | Vitis HLS (+ Vivado), Python bez bibliotek | raporty z syntezy i mocy w `raporty/P*/` |
| **C** | w domu, po labie | Python + `numpy` | tabele w `wyniki/` i `docs/3_wyniki.md` |

### A. W domu, przed labem (zrobione, powtarzaj tylko po zmianie modelu)

```bash
pip install -r requirements.txt
cd python
python krok1_dane.py            # pobiera UCI HAR do dane/ (raz, ok. 60 MB)
python krok2_trening.py         # MLP float 561→64→6, ok. 2 s
python krok3_kwantyzacja.py     # int8 + eksport do hls/wygenerowane/
python krok5_ocena.py           # dokładność + szacunki taktów/zasobów → wyniki/wyniki.md
python ulepszenie_mniej_cech.py # ULEPSZENIE 3 (tylko Python) → wyniki/mniej_cech.md
```

Na koniec wyślij wszystko do gita: `git add -A && git commit -m "..." && git push`.
`hls/wygenerowane/` jest w gicie celowo, żeby na labie nie trzeba było niczego trenować.

### B. Na labie

**B1. Pobierz repo**
```bash
git clone <adres-repo>      # albo: cd esl_projekt && git pull
cd esl_projekt/python
```

**B2. Włącz środowisko Vitis** (ścieżka zależy od wersji zainstalowanej na labie)
```bash
# Linux:
source /tools/Xilinx/Vitis/2023.2/settings64.sh        # starsze wersje
source /tools/Xilinx/2025.1/Vitis/settings64.sh        # nowsze wersje
# Windows: menu Start → "Vitis HLS Command Prompt" (albo C:\Xilinx\...\settings64.bat)
```
Sprawdź, czy działa `vitis_hls -version` (albo `vitis-run --help` w Vitis 2024.2+).

**B3. Wariant 0: jedna jednostka MAC (P = 1).** Zajmuje kilka minut.
```bash
python krok4_synteza.py 1
```
Skrypt uruchamia `hls/run_hls.tcl`, który robi trzy rzeczy:
1. **csim**: C++ liczy wszystkie 2947 okien i porównuje je z modelem z Pythona.
2. **csynth**: synteza daje takty, DSP, BRAM, LUT i FF.
3. Kopiuje raporty do `raporty/P1/`.

Na końcu skrypt wypisuje podsumowanie. Musi być `csim TEST OK | raport syntezy jest`.

**B4. Ulepszenie 1: P jednostek MAC.** Zajmuje kilka minut na każde P.
```bash
python krok4_synteza.py 2 4 8 16
```

**B5. Moc i prawdziwe zasoby po implementacji (do energii na decyzję).**
Zajmuje ok. 5–15 min na każde P, więc zrób przynajmniej P = 1 i jedno większe P.
```bash
python krok4_synteza.py --impl 1 4
```
Skrypt robi implementację w Vivado (place & route), a potem uruchamia `hls/moc.tcl`.
Ten skrypt zapisuje do `raporty/P<P>/` pliki `moc.rpt`, `zasoby_impl.rpt` i `timing.rpt`.
Jeśli `moc.tcl` nie zadziała, zrób to ręcznie w GUI:
Vivado → Open Project `hls/proj_mlp/P1/impl/verilog/project.xpr` → Open Implemented Design
→ Report Power → zapisz jako `raporty/P1/moc.rpt`.

**B6. (opcjonalnie) Kosimulacja RTL.** Sprawdza, czy wygenerowany Verilog liczy to samo co C++ (10 okien).
```bash
python krok4_synteza.py --cosim 1
```

**B7. Zabierz raporty do domu**
```bash
cd ..
git add raporty && git commit -m "raporty z labu" && git push
```
Bez gita skopiuj na pendrive cały folder `raporty/` i wklej go w domu do repo.

**Co sprawdzić od razu na labie** (w `raporty/P<P>/`):

| Plik | Na co patrzeć |
|---|---|
| `mlp_hw_csim.log` | `TEST OK – zgodność bit w bit` i dokładność ok. 0,947 |
| `mlp_hw_csynth.rpt` | *Latency (cycles)* czyli takty na okno, *Estimated* zegar < 10 ns, tabela *Utilization*: BRAM_18K, DSP, FF, LUT |
| `moc.rpt` | *Total On-Chip Power* i *Dynamic* (W) |
| `timing.rpt` | *WNS* ≥ 0 oznacza, że 100 MHz się mieści |

**Plan B: bez Pythona na labie.** Z katalogu `hls/` uruchom ręcznie:
```bash
vitis_hls -f run_hls.tcl                  # P = 1
P=4 vitis_hls -f run_hls.tcl              # P = 4 (Linux; Windows cmd: set P=4, potem vitis_hls ...)
IMPL=1 P=4 vitis_hls -f run_hls.tcl       # + implementacja
P=4 vivado -mode batch -source moc.tcl    # moc
```
W Vitis 2024.2+ zamiast `vitis_hls -f run_hls.tcl` użyj `vitis-run --mode hls --tcl run_hls.tcl`.
Gdy coś się wywali, przyczyna jest w `hls/vitis_hls.log`.

### C. W domu, po labie

```bash
git pull
cd python
python krok5_ocena.py           # czyta raporty/P*/ → wyniki/wyniki.md
```
W tabeli przy każdej liczbie jest źródło: **(HLS)** / **(Vivado)** oznacza raport z labu, **(szac.)** oznacza wzór.
Potem w Claude Code poproś: *„użyj agenta raport”*. Agent wpisze liczby i wnioski do
[docs/3_wyniki.md](docs/3_wyniki.md).

### Ulepszenia: co i gdzie

| Ulepszenie | Gdzie się to robi | Polecenie | Wynik |
|---|---|---|---|
| 1. P jednostek MAC | lab (Vitis) | `python krok4_synteza.py 2 4 8 16` (+ `--impl`) | `raporty/P*/`, potem tabela w `wyniki/wyniki.md` |
| 2. surowe okna + splot 1D | do zrobienia | plan w [docs/2_architektura.md](docs/2_architektura.md) | – |
| 3. mniej cech a dokładność | dom (Python) | `python ulepszenie_mniej_cech.py` | `wyniki/mniej_cech.md` |

### Szybki test bez Vitisa (dowolny komputer z g++)
```bash
cd hls
g++ -O2 -DP=1 mlp_hw.cpp tb_mlp_hw.cpp -o tb && ./tb    # musi wypisać TEST OK
```

---

## Mapa repo

```
esl_projekt/
├── README.md                  ← jesteś tutaj
├── docs/
│   ├── 1_wytyczne.md          ← temat: co budujemy, dane, wariant 0, ulepszenia, kryteria, wykłady
│   ├── 2_architektura.md      ← jak działa akcelerator, kwantyzacja, liczenie taktów
│   └── 3_wyniki.md            ← wyniki do sprawozdania
├── python/
│   ├── config.py              ← WSZYSTKIE parametry w jednym miejscu
│   ├── mlp.py                 ← sieć float, kwantyzacja, model wzorcowy int8 (= sprzęt bit w bit)
│   ├── krok1_dane.py          ← A: pobranie zbioru
│   ├── krok2_trening.py       ← A: trening
│   ├── krok3_kwantyzacja.py   ← A: int8 + eksport do HLS
│   ├── krok4_synteza.py       ← B: LAB, Vitis HLS / Vivado dla wielu P
│   ├── krok5_ocena.py         ← A/C: kryteria → wyniki/wyniki.md
│   └── ulepszenie_mniej_cech.py
├── hls/
│   ├── mlp_hw.h / mlp_hw.cpp  ← akcelerator; parametr P = liczba jednostek MAC
│   ├── tb_mlp_hw.cpp          ← testbench: porównanie z modelem wzorcowym
│   ├── run_hls.tcl            ← Vitis HLS: csim, synteza (+cosim, +impl), kopia raportów
│   ├── moc.tcl                ← Vivado: moc, zasoby, timing po implementacji
│   └── wygenerowane/          ← wagi.h + wektory testowe (z kroku 3, w gicie)
├── raporty/P<P>/              ← raporty z labu (w gicie)
├── wyniki/                    ← tabele .md/.json (modele .npz poza gitem)
├── dane/                      ← zbiór UCI HAR (pobierany, poza gitem)
└── .claude/agents/            ← agenci Claude Code: weryfikator, raport
```

## Jak weryfikujemy poprawność

`python/mlp.py::forward_int8` to **model wzorcowy**: liczy dokładnie to samo co
`hls/mlp_hw.cpp`, linijka po linijce. Testbench porównuje logity sprzętu z logitami
modelu dla wszystkich 2947 okien testowych. Wymagana jest zgodność bit w bit.

## Stan

- [x] Dane, trening float, kwantyzacja int8 (float 94,7%, int8 94,7%)
- [x] Wariant 0: jedna jednostka MAC z potokiem. C++ jest zgodny z modelem bit w bit dla P = 1, 4 i 7
- [x] Ulepszenie 1: P jednostek MAC (parametr `P`)
- [x] Ulepszenie 3: mniej cech a dokładność
- [ ] **Lab B3–B5:** synteza (takty, DSP, BRAM) i moc z Vivado
- [ ] Ulepszenie 2: surowe okna + splot 1D w strumieniu
- [ ] Prototyp L07: czujnik → decyzja
