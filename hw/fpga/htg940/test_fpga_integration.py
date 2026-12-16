import importlib.util
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path


FPGA = Path(__file__).resolve().parents[1]
SS = FPGA.parent / "caliptra-ss"


class FpgaIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wrapper = (FPGA / "src/caliptra_wrapper_top.sv").read_text()
        cls.subsystem = (SS / "src/integration/rtl/caliptra_ss_top.sv").read_text()
        with tempfile.TemporaryDirectory() as directory:
            generated = Path(directory) / "caliptra_ss_top.sv"
            generated.write_text(cls.subsystem)
            subprocess.run(
                [
                    "patch", "--batch", "--forward", "--fuzz=0",
                    str(generated), str(FPGA / "src/caliptra_ss_top.patch"),
                ],
                check=True, capture_output=True, text=True,
            )
            cls.generated = generated.read_text()

    def dual_mcu_sources(self):
        spec = importlib.util.spec_from_file_location(
            "prepare_dual_mcu", FPGA / "htg940/prepare_dual_mcu.py"
        )
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        subsystem = generator.subsystem(
            self.generated, (SS / "src/mci/rtl/mci_top.sv").read_text()
        )
        wrapper = generator.wrapper(self.wrapper)
        package = generator.package((FPGA / "src/caliptra_package_top.v").read_text())
        return generator, subsystem, wrapper, package

    def test_dual_mcu_preserves_shared_usb_and_isolates_reset_and_lifecycle_outputs(self):
        generator, subsystem, wrapper, _ = self.dual_mcu_sources()
        secondary = subsystem.split("begin : soc_controller", 1)[1]
        mcu1 = generator.connections(generator.instance(secondary, "mcu1"))
        mci1 = generator.connections(generator.instance(secondary, "mci1"))
        self.assertEqual(mcu1["rst_l"], "cptra_ss_mcu_rst_b_o")
        self.assertEqual(mci1["mcu_cpu_halt_ack_i"], mcu1["o_cpu_halt_ack"])
        self.assertEqual(mci1["mcu_cpu_halt_status_i"], mcu1["o_cpu_halt_status"])
        self.assertEqual(mci1["cptra_core_rst_b_i"], mci1["cptra_rst_b"])
        for port in ("cptra_ss_rst_b_o", "mcu_clk_cg", "lc_init", "fc_opt_init"):
            self.assertRegex(secondary, rf"\blogic\s+{mci1[port]}\s*;")
        original_mci = generator.connections(generator.instance(self.generated, "mci_top_i"))
        for port in ("lc_done", "fc_opt_done", "from_lcc_to_otp_program_i", "from_otp_to_lcc_program_i"):
            self.assertEqual(mci1[port], original_mci[port])
            self.assertNotRegex(secondary, rf"\blogic\b[^;\n]*\b{mci1[port]}\s*;")
        self.assertRegex(secondary, r"ext_int\[`VEER_INTR_VEC_USB\]\s*=\s*cptra_ss_usb_dev1_irq_o;")
        self.assertNotIn("= usb_dev_irq;", secondary)
        usb = generator.instance(self.generated, "usb_core_i")
        self.assertEqual(generator.instance(subsystem, "usb_core_i"), usb)
        self.assertNotIn("caliptra_ss_top_0.rvtop_wrapper.", wrapper)
        self.assertNotIn("caliptra_ss_top_0.mci_top_i.", wrapper)

    def test_dual_mcu_connects_all_new_axi_ports_through_both_wrappers(self):
        generator, subsystem, wrapper, package = self.dual_mcu_sources()
        package_ports = generator.connections(
            re.sub(r"^`[^\n]*", "", generator.instance(package, "cptra_wrapper"), flags=re.M)
        )
        subsystem_ports = generator.instance(wrapper, "caliptra_ss_top_0")
        for old, new in generator.AXI_PORTS.items():
            old_names = set(re.findall(rf"\b{old}_\w+\b", self.wrapper))
            self.assertTrue(old_names)
            for name in old_names:
                new_name = name.replace(old, new, 1)
                self.assertEqual(package_ports[new_name], new_name)
                self.assertEqual(
                    len(re.findall(rf"\b{new_name}\b", wrapper)),
                    len(re.findall(rf"\b{name}\b", self.wrapper)),
                    f"Missing or duplicated AXI adapter signal {new_name}",
                )
        for old, new in generator.INTERFACES.items():
            suffixes = ("_w_sub", "_r_sub") if "mci_s_axi" in old or "rom_s_axi" in old else ("_w_mgr", "_r_mgr")
            for suffix in suffixes:
                self.assertRegex(subsystem_ports, rf"\.{new + suffix}\s*\({new}\.{suffix[1:]}\)")
                self.assertRegex(subsystem, rf"axi_if\.{suffix[1:]}\s+{new + suffix},")
        secondary = subsystem.split("begin : soc_controller", 1)[1]
        self.assertEqual(secondary.count("xpm_memory_spram #("), 5)
        self.assertIn("caliptra_ss_veer_sram_export mcu1_memories", secondary)
        self.assertIn(") mcu1_rom (", secondary)
        self.assertNotRegex(secondary, r"\bgenerate\b")

    def test_dual_mcu_rom_patcher_selects_distinct_mmi_and_rejects_single_mcu_mmi(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "base.bit").write_bytes(b"test-bitstream")
            (path / "mcu1.bin").write_bytes(b"\x13\x00\x00\x00")
            memory = """<MemoryArray InstPath="top/soc_controller/mcu1_rom" MemoryPrimitive="block">
<MemoryLayout CoreMemory_Width="64"><BRAM>
<DataWidth_PortA LSB="0" MSB="63"/><AddressRange_PortA Begin="0" End="16383"/>
</BRAM></MemoryLayout></MemoryArray>"""
            mmi = path / "base.mmi"
            mmi.write_text("<MemInfo>" + memory + "</MemInfo>")
            cmd = [
                "python3", str(FPGA / "htg940_update_roms.py"),
                "--bit", str(path / "base.bit"), "--mmi", str(mmi),
                "--mcu1-rom", str(path / "mcu1.bin"), "--out", str(path / "out.bit"),
                "--dry-run",
            ]
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            self.assertIn("mcu1: ", result.stdout)
            self.assertIn("top/soc_controller/mcu1_rom", result.stdout)
            self.assertFalse((path / "out.bit").exists())
            mmi.write_text("<MemInfo>" + memory.replace(
                "soc_controller/mcu1_rom", "soc_controller.mcu1_rom"
            ) + "</MemInfo>")
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            self.assertIn("top/soc_controller.mcu1_rom", result.stdout)
            mmi.write_text("<MemInfo>" + memory.replace(
                "mcu1_rom", "other_mcu1_rom"
            ) + "</MemInfo>")
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            mmi.write_text("<MemInfo>" + memory.replace("mcu1_rom", "mcu_rom") + "</MemInfo>")
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Expected exactly one MemoryArray for mcu1_rom", result.stderr)

    def test_dual_mci_instances_use_distinct_axi_interfaces(self):
        generator, subsystem, wrapper, _ = self.dual_mcu_sources()
        primary = generator.connections(generator.instance(subsystem, "mci0"))
        secondary = generator.connections(generator.instance(subsystem, "mci1"))
        wrapper_ports = generator.instance(wrapper, "caliptra_ss_top_0")
        for port, suffix in (("s_axi_w_if", "w_sub"), ("s_axi_r_if", "r_sub")):
            target = f"cptra_ss_mci1_s_axi_{suffix}"
            self.assertNotEqual(primary[port], secondary[port])
            self.assertEqual(secondary[port], target)
            self.assertIn(f".{target}(cptra_ss_mci1_s_axi.{suffix})", wrapper_ports)
        secondary_block = subsystem.split("begin : soc_controller", 1)[1]
        self.assertNotRegex(secondary_block, r"\bcptra_ss_mci_s_axi_if_[rw]_sub\b")

    def test_dual_mci_declares_every_output_locally_including_final_struct_port(self):
        generator, subsystem, _, _ = self.dual_mcu_sources()
        block = subsystem.split("begin : soc_controller", 1)[1]
        mci1 = generator.connections(generator.instance(block, "mci1"))
        header = (SS / "src/mci/rtl/mci_top.sv").read_text().split("\n    );", 1)[0]
        declarations = re.sub(r"//[^\n]*", "", header).splitlines()
        outputs = [
            line.strip().rstrip(",").split()[-1]
            for line in declarations if line.strip().startswith("output ")
        ]
        self.assertIn("security_state_o", outputs)
        self.assertEqual(mci1["security_state_o"], "mci_cptra_security_state")
        for port in outputs:
            with self.subTest(port=port):
                self.assertIsNotNone(re.search(
                    rf"^\s*[\w:]+(?:\s*\[[^\n]*?\])?\s+{mci1[port]}\s*;",
                    block, re.M,
                ), f"MCI1 output {port} escapes its private scope")

    def test_dual_mci_memories_do_not_reuse_parent_interface_names(self):
        generator, subsystem, _, _ = self.dual_mcu_sources()
        block = subsystem.split("begin : soc_controller", 1)[1]
        mci1 = generator.connections(generator.instance(block, "mci1"))
        ports = {
            "mci_mcu_sram_req_if": "mcu1_sram_req_if",
            "mci_mcu_rom_patch_sram_req_if": "mcu1_rom_patch_sram_req_if",
            "mcu_mbox0_sram_req_if": "mcu1_mbox0_sram_req_if",
            "mcu_mbox1_sram_req_if": "mcu1_mbox1_sram_req_if",
        }
        for port, interface in ports.items():
            with self.subTest(port=port):
                self.assertEqual(mci1[port], interface)
                self.assertRegex(block, rf"\)\s+{interface}\s*\(")
                self.assertIn(f".douta({interface}.resp.rdata)", block)
                self.assertLess(block.index(f") {interface} ("), block.index(") mci1 ("))
        for original in generator.MEMORY_INTERFACES:
            self.assertNotRegex(block, rf"\b{original}\b")

    def test_wrapper_subsystem_ports_exist(self):
        start = self.generated.index("module caliptra_ss_top")
        header = self.generated[start:self.generated.index("\n);", start)]
        start = self.wrapper.index(") caliptra_ss_top_0 (")
        instance = self.wrapper[start:self.wrapper.index("\n);", start)]
        connections = re.findall(r"\.(cptra\w+)\s*\(", instance)
        self.assertTrue(connections)
        for port in set(connections):
            with self.subTest(port=port):
                self.assertRegex(header, rf"\b{port}\b")

    def test_wrapper_subsystem_parameters_exist(self):
        start = self.generated.index("module caliptra_ss_top")
        header = self.generated[start:self.generated.index(") (", start)]
        start = self.wrapper.index("caliptra_ss_top #(")
        parameters = self.wrapper[start:self.wrapper.index(") caliptra_ss_top_0", start)]
        connections = re.findall(r"\.(\w+)\s*\(", parameters)
        self.assertTrue(connections)
        for parameter in connections:
            with self.subTest(parameter=parameter):
                self.assertRegex(header, rf"\b{parameter}\b")

    def test_removed_subsystem_spi_uart_connections_absent(self):
        for legacy in (
            "SPI_HOST_ENA", "UART_ENA", "htg940_unused_spi_host_axi",
            "htg940_unused_uart_axi", "cptra_ss_spi_host_s_axi_if",
            "cptra_ss_uart_s_axi_if", "cptra_ss_sd_i", "cptra_ss_uart_rx_i",
        ):
            with self.subTest(legacy=legacy):
                self.assertNotIn(legacy, self.wrapper)
        self.assertRegex(
            self.generated, r"ext_int\[`VEER_INTR_VEC_RSVD4\]\s*=\s*1'b0;",
        )
        self.assertRegex(
            self.generated, r"ext_int\[`VEER_INTR_VEC_RSVD5\]\s*=\s*1'b0;",
        )

    def test_full_profile_clock_and_board_timing_are_consistent(self):
        flow = (FPGA / "htg940_usb_min_ila/run_dual_ila.tcl").read_text()
        board = (FPGA / "board/htg940_board_top.sv").read_text()
        connection = (FPGA / "board/connect_htg940_board.tcl").read_text()
        debug = (FPGA / "htg940_usb_min_ila/add_dual_ila.tcl").read_text()
        config = (FPGA / "fpga_configuration_htg940_hw.tcl").read_text()
        self.assertIn("set htgCoreClockMHz 60", flow)
        self.assertIn("CORE_CLK_MHZ=$htgCoreClockMHz", flow)
        self.assertIn("CORE_CLK_HZ=60000000", flow)
        self.assertNotIn("htg940_40mhz_20260928", flow)
        self.assertIn("CONFIG.CLKOUT1_REQUESTED_OUT_FREQ $CORE_CLK_MHZ", config)
        self.assertIn("set htgI3cClockPin htg940_i3c_clocks/clk_out1", config)
        self.assertIn("set htgClockLockedPin htg940_clocks_locked/Res", config)
        self.assertIn("[get_bd_pins $htgClockLockedPin]", config)
        self.assertIn("board_clock_locked $htgClockLockedPin", connection)
        self.assertIn("HTG940_EXACT_CLOCK_PASS", config)
        self.assertIn("CORE_CLK_HZ=[expr {int($CORE_CLK_MHZ * 1000000)}]", connection)
        self.assertIn(".CLK_HZ(CORE_CLK_HZ)", board)
        self.assertIn("PHY_HOLD_CYCLES = CORE_CLK_HZ / 100", board)
        self.assertIn("$clog2(PHY_HOLD_CYCLES + 1)", board)
        self.assertIn("C_CLK_INPUT_FREQ_HZ [expr {$htgCoreClockMHz * 1000000}]", debug)

    def test_usb_policy_and_phy_tieoffs_preserved(self):
        for port, value in {
            "combo_enable_axi_user_filtering_i": "0",
            "dev1_enable_axi_user_filtering_i": "0",
        }.items():
            with self.subTest(port=port):
                self.assertIn(f".cptra_ss_usb_{port}(1'b{value})", self.wrapper)
        for port, value in {
            "sys_donotwakeup_n": "1",
            "sys_dev_wakeup_n": "1",
            "USB_EnableHub": "0",
            "USB_self_powered": "1",
        }.items():
            with self.subTest(port=port):
                self.assertRegex(self.generated, rf"\.{port}\s*\(1'b{value}\)")
        usb = (SS / "third_party/usb2/src/integration/rtl/"
               "ip_xxx_3511_hs_mem_compound_wrapper.sv").read_text()
        self.assertIn(".C_UTMI_SUPPORT(1'b0)", usb)
        self.assertIn(".C_ULPI_SUPPORT(1'b1)", usb)

    def test_ulpi_tristate_preserved(self):
        self.assertIn("ulpi_bit < 8", self.wrapper)
        for connection in (
            ".IO(USB_ULPI_DATA[ulpi_bit])",
            ".I(usb_ulpi_txdata[ulpi_bit])",
            ".O(usb_ulpi_rxdata[ulpi_bit])",
            ".T(~usb_ulpi_txenable)",
            ".cptra_ss_usb_ulpi_txenable_o(usb_ulpi_txenable)",
        ):
            self.assertIn(connection, self.wrapper)

    def test_subsystem_usb_connections_match_updated_wrapper(self):
        usb = (SS / "third_party/usb2/src/integration/rtl/"
               "ip_xxx_3511_hs_mem_compound_wrapper.sv").read_text()
        header = usb[:usb.index("\n);")]
        start = self.generated.index(") usb_core_i (")
        instance = self.generated[start:self.generated.index("\n    );", start)]
        for port in re.findall(r"\.(\w+)\s*\(", instance):
            with self.subTest(port=port):
                self.assertRegex(header, rf"\b{port}\b")
        for port in ("vbuscomp_on", "chrgvbus", "dischrgvbus", "avalid", "sessend"):
            self.assertNotRegex(self.wrapper, rf"\.cptra_ss_usb_{port}_[io]\s*\(")

    def test_usb_scan_ports_preserve_ulpi_only_clock_selection(self):
        generator, subsystem, _, _ = self.dual_mcu_sources()
        self.assertRegex(self.wrapper, r"\.cptra_ss_usb_scan_pie_clk_sel_i\s*\(1'b1\)")
        self.assertNotIn(".cptra_ss_usb_async_disable_i", self.wrapper)
        for source in (self.generated, subsystem):
            ports = generator.connections(generator.instance(source, "usb_core_i"))
            self.assertEqual(ports["scan_mode"], "cptra_ss_cptra_core_scan_mode_i")
            self.assertEqual(ports["scan_pie_clk_sel"], "1'b1")
            self.assertNotIn("testmode", ports)
            self.assertNotIn("async_disable", ports)

    def test_hub_descriptor_capacity_matches_usb_release(self):
        usb = (SS / "third_party/usb2/src/integration/rtl/"
               "ip_xxx_3511_hs_mem_compound_wrapper.sv").read_text()
        capacity = int(re.search(r"\.USB_C_HUB_FIFO_SIZE\((\d+)\)", self.wrapper)[1])
        minimum = int(re.search(r"HUB_FIFO_SIZE_MIN = (\d+)", usb)[1])
        default = int(re.search(r"C_HUB_FIFO_SIZE = (\d+)", usb)[1])
        self.assertGreaterEqual(capacity, minimum)
        self.assertEqual(capacity, default)
        ss_default = int(re.search(r"USB_C_HUB_FIFO_SIZE = (\d+)", self.generated)[1])
        self.assertEqual(ss_default, capacity)

    def test_usb_header_matches_hub_register_map(self):
        header = (SS / "src/integration/rtl/soc_address_map/soc_address_map.h").read_text()
        hub = (SS / "third_party/usb2/systemrdl/usb_hub.rdl").read_text()
        combo = (SS / "third_party/usb2/systemrdl/usb_combo.rdl").read_text()
        control = int(re.search(r"}\s*CONTROL\s*@\s*(0x[0-9a-fA-F]+)", hub)[1], 16)
        hub_base = int(re.search(r"\)\s*hub\s*@\s*(0x[0-9a-fA-F]+)", combo)[1], 16)
        offset = int(re.search(r"#define HUB_CONTROL\s+\((0x[0-9a-fA-F]+)\)", header)[1], 16)
        address = int(re.search(
            r"#define SOC_USB_COMBO_HUB_CONTROL\s+\((0x[0-9a-fA-F]+)\)", header,
        )[1], 16)
        self.assertEqual(offset, control)
        self.assertEqual(address, 0x20000000 + hub_base + control)
        self.assertNotRegex(header, r"#define DEV0_CSR_ULPIDEBUG\s")

    def test_core_and_nested_dependencies_match_selected_pins(self):
        pins = {
            entry["path"]: entry
            for entry in json.loads(
                (FPGA / "htg940/submodule_pins.json").read_text()
            )
        }
        for parent, child in (
            (SS, "third_party/caliptra-rtl"),
            (SS / "third_party/caliptra-rtl", "submodules/adams-bridge"),
        ):
            with self.subTest(child=child):
                tree = subprocess.run(
                    ["git", "-C", str(parent), "ls-tree", "HEAD", child],
                    check=True, capture_output=True, text=True,
                ).stdout
                head = subprocess.run(
                    ["git", "-C", str(parent / child), "rev-parse", "HEAD"],
                    check=True, capture_output=True, text=True,
                ).stdout.strip()
                pin = pins[str((parent / child).relative_to(FPGA.parents[1]))]
                self.assertEqual(pin["commit"], head)
                if tree.split()[2] != head:
                    self.assertIn("explicit override", pin.get("selection", ""))

    @staticmethod
    def generate_usb_debug_sources(directory, force=False, software=False, passthrough=False, usb_phy=False):
        script = (
            f"set fpgaDir {{{FPGA}}}\nset outputDir {{{directory}}}\n"
            f"set htgForceUlpiMode {int(force)}\n"
            f"set htgSoftwareUlpiStartup {int(software)}\n"
            f"set htgPhyModePassthrough {int(passthrough)}\n"
            f"set htgUsbPhyIla {int(usb_phy)}\n"
        ) + r"""
set ssrtlDir [file join $fpgaDir .. caliptra-ss]
set caliptrartlDir [file join $ssrtlDir third_party caliptra-rtl]
set files {}
proc add_files {args} {
    global files
    foreach arg $args {
        if {[string match -* $arg]} {continue}
        if {![file isfile $arg]} {error "Missing source: $arg"}
        lappend files $arg
    }
}
proc get_files {args} {
    global files
    set result {}
    foreach f $files {
        if {[string match [lindex $args end] $f]} {lappend result $f}
    }
    return $result
}
proc set_property {args} {}
proc get_property {args} {return rtl}
proc current_fileset {} {return sources_1}
proc remove_files {args} {}
if {[catch {
    source [file join $fpgaDir htg940_usb_compound_sources.tcl]
    set wrapperGenerated [file join $outputDir wrapper.sv]
    file copy [file join $fpgaDir src caliptra_wrapper_top.sv] $wrapperGenerated
    source [file join $fpgaDir htg940_usb_min_ila prepare_debug_sources.tcl]
} message]} {puts stderr $message; exit 1}
"""
        result = subprocess.run(
            ["tclsh"], input=script, capture_output=True, text=True,
        )
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)

    def test_usb_debug_sources_generate_with_current_release(self):
        with tempfile.TemporaryDirectory() as directory:
            self.generate_usb_debug_sources(directory)
            pie = (Path(directory) / "htg_debug_usb_pie.m.vhdl").read_text()
            self.assertNotIn("usb_pie_fpga", pie)
            self.assertIn("t_ulpi_oper_state'pos(ulpi_oper_state_r)", pie)
            self.assertRegex(pie, r"(?i)use\s+ieee\.numeric_std\.all")
            states = re.search(
                r"(?is)type\s+t_ulpi_oper_state\s+is\s*\((.*?)\);", pie,
            )[1]
            self.assertLessEqual(len(states.split(",")), 32)

    def test_single_usb_phy_debug_generates_both_domains_without_changing_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            self.generate_usb_debug_sources(directory, usb_phy=True)
            path = Path(directory)
            pie = (path / "htg_usb_phy_usb_pie.m.vhdl").read_text()
            compound = (path / "htg_usb_phy_ip_xxx_3511_hs_mem_compound_structure.a.vhdl").read_text()
            aliases = re.findall(r"signal (htg_usb_\w+)\s*:", pie + compound)
            self.assertEqual(len(aliases), 29)
            self.assertEqual(len(set(aliases)), 29)
            self.assertIn("htg_usb_utmi_rxdata_selected <= rxdata;", pie)
            self.assertIn("htg_usb_ulpi_dir <= ulpi_dir;", compound)
            self.assertIn("htg_usb_ulpi_nxt <= ulpi_nxt;", compound)
            self.assertRegex(compound, r"hub_phy_mode\s*=>\s*usbreg_phy_mode")
            self.assertNotRegex(compound, r"usbreg_phy_mode\s*<=\s*'1';")
            self.assertRegex(
                compound,
                r"pie_clk_sel\s*<=\s*scan_pie_clk_sel when scan_mode = '1' "
                r"else usbreg_phy_mode;",
            )
            self.assertRegex(
                compound,
                r"u_pie_clk_mux\s*:\s*caliptra_prim_clock_mux2\s+port map\s*\("
                r"\s*clk0_i\s*=>\s*utmi_clk_int,\s*clk1_i\s*=>\s*ulpi_clk,"
                r"\s*sel_i\s*=>\s*pie_clk_sel,\s*clk_o\s*=>\s*pie_clk\s*\);",
            )
            self.assertNotIn("htg_boot_", pie + compound)
            self.assertEqual((path / "htg_phy_mode.txt").read_text().strip(), "REGISTER_CONTROLLED")

    def test_normal_profile_preserves_pr126_wakeup_and_mode_synchronizer(self):
        rtl = SS / "third_party/usb2/src/usb_hub_composite_device/RTL"
        with tempfile.TemporaryDirectory() as directory:
            self.generate_usb_debug_sources(directory)
            synchronizer = (Path(directory) / "htg_debug_usb_synchronizer.m.vhdl").read_text()
            for assignment in (
                r"sync_phy_mode_s\s*<=\s*usbreg_phy_mode;",
                r"sync_phy_mode_ss\s*<=\s*sync_phy_mode_s;",
                r"\bphy_mode\s*<=\s*sync_phy_mode_ss;",
            ):
                self.assertRegex(synchronizer, assignment)
            self.assertNotRegex(synchronizer, r"\bphy_mode\s*<=\s*usbreg_phy_mode;")
            source = (rtl / "STRUCTURE/ip_xxx_3511_hs_mem_compound_structure.a.vhdl").read_text()
            generated = (Path(directory) /
                         "htg_debug_ip_xxx_3511_hs_mem_compound_structure.a.vhdl").read_text()
            without_debug = re.sub(
                r"(?m)^attribute (?:mark_debug|keep)[^\n]*\n", "", generated,
            )
            self.assertEqual(without_debug.split(), source.split())
            self.assertRegex(generated, r"ulpi_pwrctrl_wakeup\s*<=\s*set_clock_on_ulpi;")
            self.assertEqual((Path(directory) / "htg_phy_mode.txt").read_text().strip(),
                             "REGISTER_CONTROLLED")

    def test_force_ulpi_changes_only_build_local_shared_mode(self):
        rtl = SS / "third_party/usb2/src/usb_hub_composite_device/RTL"
        original = (rtl / "STRUCTURE/ip_xxx_3511_hs_mem_compound_structure.a.vhdl").read_bytes()
        with tempfile.TemporaryDirectory() as normal, tempfile.TemporaryDirectory() as forced:
            self.generate_usb_debug_sources(normal)
            self.generate_usb_debug_sources(forced, force=True)
            name = "htg_debug_ip_xxx_3511_hs_mem_compound_structure.a.vhdl"
            baseline = (Path(normal) / name).read_text()
            candidate = (Path(forced) / name).read_text()
            self.assertRegex(baseline, r"hub_phy_mode\s*=>\s*usbreg_phy_mode")
            self.assertNotIn("usbreg_phy_mode <= '1';", baseline)
            self.assertRegex(candidate, r"hub_phy_mode\s*=>\s*open")
            self.assertEqual(candidate.count("usbreg_phy_mode <= '1';"), 1)
            restored = re.sub(
                r"hub_phy_mode\s*=>\s*open",
                "hub_phy_mode         => usbreg_phy_mode", candidate,
            ).replace(
                "-- HTG940 diagnostic: select ULPI even while subsystem reset is asserted.\n"
                "usbreg_phy_mode <= '1';\n\n", "",
            )
            self.assertEqual(restored, baseline)
            for name in (
                "htg_debug_usb_pie.m.vhdl",
                "htg_debug_usb_synchronizer.m.vhdl",
                "htg_debug_usb_reg_if.m.vhdl",
                "wrapper.sv",
            ):
                self.assertEqual((Path(normal) / name).read_bytes(),
                                 (Path(forced) / name).read_bytes())
            synchronizer = (Path(forced) / "htg_debug_usb_synchronizer.m.vhdl").read_text()
            self.assertRegex(synchronizer, r"sync_phy_mode_s\s*<=\s*usbreg_phy_mode;")
            self.assertRegex(synchronizer, r"sync_phy_mode_ss\s*<=\s*sync_phy_mode_s;")
            self.assertRegex(synchronizer, r"\bphy_mode\s*<=\s*sync_phy_mode_ss;")
            self.assertEqual((Path(normal) / "htg_phy_mode.txt").read_text().strip(),
                             "REGISTER_CONTROLLED")
            self.assertEqual((Path(forced) / "htg_phy_mode.txt").read_text().strip(),
                             "FORCED_ULPI")
        self.assertEqual(
            (rtl / "STRUCTURE/ip_xxx_3511_hs_mem_compound_structure.a.vhdl").read_bytes(),
            original,
        )

    def test_software_ulpi_startup_preserves_mode_and_register_reset(self):
        rtl = SS / "third_party/usb2/src/usb_hub_composite_device/RTL"
        source = rtl / "STRUCTURE/ip_xxx_3511_hs_mem_compound_structure.a.vhdl"
        original = source.read_bytes()
        with tempfile.TemporaryDirectory() as normal, tempfile.TemporaryDirectory() as software:
            self.generate_usb_debug_sources(normal)
            self.generate_usb_debug_sources(software, software=True)
            name = "htg_debug_ip_xxx_3511_hs_mem_compound_structure.a.vhdl"
            baseline = (Path(normal) / name).read_text()
            candidate = (Path(software) / name).read_text()
            self.assertRegex(candidate, r"hub_phy_mode\s*=>\s*usbreg_phy_mode")
            self.assertNotIn("usbreg_phy_mode <= '1';", candidate)
            self.assertIn("assert C_ULPI_SUPPORT and not C_UTMI_SUPPORT", candidate)
            self.assertEqual(candidate.count("pie_clk <="), 1)
            self.assertIn("pie_clk <= ulpi_clk;", candidate)
            self.assertNotIn("utmi_clk when phy_mode", candidate)
            self.assertIn(
                "htg_pie_reset_n <= hresetn and (usbreg_phy_mode or testmode);",
                candidate,
            )
            self.assertIn(
                "proc_pie_reset_gen : process(htg_pie_reset_n,pie_clk)\n"
                "  begin\n    if htg_pie_reset_n = '0' then",
                candidate,
            )
            self.assertIn(
                "elsif pie_clk'event and pie_clk = '1' then\n"
                "      sync_s_reset_n  <= sync_s_reset_n or not(sync_s_reset_n);\n"
                "      sync_ss_reset_n <= sync_s_reset_n;",
                candidate,
            )
            self.assertEqual(candidate.count("=> htg_pie_reset_n"), 0)
            for name in (
                "htg_debug_usb_pie.m.vhdl",
                "htg_debug_usb_synchronizer.m.vhdl",
                "htg_debug_usb_reg_if.m.vhdl",
                "wrapper.sv",
            ):
                self.assertEqual((Path(normal) / name).read_bytes(),
                                 (Path(software) / name).read_bytes())
            self.assertEqual(
                (Path(software) / "htg_phy_mode.txt").read_text().strip(),
                "SOFTWARE_ULPI_STARTUP",
            )
            for component in ("usb_ahb_slave", "usb_synchronizer", "usb_ep0_hub_descr"):
                instances = list(re.finditer(rf"\b\w+\s*:\s*{component}\b", baseline))
                self.assertTrue(instances, component)
                for match in instances:
                    start = match.start()
                    instance = baseline[start:baseline.index(");", start) + 2]
                    self.assertIn(instance, candidate)
        self.assertEqual(source.read_bytes(), original)

    def test_software_ulpi_and_forced_generator_are_mutually_exclusive(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(RuntimeError, "mutually exclusive"):
                self.generate_usb_debug_sources(directory, force=True, software=True)

    def test_phy_mode_passthrough_changes_only_mode_output_connection(self):
        rtl = SS / "third_party/usb2/src/usb_hub_composite_device/RTL"
        source = rtl / "RTL/usb_synchronizer.m.vhdl"
        original = source.read_bytes()
        with tempfile.TemporaryDirectory() as normal, tempfile.TemporaryDirectory() as direct:
            self.generate_usb_debug_sources(normal)
            self.generate_usb_debug_sources(direct, passthrough=True)
            name = "htg_debug_usb_synchronizer.m.vhdl"
            baseline = (Path(normal) / name).read_text()
            candidate = (Path(direct) / name).read_text()
            self.assertEqual(candidate, re.sub(
                r"\bphy_mode(\s*<=\s*)sync_phy_mode_ss;",
                r"phy_mode\1usbreg_phy_mode;", baseline,
            ))
            self.assertRegex(candidate, r"\bphy_mode\s*<=\s*usbreg_phy_mode;")
            for name in (
                "htg_debug_usb_pie.m.vhdl", "htg_debug_usb_reg_if.m.vhdl",
                "htg_debug_ip_xxx_3511_hs_mem_compound_structure.a.vhdl", "wrapper.sv",
            ):
                self.assertEqual((Path(normal) / name).read_bytes(),
                                 (Path(direct) / name).read_bytes())
            self.assertEqual((Path(direct) / "htg_phy_mode.txt").read_text().strip(),
                             "PHY_MODE_PASSTHROUGH")
        self.assertEqual(source.read_bytes(), original)
        for mode in ("force", "software"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                with self.assertRaisesRegex(RuntimeError, "mutually exclusive"):
                    self.generate_usb_debug_sources(directory, passthrough=True, **{mode: True})

    def test_force_ulpi_runner_guards_and_argument_forwarding(self):
        runner = (FPGA / "htg940_usb_min_ila/run_dual_ila.tcl").read_text()
        cases = (
            ("DUAL_MCU", None, "requires a separate full BUILD_NAME"),
            ("BUILD_NAME=build_mcu_usb_only_test MCU_USB_ONLY DUAL_MCU",
             None, "requires a separate full BUILD_NAME"),
            ("BUILD_NAME=build_full_test DUAL_MCU RESUME",
             "", "MCU count mismatch"),
            ("FORCE_ULPI_MODE", None, "requires a separate BUILD_NAME"),
            ("BUILD_NAME=build_full_test VERSION=invalid", None, "VERSION must be"),
            ("BUILD_NAME=build_full_test FORCE_ULPI_MODE VERSION=52a124ef",
             None, "FRESH 1 VERSION=52a124ef"),
            ("BUILD_NAME=build_full_test", None, "FRESH 0"),
            ("BUILD_NAME=build_full_test RESUME FORCE_ULPI_MODE",
             "FORCED_ULPI", "VALID_RESUME"),
            ("BUILD_NAME=build_full_test RESUME FORCE_ULPI_MODE",
             "", "PHY mode mismatch"),
            ("BUILD_NAME=build_full_test RESUME",
             "FORCED_ULPI", "PHY mode mismatch"),
            ("BUILD_NAME=build_full_test RESUME", "", "VALID_RESUME"),
            ("SOFTWARE_ULPI_STARTUP", None, "requires a separate BUILD_NAME"),
            ("BUILD_NAME=build_full_test FORCE_ULPI_MODE SOFTWARE_ULPI_STARTUP",
             None, "mutually exclusive"),
            ("BUILD_NAME=build_full_test SOFTWARE_ULPI_STARTUP VERSION=52a124ef",
             None, "FRESH 0 VERSION=52a124ef SOFTWARE=1"),
            ("BUILD_NAME=build_full_test SOFTWARE_ULPI_STARTUP RESUME",
             "SOFTWARE_ULPI_STARTUP", "VALID_RESUME"),
            ("BUILD_NAME=build_full_test SOFTWARE_ULPI_STARTUP RESUME",
             "FORCED_ULPI", "PHY mode mismatch"),
            ("BUILD_NAME=build_full_test SOFTWARE_ULPI_STARTUP RESUME",
             "", "PHY mode mismatch"),
            ("BUILD_NAME=build_full_test RESUME",
             "SOFTWARE_ULPI_STARTUP", "PHY mode mismatch"),
            ("BUILD_NAME=build_mcu_usb_only_test MCU_USB_ONLY SOFTWARE_ULPI_STARTUP",
             None, "requires a separate BUILD_NAME"),
            ("PHY_MODE_PASSTHROUGH", None, "requires a separate single-MCU BUILD_NAME"),
            ("BUILD_NAME=build_full_test DUAL_MCU PHY_MODE_PASSTHROUGH",
             None, "requires a separate single-MCU BUILD_NAME"),
            ("BUILD_NAME=build_full_test FORCE_ULPI_MODE PHY_MODE_PASSTHROUGH",
             None, "mutually exclusive"),
            ("BUILD_NAME=build_full_test SOFTWARE_ULPI_STARTUP PHY_MODE_PASSTHROUGH",
             None, "mutually exclusive"),
            ("BUILD_NAME=build_full_test PHY_MODE_PASSTHROUGH",
             None, "SOFTWARE=0 PASSTHROUGH=1"),
            ("BUILD_NAME=build_full_test PHY_MODE_PASSTHROUGH RESUME",
             "PHY_MODE_PASSTHROUGH", "VALID_RESUME"),
            ("BUILD_NAME=build_full_test PHY_MODE_PASSTHROUGH RESUME",
             "FORCED_ULPI", "PHY mode mismatch"),
            ("BUILD_NAME=build_full_test PHY_MODE_PASSTHROUGH RESUME",
             "", "PHY mode mismatch"),
        )
        for args, saved_mode, expected in cases:
            with self.subTest(args=args, saved_mode=saved_mode), \
                    tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                diagnostic = root / "htg940_usb_min_ila"
                diagnostic.mkdir()
                script_path = diagnostic / "run_dual_ila.tcl"
                script_path.write_text(runner)
                if saved_mode is not None:
                    build = diagnostic / "build_full_test"
                    build.mkdir()
                    (build / "caliptra_htg940_project.xpr").touch()
                    if saved_mode:
                        (build / "htg_phy_mode.txt").write_text(saved_mode)
                script = f"set argv {{{args}}}\n" + r"""
proc open_project {args} {}
proc get_filesets {args} {return sources_1}
proc get_runs {args} {return synth_1}
proc get_property {name args} {
    switch $name {
        generic {return CORE_CLK_HZ=60000000}
        PROGRESS {return 100%}
        NEEDS_REFRESH {return 0}
        default {error "Unexpected property: $name"}
    }
}
rename source real_source
proc source {path} {
    global argv htgForceUlpiMode htgSoftwareUlpiStartup htgPhyModePassthrough
    if {[file tail $path] eq "fpga_configuration_htg940_hw.tcl"} {
        error "FRESH $htgForceUlpiMode [lsearch -inline -glob $argv VERSION=*] SOFTWARE=$htgSoftwareUlpiStartup PASSTHROUGH=$htgPhyModePassthrough"
    }
    if {[file tail $path] eq "isolate_dual_ila_constraints.tcl"} {
        error VALID_RESUME
    }
    error "Unexpected source: $path"
}
""" + f"\nif {{[catch {{real_source {{{script_path}}}}} message]}} {{puts $message}}\n"
                result = subprocess.run(
                    ["tclsh"], input=script, capture_output=True, text=True, check=True,
                )
                self.assertIn(expected, result.stdout, result.stdout + result.stderr)

    def test_packaged_mcu_clock_gate_resolves_to_fpga_module(self):
        script = """
set outputDir unused
set PART unused
set BOARD HTG940
set VERILOG_OPTIONS {}
proc create_project {args} {}
proc current_fileset {} {return sources_1}
proc set_property {property value object} {
    puts [join $value "\\n"]
    error STOP_AFTER_DEFINES
}
""" + f"\ncatch {{source {{{FPGA / 'create_caliptra_package.tcl'}}}}} message\n" + """
if {$message ne "STOP_AFTER_DEFINES"} {error $message}
"""
        result = subprocess.run(
            ["tclsh"], input=script, capture_output=True, text=True, check=True,
        )
        defines = set(result.stdout.splitlines())
        self.assertIn("RV_FPGA_OPTIMIZE", defines)
        mcu_library = (
            SS / "src/riscv_core/veer_el2/rtl/design/lib/css_mcu0_beh_lib.sv"
        ).read_text()
        fpga_modes = set(re.findall(
            r"(?m)^`ifdef\s+(\w*RV_FPGA_OPTIMIZE)\b", mcu_library,
        ))
        self.assertTrue(fpga_modes, "MCU FPGA implementation selectors not found")
        self.assertTrue(
            fpga_modes <= defines,
            f"Missing MCU FPGA implementation selectors: {fpga_modes - defines}",
        )
        gate = re.search(r"^css_mcu0_USER_EC_RV_ICG=(\w+)$", result.stdout, re.M)
        self.assertIsNotNone(gate)
        rtl = "\n".join(path.read_text() for path in (FPGA / "src").glob("*.sv"))
        modules = re.findall(rf"\bmodule\s+{gate[1]}\s*\((.*?)\);", rtl, re.S)
        self.assertEqual(len(modules), 1, f"Unresolved FPGA clock gate: {gate[1]}")
        ports = set(re.findall(r"\b(?:CK|SE|EN|Q)\b", modules[0]))
        self.assertEqual(ports, {"CK", "SE", "EN", "Q"})

    def test_rom_patch_sram_connected_with_ecc(self):
        self.assertIn(".MCU_ROM_PATCH_SRAM_SIZE_KB(4)", self.wrapper)
        self.assertIn(".ADDR_WIDTH(10)", self.wrapper)
        start = self.wrapper.index("// Upstream MCI exposes")
        ram = self.wrapper[start:self.wrapper.index("mci_mcu_sram_if cptra_ss_mcu_mbox0", start)]
        for parameter in (
            ".ADDR_WIDTH_A(10)", ".MEMORY_SIZE(1024*39)",
            ".READ_DATA_WIDTH_A(39)", ".WRITE_DATA_WIDTH_A(39)",
            ".READ_LATENCY_A(1)",
        ):
            self.assertIn(parameter, ram)
        for port, signal in {
            "douta": "resp.rdata", "addra": "req.addr", "dina": "req.wdata",
            "ena": "req.cs", "wea": "req.we",
        }.items():
            self.assertIn(f".{port}(cptra_ss_mcu_rom_patch_sram_req_if.{signal})", ram)
        self.assertIn(
            ".cptra_ss_mcu_rom_patch_sram_req_if(cptra_ss_mcu_rom_patch_sram_req_if)",
            self.wrapper,
        )

    def test_i3c_cdc_and_upstream_allowlist_preserved(self):
        self.assertIn(".clk_i                          (cptra_i3c_clk_i)", self.generated)
        self.assertIn(".rst_ni                         (i3c_rst_sync)", self.generated)
        for index, strap in enumerate(("caliptra_dma", "mcu_lsu") * 2):
            self.assertIn(
                f"assign priv_ids[{index}] = cptra_ss_strap_{strap}_axi_user_i_synch;",
                self.generated,
            )
        self.assertIn("(disable_id_filtering_i_synch)", self.generated)
        self.assertIn("(i3c_irq_o_presync)", self.generated)
        self.assertIn("import css_mcu0_el2_pkg::*;", self.generated)
        self.assertNotIn('`include "css_mcu0_el2_pdef.vh"', self.generated)
        self.assertNotIn('`include "i3c_defines.svh"', self.wrapper)

    def test_fuse_access_bounds_match_upstream_table(self):
        package = (SS / "src/fuse_ctrl/rtl/otp_ctrl_pkg.sv").read_text()
        control = (SS / "src/fuse_ctrl/rtl/fuse_ctrl_filter.sv").read_text()
        bounds = re.findall(
            r"lower_addr:\s*(32'h[0-9A-Fa-f]+),\s*upper_addr:\s*(32'h[0-9A-Fa-f]+)",
            package,
        )
        self.assertEqual(len(bounds), 3)
        for index, (lower, upper) in enumerate(bounds):
            with self.subTest(index=index):
                self.assertRegex(
                    control,
                    rf"wr_allowed_vec\[{index}\]\s*=\s*"
                    rf"\(fuse_addr >= {lower}\) &&\s*"
                    rf"\(fuse_addr <= {upper}\)",
                )

    def test_ss_recursive_submodules_follow_parent_gitlinks_except_explicit_overrides(self):
        result = subprocess.run(
            ["git", "-C", str(SS), "submodule", "status", "--recursive"],
            check=True, capture_output=True, text=True,
        )
        lines = result.stdout.splitlines()
        self.assertTrue(lines)
        pins = {
            entry["path"]: entry
            for entry in json.loads(
                (FPGA / "htg940/submodule_pins.json").read_text()
            )
        }
        for line in lines:
            with self.subTest(submodule=line):
                commit, path = line[1:].split()[:2]
                pin = pins[f"hw/caliptra-ss/{path}"]
                tree = subprocess.run(
                    ["git", "-C", str((SS / path).parent), "ls-tree", "HEAD",
                     (SS / path).name],
                    check=True, capture_output=True, text=True,
                ).stdout
                overridden = tree.split()[2] != commit
                self.assertEqual(line[0], "+" if overridden else " ")
                if overridden:
                    self.assertIn("explicit override", pin.get("selection", ""))
                self.assertEqual(pin["commit"], commit)

    def test_upstream_iccm_hash_retains_lock_gate(self):
        source = (SS / "third_party/caliptra-rtl/src/soc_ifc/rtl/"
                  "sha512_acc_iccm_hash.sv").read_text()
        self.assertRegex(
            source,
            r"iccm_hash_trigger\s*=\s*\(iccm_hash_dv_i \| iccm_lock_i\)"
            r" & ~soc_has_lock & ~lock_value;",
        )
        self.assertIn("(iccm_armed | iccm_hash_trigger) & ~iccm_mode_done", source)
        self.assertIn("else if (iccm_hash_trigger & ~iccm_mode_done)", source)

    def test_spare_i3c_uses_explicit_upstream_configuration(self):
        start = self.wrapper.index("i3c_wrapper #(")
        instance = self.wrapper[start:self.wrapper.index("\n    );", start)]
        for connection in (
            ".UseAxi(1'b1)", ".EnableIdFiltering(1'b1)", ".NumPrivIds(4)",
            ".disable_id_filtering_i(1'b1)", ".priv_ids_i('{default: '0})",
            ".hsel_i(1'b0)", ".hready_i(1'b1)", ".htrans_i(2'b00)",
        ):
            self.assertIn(connection, instance)
        self.assertNotIn("`ifdef AXI_ID_FILTERING", self.wrapper)

    def test_patches_reconstruct_prepared_files(self):
        pins = json.loads((FPGA / "htg940/submodule_pins.json").read_text())
        for pin in pins:
            if "patch" not in pin:
                continue
            repository = FPGA.parents[1] / pin["path"]
            patch = FPGA / "htg940/submodule_patches" / pin["patch"]
            names = re.findall(r"^diff --git a/(\S+) b/\S+$", patch.read_text(), re.MULTILINE)
            self.assertTrue(names)
            with self.subTest(repository=pin["path"]), tempfile.TemporaryDirectory() as directory:
                for name in names:
                    base = subprocess.run(
                        ["git", "-C", str(repository), "show", f"{pin['commit']}:{name}"],
                        check=True, capture_output=True,
                    ).stdout
                    path = Path(directory) / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(base)
                subprocess.run(
                    ["git", "-C", directory, "apply", str(patch)],
                    check=True, capture_output=True,
                )
                for name in names:
                    self.assertEqual(
                        (Path(directory) / name).read_bytes(),
                        (repository / name).read_bytes(),
                    )


if __name__ == "__main__":
    unittest.main()
