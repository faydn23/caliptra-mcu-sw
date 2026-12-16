# SPDX-License-Identifier: Apache-2.0
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).parent
USB = ROOT.parents[1] / "caliptra-ss/third_party/usb2/src/usb_hub_composite_device/RTL"


class EndpointProbeTest(unittest.TestCase):
    def tcl(self, script):
        return subprocess.run(
            ["tclsh", "/dev/stdin"], input=script, text=True,
            capture_output=True, check=True,
        ).stdout

    def test_build_local_instrumentation_preserves_functional_source(self):
        for owner, relative in (
            ("usb_pie_1", "RTL/usb_pie.m.vhdl"),
            ("usb_dma_1", "RTL/usb_dma.m.vhdl"),
            ("u_hub_compound", "STRUCTURE/ip_xxx_3511_hs_mem_compound_structure.a.vhdl"),
        ):
            with self.subTest(owner=owner):
                self.tcl(f"""
source {{{ROOT / 'ep_probes.tcl'}}}
set fh [open {{{USB / relative}}} r]
set original [read $fh]
close $fh
set generated [htg_ep_instrument $original {owner}]
if {{![catch {{htg_ep_instrument $generated {owner}}}]}} {{
    error "Duplicate instrumentation accepted"
}}
foreach spec $htg_ep_schema {{
    lassign $spec domain instance label width expression
    if {{$instance eq "{owner}" &&
        [string first "htg_ep_$label <= $expression;" $generated] < 0}} {{
        error "Missing observation assignment: $label"
    }}
}}
regsub {{\\n-- HTG_EP_DECL_BEGIN\\n.*?-- HTG_EP_DECL_END\\n}} $generated {{}} restored
regsub {{\\n-- HTG_EP_ASSIGN_BEGIN\\n.*?-- HTG_EP_ASSIGN_END\\n}} $restored {{}} restored
if {{$restored ne $original}} {{error "Functional source changed"}}
if {{![catch {{htg_ep_instrument [string map {{begin BEGIN}} $original] {owner}}}]}} {{
    error "Changed upstream body anchor accepted"
}}
""")

    def test_endpoint_profile_rejects_mixed_modes_before_project_creation(self):
        for arguments in (
            "EP_DEBUG_ILA",
            "EP_DEBUG_ILA DUAL_MCU LPM_ILA",
            "EP_DEBUG_ILA DUAL_MCU FORCE_ULPI_MODE",
            "EP_DEBUG_ILA DUAL_MCU USB_PHY_ILA",
            "EP_DEBUG_ILA DUAL_MCU MCU_USB_ONLY",
        ):
            with self.subTest(arguments=arguments):
                self.tcl(f"""
set argv {{{arguments}}}
if {{![catch {{source {{{ROOT / 'run_dual_ila.tcl'}}}}} message] ||
    ![string match "EP_DEBUG_ILA requires*" $message]}} {{
    error "Unexpected profile guard result: $message"
}}
""")

    def test_native_clock_insertion_and_missing_probe_fail_closed(self):
        self.tcl(f"""
source {{{ROOT / 'ep_probes.tcl'}}}
set htgEpDebugIla true
set htgCoreClockMHz 60
set nets {{}}
foreach spec $htg_ep_schema {{
    lassign $spec domain owner label width expression
    for {{set bit 0}} {{$bit < $width}} {{incr bit}} {{
        lappend nets [format {{dut/%s/htg_ep_%s[%d]}} $owner $label $bit]
    }}
}}
set cores {{}}
set properties {{}}
set connections {{}}
proc get_debug_cores {{args}} {{
    if {{[lindex $args end] eq "-quiet"}} {{return $::cores}}
    return [lindex $args end]
}}
proc get_nets {{args}} {{
    if {{"-regexp" in $args}} {{
        return [lsearch -all -inline -regexp $::nets [lindex $args end]]
    }}
    return [lindex $args end]
}}
proc get_pins {{args}} {{
    return [string map {{* dut}} [string range [lindex $args end] 8 end]]
}}
proc get_cells {{args}} {{return buffer}}
proc get_clocks {{args}} {{return active_clock}}
proc get_property {{key object}} {{
    if {{$key eq "PERIOD"}} {{return 16.666667}}
    if {{$key eq "REF_NAME"}} {{return BUFG}}
    error "Unexpected property: $key"
}}
proc create_debug_core {{name kind}} {{
    lappend ::cores $name
    if {{"dbg_hub" ni $::cores}} {{lappend ::cores dbg_hub}}
}}
proc get_debug_ports {{args}} {{return [lindex $args end]}}
proc create_debug_port {{args}} {{}}
proc set_property {{key value object}} {{
    dict set ::properties $object $key $value
}}
proc connect_debug_port {{port nets}} {{dict set ::connections $port $nets}}
source {{{ROOT / 'add_dual_ila.tcl'}}}
if {{[lsort $cores] ne {{dbg_hub ep_core_ila ep_pie_ila}}}} {{error "Wrong debug cores"}}
foreach {{name path}} {{ep_pie_ila usb_pie_1/pie_clk ep_core_ila usb_dma_1/hclk}} {{
    if {{[dict get $properties $name C_DATA_DEPTH] != 4096 ||
        ![dict get $properties $name C_EN_STRG_QUAL] ||
        ![string match */$path [dict get $connections $name/clk]]}} {{
        error "Incorrect native clock, storage qualification or depth: $name"
    }}
}}
set cores {{}}
set nets [lrange $nets 1 end]
if {{![catch {{source {{{ROOT / 'add_dual_ila.tcl'}}}}}] || $cores ne {{}}}} {{
    error "Missing probe did not fail before insertion"
}}
""")


if __name__ == "__main__":
    unittest.main()
