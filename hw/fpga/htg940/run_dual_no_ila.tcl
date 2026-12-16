set entryDir [file dirname [file normalize [info script]]]
set fpgaDir [file dirname $entryDir]
set options [dict create JOBS 4 PREFLIGHT FALSE VERSION 52a124ef]
foreach arg $argv {
    if {![regexp {^([A-Z_]+)=(.+)$} $arg _ key value] ||
        $key ni {OUTPUT_DIR FW_IMAGE_DIR JOBS PREFLIGHT VERSION}} {
        error "Unsupported argument: $arg"
    }
    dict set options $key $value
}
foreach key {OUTPUT_DIR FW_IMAGE_DIR} {
    if {![dict exists $options $key]} {error "Required argument: $key=/absolute/path"}
    if {[file pathtype [dict get $options $key]] ne "absolute"} {
        error "$key must be an absolute path"
    }
    set $key [file normalize [dict get $options $key]]
}
set jobs [dict get $options JOBS]
if {![string is integer -strict $jobs] || $jobs < 1} {error "JOBS must be positive"}
set preflight [dict get $options PREFLIGHT]
if {$preflight ni {TRUE FALSE}} {error "PREFLIGHT must be TRUE or FALSE"}
set VERSION [dict get $options VERSION]
if {![regexp {^[0-9a-fA-F]{1,8}$} $VERSION]} {error "Invalid VERSION: $VERSION"}
if {[file exists $OUTPUT_DIR]} {error "Output exists; refusing to overwrite: $OUTPUT_DIR"}
foreach filename {caliptra_rom.bin mcu_rom.bin flash_image.bin} {
    if {![file isfile [file join $FW_IMAGE_DIR $filename]]} {
        error "Missing firmware input: $filename"
    }
}
puts [exec python3 [file join $entryDir prepare_sources.py] --check]
set outputPath $OUTPUT_DIR
set firmwarePath $FW_IMAGE_DIR
set boardConstraints "${outputPath}_constraints"
if {[file exists $boardConstraints]} {error "Constraint output exists: $boardConstraints"}
puts [exec python3 [file join $fpgaDir htg940_usb_min_ila prepare_dual_ila_constraints.py] \
    [file join $fpgaDir constraints htg940_board_nxp.xdc] $boardConstraints]
set htgDualMcu true
set HTG_ULPI_DIAGNOSTICS false
set argv [list BUILD=FALSE GUI=FALSE CORE_CLK_MHZ=60 DEBUG=FALSE \
    STUB_ADAMS_BRIDGE=FALSE STUB_ECC=FALSE MCU_USB_ONLY=FALSE \
    OUTPUT_DIR=$outputPath FW_IMAGE_DIR=$firmwarePath \
    HTG_XDC=[file join $boardConstraints htg940_board_io.xdc]]
cd $fpgaDir
source [file join $fpgaDir fpga_configuration_htg940_hw.tcl]
file copy [file join $entryDir submodule_pins.json] [file join $outputPath resolved_sources.json]
set profile [open [file join $outputPath htg_profile.txt] w]
puts $profile "DUAL_MCU_NO_ILA_60MHZ_ALL_MAIN_20261214"
close $profile
proc dual_require_hierarchy {} {
    foreach instance {mcu0 mcu1 mci0 mci1 mcu_rom mcu1_rom caliptra_top_dut abr_inst u_hub_compound} {
        set cells [get_cells -quiet -hier -regexp [format {.*[/\.]%s$} $instance]]
        if {[llength $cells] != 1 || [get_property IS_BLACKBOX $cells]} {
            error "Missing or unbound instance $instance: $cells"
        }
        puts "HTG_DUAL_INSTANCE_PASS: $instance"
    }
    if {[llength [get_debug_cores -quiet]] != 0 ||
        [llength [get_cells -quiet -hier -filter {REF_NAME =~ ila* || REF_NAME =~ dbg_hub*}]] != 0} {
        error "No-ILA build contains debug cores"
    }
}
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
    dual_require_hierarchy
    foreach instance {u_epinfo_capture u_epinfo_req_capture u_endtransfer_capture u_pie_clk_mux
        u_utmi_clk_gate u_pie_rst_mux
        u_self_powered_pin_sync u_hubenable_sync u_pie_vbusvalid_sync
        u_ulpi_awake_sync u_clock_counter_msb_sync} {
        set cells [get_cells -quiet -hier -regexp [format {.*[/\.]%s$} $instance]]
        if {[llength $cells] != 1 || [get_property IS_BLACKBOX $cells]} {
            error "Missing or unbound USB instance: $instance"
        }
        puts "HTG_DUAL_USB_BINDING_PASS: $instance [get_property REF_NAME $cells]"
    }
    puts "HTG_DUAL_PREFLIGHT_PASS: Caliptra SS/Core/Adams/USB main, full dual MCU, full Core/crypto, no ILA"
    close_design
    close_project
    exit 0
}
proc dual_require_complete {run} {
    wait_on_run $run
    set status [get_property STATUS [get_runs $run]]
    if {![string match "*Complete*" $status]} {error "$run failed: $status"}
}
launch_runs synth_1 -jobs $jobs
dual_require_complete synth_1
open_run synth_1
dual_require_hierarchy
close_design
launch_runs impl_1 -to_step write_bitstream -jobs $jobs
dual_require_complete impl_1
open_run impl_1
set resultDir [get_property DIRECTORY [get_runs impl_1]]
set_property XPM_LIBRARIES {XPM_CDC XPM_FIFO XPM_MEMORY} [current_project]
write_mem_info -force [file join $resultDir htg940_board_top.mmi]
report_timing_summary -file [file join $resultDir htg940_timing_summary.rpt]
report_clock_utilization -file [file join $resultDir htg940_clock_utilization.rpt]
report_drc -file [file join $resultDir htg940_drc.rpt]
puts "HTG_DUAL_NO_ILA_BITSTREAM: $resultDir/htg940_board_top.bit"
close_project
exit 0
