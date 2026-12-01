# Architektura akceleratora

## Przepływ danych

```
x[561] int8 ──► WARSTWA 1 (MAC) ──► acc1[64] int32 ──► ReLU + przeskalowanie ──► h[64] int8
                 W1[64][561] w BRAM                     (acc·M) >> 24, nasycenie 127

h[64] int8 ──► WARSTWA 2 (MAC) ──► logity[6] int32 ──► argmax ──► klasa 0..5
                W2[6][64] w BRAM
```

## Jednostka MAC z potokiem (wariant 0, P = 1)

```
             takt 1           takt 2              takt 3
          ┌──────────┐    ┌────────────┐     ┌──────────────┐
 BRAM W ─►│ odczyt   │    │            │     │              │
          │ W[o][i]  ├───►│  mnożenie  ├────►│ acc += iloczyn│──► po 561 taktach: acc1[o]
 x[i]  ──►│ x[i]     │    │  8b × 8b   │     │   (32 bity)   │
          └──────────┘    └────────────┘     └──────────────┘
```

- Pętla `INPUT` ma `#pragma HLS PIPELINE II=1`, więc co takt wchodzi nowa para (waga, cecha).
  Kolejne etapy pracują równocześnie na różnych parach.
- Po każdym neuronie potok się opróżnia, co kosztuje kilka taktów (`GLEBOKOSC_POTOKU` w `config.py`).
- **Takty na okno ≈ 64·(561 + D) + 64 + 6·(64 + D) + 6 ≈ 36,6 tys.** Przy 100 MHz daje to ok. 366 µs,
  czyli ok. 2700 decyzji/s. Nowe okno przychodzi co 1,28 s (zakładka 50%), więc zapas jest ogromny.
  Dla urządzenia noszonego liczy się więc **energia**, a nie szybkość.

## Ulepszenie 1: P jednostek MAC

- Pętla `MAC` (rozwinięta, `UNROLL`) wykonuje P mnożeń na takt i sumuje je drzewem sumatorów.
- `ARRAY_PARTITION cyclic factor=P` dzieli W1, W2, x i h na P banków BRAM.
  Bez tego P mnożarek nie mogłoby czytać wag w tym samym takcie.
- Takty spadają ok. P razy, a DSP i BRAM rosną ok. P razy. Energia na decyzję spada tylko wtedy,
  gdy moc rośnie wolniej niż maleje czas, więc trzeba to sprawdzić w Vivado.

## Kwantyzacja int8 (L06)

| Tensor | Skala | Typ |
|---|---|---|
| wejście x | 1/127 (cechy są już w [-1, 1]) | int8 |
| W1, W2 | max\|W\| / 127, jedna skala na tensor, symetryczna | int8 |
| b1, b2 | s_x·s_W1 oraz s_h·s_W2 | int32 |
| h (warstwa ukryta) | 99,9 percentyl aktywacji na zbiorze treningowym / 127 | int8 (0..127 po ReLU) |

Przeskalowanie `acc1 → h` to mnożenie całkowite i przesunięcie: `h = (acc1·M + 2²³) >> 24`.
`M` liczy `krok3_kwantyzacja.py`. W sprzęcie nie ma zmiennoprzecinkowych liczb ani dzielenia.
Warstwa 2 nie wymaga przeskalowania, bo argmax działa wprost na logitach int32.

## Ulepszenie 2: surowe okna + splot 1D w strumieniu

*(do zrobienia, plan)*

- Wejście to surowe sygnały z `dane/UCI HAR Dataset/*/Inertial Signals/`:
  9 kanałów × 128 próbek na okno, zamiast 561 gotowych cech.
- Sieć: Conv1D (9 → 8 kanałów, jądro 5), ReLU, uśrednianie w czasie (global average pooling),
  Dense 8 → 6. Trening w numpy albo Keras, potem ta sama kwantyzacja.
- Sprzęt: próbki płyną przez `hls::stream`, a bufor linii trzyma ostatnie 5 próbek
  każdego kanału. Splot liczy się w locie, bez trzymania całego okna w pamięci.
- Porównujemy z wariantem 0: dokładność, takty, BRAM (brak wag 561×64) oraz to,
  że odpada liczenie cech na procesorze.

## Inne możliwe ulepszenia

- Brak opróżniania potoku między neuronami (`LOOP_FLATTEN` / jedna spłaszczona pętla), oszczędność ok. 64·D taktów.
- Interfejs AXI-Stream lub AXI-Lite (`#pragma HLS INTERFACE`), żeby podłączyć akcelerator do procesora (Zynq / MicroBlaze).
