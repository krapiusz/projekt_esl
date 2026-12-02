# Vitis HLS dla jednego wariantu. Normalnie odpalane przez: python run.py hls
# Ręcznie (z katalogu hw/):  WARIANT=V1 P=4 K=561 vitis_hls -f run_hls.tcl
#                       albo vitis-run --mode hls --tcl run_hls.tcl   (Vitis 2023.2+)
# Raporty lądują w results/hls/<WARIANT>/

proc ustaw {nazwa domyslnie} {
    if {[info exists ::env($nazwa)] && $::env($nazwa) ne ""} { return $::env($nazwa) }
    return $domyslnie
}
set W      [ustaw WARIANT V0]
set P      [ustaw P 1]
set K      [ustaw K 561]
set PART   [ustaw PART xc7a35tcpg236-1]
set CLK_NS [ustaw CLK_NS 10]
set COSIM  [ustaw COSIM 0]
set IMPL   [ustaw IMPL 0]
set DANE   [file normalize dane/K$K]

puts "=== $W: P=$P K=$K part=$PART zegar=${CLK_NS}ns cosim=$COSIM impl=$IMPL ==="

open_project -reset proj_$W
set_top mlp_hw
add_files     mlp_hw.cpp    -cflags "-DP=$P -I$DANE"
add_files -tb tb_mlp_hw.cpp -cflags "-DP=$P -I$DANE"
open_solution -reset $W -flow_target vivado
set_part $PART
create_clock -period $CLK_NS

csim_design -argv "$DANE/"
csynth_design
if {$COSIM} { cosim_design -argv "$DANE/" }
if {$IMPL}  { export_design -flow impl -rtl verilog }

set S proj_$W/$W
set cel ../results/hls/$W
file mkdir $cel
foreach f [glob -nocomplain $S/csim/report/*.log $S/syn/report/csynth.xml \
               $S/syn/report/mlp_hw_csynth.rpt $S/sim/report/*.rpt $S/sim/report/*.log \
               $S/impl/report/verilog/*.rpt] {
    file copy -force $f $cel
}
set f [open $cel/ustawienia.txt w]
puts $f "wariant=$W P=$P K=$K part=$PART clk_ns=$CLK_NS cosim=$COSIM impl=$IMPL"
puts $f "data=[clock format [clock seconds] -format {%Y-%m-%d %H:%M}]"
close $f
exit
