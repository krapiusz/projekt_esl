// Testbench: puszcza okna testowe przez mlp_hw() i porównuje bit w bit
// z modelem wzorcowym z Pythona (hls/wygenerowane/logity_wzorzec.bin).
// Zwraca 0 = OK (tego wymaga Vitis HLS), 1 = błąd.
#include <cstdio>
#include <vector>
#include "mlp_hw.h"

// Pliki szukamy w kilku miejscach: g++ uruchamiamy z hls/,
// a Vitis HLS kopiuje pliki -tb do katalogu proj_mlp/P*/csim/build.
static FILE* otworz(const char* nazwa) {
    const char* katalogi[] = {"", "wygenerowane/", "../../../../wygenerowane/"};
    char sciezka[256];
    for (const char* k : katalogi) {
        snprintf(sciezka, sizeof sciezka, "%s%s", k, nazwa);
        if (FILE* f = fopen(sciezka, "rb")) return f;
    }
    printf("Nie znaleziono %s – uruchom najpierw python/krok3_kwantyzacja.py\n", nazwa);
    return nullptr;
}

template <typename T>
static std::vector<T> wczytaj(const char* nazwa) {
    std::vector<T> v;
    FILE* f = otworz(nazwa);
    if (!f) return v;
    T e;
    while (fread(&e, sizeof e, 1, f) == 1) v.push_back(e);
    fclose(f);
    return v;
}

int main() {
    auto X  = wczytaj<int8_t>("x_test_q.bin");
    auto Y  = wczytaj<uint8_t>("y_test.bin");
    auto LW = wczytaj<int32_t>("logity_wzorzec.bin");
    if (Y.empty() || X.size() != Y.size() * N_IN || LW.size() != Y.size() * N_OUT) {
        printf("Złe albo brakujące pliki testowe.\n");
        return 1;
    }

    int n = (int)Y.size();
#ifdef __RTL_SIMULATION__
    n = 10;   // kosimulacja RTL jest wolna – wystarczy kilka okien
#endif

    int niezgodne = 0, trafione = 0;
    for (int s = 0; s < n; s++) {
        acc_t logity[N_OUT];
        int klasa = mlp_hw(&X[s * N_IN], logity);
        for (int k = 0; k < N_OUT; k++) {
            if (logity[k] != LW[s * N_OUT + k]) {
                if (niezgodne < 5)
                    printf("okno %d, logit %d: sprzęt %d, wzorzec %d\n",
                           s, k, logity[k], LW[s * N_OUT + k]);
                niezgodne++;
            }
        }
        trafione += (klasa == Y[s]);
    }

    printf("P = %d, okien: %d\n", P, n);
    printf("Dokładność sprzętu (int8): %.4f\n", (double)trafione / n);
    printf("Niezgodnych logitów z modelem wzorcowym: %d\n", niezgodne);
    printf(niezgodne == 0 ? "TEST OK – zgodność bit w bit\n" : "TEST NIEUDANY\n");
    return niezgodne == 0 ? 0 : 1;
}
