# Vivado: moc, zasoby i timing po implementacji (wymaga wcześniej IMPL=1 w run_hls.tcl).
# Zapisuje ../raporty/P<P>/moc.rpt, zasoby_impl.rpt, timing.rpt.
#
# Użycie (z katalogu hls/):   P=4 vivado -mode batch -nojournal -nolog -source moc.tcl
# albo:                       vivado -mode batch -nojournal -nolog -source moc.tcl -tclargs 4
#
# Moc jest szacowana bez wektorów aktywności (vectorless, domyślnie 12,5% przełączeń),
# czyli to szacunek. Tak trzeba ją opisać w sprawozdaniu.

set P 1
if {[info exists ::env(P)] && $::env(P) ne ""} { set P $::env(P) }
if {$argc > 0} { set P [lindex $argv 0] }

# szukamy *_routed.dcp w drzewie implementacji (nazwa zależy od wersji Vitis)
proc znajdz {katalog wzorzec} {
    set wynik [glob -nocomplain -directory $katalog $wzorzec]
    foreach d [glob -nocomplain -type d -directory $katalog *] {
        set wynik [concat $wynik [znajdz $d $wzorzec]]
    }
    return $wynik
}
set dcp [lindex [znajdz proj_mlp/P$P/impl *_routed.dcp] 0]
if {$dcp eq ""} {
    puts "BRAK proj_mlp/P$P/impl/.../*_routed.dcp – najpierw: IMPL=1 (python krok4_synteza.py --impl $P)"
    exit 1
}
puts "=== Otwieram $dcp ==="
open_checkpoint $dcp

set cel ../raporty/P$P
file mkdir $cel
report_power          -file $cel/moc.rpt
report_utilization    -file $cel/zasoby_impl.rpt
report_timing_summary -file $cel/timing.rpt
puts "=== Zapisano moc/zasoby/timing w raporty/P$P ==="
exit
