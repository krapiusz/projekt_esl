# Vitis HLS: symulacja C, synteza, opcjonalnie kosimulacja i implementacja.
# Na koniec kopiuje raporty do ../raporty/P<P>/ (ten folder idzie do gita).
#
# Najprościej uruchamiać przez:  python python/krok4_synteza.py   (patrz README)
# Ręcznie, z katalogu hls/:
#   vitis_hls -f run_hls.tcl                        -> P = 1 (wariant 0)
#   P=4 vitis_hls -f run_hls.tcl                    -> P = 4 (Linux / Git Bash)
#   set P=4  &  vitis_hls -f run_hls.tcl            -> P = 4 (Windows cmd, dwa polecenia)
#   vitis-run --mode hls --tcl run_hls.tcl          -> nowsze Vitis (2024.2+), P też ze zmiennej P
# Zmienne środowiskowe: P (liczba MAC), COSIM=1 (kosimulacja RTL), IMPL=1 (implementacja Vivado).

proc env_lub {nazwa domyslnie} {
    if {[info exists ::env($nazwa)] && $::env($nazwa) ne ""} { return $::env($nazwa) }
    return $domyslnie
}
set P     [env_lub P 1]
set COSIM [env_lub COSIM 0]
set IMPL  [env_lub IMPL 0]
if {[info exists argc] && $argc > 0} { set P [lindex $argv 0] }

set PART   xc7a35tcpg236-1   ;# Artix-7 35T (Basys3 / Arty A7) – zmień, jeśli na labie jest inna płytka
set CLK_NS 10                ;# 100 MHz – trzymaj zgodnie z F_CLK_MHZ w python/config.py

puts "=== Vitis HLS: P = $P, COSIM = $COSIM, IMPL = $IMPL ==="

open_project -reset proj_mlp
set_top mlp_hw
add_files    mlp_hw.cpp     -cflags "-DP=$P"
add_files -tb tb_mlp_hw.cpp -cflags "-DP=$P"
add_files -tb wygenerowane/x_test_q.bin
add_files -tb wygenerowane/y_test.bin
add_files -tb wygenerowane/logity_wzorzec.bin

open_solution -reset "P$P" -flow_target vivado
set_part $PART
create_clock -period $CLK_NS

csim_design                                          ;# 1. C++ == model wzorcowy (wszystkie okna)
csynth_design                                        ;# 2. synteza -> takty, DSP, BRAM, LUT, FF
if {$COSIM} { cosim_design }                         ;# 3. RTL == C++ (10 okien, wolne)
if {$IMPL}  { export_design -flow impl -rtl verilog } ;# 4. Vivado: zasoby i zegar po place & route

# --- kopia raportów do repo -------------------------------------------------
set S proj_mlp/P$P
set cel ../raporty/P$P
file mkdir $cel
foreach f [glob -nocomplain \
        $S/csim/report/*.log \
        $S/syn/report/csynth.xml $S/syn/report/mlp_hw_csynth.rpt \
        $S/sim/report/*.rpt \
        $S/impl/report/verilog/*.rpt] {
    file copy -force $f $cel
}
puts "=== Raporty skopiowane do raporty/P$P ==="
exit
