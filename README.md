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

## Szybki start

Potrzebny jest tylko Python z `numpy` (`pip install -r requirements.txt`).

```bash
cd python
python krok1_dane.py            # pobiera UCI HAR do dane/ (raz)
python krok2_trening.py         # MLP float 561→64→6, ok. 2 s
python krok3_kwantyzacja.py     # int8 + eksport wag i wektorów testowych do hls/wygenerowane/
python krok4_ocena.py           # kryteria: dokładność, takty, DSP/BRAM, energia → wyniki/wyniki.md
python ulepszenie_mniej_cech.py # ulepszenie 3: mniej cech a dokładność → wyniki/mniej_cech.md
```

Sprzęt (potrzebny Vitis HLS albo samo g++ do testu funkcjonalnego):

```bash
cd hls
vitis_hls -f run_hls.tcl              # wariant 0: P = 1 jednostka MAC (csim + synteza)
vitis_hls -f run_hls.tcl -tclargs 4   # ulepszenie 1: P = 4 jednostki MAC

# bez Vitisa, sam test zgodności z modelem w Pythonie:
g++ -O2 -DP=1 mlp_hw.cpp tb_mlp_hw.cpp -o tb && ./tb
```

Po syntezie uruchom ponownie `python krok4_ocena.py`. Odczyta raport HLS i wpisze
prawdziwe takty, DSP i BRAM obok szacunków.

---

## Mapa repo

```
esl_projekt/
├── README.md                  ← jesteś tutaj
├── docs/
│   ├── 1_wytyczne.md          ← temat: co budujemy, dane, wariant 0, ulepszenia, kryteria, wykłady
│   ├── 2_architektura.md      ← jak działa akcelerator, kwantyzacja, liczenie taktów
│   └── 3_wyniki.md            ← wyniki do sprawozdania
├── python/                    ← wszystko poza samym sprzętem
│   ├── config.py              ← WSZYSTKIE parametry w jednym miejscu
│   ├── mlp.py                 ← sieć float, kwantyzacja, model wzorcowy int8 (= sprzęt bit w bit)
│   ├── krok1_dane.py … krok4_ocena.py
│   └── ulepszenie_mniej_cech.py
├── hls/                       ← sprzęt (Vitis HLS, C++)
│   ├── mlp_hw.h / mlp_hw.cpp  ← akcelerator; parametr P = liczba jednostek MAC
│   ├── tb_mlp_hw.cpp          ← testbench: porównanie z modelem wzorcowym
│   ├── run_hls.tcl            ← skrypt Vitis HLS
│   └── wygenerowane/          ← (generowane) wagi.h + wektory testowe
├── wyniki/                    ← (generowane) tabele .md/.json, modele .npz
├── dane/                      ← (pobierane) zbiór UCI HAR, nie w gicie
└── .claude/agents/            ← agenci Claude Code: weryfikator, raport
```

## Jak weryfikujemy poprawność

`python/mlp.py::forward_int8` to **model wzorcowy**: liczy dokładnie to samo co
`hls/mlp_hw.cpp`, linijka po linijce. Testbench HLS porównuje logity sprzętu
z logitami modelu dla wszystkich 2947 okien testowych. Wymagana jest zgodność bit w bit.

## Stan

- [x] Dane, trening float, kwantyzacja int8 (float 94,7%, int8 94,7%)
- [x] Wariant 0: jedna jednostka MAC z potokiem. C++ jest zgodny z modelem bit w bit dla P = 1, 4 i 7
- [x] Ulepszenie 1: P jednostek MAC, parametr `P`
- [x] Ulepszenie 3: mniej cech a dokładność
- [ ] Synteza w Vitis HLS: prawdziwe takty, DSP i BRAM (`run_hls.tcl`)
- [ ] Moc z Vivado (`report_power`) zamiast szacunku `MOC_W` w `config.py`
- [ ] Ulepszenie 2: surowe okna + splot 1D w strumieniu (plan w [docs/2_architektura.md](docs/2_architektura.md))
- [ ] Prototyp L07: czujnik → decyzja
