import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import prepare_ci
import prepare_dual_mcu
from prepare_board_constraints import board_constraints


FPGA = Path(__file__).resolve().parents[1]
SS = FPGA.parent / "caliptra-ss"


class CiBuildTest(unittest.TestCase):
    def test_recursive_pin_parser_preserves_first_status_prefix(self):
        status = (
            " " + "a" * 40 + " third_party/usb2 (heads/main)\n"
            " " + "b" * 40 + " third_party/usb2/submodules/caliptra-rtl\n"
        )
        with patch.object(prepare_ci, "submodule_status", return_value=status):
            pins = prepare_ci.submodules()
        self.assertEqual(pins[0]["commit"], "a" * 40)
        self.assertEqual(pins[1]["path"],
                         "hw/caliptra-ss/third_party/usb2/submodules/caliptra-rtl")
        for prefix in ("-", "+", "U"):
            with self.subTest(prefix=prefix):
                with patch.object(prepare_ci, "submodule_status",
                                  return_value=prefix + status[1:]):
                    with self.assertRaises(RuntimeError):
                        prepare_ci.submodules()

    def test_resolver_preserves_existing_snapshot_without_touching_git(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "sources.json"
            manifest.write_text("[]")
            with patch.object(prepare_ci, "run") as run:
                with self.assertRaises(FileExistsError):
                    prepare_ci.resolve(manifest, "main")
                run.assert_not_called()
            self.assertEqual(json.loads(manifest.read_text()), [])

    def test_dirty_dependencies_are_not_replaced(self):
        with patch.object(prepare_ci, "submodule_status", return_value=""):
            with patch.object(prepare_ci, "git", return_value=" M source.sv"):
                with self.assertRaisesRegex(RuntimeError, "dirty dependency"):
                    prepare_ci.require_clean_dependencies()

    def test_ci_rejects_missing_inputs_without_vivado(self):
        script = FPGA / "htg940/run_ci.tcl"
        for arguments, expected in (
            ("", "Required argument"),
            ("OUTPUT_DIR=relative", "absolute path"),
            ("LPM_ILA=TRUE", "Unsupported argument"),
        ):
            result = subprocess.run(
                ["tclsh"], input=(
                    f"set argv {{{arguments}}}\n"
                    f"if {{[catch {{source {{{script}}}}} message]}} {{puts $message; exit 1}}\n"
                ), text=True, capture_output=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(expected, result.stdout)

    def test_board_timing_and_pins_survive_debug_removal(self):
        source = (FPGA / "constraints/htg940_board_nxp.xdc").read_text()
        cleaned, count = board_constraints(source)
        self.assertGreater(count, 0)
        self.assertNotIn("create_debug_core", cleaned)
        self.assertNotIn("connect_debug_port", cleaned)
        for line in source.splitlines():
            if any(word in line for word in (
                "PACKAGE_PIN", "IOSTANDARD", "create_clock", "set_input_delay",
                "set_output_delay",
            )):
                self.assertIn(line, cleaned)

    def test_dual_generation_retains_one_usb_and_distinct_mcu_reset_loops(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "subsystem.sv"
            path.write_text((SS / "src/integration/rtl/caliptra_ss_top.sv").read_text())
            subprocess.run(
                ["patch", "--batch", "--forward", "--fuzz=0", str(path),
                 str(FPGA / "src/caliptra_ss_top.patch")],
                check=True, capture_output=True, text=True,
            )
            original = path.read_text()
            generated = prepare_dual_mcu.subsystem(
                original, (SS / "src/mci/rtl/mci_top.sv").read_text(),
            )
        self.assertEqual(prepare_dual_mcu.instance(original, "usb_core_i"),
                         prepare_dual_mcu.instance(generated, "usb_core_i"))
        secondary = generated.split("begin : soc_controller", 1)[1]
        mcu = prepare_dual_mcu.connections(prepare_dual_mcu.instance(secondary, "mcu1"))
        mci = prepare_dual_mcu.connections(prepare_dual_mcu.instance(secondary, "mci1"))
        self.assertEqual(mcu["rst_l"], "cptra_ss_mcu_rst_b_o")
        self.assertEqual(mci["mcu_cpu_halt_ack_i"], mcu["o_cpu_halt_ack"])
        self.assertEqual(mci["mcu_cpu_halt_status_i"], mcu["o_cpu_halt_status"])
        self.assertIn("mcu1_rom", secondary)


if __name__ == "__main__":
    unittest.main()
