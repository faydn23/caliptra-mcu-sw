import re
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).parent
CORE = ROOT.parents[1] / "caliptra-ss/third_party/caliptra-rtl"
SS = ROOT.parents[1] / "caliptra-ss"


def tcl(script):
    result = subprocess.run(
        ["tclsh"], input="try {\n" + script + "\n} on error {msg opts} {\n"
        "puts stderr [dict get $opts -errorinfo]\nexit 1\n}\n",
        capture_output=True, text=True, check=True,
    )
    return result.stdout


class BootFlowProbeTest(unittest.TestCase):
    def test_mmi_export_restores_xpm_memory_context(self):
        runner = (ROOT / "run_dual_ila.tcl").read_text()
        export = runner[
            runner.index("set resultDir "):runner.index("report_timing_summary ")
        ]
        output = tcl("""
set htgBootFlowIla true
set htgUsbPhyIla false
set libraries {}
proc get_runs {name} {return $name}
proc current_project {} {return project}
proc get_property {property object} {
    if {$property eq "DIRECTORY"} {return unused}
    error "Unexpected property: $property"
}
proc set_property {property value object} {
    if {$property ne "XPM_LIBRARIES" || $object ne "project"} {
        error "Unexpected project property: $property $object"
    }
    set ::libraries $value
}
proc write_debug_probes {args} {}
proc write_mem_info {args} {
    if {"XPM_MEMORY" ni $::libraries} {error "Missing XPM memory context"}
    puts MMI_EXPORT_PASS
}
""" + export)
        self.assertIn("MMI_EXPORT_PASS", output)

    def test_instrumentation_only_appends_observation_aliases_to_real_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            output = tcl(
                f"source {{{ROOT / 'boot_flow_probes.tcl'}}}\n"
                f"set caliptrartlDir {{{CORE}}}\nset ssrtlDir {{{SS}}}\n"
                f"set outputDir {{{CORE / 'src/soc_ifc/rtl'}}}\n"
                "foreach source $htg_boot_sources {\n"
                "lassign $source instance root relative\n"
                "set sourcePath [file join [set $root] $relative]\n"
                "set fh [open $sourcePath r]\n"
                "set original [read $fh]; close $fh\n"
                "set generated [htg_boot_instrument $original $instance]\n"
                f"set fh [open [file join {{{directory}}} [file tail $relative]] w]\n"
                "puts -nonewline $fh $generated; close $fh\n"
                "puts \"$sourcePath [file tail $relative]\"\n"
                "}\n"
            )
            for entry in output.splitlines():
                source, filename = entry.split()
                original = Path(source).read_text()
                generated = (Path(directory) / filename).read_text()
                unchanged, count = re.subn(
                    r'\n(?:\(\* mark_debug = "true", keep = "true" \*\) wire [^\n]+\n)+',
                    "", generated,
                )
                self.assertEqual(count, 1)
                self.assertEqual(unchanged, original)

    def test_preparation_preserves_the_packaging_patched_soc_ifc(self):
        with tempfile.TemporaryDirectory() as directory:
            output = tcl(
                f"set fpgaDir {{{ROOT.parent}}}\n"
                f"set caliptrartlDir {{{CORE}}}\nset ssrtlDir {{{SS}}}\n"
                f"set outputDir {{{directory}}}\n"
                "set files {}\n"
                f"source {{{ROOT / 'boot_flow_probes.tcl'}}}\n"
                "foreach source $htg_boot_sources {\n"
                "lassign $source instance root relative\n"
                "lappend files [file join [set $root] $relative]\n}\n"
                "set fh [open [file join $outputDir soc_ifc_top.sv] w]\n"
                "puts $fh {module soc_ifc_top; wire packaging_patch_preserved; endmodule}\n"
                "close $fh\n"
                "proc get_files {args} {\n"
                "set index [lsearch -exact $::files [lindex $args end]]\n"
                "if {$index < 0} {return {}}\nreturn [lindex $::files $index]\n}\n"
                "proc remove_files {file} {set ::files [lsearch -all -inline -not -exact $::files $file]}\n"
                "proc add_files {args} {lappend ::files [lindex $args end]}\n"
                "proc set_property {args} {}\n"
                f"source {{{ROOT / 'prepare_boot_flow_sources.tcl'}}}\n"
                "foreach file $files {\n"
                'if {[file dirname $file] ne [file join $outputDir htg_boot_flow]} {\n'
                'error "Original source still selected: $file"\n}\n}\nputs PASS'
            )
            generated = (Path(directory) / "htg_boot_flow/soc_ifc_top.sv").read_text()
            self.assertIn("packaging_patch_preserved", generated)
            self.assertIn("htg_boot_fw_error_fatal", generated)
            self.assertIn("PASS", output)

    def test_fatal_trigger_covers_firmware_and_hardware_without_reset_trigger(self):
        output = tcl(
            f"source {{{ROOT / 'boot_flow_probes.tcl'}}}\n" + r"""
foreach spec $htg_boot_schema {
    lassign $spec owner label expression width
    if {$label eq "trigger_event"} {set trigger $expression}
}
set trigger [string map {
    cptra_hw_fatal_errors.kv_error $kv
    (|htg_boot_fw_error_fatal) {($fw != 0)}
    (|htg_boot_hw_error_fatal) {($hw != 0)}
    unmasked_hw_error_fatal_write $hw_write
    htg_boot_fw_fatal_write $fw_write
    (|htg_boot_fw_fatal_wdata) {($data != 0)}
} $trigger]
foreach case {
    {0 0 0 0 0 0 0}
    {1 0 0 0 0 0 1}
    {0 0x80000000 0 0 0 0 1}
    {0 0 1 0 0 0 1}
    {0 0 0x100 0 0 0 1}
    {0 0 0 1 0 0 1}
    {0 0 0 0 1 0x10001 1}
    {0 0 0 0 1 0 0}
    {0 0 0 0 0 0x10001 0}
} {
    lassign $case kv fw hw hw_write fw_write data expected
    if {[expr $trigger] != $expected} {error "Wrong fatal trigger for $case"}
}
puts PASS
"""
        )
        self.assertIn("PASS", output)

    def test_rejects_reinstrumentation_and_ambiguous_modules(self):
        output = tcl(
            f"source {{{ROOT / 'boot_flow_probes.tcl'}}}\n"
            "foreach text {{module x; endmodule module y; endmodule} "
            "{module x; wire htg_boot_old; endmodule}} {\n"
            "if {![catch {htg_boot_instrument $text caliptra_top_dut}]} {\n"
            'error "Unexpected instrumentation of ambiguous input"\n}\n}\nputs PASS'
        )
        self.assertIn("PASS", output)

    def test_boot_profile_creates_one_4k_ila_and_rejects_missing_probe_or_clock(self):
        harness = r"""
set htgBootFlowIla true
set htgCoreClockMHz 60
set cores {}
set allNets {}
foreach spec $htg_boot_schema {
    lassign $spec instance label expression width
    for {set k 0} {$k < $width} {incr k} {
        lappend allNets [format {dut/%s/htg_boot_%s[%d]} $instance $label $k]
    }
}
lappend allNets {dut/caliptra_top_dut/rvtop/lockstep/xshadow_core/dec/tlu/htg_boot_bpred_disable}
set clockPins {dut/htg940_clocks/inst/clkout1_buf/O}
set clockRef BUFG
set clocks {core_clock}
set period 16.667
proc get_nets {args} {
    if {[lsearch -exact $args -regexp] >= 0} {
        return [lsearch -all -inline -regexp $::allNets [lindex $args end]]
    }
    return core_clk
}
proc get_pins {args} {
    if {[lindex $args end] eq "NAME =~ */htg940_clocks/inst/clkout1_buf/O"} {
        return $::clockPins
    }
    return {}
}
proc get_cells {args} {return clock_buffer}
proc get_clocks {args} {return $::clocks}
proc get_property {key object} {
    if {$key eq "REF_NAME"} {return $::clockRef}
    if {$key eq "PERIOD"} {return $::period}
    error "Unexpected property $key"
}
proc get_debug_cores {args} {
    if {[lindex $args end] eq "-quiet"} {return $::cores}
    return [lindex $args end]
}
proc get_debug_ports {args} {return [lindex $args end]}
proc create_debug_core {name kind} {
    lappend ::cores $name
    if {"dbg_hub" ni $::cores} {lappend ::cores dbg_hub}
}
proc create_debug_port {args} {}
proc connect_debug_port {args} {}
proc set_property {key value objects} {
    if {$key eq "C_DATA_DEPTH"} {set ::depth $value}
}
"""
        output = tcl(
            f"source {{{ROOT / 'boot_flow_probes.tcl'}}}\n" + harness
            + f"\nsource {{{ROOT / 'add_dual_ila.tcl'}}}\n"
            'if {$cores ne {boot_flow_ila dbg_hub} || $depth != 4096} {error "Wrong ILA profile"}\n'
            "foreach port {boot_flow_ila/clk dbg_hub/clk} {\n"
            "if {[dict get $htgDebugClockPins $port] ne [lindex $clockPins 0]} {\n"
            'error "Debug clock does not use the Core BUFG output"\n}\n}\n'
            "set completeNets $allNets\n"
            "set cores {}; set allNets [lrange $allNets 1 end]\n"
            f"if {{![catch {{source {{{ROOT / 'add_dual_ila.tcl'}}}}} message]}} {{\n"
            'error "Missing probe was accepted"\n}\n'
            'if {![string match {*expected 4 bits*} $message]} {error $message}\n'
            "set allNets $completeNets\n"
            "foreach clockPins {{} {first/clk second/clk}} {\n"
            f"if {{![catch {{source {{{ROOT / 'add_dual_ila.tcl'}}}}} message]}} {{\n"
            'error "Missing or ambiguous clock was accepted"\n}\n'
            'if {![string match {HTG940 Core clock buffer output: expected one object*} $message]} {\n'
            "error $message\n}\n"
            'if {$cores ne {}} {error "ILA created before clock validation"}\n'
            "}\n"
            "set clockPins {dut/htg940_clocks/inst/clkout1_buf/O}\n"
            "foreach bad {{GND {core_clock} 16.667} {BUFG {} 16.667} {BUFG {core_clock} 8.333}} {\n"
            "lassign $bad clockRef clocks period\n"
            f"if {{![catch {{source {{{ROOT / 'add_dual_ila.tcl'}}}}}]}} {{\n"
            'error "Invalid Core clock accepted"\n}\n'
            'if {$cores ne {}} {error "ILA created before clock validation"}\n'
            "}\nputs PASS"
        )
        self.assertIn("PASS", output)

    def test_runner_rejects_dual_mcu_and_mcu_only_boot_profiles(self):
        output = tcl(
            "foreach profile {DUAL_MCU MCU_USB_ONLY} {\n"
            "set argv [list BOOT_FLOW_ILA FORCE_ULPI_MODE $profile]\n"
            f"if {{![catch {{source {{{ROOT / 'run_dual_ila.tcl'}}}}} message]}} {{\n"
            'error "Incompatible boot-flow profile was accepted"\n}\n'
            'if {![string match {*normal single-MCU full-system profile*} $message]} {error $message}\n'
            "}\nputs PASS"
        )
        self.assertIn("PASS", output)

    def test_runner_accepts_dual_mcu_usb_phy_without_mode_or_reset_override(self):
        output = tcl(
            "rename source original_source\n"
            "proc source {path} {\n"
            'if {[file tail $path] eq "fpga_configuration_htg940_hw.tcl"} {\n'
            "if {!$::htgDualMcu || !$::htgUsbPhyIla || $::htgForceUlpiMode ||\n"
            "    $::htgSoftwareUlpiStartup || $::htgPhyModePassthrough ||\n"
            '    $::requestedMode ne "REGISTER_CONTROLLED"} {error "Wrong profile"}\n'
            "error DUAL_USB_PROFILE_PASS\n"
            "}\n"
            "uplevel 1 [list original_source $path]\n"
            "}\n"
            "proc exec {args} {return PIN_CHECK_PASS}\n"
            "set argv {DUAL_MCU USB_PHY_ILA BUILD_NAME=build_full_dual_usb_profile_test}\n"
            f"catch {{source {{{ROOT / 'run_dual_ila.tcl'}}}}} message\n"
            'if {$message ne "DUAL_USB_PROFILE_PASS"} {error $message}\n'
            "puts PASS"
        )
        self.assertIn("PASS", output)

    def clock_helpers(self):
        return (
            "proc get_debug_cores {args} {return existing_ila}\n"
            f"catch {{source {{{ROOT / 'add_dual_ila.tcl'}}}}} message\n"
            'if {$message ne "Existing ILA found; reopen the clean synthesized design."} {\n'
            "error $message\n}\n"
        )

    def test_saved_clocks_reload_through_preserved_pin_not_temporary_alias(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "debug.xdc"
            probe = "connect_debug_port boot_flow_ila/probe0 [get_nets {source_signal}]\n"
            path.write_text(
                "connect_debug_port boot_flow_ila/clk [get_nets temporary_ila_clock]\n"
                + probe
                + "connect_debug_port dbg_hub/clk [get_nets temporary_hub_clock]\n"
            )
            output = tcl(
                self.clock_helpers()
                + "set monitorPin {dut/monitor[0]/clk}\n"
                + f"min_save_debug_clocks {{{path}}} [dict create "
                "boot_flow_ila/clk $monitorPin dbg_hub/clk $monitorPin]\n"
                "proc get_pins {pin} {\n"
                'if {$pin ne $::monitorPin} {error "Wrong clock pin: $pin"}\n'
                "return stable_pin\n}\n"
                "proc get_nets {args} {\n"
                'if {$args eq {-quiet -of_objects stable_pin}} {return real_core_clock}\n'
                'if {$args eq {source_signal}} {return source_signal}\n'
                'error "Unknown net lookup: $args"\n}\n'
                "proc connect_debug_port {port nets} {dict set ::connections $port $nets}\n"
                "proc get_clocks {args} {return core_clock}\n"
                f"source {{{path}}}\n"
                "foreach port {boot_flow_ila/clk dbg_hub/clk} {\n"
                'if {[dict get $connections $port] ne "real_core_clock"} {error "Wrong clock"}\n'
                "}\nputs PASS"
            )
            self.assertIn("PASS", output)
            self.assertIn(probe, path.read_text())
            self.assertNotIn("temporary_", path.read_text())

    def test_saved_clock_reload_rejects_disconnected_or_inactive_net(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "debug.xdc"
            path.write_text(
                "connect_debug_port boot_flow_ila/clk [get_nets old_clock]\n"
            )
            output = tcl(
                self.clock_helpers()
                + f"min_save_debug_clocks {{{path}}} "
                "[dict create boot_flow_ila/clk dut/htg940_clocks/inst/clkout1_buf/O]\n"
                "proc get_pins {args} {return clock_pin}\n"
                "proc get_nets {args} {return $::clockNets}\n"
                "proc get_clocks {args} {return $::activeClocks}\n"
                'proc connect_debug_port {args} {error "Invalid clock connected"}\n'
                "foreach bad {{{} {}} {{const0} {}} {{first second} {core_clock}}} {\n"
                "lassign $bad clockNets activeClocks\n"
                f"if {{![catch {{source {{{path}}}}} message]}} {{\n"
                'error "Invalid saved clock was accepted"\n}\n'
                'if {$message ne "Missing or inactive saved debug clock for boot_flow_ila/clk"} {\n'
                "error $message\n}\n}\nputs PASS"
            )
            self.assertIn("PASS", output)

    def test_saved_clock_rewrite_rejects_missing_or_duplicate_connection(self):
        clock = "connect_debug_port boot_flow_ila/clk [get_nets old_clock]\n"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "debug.xdc"
            for text in ("# no saved clock\n", clock + clock):
                with self.subTest(text=text):
                    path.write_text(text)
                    output = tcl(
                        self.clock_helpers()
                        + f"if {{![catch {{min_save_debug_clocks {{{path}}} "
                        "[dict create boot_flow_ila/clk dut/monitor/clk]} message]} {\n"
                        'error "Invalid saved clock was accepted"\n}\n'
                        'if {![string match {*expected one saved clock connection*} $message]} {\n'
                        "error $message\n}\nputs PASS"
                    )
                    self.assertIn("PASS", output)
                    self.assertEqual(path.read_text(), text)


class LpmProbeTest(unittest.TestCase):
    def test_wake_capture_includes_every_real_rtl_predicate_input(self):
        source = (
            SS / "third_party/usb2/src/usb_hub_composite_device/RTL"
            "/STRUCTURE/ip_xxx_3511_hs_mem_compound_structure.a.vhdl"
        ).read_text()
        predicate = re.search(r"\bset_clock_on_ulpi\s*<=.*?;", source, re.S).group()
        required = set(re.findall(r"\b[a-zA-Z]\w*\b", predicate)) - {
            "when", "and", "or", "else",
        }
        output = tcl(
            f"source {{{ROOT / 'lpm_probes.tcl'}}}\n"
            "foreach spec $htg_lpm_schema {\n"
            "lassign $spec domain owner label width expression\n"
            'if {$domain eq "core" && $owner eq "u_hub_compound"} {\n'
            'puts "$label $width $expression"\n}\n}\n'
        )
        observed = {
            label for label, width, expression in map(str.split, output.splitlines())
            if label == expression and width == "1"
        }
        self.assertTrue(required <= observed, required - observed)

    def test_build_local_instrumentation_preserves_all_three_real_sources(self):
        usb = SS / "third_party/usb2/src/usb_hub_composite_device/RTL"
        sources = {
            "usb_pie_1": usb / "RTL/usb_pie.m.vhdl",
            "u_hub_compound": usb / "STRUCTURE/ip_xxx_3511_hs_mem_compound_structure.a.vhdl",
            "usb_app_hw_hub_1": usb / "RTL/usb_app_hw_hub.m.vhdl",
        }
        with tempfile.TemporaryDirectory() as directory:
            script = (
                f"set fpgaDir {{{ROOT.parent}}}\nset outputDir {{{directory}}}\n"
                "set htgLpmIla true\nset files {}\n"
            )
            for path in sources.values():
                script += f"lappend files {{{path}}}\n"
            script += r"""
proc get_files {args} {
    return [lsearch -all -inline -glob $::files [lindex $args end]]
}
proc get_property {args} {return usb_library}
proc remove_files {file} {set ::files [lsearch -all -inline -not -exact $::files $file]}
proc add_files {args} {lappend ::files [lindex $args end]}
proc set_property {args} {}
"""
            script += f"source {{{ROOT / 'prepare_debug_sources.tcl'}}}\n"
            script += (
                "foreach file $files {\n"
                'if {[file dirname $file] ne $outputDir} {error "Original still selected"}\n'
                "set fh [open $file r]; set text [read $fh]; close $fh\n"
                'if {![catch {htg_lpm_instrument $text usb_pie_1}]} {error "Reinstrumented"}\n'
                "}\nputs PASS"
            )
            self.assertIn("PASS", tcl(script))
            for path in sources.values():
                generated = (Path(directory) / f"htg_lpm_{path.name}").read_text()
                restored = generated
                for block in ("DECL", "ASSIGN"):
                    restored, count = re.subn(
                        rf"\n-- HTG_LPM_{block}_BEGIN\n.*?-- HTG_LPM_{block}_END\n",
                        "", restored, flags=re.S,
                    )
                    self.assertEqual(count, 1)
                self.assertEqual(restored, path.read_text())
            pie = (Path(directory) / "htg_lpm_usb_pie.m.vhdl").read_text()
            states = re.search(
                r"type t_packet_handling_state is\s*\((.*?)\);", pie, re.S
            ).group(1).split(",")
            self.assertLessEqual(len(states), 64)
            self.assertEqual(states[36].strip(), "USB_PROT_EXT_TOKEN_WF_EOP")
            self.assertIn("rxactive = '0' and ((usbreg_lpm_hird_sw > lpm_hird_hw_r)", pie)

    def test_native_clock_ila_insertion_and_fail_closed_validation(self):
        harness = r"""
set htgLpmIla true
set htgCoreClockMHz 60
set cores {}; set depths {}; set connections {}; set allNets {}
foreach spec $htg_lpm_schema {
    lassign $spec domain instance label width expression
    for {set k 0} {$k < $width} {incr k} {
        lappend allNets [format {dut/%s/htg_lpm_%s[%d]} $instance $label $k]
    }
}
set missingClock false
set period 16.666667
proc get_debug_cores {args} {
    if {[lindex $args end] eq "-quiet"} {return $::cores}
    if {[lindex $args end] eq "dbg_hub"} {return dbg_hub}
    return [lindex $args end]
}
proc get_nets {args} {
    if {"-regexp" in $args} {
        return [lsearch -all -inline -regexp $::allNets [lindex $args end]]
    }
    return [lindex $args end]
}
proc get_pins {args} {
    if {$::missingClock} {return {}}
    set pattern [string range [lindex $args end] 8 end]
    return [string map {* dut} $pattern]
}
proc get_clocks {args} {return active_clock}
proc get_cells {args} {return clock_buffer}
proc get_property {key object} {
    if {$key eq "PERIOD"} {return $::period}
    if {$key eq "REF_NAME"} {return BUFG}
    error "Unexpected property $key"
}
proc create_debug_core {name kind} {
    lappend ::cores $name
    if {"dbg_hub" ni $::cores} {lappend ::cores dbg_hub}
}
proc get_debug_ports {args} {return [lindex $args end]}
proc create_debug_port {args} {}
proc set_property {key value object} {
    if {$key eq "C_DATA_DEPTH"} {dict set ::depths $object $value}
}
proc connect_debug_port {port nets} {dict set ::connections $port $nets}
"""
        script = f"source {{{ROOT / 'lpm_probes.tcl'}}}\n" + harness
        script += f"source {{{ROOT / 'add_dual_ila.tcl'}}}\n"
        script += r"""
if {[lsort $cores] ne {dbg_hub lpm_hub_ila lpm_pie_ila}} {error "Wrong cores"}
foreach name {lpm_pie_ila lpm_hub_ila} {
    if {[dict get $depths $name] != 4096} {error "Wrong depth"}
}
if {![string match */usb_pie_1/pie_clk [dict get $connections lpm_pie_ila/clk]] ||
    ![string match */usb_app_hw_hub_1/sys_clk [dict get $connections lpm_hub_ila/clk]] ||
    ![string match */htg940_clocks/inst/clkout1_buf/O [dict get $connections dbg_hub/clk]]} {
    error "Incorrect clock-domain connection"
}
set savedNets $allNets
foreach bad {probe clock period} {
    set cores {}; set allNets $savedNets; set missingClock false; set period 16.666667
    if {$bad eq "probe"} {set allNets [lrange $allNets 1 end]}
    if {$bad eq "clock"} {set missingClock true}
    if {$bad eq "period"} {set period 8.333333}
"""
        script += f"if {{![catch {{source {{{ROOT / 'add_dual_ila.tcl'}}}}}]}} {{error \"Accepted bad $bad\"}}\n"
        script += 'if {$cores ne {}} {error "Partial ILA insertion"}\n}\nputs PASS'
        self.assertIn("PASS", tcl(script))

    def test_runner_requires_isolated_unmodified_dual_lpm_profile(self):
        script = (
            "rename source original_source\n"
            "proc source {path} {\n"
            'if {[file tail $path] eq "fpga_configuration_htg940_hw.tcl"} {\n'
            "if {!$::htgDualMcu || !$::htgLpmIla || $::htgUsbPhyIla ||\n"
            '    $::requestedMode ne "REGISTER_CONTROLLED"} {error "Wrong LPM profile"}\n'
            "error LPM_PROFILE_PASS\n}\n"
            "uplevel 1 [list original_source $path]\n}\n"
            "proc exec {args} {return PIN_CHECK_PASS}\n"
            "set argv {DUAL_MCU LPM_ILA BUILD_NAME=build_full_lpm_profile_test}\n"
            f"catch {{source {{{ROOT / 'run_dual_ila.tcl'}}}}} message\n"
            'if {$message ne "LPM_PROFILE_PASS"} {error $message}\n'
            "foreach bad {USB_PHY_ILA BOOT_FLOW_ILA FORCE_ULPI_MODE MCU_USB_ONLY} {\n"
            "set argv [list DUAL_MCU LPM_ILA $bad BUILD_NAME=build_full_lpm_profile_test]\n"
            f"catch {{source {{{ROOT / 'run_dual_ila.tcl'}}}}} message\n"
            'if {![string match {LPM_ILA requires*} $message]} {error $message}\n'
            "}\nputs PASS"
        )
        self.assertIn("PASS", tcl(script))


if __name__ == "__main__":
    unittest.main()
