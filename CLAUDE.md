# Projekt HAR na FPGA: zasady dla Claude

- Repo ma być **proste i czytelne**. Nie dodawaj warstw abstrakcji, frameworków ani nowych zależności (tylko `numpy`).
- Komentarze i dokumentacja po polsku.
- Parametry trzymaj w `python/config.py`. Część sprzętowa (`P`, układ, zegar) jest w `hls/mlp_hw.h` i `hls/run_hls.tcl`.
- `python/mlp.py::forward_int8` i `hls/mlp_hw.cpp` muszą liczyć to samo **bit w bit**. Zmieniasz jedno, to zmieniasz drugie
  i uruchamiasz agenta `weryfikator`.
- `hls/wygenerowane/`, `raporty/`, `dane/`, `hls/proj_mlp/` są generowane. Nie edytuj ich ręcznie. `hls/wygenerowane/` i `raporty/` są w gicie: po zmianie modelu uruchom krok 3 i zacommituj `hls/wygenerowane/`.
- Liczby do sprawozdania trafiają do `docs/3_wyniki.md` (agent `raport`) i muszą pochodzić z wyników skryptów lub raportów narzędzi.
- Commity bez `Co-Authored-By`.
