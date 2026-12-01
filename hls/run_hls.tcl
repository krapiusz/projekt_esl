# Vitis HLS: symulacja C, synteza (+ opcjonalnie kosimulacja i implementacja).
#
# Użycie (z katalogu hls/):
#   vitis_hls -f run_hls.tcl                 -> wariant 0 (P = 1)
#   vitis_hls -f run_hls.tcl -tclargs 4      -> P = 4 jednostki MAC
#
# Raport: proj_mlp/P<P>/syn/report/mlp_hw_csynth.rpt  (takty, DSP, BRAM, LUT, FF)
# python/krok4_ocena.py sam go odczyta i wpisze do wyniki/wyniki.md.

set P 1
if {$argc > 0} { set P [lindex $argv 0] }

set PART   xc7a35tcpg236-1   ;# Artix-7 35T (Basys3 / Arty A7) – zmień, jeśli masz inną płytkę
set CLK_NS 10                ;# 100 MHz – trzymaj zgodnie z F_CLK_MHZ w python/config.py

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

csim_design                                   ;# 1. czy C++ == model wzorcowy (wszystkie okna)
csynth_design                                 ;# 2. synteza -> takty, DSP, BRAM
# cosim_design                                ;# 3. RTL == C++ (10 okien, wolne)
# export_design -flow impl -rtl verilog       ;# 4. Vivado: prawdziwe zasoby i zegar po P&R

exit
