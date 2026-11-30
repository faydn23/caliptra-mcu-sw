HTG940 folder-69 dual MCU with shared USB PHY
===========================================

Repository: faydn23/caliptra-mcu-sw
Branch: htg940_dual_mcu_shared_usb
Board: HiTech Global HTG-940, XCVU13P-FHGB2104-3-E
Selected profile: two MCU/MCI pairs, full Caliptra Core/crypto, one USB/ULPI PHY.
Core clock: 60 MHz. External ULPI clock: 60 MHz. Debug clock: 120 MHz.

This branch publishes folder-69 dual-MCU sources using folder-68 USB behavior.
MCU0 initializes the shared hub/PHY and owns DEV0; MCU1 owns DEV1.
MCU1 has private memories, ROM, MCI, reset/halt loops and mailboxes.
MCI1 is at 0xA9000000; MCU1 ROM is at 0xB0060000.
Coordinated dual-MCU firmware is required and is not included.
Its USB2 pin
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
Select DUAL_MCU USB_PHY_ILA; do not add MCU_USB_ONLY or BOOT_FLOW_ILA.
These are the folder-69 dependencies, not the later single-MCU main/PR116 set.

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
One usb_phy_ila plus the required dbg_hub. 30 probes, 1024 samples at 120 MHz,
approximately 8.53 us. Probe order and widths are in:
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
For the same ROM-placeholder synthesis flow used by folder 69, provide
zero-ROM/erased-flash build inputs; patch the desired ROMs after generation.

  cd hw/fpga
  submit --timeout 1440 --memory 168 --name htg940_dual_mcu_usb_phy \
    --project caliptra.fe.caliptra --licenses Synopsys_Vivado_Bundle \
    /home/cad/tools/synopsys/xilinx_vivado/2025.1_rel2/Vivado/bin/vivado \
    -mode batch -log htg940_dual_mcu_usb_phy.log \
    -journal htg940_dual_mcu_usb_phy.jou \
    -source "$PWD/htg940_usb_min_ila/run_dual_ila.tcl" \
    -tclargs VERSION=52a124ef DUAL_MCU USB_PHY_ILA \
    BUILD_NAME=build_full_dual_mcu_usb_phy \
    FW_IMAGE_DIR=/absolute/path/to/firmware_inputs IMPLEMENT

VERSION is the retained FPGA identification value, not this branch's commit.
Output: htg940_usb_min_ila/build_full_dual_mcu_usb_phy/
  caliptra_htg940_project.runs/impl_1/
Keep htg940_board_top.bit, matching htg940_board_top.mmi and
htg940_usb_phy_ila.ltx from this implementation together.

ROM postpatching
----------------
Use ../htg940_update_roms.py with that matching BIT/MMI:
  --bit <base.bit> --mmi <matching.mmi> \
  --core-rom <desired-caliptra-rom.bin> --mcu-rom <desired-mcu-rom.bin> \
  --mcu1-rom <desired-mcu1-rom.bin> \
  --out <new-patched.bit> --updatemem <Vivado-updatemem-path>
First validate with --dry-run. Never program a zero-ROM placeholder BIT.
The tool records input/output hashes; it does not prove a successful boot.
OTP/flash storage, reset logic and implementation routing are not modified.

Validation
----------
simulate_usb_startup.py compiles the actual USB2 VHDL startup logic using
Vivado Simulator and a limited transaction-level PHY responder. It does
not execute MCU firmware or qualify electrical behavior or routed timing.
See its --help output for simulation-only arguments.

Folder-69 dual-MCU source checks, full mixed-language RTL elaboration,
Vivado packaging/block-design and all 29 internal probe widths passed.
The supplied reports show both devices passed Chapter 9, but the hub failed
L1 Suspend/Resume. Hub-class port tests were skipped as embedded ports.
For subsequent implementation and board bring-up results, see the dated
Checks and qualification section in ../README.md. Full authenticated USB
recovery and recovered-runtime execution have not passed.
No FPGA build is submitted and no board is programmed by source preparation.
Publication checks: dependency manifest, four selected integration tests and
24 debug-runner tests passed. The broader integration suite has two inherited
failures in the optional SOFTWARE_ULPI_STARTUP profile and an obsolete USB
parent-pin expectation. Neither profile is selected by this build.
