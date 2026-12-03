# Full dual-MCU HTG940 pipeline entry point. No ILA/debug-hub insertion.
set ciDir [file dirname [file normalize [info script]]]
set fpgaDir [file dirname $ciDir]
set required {OUTPUT_DIR FW_IMAGE_DIR SOURCE_MANIFEST}
set options [dict create JOBS 4 PREFLIGHT FALSE]
foreach arg $argv {
    if {![regexp {^([A-Z_]+)=(.+)$} $arg _ key value] ||
        $key ni {OUTPUT_DIR FW_IMAGE_DIR SOURCE_MANIFEST JOBS PREFLIGHT}} {
        error "Unsupported argument: $arg"
    }
    if {[dict exists $options $key] && $key in $required} {
        error "Duplicate argument: $key"
    }
    dict set options $key $value
}
foreach key $required {
    if {![dict exists $options $key]} {error "Required argument: $key=/absolute/path"}
    set $key [file normalize [dict get $options $key]]
    if {[file pathtype [dict get $options $key]] ne "absolute"} {
        error "$key must be an absolute path"
    }
}
set jobs [dict get $options JOBS]
if {![string is integer -strict $jobs] || $jobs < 1} {error "JOBS must be positive"}
set preflight [dict get $options PREFLIGHT]
if {$preflight ni {TRUE FALSE}} {error "PREFLIGHT must be TRUE or FALSE"}
if {[file exists $OUTPUT_DIR]} {error "Output exists; refusing to overwrite: $OUTPUT_DIR"}
foreach filename {caliptra_rom.bin mcu_rom.bin flash_image.bin} {
    if {![file isfile [file join $FW_IMAGE_DIR $filename]]} {
        error "Missing firmware input: $filename"
    }
}
set python [auto_execok python3]
if {$python eq ""} {error "Python 3.10+ must be on PATH"}
puts [exec {*}$python [file join $ciDir prepare_ci.py] --check --manifest $SOURCE_MANIFEST]
set VERSION [string range [exec git -C [file join $fpgaDir .. ..] rev-parse HEAD] 0 7]
set outputPath $OUTPUT_DIR
set manifestPath $SOURCE_MANIFEST
set firmwarePath $FW_IMAGE_DIR
set boardConstraints "${outputPath}_constraints"
if {[file exists $boardConstraints]} {error "Constraint output exists: $boardConstraints"}
puts [exec {*}$python [file join $ciDir prepare_board_constraints.py] \
    [file join $fpgaDir constraints htg940_board_nxp.xdc] $boardConstraints]
set htgDualMcu true
set HTG_ULPI_DIAGNOSTICS false
set argv [list BUILD=FALSE GUI=FALSE CORE_CLK_MHZ=60 DEBUG=FALSE \
    STUB_ADAMS_BRIDGE=FALSE STUB_ECC=FALSE MCU_USB_ONLY=FALSE \
    OUTPUT_DIR=$outputPath FW_IMAGE_DIR=$firmwarePath \
    HTG_XDC=[file join $boardConstraints htg940_board_io.xdc]]
cd $fpgaDir
source [file join $fpgaDir fpga_configuration_htg940_hw.tcl]
file copy $manifestPath [file join $outputPath resolved_sources.json]
set profile [open [file join $outputPath htg_profile.txt] w]
puts $profile "DUAL_MCU_NO_ILA_60MHZ"
close $profile
if {$preflight eq "TRUE"} {
    foreach run [get_runs] {
        if {[get_property PROGRESS $run] ne "0%"} {error "Preflight launched $run"}
    }
    close_project
    open_project [file join $outputPath caliptra_package_project.xpr]
    set_property TOP_AUTO_SET 0 [get_filesets sources_1]
    set_property TOP caliptra_package_axi_top [get_filesets sources_1]
    update_compile_order -fileset sources_1
    synth_design -rtl -name rtl_1 -top caliptra_package_axi_top -part xcvu13p-fhgb2104-3-e
    foreach instance {mcu0 mcu1 mci0 mci1 mcu1_rom caliptra_top_dut u_hub_compound} {
        set cells [get_cells -quiet -hier -regexp [format {.*[/\.]%s$} $instance]]
        if {[llength $cells] != 1} {error "Expected one $instance: $cells"}
        puts "HTG_CI_INSTANCE_PASS: $instance"
    }
    puts "HTG_CI_PREFLIGHT_PASS: full dual MCU without ILA insertion"
    close_design
    close_project
    exit 0
}
proc ci_require_complete {run} {
    wait_on_run $run
    set status [get_property STATUS [get_runs $run]]
    if {![string match "*Complete*" $status]} {error "$run failed: $status"}
}
launch_runs synth_1 -jobs $jobs
ci_require_complete synth_1
open_run synth_1
if {[llength [get_debug_cores -quiet]] != 0 ||
    [llength [get_cells -quiet -hier -filter {REF_NAME =~ ila* || REF_NAME =~ dbg_hub*}]] != 0} {
    error "No-ILA build contains debug cores"
}
close_design
launch_runs impl_1 -to_step write_bitstream -jobs $jobs
ci_require_complete impl_1
open_run impl_1
set resultDir [get_property DIRECTORY [get_runs impl_1]]
set_property XPM_LIBRARIES {XPM_CDC XPM_FIFO XPM_MEMORY} [current_project]
write_mem_info -force [file join $resultDir htg940_board_top.mmi]
report_timing_summary -file [file join $resultDir htg940_timing_summary.rpt]
report_drc -file [file join $resultDir htg940_drc.rpt]
puts "HTG_CI_BITSTREAM: $resultDir/htg940_board_top.bit"
close_project
exit 0
