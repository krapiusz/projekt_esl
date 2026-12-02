"""Odczyt raportów z labu z results/hls/<wariant>/. Gdy pliku nie ma, funkcja zwraca None."""
import re
import xml.etree.ElementTree as ET

import config as C


def _plik(W, nazwa):
    p = C.HLS_RAPORTY / W / nazwa
    return p if p.exists() else None


def hls(W):
    p = _plik(W, "csynth.xml")
    if not p:
        return None
    r = ET.parse(p).getroot()

    def wartosc(*tagi):
        for t in tagi:
            v = r.findtext(".//" + t)
            if v and v.strip() not in ("", "-"):
                return v.strip()
        return None

    liczba = lambda *t: int(wartosc(*t)) if wartosc(*t) and wartosc(*t).isdigit() else None
    okres = wartosc("SummaryOfTimingAnalysis/EstimatedClockPeriod")
    return {
        "takty": liczba("SummaryOfOverallLatency/Worst-caseLatency"),
        "LUT": liczba("AreaEstimates/Resources/LUT"),
        "FF": liczba("AreaEstimates/Resources/FF"),
        "DSP": liczba("AreaEstimates/Resources/DSP", "AreaEstimates/Resources/DSP48E"),
        "BRAM18": liczba("AreaEstimates/Resources/BRAM_18K"),
        "fmax": 1000 / float(okres) if okres else None,
        "wersja": wartosc("ReportVersion/Version"),
    }


def moc(W):
    p = _plik(W, "moc.rpt")
    if not p:
        return None
    t = p.read_text(errors="ignore")
    w = lambda n: float(re.search(n + r"\s*\(W\)\s*\|\s*([\d.]+)", t).group(1))
    return {"calkowita": w("Total On-Chip Power"), "dynamiczna": w("Dynamic")}


def fmax_impl(W):
    """f_max po implementacji z WNS: 1 / (okres - WNS)."""
    p = _plik(W, "timing.rpt")
    if not p:
        return None
    m = re.search(r"WNS\(ns\)[^\n]*\n[^\n]*\n\s*(-?[\d.]+)", p.read_text(errors="ignore"))
    return 1000 / (1000 / C.F_CLK_MHZ - float(m.group(1))) if m else None


def test(W):
    """Najmocniejszy dowód, jaki jest: cosim > csim w Vitis > g++."""
    kat = C.HLS_RAPORTY / W
    cosim = [p for p in kat.glob("*cosim*.rpt") if re.search(r"\bPass\b", p.read_text(errors="ignore"))]
    csim = [p for p in kat.glob("*csim*.log") if "WYNIK: OK" in p.read_text(errors="ignore")]
    gpp = C.LOGI / f"csim_{W}.log"
    if cosim and csim:
        return "OK csim+cosim"
    if csim:
        return "OK csim"
    if gpp.exists() and "WYNIK: OK" in gpp.read_text(encoding="utf-8", errors="ignore"):
        return "OK g++"
    return "brak"
