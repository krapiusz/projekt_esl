# Moc, zasoby i timing po implementacji (najpierw run_hls.tcl z IMPL=1).
# Z katalogu hw/:  WARIANT=V1 vivado -mode batch -nojournal -nolog -source moc.tcl
# Moc jest liczona bez wektorów aktywności (vectorless), więc to szacunek.

set W V0
if {[info exists ::env(WARIANT)]} { set W $::env(WARIANT) }

proc szukaj {kat wzorzec} {
    set w [glob -nocomplain -directory $kat $wzorzec]
    foreach d [glob -nocomplain -type d -directory $kat *] { set w [concat $w [szukaj $d $wzorzec]] }
    return $w
}
set dcp [lindex [szukaj proj_$W/$W/impl *_routed.dcp] 0]
if {$dcp eq ""} { puts "brak *_routed.dcp dla $W, najpierw IMPL=1"; exit 1 }

open_checkpoint $dcp
set cel ../results/hls/$W
file mkdir $cel
report_power          -file $cel/moc.rpt
report_utilization    -file $cel/zasoby_impl.rpt
report_timing_summary -file $cel/timing.rpt
exit
