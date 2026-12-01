"""KROK 4 (NA LABIE): Vitis HLS dla kilku P + kopia raportów do raporty/P<P>/.

Użycie (z katalogu python/, po włączeniu środowiska Vitis – patrz README):
  python krok4_synteza.py                # P = 1 2 4 8 16: csim + synteza
  python krok4_synteza.py 1 4            # tylko wybrane P
  python krok4_synteza.py --impl 1 4     # + implementacja Vivado + moc (długo, kilka-kilkanaście min na P)
  python krok4_synteza.py --cosim 1      # + kosimulacja RTL (sprawdza wygenerowany Verilog)

Nie wymaga numpy, tylko Pythona i Vitisa w PATH.
"""
import os
import shutil
import subprocess
import sys

import config as C

HLS = C.REPO / "hls"


def polecenie_hls():
    if shutil.which("vitis_hls"):                       # Vitis do 2024.1
        return [shutil.which("vitis_hls"), "-f", "run_hls.tcl"]
    if shutil.which("vitis-run"):                       # Vitis 2024.2+
        return [shutil.which("vitis-run"), "--mode", "hls", "--tcl", "run_hls.tcl"]
    sys.exit("Nie ma vitis_hls ani vitis-run w PATH – uruchom najpierw settings64 (README, krok B2).")


def main():
    arg = sys.argv[1:]
    impl, cosim = "--impl" in arg, "--cosim" in arg
    lista_P = [int(a) for a in arg if a.isdigit()] or C.P_DO_SPRAWDZENIA

    if not (C.HLS_GEN / "wagi.h").exists():
        sys.exit("Brak hls/wygenerowane/wagi.h – uruchom krok1..krok3 (albo git pull).")
    hls = polecenie_hls()

    for P in lista_P:
        print(f"\n######## P = {P} ########", flush=True)
        env = dict(os.environ, P=str(P), IMPL="1" if impl else "0", COSIM="1" if cosim else "0")
        if subprocess.run(hls, cwd=HLS, env=env).returncode != 0:
            print(f"!! Vitis HLS zakończył się błędem dla P = {P} – zobacz hls/vitis_hls.log")
            continue
        if impl:
            vivado = shutil.which("vivado")
            if vivado:
                subprocess.run([vivado, "-mode", "batch", "-nojournal", "-nolog",
                                "-source", "moc.tcl"], cwd=HLS, env=env)
            else:
                print("!! Brak 'vivado' w PATH – moc trzeba odczytać ręcznie (README, krok B5).")

    # --- podsumowanie --------------------------------------------------------
    print("\n======== PODSUMOWANIE ========")
    for P in lista_P:
        d = C.REPO / "raporty" / f"P{P}"
        logi = list(d.glob("*csim*.log"))
        csim = "TEST OK" if any("TEST OK" in l.read_text(errors="ignore") for l in logi) else "BRAK/BŁĄD"
        synt = "jest" if (d / "csynth.xml").exists() else "BRAK"
        moc = "jest" if (d / "moc.rpt").exists() else "-"
        print(f"P = {P:2d}:  csim {csim:9s} | raport syntezy {synt:4s} | moc {moc}")
    print("\nDalej: git add raporty && git commit -m \"raporty z labu\" && git push")


if __name__ == "__main__":
    main()
