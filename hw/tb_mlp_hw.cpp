// Testbench: ten sam dla g++, csim i kosymulacji RTL.
// Porównuje logity układu z modelem bitowym (bit w bit) dla 4 zestawów z hw/dane/K<K>/.
// Użycie: ./tb <katalog z danymi>/    zwraca 0 gdy wszystko zgodne
#include <cstdio>
#include <string>
#include <vector>
#include "mlp_hw.h"

template <typename T>
static std::vector<T> wczytaj(const std::string& plik) {
    std::vector<T> v;
    FILE* f = fopen(plik.c_str(), "rb");
    if (!f) return v;
    T e;
    while (fread(&e, sizeof e, 1, f) == 1) v.push_back(e);
    fclose(f);
    return v;
}

// zwraca liczbę błędów; pusty zestaw też jest błędem
static int zestaw(const std::string& kat, const char* nazwa) {
    auto X = wczytaj<int8_t>(kat + "x_" + nazwa + ".bin");
    auto L = wczytaj<int32_t>(kat + "logity_" + nazwa + ".bin");
    int n = (int)(X.size() / N_IN);
    if (n == 0 || X.size() != (size_t)n * N_IN || L.size() != (size_t)n * N_OUT) {
        printf("[%s] brak albo złe pliki w %s\n", nazwa, kat.c_str());
        return 1;
    }
    std::vector<uint8_t> Y;
    if (std::string(nazwa) == "test") Y = wczytaj<uint8_t>(kat + "y_test.bin");
#ifdef __RTL_SIMULATION__
    if (n > LIMIT_COSIM) n = LIMIT_COSIM;
#endif
    int bledy = 0, trafione = 0;
    for (int s = 0; s < n; s++) {
        acc_t logity[N_OUT];
        int klasa = mlp_hw(&X[(size_t)s * N_IN], logity);
        for (int k = 0; k < N_OUT; k++) {
            if (logity[k] != L[(size_t)s * N_OUT + k]) {
                if (bledy < 5) printf("  wektor %d logit %d: układ %d, model %d\n",
                                      s, k, logity[k], L[(size_t)s * N_OUT + k]);
                bledy++;
            }
        }
        if (!Y.empty()) trafione += (klasa == Y[s]);
    }
    printf("[%s] wektorów: %d, niezgodnych logitów: %d", nazwa, n, bledy);
    if (!Y.empty()) printf(", dokładność: %.4f", (double)trafione / n);
    printf("\n");
    return bledy;
}

int main(int argc, char** argv) {
    std::string kat = argc > 1 ? argv[1] : "";
    printf("P = %d, N_IN = %d, ziarno wektorów = %d\n", P, N_IN, ZIARNO_WEKTOROW);
    int bledy = 0;
    for (const char* z : {"reczny", "brzegowe", "losowe", "test"}) bledy += zestaw(kat, z);
    printf(bledy == 0 ? "WYNIK: OK, bit w bit\n" : "WYNIK: BŁĄD\n");
    return bledy == 0 ? 0 : 1;
}
