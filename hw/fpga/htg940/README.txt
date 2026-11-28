HTG940 software-controlled USB PHY mode and ULPI debug
====================================================

Repository: faydn23/caliptra-mcu-sw
Branch: htg940-software-controlled-usb-phy
Board: HiTech Global HTG-940, XCVU13P-FHGB2104-3-E
Selected profile: one MCU/MCI, full Caliptra Core/crypto, one USB/ULPI PHY.
Core clock: 60 MHz. External ULPI clock: 60 MHz. Debug clock: 120 MHz.

This branch publishes the hardware sources used for folder 68. Its USB2 pin
advances from 5fc180e6 plus the local descriptor type correction to upstream
1c62aaa5bb1c1036bf96ee3ef962139b6f722768, which contains the same correction.
No local USB clock/mode/reset or synchronizer modification is applied.
The FPGA wrapper patch retains C_UTMI_SUPPORT=0 and C_ULPI_SUPPORT=1.
All eight ULPI data bits retain their explicit IOBUF instances.

Clock selection:
  pie_clk_sel <= '0' when (usbreg_phy_mode = '0') or
                         (testmode = '1' and C_UTMI_SUPPORT) else '1';
  utmi_clk_int <= utmi_clk_not_ok_ss or utmi_clk;
  pie_clk <= utmi_clk_int when pie_clk_sel = '0' else ulpi_clk;

The upstream descriptor initializes and constrains PHY_MODE to ULPI when
only ULPI is supported. Software controls PHY register accesses. No local
FORCE_ULPI_MODE, SOFTWARE_ULPI_STARTUP or PHY_MODE_PASSTHROUGH is selected.
Inherited dual-MCU and other debug profiles are not this branch's selected
profile; do not add DUAL_MCU, MCU_USB_ONLY or BOOT_FLOW_ILA to USB_PHY_ILA.

Dependency preparation
----------------------
After a recursive clone, fetch every exact manifest pin before --apply.
The helper never downloads implicitly and refuses dirty source replacement.
Run from the repository root:

  python3 - <<'PY'
  import json
  import subprocess
  from pathlib import Path
  pins = json.loads(Path("hw/fpga/htg940/submodule_pins.json").read_text())
  for pin in pins:
      subprocess.run(
          ["git", "-C", pin["path"], "-c", "fetch.recurseSubmodules=false",
           "fetch", "origin", pin["commit"]], check=True)
  PY
  python3 hw/fpga/htg940/prepare_sources.py --apply
  python3 hw/fpga/htg940/prepare_sources.py --check

Do not run submodule update after applying the patches. It would restore
the submodule gitlinks instead of the exact recursive manifest selections.
No changes are pushed to the dependency repositories.

USB PHY ILA
-----------
One usb_phy_ila plus the required dbg_hub. 30 probes, 2048 samples at 120 MHz,
approximately 17.07 us. Probe order and widths are in:
  ../htg940_usb_min_ila/usb_phy_probes.tcl
Includes ULPI data/DIR/NXT/STP/TX enable, selected internal UTMI-style signals,
sampled DIR/NXT, turnaround/FSM, mode and PHY-access handshakes, resets,
clock levels/divided activity, wakeup/power, VBUS and daughter-card resets.
These UTMI-style probes are internal signals, not unused external UTMI pins.
KEEP/MARK_DEBUG aliases are added only to generated build-local VHDL.
Post-synthesis insertion rejects missing/ambiguous/wrong-width probes and
requires the active 120 MHz BUFG clock before connecting the ILA.
Cross-domain snapshots are digital/asynchronous, not analog timing proof.

Build
-----
Provide an absolute, writable FW_IMAGE_DIR containing:
  caliptra_rom.bin: 98304 bytes
  mcu_rom.bin: 131072 bytes
  flash_image.bin: payload fitting the 2 MiB flash memory
Conversion creates MEM/COE files there. No firmware binaries are published.
For the same ROM-placeholder synthesis flow used by folder 68, provide its
zero-ROM/erased-flash build inputs; patch the desired ROMs after generation.

  cd hw/fpga
  vivado -mode batch -log htg940_software_usb_phy.log \
    -journal htg940_software_usb_phy.jou \
    -source "$PWD/htg940_usb_min_ila/run_dual_ila.tcl" \
    -tclargs VERSION=52a124ef USB_PHY_ILA \
    BUILD_NAME=build_full_software_usb_phy \
    FW_IMAGE_DIR=/absolute/path/to/firmware_inputs IMPLEMENT

VERSION is the retained FPGA identification value, not this branch's commit.
Output: htg940_usb_min_ila/build_full_software_usb_phy/
  caliptra_htg940_project.runs/impl_1/
Keep htg940_board_top.bit, matching htg940_board_top.mmi and
htg940_usb_phy_ila.ltx from this implementation together.

ROM postpatching
----------------
Use ../htg940_update_roms.py with that matching BIT/MMI:
  --bit <base.bit> --mmi <matching.mmi> \
  --core-rom <desired-caliptra-rom.bin> --mcu-rom <desired-mcu-rom.bin> \
  --out <new-patched.bit> --updatemem <Vivado-updatemem-path>
First validate with --dry-run. Never program a zero-ROM placeholder BIT.
The tool records input/output hashes; it does not prove a successful boot.
OTP/flash storage, reset logic and implementation routing are not modified.

Validation
----------
The original folder-68 version passed actual Vivado RTL compilation,
PHY startup/register read-write simulation and full-package RTL/probe-width
preflight; its generated FPGA image was reported working by the user.
The upstream type fix matches the local correction except parentheses.
Publication validation passed: a fresh public recursive submodule clone,
manifest application/check, three focused integration tests, ten debug-runner
tests, and actual Vivado RTL compilation/PHY startup-register read-write
simulation. Upstream USB VHDL remains unmodified; only the HTG940 wrapper
capability setting is patched.
No new FPGA implementation, programming or lint run is requested here.
