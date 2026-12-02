"""Od źródeł do tabeli wariantów.

python run.py                 model + testy + csim przez g++ (jeśli jest) + tabela
python run.py model           dane, trening (gdy brak wag), eksport do hw/dane, testy modelu
python run.py csim            testbench C++ przez g++ dla każdego wariantu, bez Vitisa
python run.py hls [V0 V1..]   Vitis HLS na labie: csim + synteza, raporty do results/hls/
      --cosim                 + kosymulacja RTL
      --impl                  + implementacja w Vivado i raport mocy
python run.py tabela          tabela wariantów, prototyp wirtualny, wykresy
"""
import contextlib
import io
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "model"))
import config as C  # noqa: E402

HW = C.ROOT / "hw"


def z_logiem(nazwa, funkcja):
    """Uruchamia funkcję, pokazuje wyjście i zapisuje je do results/logi/<nazwa>.log."""
    C.LOGI.mkdir(parents=True, exist_ok=True)
    bufor = io.StringIO()
    with contextlib.redirect_stdout(bufor):
        wynik = funkcja()
    print(bufor.getvalue(), end="")
    (C.LOGI / f"{nazwa}.log").write_text(bufor.getvalue(), encoding="utf-8")
    return wynik


def model():
    import dane, eksport, test_model, trening
    dane.pobierz()
    trening.main()
    eksport.main()
    if not z_logiem("test_model", test_model.main):
        sys.exit("testy modelu nie przeszły")


def kompilator():
    if os.environ.get("CXX"):
        return shlex.split(os.environ["CXX"])
    for c in ["g++", "clang++"]:
        if shutil.which(c):
            return [c]
    return None


def csim():
    cxx = kompilator()
    if not cxx:
        print("brak g++ (albo zmiennej CXX), pomijam csim")
        return
    bin_dir = C.RESULTS / "build"
    bin_dir.mkdir(parents=True, exist_ok=True)
    for W, w in C.WARIANTY.items():
        dane_k = C.HW_DANE / f"K{w['K']}"
        exe = bin_dir / f"tb_{W}.exe"
        subprocess.run(cxx + ["-O2", "-std=c++14", f"-DP={w['P']}", f"-I{dane_k}",
                              str(HW / "mlp_hw.cpp"), str(HW / "tb_mlp_hw.cpp"), "-o", str(exe)],
                       check=True, stderr=subprocess.DEVNULL)
        r = subprocess.run([str(exe), f"{dane_k}/"], capture_output=True, text=True, encoding="utf-8")
        log = f"{W}: {w['zmiana']}\n" + r.stdout
        (C.LOGI / f"csim_{W}.log").write_text(log, encoding="utf-8")
        print(log)
        if r.returncode != 0:
            sys.exit(f"csim {W} nie przeszedł")


def hls(argumenty):
    if shutil.which("vitis_hls"):
        polecenie = [shutil.which("vitis_hls"), "-f", "run_hls.tcl"]
    elif shutil.which("vitis-run"):
        polecenie = [shutil.which("vitis-run"), "--mode", "hls", "--tcl", "run_hls.tcl"]
    else:
        sys.exit("nie ma vitis_hls ani vitis-run w PATH, najpierw settings64 (README)")
    wybrane = [a for a in argumenty if a in C.WARIANTY] or list(C.WARIANTY)
    for W in wybrane:
        w = C.WARIANTY[W]
        env = dict(os.environ, WARIANT=W, P=str(w["P"]), K=str(w["K"]), PART=C.PART,
                   CLK_NS=str(1000 / C.F_CLK_MHZ),
                   COSIM="1" if "--cosim" in argumenty else "0",
                   IMPL="1" if "--impl" in argumenty else "0")
        print(f"\n##### {W}: {w['zmiana']} #####", flush=True)
        if subprocess.run(polecenie, cwd=HW, env=env).returncode != 0:
            print(f"!! {W}: błąd Vitisa, szczegóły w hw/vitis_hls.log")
            continue
        if "--impl" in argumenty:
            if shutil.which("vivado"):
                subprocess.run([shutil.which("vivado"), "-mode", "batch", "-nojournal", "-nolog",
                                "-source", "moc.tcl"], cwd=HW, env=env)
            else:
                print("!! brak vivado w PATH, moc trzeba zapisać ręcznie (README)")

    import raporty
    print("\n===== podsumowanie =====")
    for W in wybrane:
        h = raporty.hls(W)
        print(f"{W}: test {raporty.test(W):14s} synteza {'jest' if h else 'BRAK':5s} "
              f"takty {h['takty'] if h else '-'}  moc {'jest' if raporty.moc(W) else '-'}")
    print("\ndalej: git add results && git commit -m \"raporty z labu\" && git push")


def tabela():
    import mniej_cech, prototyp, tabela as tab
    tab.main()
    prototyp.main()
    mniej_cech.main()


if __name__ == "__main__":
    cel = sys.argv[1] if len(sys.argv) > 1 else "wszystko"
    if cel == "model":
        model()
    elif cel == "csim":
        csim()
    elif cel == "hls":
        hls(sys.argv[2:])
    elif cel == "tabela":
        tabela()
    elif cel == "wszystko":
        model()
        csim()
        tabela()
    else:
        print(__doc__)
