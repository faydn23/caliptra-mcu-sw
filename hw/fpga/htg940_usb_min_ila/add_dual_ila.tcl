# Resolve all dual-domain probes before modifying the synthesized design.
set diagnosticDir [file dirname [file normalize [info script]]]
source [file join $diagnosticDir probe_schema.tcl]
proc min_one {objects label} {
    if {[llength $objects] != 1} {
        error "$label: expected one object, found $objects"
    }
    return [lindex $objects 0]
}
proc min_pin_net {pin} {
    return [min_one [get_nets -quiet -of_objects $pin] "net on $pin"]
}
proc min_boot_clock {mhz} {
    set pin [min_one [get_pins -quiet -hier -filter \
        {NAME =~ */htg940_clocks/inst/clkout1_buf/O}] "HTG940 Core clock buffer output"]
    set cell [min_one [get_cells -quiet -of_objects $pin] "Core clock buffer"]
    if {![string match BUFG* [get_property REF_NAME $cell]]} {
        error "Core debug clock must be driven by a BUFG: $pin"
    }
    set net [min_pin_net $pin]
    set clock [min_one [get_clocks -quiet -of_objects $pin] "active Core debug clock"]
    set period [get_property PERIOD $clock]
    if {abs($period - 1000.0 / $mhz) > 0.01} {
        error "Core debug clock has period $period ns; expected $mhz MHz"
    }
    return [list $pin $net]
}
proc min_pad_buffer {port ref padpin} {
    set portObject [min_one [get_ports -quiet [list $port]] "port $port"]
    set nets [get_nets -quiet -segments -of_objects $portObject]
    set pins [get_pins -quiet -of_objects $nets -filter "REF_PIN_NAME == $padpin"]
    set cells [get_cells -quiet -of_objects $pins -filter "REF_NAME == $ref"]
    return [min_one [lsort -unique $cells] "$port $ref"]
}
proc min_hier_pin_net {pattern} {
    set pins [get_pins -quiet -hier -filter "NAME =~ $pattern"]
    return [min_pin_net [min_one $pins "pin $pattern"]]
}
proc min_signal {instance signal width} {
    set expression [format {^.*/%s/%s(\[[0-9]+\])?$} $instance $signal]
    set nets [lsort -dictionary [get_nets -quiet -hier -regexp $expression]]
    if {[llength $nets] != $width} {
        error "$instance/$signal: expected $width bits, found $nets. Do not continue implementation."
    }
    return $nets
}
proc min_schema_probes {schema} {
    set probes {}
    foreach spec $schema {
        lassign $spec instance signal width
        lappend probes [list "$instance/$signal" [min_signal $instance $signal $width]]
    }
    return $probes
}
proc min_save_debug_clocks {path clockPins} {
    set fh [open $path r]
    set text [read $fh]
    close $fh
    dict for {port pin} $clockPins {
        set count 0
        set lines {}
        foreach line [split $text "\n"] {
            if {[regexp {^\s*connect_debug_port\s+(\S+)\s+} $line -> savedPort] &&
                $savedPort eq $port} {
                set line [format {set htgSavedDebugClock [get_nets -quiet -of_objects [get_pins %s]]
if {[llength $htgSavedDebugClock] != 1 || [llength [get_clocks -quiet -of_objects $htgSavedDebugClock]] == 0} {
    error "Missing or inactive saved debug clock for %s"
}
connect_debug_port %s $htgSavedDebugClock} \
                    [list $pin] $port $port]
                incr count
            }
            lappend lines $line
        }
        if {$count != 1} {
            error "$path: expected one saved clock connection for $port, found $count"
        }
        set text [join $lines "\n"]
    }
    set fh [open $path w]
    puts -nonewline $fh $text
    close $fh
}
proc min_add_ila {name clk probes {depth 1024}} {
    create_debug_core $name ila
    set core [get_debug_cores $name]
    set_property C_DATA_DEPTH $depth $core
    set_property C_ADV_TRIGGER false $core
    set_property C_EN_STRG_QUAL false $core
    connect_debug_port $name/clk [get_nets [list $clk]]
    set index 0
    foreach spec $probes {
        lassign $spec label nets
        if {$index > 0} {create_debug_port $name probe}
        set port "$name/probe$index"
        set_property port_width [llength $nets] [get_debug_ports $port]
        set_property PROBE_TYPE DATA_AND_TRIGGER [get_debug_ports $port]
        set_property MARK_DEBUG true [get_nets $nets]
        connect_debug_port $port [get_nets $nets]
        puts "HTG_ILA $port $label -> $nets"
        incr index
    }
}
set existing [lsearch -all -inline -not -exact [get_debug_cores -quiet] dbg_hub]
if {[llength $existing] != 0} {
    error "Existing ILA found; reopen the clean synthesized design."
}
if {([info exists htgLpmIla] && $htgLpmIla) ||
    ([info exists htgEpDebugIla] && $htgEpDebugIla)} {
    set epDebug [expr {[info exists htgEpDebugIla] && $htgEpDebugIla}]
    if {$epDebug} {
        source [file join $diagnosticDir ep_probes.tcl]
        set schema $htg_ep_schema
        set prefix htg_ep
        set pieName ep_pie_ila
        set coreName ep_core_ila
    } else {
        source [file join $diagnosticDir lpm_probes.tcl]
        set schema $htg_lpm_schema
        set prefix htg_lpm
        set pieName lpm_pie_ila
        set coreName lpm_hub_ila
    }
    set domainProbes [dict create pie {} core {}]
    foreach spec $schema {
        lassign $spec domain instance label width expression
        dict lappend domainProbes $domain [list "$instance/$label" \
            [min_signal $instance ${prefix}_$label $width]]
    }
    set hub */usb_core_i/u_hub_compound
    set coreClockPin $hub/usb_app_hw_hub_1/sys_clk
    if {$epDebug} {set coreClockPin $hub/usb_dma_1/hclk}
    set htgDebugClockPins {}
    foreach {domain name pinPattern} [list \
        pie $pieName $hub/usb_pie_1/pie_clk \
        core $coreName $coreClockPin] {
        set pin [min_one [get_pins -quiet -hier -filter "NAME =~ $pinPattern"] "$domain LPM clock pin"]
        set clock [min_one [get_clocks -quiet -of_objects $pin] "$domain LPM clock"]
        if {abs([get_property PERIOD $clock] - 1000.0/60) > 0.01} {
            error "$domain LPM capture requires the native 60 MHz clock"
        }
        dict set htgDebugClockPins $name/clk $pin
        dict set domainClocks $domain [min_pin_net $pin]
    }
    lassign [min_boot_clock $htgCoreClockMHz] hubClockPin hubClock
    dict set htgDebugClockPins dbg_hub/clk $hubClockPin
    puts "HTG_NATIVE_PROBES_VALIDATED: $prefix [llength [dict get $domainProbes pie]] PIE and [llength [dict get $domainProbes core]] hclk probes; native clocks; 4096 samples each"
    if {![info exists htgValidateOnly] || !$htgValidateOnly} {
        min_add_ila $pieName [dict get $domainClocks pie] [dict get $domainProbes pie] 4096
        min_add_ila $coreName [dict get $domainClocks core] [dict get $domainProbes core] 4096
        if {$epDebug} {
            foreach name [list $pieName $coreName] {
                set_property C_EN_STRG_QUAL true [get_debug_cores $name]
            }
        }
        set actual [lsort [lsearch -all -inline -not -exact [get_debug_cores -quiet] dbg_hub]]
        if {$actual ne [lsort [list $coreName $pieName]]} {error "Expected only two native-domain ILAs: $actual"}
        connect_debug_port dbg_hub/clk [get_nets [list $hubClock]]
        set_property C_CLK_INPUT_FREQ_HZ [expr {$htgCoreClockMHz * 1000000}] \
            [min_one [get_debug_cores -quiet dbg_hub] "debug hub"]
    }
    return
}
if {[info exists htgUsbPhyIla] && $htgUsbPhyIla} {
    source [file join $diagnosticDir usb_phy_probes.tcl]
    set probes {}
    foreach spec $htg_usb_phy_schema {
        lassign $spec instance label width expression
        lappend probes [list $label [min_signal $instance htg_usb_$label $width]]
    }
    set daughterResets {}
    foreach {port ref pad pin} {
        usb_phy_resetn_i IBUF I O
        usb_phy_resetn_o OBUF O I
    } {
        set cell [min_pad_buffer $port $ref $pad]
        lappend daughterResets [min_pin_net [get_pins "$cell/$pin"]]
    }
    lappend probes [list daughter_phy_resets $daughterResets]
    if {[llength $probes] > 30} {error "USB PHY ILA exceeds 30 probes"}
    set clockPin [min_one [get_pins -quiet -hier -filter \
        {NAME =~ */htg940_i3c_clocks/inst/clkout1_buf/O}] "120 MHz debug clock BUFG"]
    set cell [min_one [get_cells -of_objects $clockPin] "120 MHz clock buffer"]
    if {![string match BUFG* [get_property REF_NAME $cell]]} {
        error "USB PHY ILA requires a BUFG clock"
    }
    set clock [min_one [get_clocks -quiet -of_objects $clockPin] "active 120 MHz debug clock"]
    if {abs([get_property PERIOD $clock] - 1000.0/120) > 0.01} {
        error "USB PHY ILA clock is not 120 MHz"
    }
    set debugClock [min_pin_net $clockPin]
    set htgDebugClockPins [dict create usb_phy_ila/clk $clockPin dbg_hub/clk $clockPin]
    puts "HTG_USB_PHY_PROBES_VALIDATED: [llength $probes] probes; 120 MHz independent digital sampling"
    if {![info exists htgValidateOnly] || !$htgValidateOnly} {
        min_add_ila usb_phy_ila $debugClock $probes 1024
        set actual [lsearch -all -inline -not -exact [get_debug_cores -quiet] dbg_hub]
        if {$actual ne [list usb_phy_ila]} {error "Expected exactly one USB PHY ILA: $actual"}
        set debugHub [min_one [get_debug_cores -quiet dbg_hub] "debug hub"]
        connect_debug_port dbg_hub/clk [get_nets [list $debugClock]]
        set_property C_CLK_INPUT_FREQ_HZ 120000000 $debugHub
    }
    return
}
if {[info exists htgBootFlowIla] && $htgBootFlowIla} {
    source [file join $diagnosticDir boot_flow_probes.tcl]
    set probes {}
    foreach spec $htg_boot_schema {
        lassign $spec instance label expression width
        lappend probes [list $label [min_signal $instance htg_boot_$label $width]]
    }
    lassign [min_boot_clock $htgCoreClockMHz] clockPin coreClock
    set htgDebugClockPins [dict create \
        boot_flow_ila/clk $clockPin dbg_hub/clk $clockPin]
    puts "HTG_BOOT_FLOW_PROBES_VALIDATED: [llength $probes] probes, single Core clock domain; upstream monitor policy unchanged"
    if {![info exists htgValidateOnly] || !$htgValidateOnly} {
        min_add_ila boot_flow_ila $coreClock $probes 4096
        set actual [lsearch -all -inline -not -exact [get_debug_cores -quiet] dbg_hub]
        if {$actual ne [list boot_flow_ila]} {
            error "Expected only the Boot Flow Monitor ILA, got $actual"
        }
        set debugHub [min_one [get_debug_cores -quiet dbg_hub] "debug hub"]
        connect_debug_port dbg_hub/clk [get_nets [list $coreClock]]
        set_property C_CLK_INPUT_FREQ_HZ [expr {$htgCoreClockMHz * 1000000}] $debugHub
        puts "HTG_BOOT_FLOW_ILA_READY: 4096 samples; configure trigger_event == 1 at capture time"
    }
    return
}
set rx {}; set tx {}; set tristate {}
for {set k 0} {$k < 8} {incr k} {
    set port [format {cptra_ss_usb_ulpi_data_io[%d]} $k]
    # An OBUF is a functional error, not an acceptable fallback.
    set cell [min_pad_buffer $port IOBUF IO]
    lappend rx [min_pin_net [get_pins [list "$cell/O"]]]
    lappend tx [min_pin_net [get_pins [list "$cell/I"]]]
    lappend tristate [min_pin_net [get_pins [list "$cell/T"]]]
    puts "HTG_IOBUF $port -> $cell"
}
set tnet [min_one [lsort -unique $tristate] "shared ULPI IOBUF tristate"]
set hub */usb_core_i/u_hub_compound
set ulpiClock [min_hier_pin_net $hub/usb_pie_1/pie_clk]
set coreClock [min_hier_pin_net $hub/usb_reg_if_1/hclk]
set htgDebugClockPins [dict create \
    ulpi_min_ila/clk [min_one [get_pins -quiet -hier -filter \
        "NAME =~ $hub/usb_pie_1/pie_clk"] "ULPI clock pin"] \
    usb_core_ila/clk [min_one [get_pins -quiet -hier -filter \
        "NAME =~ $hub/usb_reg_if_1/hclk"] "core clock pin"]]
dict set htgDebugClockPins dbg_hub/clk [dict get $htgDebugClockPins usb_core_ila/clk]
set dirCell [min_pad_buffer cptra_ss_usb_ulpi_dir_i IBUF I]
set nxtCell [min_pad_buffer cptra_ss_usb_ulpi_nxt_i IBUF I]
set stpCell [min_pad_buffer cptra_ss_usb_ulpi_stp_o OBUF O]
set ulpiProbes [list \
    [list FMC_DATA_RX $rx] \
    [list FMC_DATA_TX $tx] \
    [list FMC_DIR [list [min_pin_net [get_pins "$dirCell/O"]]]] \
    [list FMC_NXT [list [min_pin_net [get_pins "$nxtCell/O"]]]] \
    [list FMC_STP [list [min_pin_net [get_pins "$stpCell/I"]]]] \
    [list FPGA_DATA_RELEASE [list $tnet]]]
set ulpiProbes [concat $ulpiProbes [min_schema_probes $htg_ulpi_schema]]
set coreProbes [min_schema_probes $htg_core_schema]
set heartbeat [min_one [get_nets -quiet -hier -filter \
    {NAME =~ */cptra_wrapper/htg_ulpi_clock_activity}] "synchronized ULPI activity"]
lappend coreProbes [list ULPI_CLOCK_ACTIVITY_SYNC [list $heartbeat]]
set phyResetIn [min_pad_buffer usb_phy_resetn_i IBUF I]
set phyResetOut [min_pad_buffer usb_phy_resetn_o OBUF O]
lappend coreProbes [list PHY_RESET_N_INPUT_RAW \
    [list [min_pin_net [get_pins "$phyResetIn/O"]]]]
lappend coreProbes [list PHY_RESET_N_OUTPUT_TO_DAUGHTER \
    [list [min_pin_net [get_pins "$phyResetOut/I"]]]]
puts "HTG_PROBES_VALIDATED: eight IOBUFs, ULPI and core-domain probes resolved."
if {![info exists htgValidateOnly] || !$htgValidateOnly} {
    min_add_ila ulpi_min_ila $ulpiClock $ulpiProbes
    min_add_ila usb_core_ila $coreClock $coreProbes
    set actual [lsort [lsearch -all -inline -not -exact [get_debug_cores -quiet] dbg_hub]]
    if {$actual ne [list ulpi_min_ila usb_core_ila]} {
        error "Expected exactly the two diagnostic ILAs, got $actual"
    }
    puts "HTG_DUAL_ILA_ONLY_VERIFIED: $actual"
    set debugHub [min_one [get_debug_cores -quiet dbg_hub] "debug hub"]
    connect_debug_port dbg_hub/clk [get_nets [list $coreClock]]
    set_property C_CLK_INPUT_FREQ_HZ [expr {$htgCoreClockMHz * 1000000}] $debugHub
    puts "HTG_DEBUG_HUB_CLOCK: free-running $htgCoreClockMHz MHz core clock $coreClock"
}
