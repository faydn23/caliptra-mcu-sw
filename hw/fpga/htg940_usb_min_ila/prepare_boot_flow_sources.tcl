source [file join $fpgaDir htg940_usb_min_ila boot_flow_probes.tcl]
set generatedDir [file join $outputDir htg_boot_flow]
file mkdir $generatedDir
foreach source $htg_boot_sources {
    lassign $source instance root relativePath
    set sourcePath [file join [set $root] $relativePath]
    set originals [get_files -quiet $sourcePath]
    if {[llength $originals] != 1} {
        error "Expected one Boot Flow Monitor source: $sourcePath; got $originals"
    }
    set fh [open $sourcePath r]
    set text [htg_boot_instrument [read $fh] $instance]
    close $fh
    set generated [file join $generatedDir [file tail $sourcePath]]
    set fh [open $generated w]
    puts -nonewline $fh $text
    close $fh
    remove_files $originals
    add_files -norecurse $generated
    set_property file_type SystemVerilog [get_files $generated]
}
puts "HTG_BOOT_FLOW_SOURCES_READY: observation-only aliases; branch prediction unchanged"
