<!-- SPDX-License-Identifier: Apache-2.0 -->

# Caliptra FPGA: HTG940 Dual-MCU

This FPGA guide is for the **HTG940 dual-MCU** target. It is not the VCK190/Versal flow; VCK190 board setup, PetaLinux instructions, and VCK190 diagrams do not apply here.

![HTG940 dual-MCU block diagram](./htg940/dual_mcu_block_diagram.svg)

## HTG940 files

- `htg940/run_dual_no_ila.tcl` — Vivado Tcl entry point for the dual-MCU, no-ILA profile.
- `htg940_usb_compound_sources.tcl` — selects the compound USB RTL sources used by the HTG940 integration.
- `htg940/submodule_pins.json` — records the expected submodule revisions and patch snapshots.
- `htg940/submodule_patches/` — source overlays used by the FPGA integration.
- `htg940/firmware_dual_main_pr116_20261130/` — firmware and memory-image inputs currently included with this profile. Verify their versions before using them for a release build.
- `htg940/README.txt` — profile notes and build history; check the recorded pins and profile before following historical commands.
- `htg940_usb_min_ila/README.txt` — optional USB ILA/debug tooling; it is not part of the no-ILA profile.

## Build notes

Use the HTG940 Tcl and source-pinning files above. The generic `fpga_configuration.tcl` and the VCK190/Versal procedures in this directory describe a different board flow.

The Tcl entry point does not itself claim that a full FPGA implementation, timing closure, bitstream generation, or board validation has completed. Check the matching build logs and firmware images for the exact release being prepared.
