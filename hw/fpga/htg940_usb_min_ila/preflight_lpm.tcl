set fpgaDir [file dirname [file dirname [file normalize [info script]]]]
cd $fpgaDir
set output [file join $fpgaDir htg940_usb_min_ila preflight_lpm_main_20261205]
if {[file exists $output]} {error "Preflight output exists: $output"}
set VERSION 52a124ef
set HTG_ULPI_DIAGNOSTICS true
set htgLpmIla true
set htgUsbPhyIla false
set htgBootFlowIla false
set htgForceUlpiMode false
set htgSoftwareUlpiStartup false
set htgPhyModePassthrough false
set htgDualMcu true
set argv [list BUILD=FALSE GUI=FALSE CORE_CLK_MHZ=60 DEBUG=FALSE \
    STUB_ADAMS_BRIDGE=FALSE STUB_ECC=FALSE MCU_USB_ONLY=FALSE \
    OUTPUT_DIR=$output FW_IMAGE_DIR=$fpgaDir/htg940/firmware_dual_main_pr116_20261130]
if {[catch {
    source [file join $fpgaDir fpga_configuration_htg940_hw.tcl]
    foreach run [get_runs] {
        if {[get_property PROGRESS $run] ne "0%"} {error "Preflight unexpectedly launched $run"}
    }
    close_project
    open_project [file join $outputDir caliptra_package_project.xpr]
    set_property TOP_AUTO_SET 0 [get_filesets sources_1]
    set_property TOP caliptra_package_axi_top [get_filesets sources_1]
    update_compile_order -fileset sources_1
    synth_design -rtl -name rtl_1 -top caliptra_package_axi_top -part xcvu13p-fhgb2104-3-e
    foreach instance {mcu0 mcu1 mci0 mci1 mcu1_rom caliptra_top_dut u_hub_compound} {
        set cells [get_cells -quiet -hier -regexp [format {.*[/\.]%s$} $instance]]
        if {[llength $cells] != 1} {error "Expected one $instance, got $cells"}
        puts "HTG_LPM_INSTANCE_PASS: $instance"
    }
    foreach instance {u_epinfo_capture u_epinfo_req_capture u_endtransfer_capture u_pie_clk_mux
        u_self_powered_pin_sync u_hubenable_sync u_pie_vbusvalid_sync
        u_ulpi_awake_sync u_clock_counter_msb_sync} {
        set cells [get_cells -quiet -hier -regexp [format {.*[/\.]%s$} $instance]]
        if {[llength $cells] != 1 || [get_property IS_BLACKBOX $cells]} {
            error "Missing or unbound USB instance: $instance"
        }
    }
    source [file join $fpgaDir htg940_usb_min_ila lpm_probes.tcl]
    foreach spec $htg_lpm_schema {
        lassign $spec domain owner label width expression
        set pattern [format {^.*/%s/htg_lpm_%s(\[[0-9]+\])?$} $owner $label]
        set nets [get_nets -quiet -hier -regexp $pattern]
        if {[llength $nets] != $width} {error "Probe $owner/$label: expected $width bits, got $nets"}
        puts "HTG_LPM_PROBE_PASS: $domain $owner/$label $width"
    }
    foreach path {usb_pie_1/pie_clk usb_app_hw_hub_1/sys_clk} {
        set pins [get_pins -quiet -hier -filter "NAME =~ */u_hub_compound/$path"]
        if {[llength $pins] != 1} {error "Missing or ambiguous clock pin: $path"}
        puts "HTG_LPM_CLOCK_PIN_PASS: $pins"
    }
    puts "HTG_LPM_RTL_PASS: full dual MCU, synchronizer bindings, all [llength $htg_lpm_schema] LPM/wake probes and both native clock pins"
    close_design
    close_project
} message]} {
    puts stderr "HTG_LPM_PREFLIGHT_FAILED: $message"
    puts stderr $::errorInfo
    exit 1
}
exit 0
