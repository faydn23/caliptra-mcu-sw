Current build: dual MCU, no ILA, USB PR189, December 13, 2026
=============================================================
Fresh isolated copy; no existing workspace or scheduled job modified.
Caliptra SS main: da7f5ab29ec3c210cd2b704065a5ba9d70461eb2
USB2 PR #189 head: dd0bbae38251182af98d62c4c28731a58f3de704
Caliptra Core RTL main: 04bffaa8f18bfcf5498b0a316bb9e8c6a5752a1d
AdamsBridge main: 1ca2215924fc28089fcf1295e295df4103d667ec
PR #189 is based on USB2 main 95b3d85401e1f75b7f6501abba95ac57b2fc16f9.
Core, USB, and Adams explicitly override SS/Core parent gitlinks as requested.
I3C remains SS-pinned at 758aa0f37a3a6a8d69fa79d7ed90ff5faf561b02;
other recursive dependencies retain their parent pins.
Existing SS fuse/Core AES/USB ULPI FPGA portability overlays retained.
Full Core/crypto, dual MCU/MCI/ROM, Core/AXI 60 MHz, I3C 120 MHz, no ILA.
Run bash submit_dual_usb_pr189_20261213.sh from repository root.
Entry: hw/fpga/htg940/run_dual_no_ila.tcl
OUTPUT_DIR=hw/fpga/htg940/build_full_dual_usb_pr189_20261213
Firmware inputs retain the historical firmware_dual_main_pr116_20261130
folder name and are placeholders; patch intended ROM images afterward.
Preparation does not submit a full build or program hardware. No timing
closure or boot/compliance pass is implied.
Validation: recursive source pins and portability patches verified; 32
selected FPGA integration/constraint tests passed; PR189 Recovery RDL
compiled/elaborated; actual Vivado dual-MCU RTL preflight passed all expected
MCU/MCI/ROM, Core/crypto, Adams and 11 USB bindings with no ILA. The
preflight reported 0 synthesis errors. No full implementation was submitted.

Historical single-MCU alternative: no ILA, December 11 morning pins
================================================================
Shares the pinned source workspace with the dual-MCU profile, but uses
separate project, constraint, log and output paths. No source refresh.
Run bash submit_single_all_main_no_ila_20261211.sh from repository root.
Entry: hw/fpga/htg940/run_single_no_ila.tcl.
OUTPUT_DIR=hw/fpga/htg940/build_full_single_all_main_no_ila_20261211
One MCU/MCI/ROM, full Core/crypto, Core/AXI 60 MHz, I3C 120 MHz,
ULPI-only PHY, no ILA/debug hub. USB hub/DEV0/DEV1 IP remains unchanged:
single MCU does not mean removing USB DEV1. No MCU1 instance or MCU1 ROM.
Input firmware directory retains its historical "dual" name but the
single-MCU profile loads only its Core/MCU/flash input files.
Firmware inputs remain placeholders. No job submission or board programming
is automatic; patch intended Core/MCU ROMs after implementation.
Validation: submit syntax and 32 applicable integration/constraint tests
passed; one existing board simulation skipped; four inherited obsolete-PHY
diagnostic tests excluded. Actual Vivado RTL preflight passed the single
MCU/MCI/ROM, Core/crypto, all 11 USB bindings, and absence of MCU1/ILA.
Log: ../htg940_single_all_main_20261211_preflight.console.log
No full synthesis/implementation or board test launched for this profile.

Dual-MCU alternative: no ILA, all-main, December 11, 2026
========================================================
caliptra-ss main: c6d7dfc2a2b33977d6a653e0650729436e7b91d4
USB2 main: 599f8aabab2713c623143ed9a5792d3bfa529df6
Caliptra Core RTL main: 77e29ece13136130dbf43b3bc63c7230d593df21
AdamsBridge main: 1ca2215924fc28089fcf1295e295df4103d667ec
Main heads resolved December 11 at preparation time.
USB main includes merged PR157, PR158, PR161 and PR165. No PR overlays.
Existing SS fuse/Core AES/USB ULPI FPGA portability overlays retained.
Core/USB override SS gitlinks; remaining recursive pins follow parents.
Full Core/crypto, dual MCU/MCI/ROM, Core/AXI 60 MHz, I3C 120 MHz.
No ILA/debug hub, no endpoint-debug instrumentation or firmware changes.
Run bash submit_dual_all_main_no_ila_20261211.sh from repository root.
Entry: hw/fpga/htg940/run_dual_no_ila.tcl.
OUTPUT_DIR=hw/fpga/htg940/build_full_dual_all_main_no_ila_20261211
Firmware inputs remain placeholders; patch intended ROMs afterward.
Preparation does not submit jobs or program hardware. Existing workspaces
and jobs are untouched. No timing closure or board pass implied.
The copied older build/debug instructions below are historical.
Validation passed: exact recursive pin/patch checks and submit-script syntax;
32 applicable integration/constraint tests passed, one existing board timing
simulation skipped, four inherited obsolete-PHY diagnostic tests excluded.
Actual Vivado RTL preflight passed both MCU/MCI/ROM pairs, Core,
AdamsBridge and all 11 USB binding checks, with no ILA/debug hub.
Log: ../htg940_all_main_20261211_preflight.console.log
No full synthesis/implementation or board test has been launched.

Historical build: dual MCU, no ILA, USB main plus PR158, December 10
=============================================================
caliptra-ss main: dc0e32d103a6cb9f3c863df3162634f25a50d79f
USB2 main base: 31610d285af9d1f500dec18a4c3fd3e0527b37ca
USB2 main + PR158 head: 9c469692a0af88dc9e07662ad3d5df17f5f9e600
Caliptra Core RTL main: 39fcd599c2d02baee7c3106d056e6e0527af6d26
AdamsBridge main: 1ca2215924fc28089fcf1295e295df4103d667ec
Main heads resolved December 10 at preparation time; PR158 is exactly
one commit (two added lines) on the selected USB main. No PR157 overlay.
Existing SS fuse/Core AES/USB ULPI FPGA portability overlays retained.
Core/USB override SS gitlinks; AdamsBridge overrides Core's gitlink.
Remaining recursive dependencies follow parent pins.
Full Core/crypto, dual MCU/MCI/ROM, Core/AXI 60 MHz, I3C 120 MHz.
No ILA/debug hub, no endpoint-debug instrumentation or firmware changes.
Run bash submit_dual_usb_pr158_20261210.sh from repository root.
Entry: hw/fpga/htg940/run_dual_no_ila.tcl.
OUTPUT_DIR=hw/fpga/htg940/build_full_dual_usb_pr158_20261210
Firmware inputs remain placeholders; patch intended ROMs afterward.
Preparation does not submit jobs or program hardware. Job 87506905 and
all older workspaces are untouched. No timing closure or board pass implied.
The copied endpoint-debug tools below are historical, not this build.
Validation: exact recursive pin/patch checks and submit-script syntax passed.
Selected no-ILA integration/constraint suite: 32 passed, one existing board
timing simulation skipped; four inherited obsolete-PHY tests excluded.
Broader inherited diagnostics: 59 passed, one skipped, one LPM-ILA test fails
because its old probe schema does not include PR158's remote-wake term and
its predicate parser includes words from the new inline comment. That ILA
profile is not enabled by this no-ILA build and was not extended here.
Actual Vivado RTL preflight passed both MCU/MCI/ROM pairs, Core,
AdamsBridge and all 11 USB binding checks, with no ILA/debug hub.
Log: ../htg940_pr158_preflight.console.log
No full synthesis/implementation or board test has been launched.

Historical build: dual MCU, all-main endpoint-debug ILAs, December 10
===============================================================
caliptra-ss main: dc0e32d103a6cb9f3c863df3162634f25a50d79f
USB2 main: 31610d285af9d1f500dec18a4c3fd3e0527b37ca
Caliptra Core RTL main: 39fcd599c2d02baee7c3106d056e6e0527af6d26
AdamsBridge main: 1ca2215924fc28089fcf1295e295df4103d667ec
These are resolved main heads, not PR157. Core/USB override SS gitlinks;
AdamsBridge overrides Core's gitlink. I3C now follows SS main's parent pin
758aa0f37a3a6a8d69fa79d7ed90ff5faf561b02; other recursive pins follow parents.
The FPGA integration/portability overlays are inherited, not upstream main.
SS main now exposes cptra_ss_usb_scan_pie_clk_sel_i; FPGA ties it to ULPI.
Full Core/crypto, dual MCU/MCI/ROM, Core/AXI 60 MHz, I3C 120 MHz.
No TR/toggle logic or firmware changes. Debug aliases are build-local.
Run bash submit_dual_all_main_ep_debug_20261210.sh from repository root.
Entry: hw/fpga/htg940_usb_min_ila/run_dual_ila.tcl
Flags: DUAL_MCU EP_DEBUG_ILA IMPLEMENT
BUILD_NAME=build_full_dual_all_main_ep_debug_20261210
Capture guide: ../htg940_usb_min_ila/README.txt
Firmware inputs remain placeholders; patch the intended Core/MCU ROMs
after implementation. Always retain this implementation's matching LTX.
Preparation does not submit jobs or program hardware; older jobs untouched.
Preflight checks RTL elaboration, not implemented probe retention or timing.
The scheduled build checks all probes/clocks again after full synthesis.
No timing closure or board-test result is implied.
Validation passed: exact recursive pins/patch checks, submit-script syntax,
60 applicable tests passed and one existing board simulation test skipped.
Four inherited legacy diagnostic tests remain excluded (obsolete PHY anchors).
Actual Vivado RTL preflight passed both MCU/MCI/ROM pairs, Core, AdamsBridge,
11 USB bindings, all 61 probes at their exact widths, and both native pins.
Log: ../htg940_ep_debug_preflight_28ep.console.log
No full synthesis/implementation or board test has been launched.

Historical build: dual MCU, no ILA, USB PR157, December 10
===================================================
caliptra-ss main: 781d3ed39d6ace22a40fd6cb152c07b457e482ca
USB2 PR157 head: 1e7c9c8db467788624267d3157fce09392e7e7b9
USB branch: ckuchta-ulpi-lp-exit-linestate
Caliptra Core RTL main: 657b55d7760abedeecd5a677702de3b1cd93095e
AdamsBridge main: cb28fa34d73a03b4635016408262822054d59332
SS/Core/Adams retain the PR156 build revisions for controlled comparison.
PR157 is pinned to its checked-out head.
Core/USB override SS gitlinks; AdamsBridge overrides Core's gitlink.
Remaining recursive dependencies retain parent pins.
Only existing SS fuse, Core AES and USB ULPI portability overlays retained.
USB ICG/reset mux sources and FPGA scan-port compatibility patch retained.
Dual MCU/MCI/ROM pairs, full Core/crypto, 60 MHz core/AXI, 120 MHz I3C,
ULPI-only PHY, no ILA/debug hub. Board constraints and firmware placeholders
are unchanged. No timing improvement or board-test result claimed.
Run bash submit_dual_usb_pr157_20261210.sh from repository root.
Entry: hw/fpga/htg940/run_dual_no_ila.tcl.
OUTPUT_DIR=hw/fpga/htg940/build_full_dual_usb_pr157_20261210
Preparation does not submit jobs or program hardware; older jobs untouched.
PR157 validation passed: exact pins/patch checks, submit-script syntax,
57 applicable tests and actual Vivado RTL preflight. Both MCU/MCI/ROM pairs,
Core, AdamsBridge and all 11 USB binding checks passed; no ILA/debug hub.
Four inherited legacy diagnostic failures excluded; one existing test skipped.
No full synthesis/implementation or board test launched.

Historical build: dual MCU, no ILA, four main selections, December 9 refresh
=====================================================================
caliptra-ss main: 0ed3ebd527f2d727ad69cb168304e581ade8f6e9
USB2 main: 8a0305609ea64491b9f71e9850b54fbc35ee4496
Caliptra Core RTL main: 176f1e623d2f7bef6de9c47e5b9febdc561977d8
AdamsBridge main: 17c6aaa369be62a971c8291f0213e01f6862dcd5
USB and Core advanced; SS and AdamsBridge unchanged at resolution time.
Core/USB override SS parent gitlinks; remaining recursive pins retained.
The existing SS fuse, Core AES and USB ULPI portability overlays remain.
Added usb_and_icg.sv and explicit reset-mux source availability checks.
The FPGA-generated SS source adapts testmode/async_disable to the new
scan_mode/scan_pie_clk_sel ports; scan clock selection is fixed to ULPI.
Dual MCU, full Core/crypto, 60 MHz core/AXI, no ILA or debug hub.
USB remains ULPI-only (C_UTMI_SUPPORT=0); no new FPGA-specific ICG override
or clock-mux override is enabled. Dedicated clock resources are not implied
by the generic RTL names; inspect implementation and clock utilization.
Preflight checks the new u_utmi_clk_gate and u_pie_rst_mux bindings.
Implementation also writes htg940_clock_utilization.rpt.
Run bash submit_dual_all_main_refresh_20261209.sh from repository root.
Entry: hw/fpga/htg940/run_dual_no_ila.tcl.
OUTPUT_DIR=hw/fpga/htg940/build_full_dual_all_main_no_ila_refresh_20261209
Firmware inputs remain placeholders; patch intended ROMs afterward.
Preparation does not submit jobs or program hardware; old builds untouched.
Validation passed: exact pins/patch checks, submit syntax, 57 current-profile
tests, and actual Vivado RTL preflight. Both MCU/MCI/ROM pairs, Core,
AdamsBridge, USB gate, clock mux and reset mux are bound; no ILA/debug hub.
Four inherited legacy diagnostic tests still fail on their obsolete PHY-mode
anchors, identically in the previous workspace; those profiles are unchanged.
No full synthesis/implementation launched; no new timing closure claimed.

Historical build: dual MCU, no ILA, four main selections, December 9, 2026
====================================================================
caliptra-ss main: 0ed3ebd527f2d727ad69cb168304e581ade8f6e9
USB2 main: 328eccfb22dab47aad630726d8770e30a0194779
Caliptra Core RTL main: e0ff6b5ede2345222b4cd12793f7b559c3a521e3
AdamsBridge main: 17c6aaa369be62a971c8291f0213e01f6862dcd5
All four heads freshly resolved. SS, USB and Core advanced; Adams unchanged.
Core and USB override SS parent gitlinks; remaining recursive pins retained.
Only existing SS fuse, Core AES and USB ULPI portability overlays applied.
Dual MCU, full Core/crypto, 60 MHz core/AXI, no ILA or debug hub.
Run bash submit_dual_all_main_20261209.sh from repository root.
Entry: hw/fpga/htg940/run_dual_no_ila.tcl.
OUTPUT_DIR=hw/fpga/htg940/build_full_dual_all_main_no_ila_20261209
Firmware inputs remain placeholders; patch intended ROMs afterward.
Preparation does not submit jobs or program hardware; old builds untouched.
Validation passed: exact pins/patch checks, remaining recursive parent pins,
portability-only overlay scope, submit syntax, 28 tests and actual Vivado
RTL preflight. Both MCU/MCI/ROM pairs, Core, AdamsBridge and USB are bound.
No ILA/debug hub is present. Full synthesis/implementation not launched.

Historical build: dual MCU, no ILA, four main selections, December 8, 2026
====================================================================
caliptra-ss main: b9f1ff9c7f5b9c04d55515d30a0ff50c6c572f69
USB2 main: 5d0dacb2b76578cbca854d64bcecb6c46fffbb97
Caliptra Core RTL main: 52c0965d0bd73a47ea5a469396b5d23b717b6dad
AdamsBridge main: 17c6aaa369be62a971c8291f0213e01f6862dcd5
All four heads freshly resolved; no extra USB PR overlays.
Core overrides SS's parent pin; remaining dependencies retain parent pins.
Only existing SS fuse, Core AES and USB ULPI portability overlays retained.
Dual MCU, full Core/crypto, 60 MHz core/AXI, no ILA or debug hub.
Run bash submit_dual_all_main_20261208.sh from the repository root.
Entry: hw/fpga/htg940/run_dual_no_ila.tcl.
OUTPUT_DIR=hw/fpga/htg940/build_full_dual_all_main_no_ila_20261208
Firmware inputs are placeholders; patch intended ROMs after implementation.
Preparation does not submit jobs or program hardware; older builds untouched.
Validation passed: exact source/patch checks, recursive parent pins except
the requested Core-main override, submit syntax, 28 tests and actual Vivado
RTL preflight. Both MCU/MCI/ROM pairs, Core, AdamsBridge and USB are bound.
No ILA/debug hub is present. Full synthesis/implementation not launched.

Historical build: refreshed single MCU, no ILA, December 7, 2026 evening
===================================================================
caliptra-ss main: 718a03ea8f2f5a601e2c30ff782047ee2d31ae25
USB2 main: 5d0dacb2b76578cbca854d64bcecb6c46fffbb97
Caliptra Core RTL main: 52c0965d0bd73a47ea5a469396b5d23b717b6dad
AdamsBridge main: 17c6aaa369be62a971c8291f0213e01f6862dcd5
All four heads freshly resolved. SS and Core advanced; USB/Adams unchanged.
Single MCU, full Core/crypto, 60 MHz core/AXI, no ILA/debug hub.
Only existing SS fuse, Core AES and USB ULPI portability overlays retained.
Core overrides SS's parent pin; other dependencies retain their parent pins.
Run bash submit_single_all_main_refresh_20261207.sh from repository root.
Entry: hw/fpga/htg940/run_single_no_ila.tcl.
OUTPUT_DIR=hw/fpga/htg940/build_full_single_all_main_no_ila_refresh_20261207
Historical firmware folder name does not enable dual MCU. Inputs remain
placeholders; patch intended Core/MCU ROMs after implementation.
No job submitted or hardware programmed; previous builds untouched.
Validation passed: exact source/patch checks, recursive parent pins except
the requested Core-main override, submit syntax, 28 tests and actual Vivado
RTL preflight. Single MCU/MCI/ROM, Core, AdamsBridge and USB are bound.
MCU1 and ILA/debug hubs are absent. No implementation launched.

Historical build: single MCU, no ILA, four main selections, December 7, 2026
=====================================================================
caliptra-ss main: e6997db36b8e85cae8cf3b679a3eafd930de9077
USB2 main: 5d0dacb2b76578cbca854d64bcecb6c46fffbb97
Caliptra Core RTL main: 39751d4d724f86aab9af0b4862348659121c920d
AdamsBridge main: 17c6aaa369be62a971c8291f0213e01f6862dcd5
Fresh upstream resolution confirmed these heads before preparation.
Core and its AdamsBridge override parent pins by explicit request.
Other recursive pins and existing three portability overlays are unchanged.
Single MCU, full Core/crypto, 60 MHz core/AXI, no ILA/debug hub.
USB2 main includes merged PR130/131/141/142/143/145; no extra PR overlays.
Run bash submit_single_all_main_20261207.sh from the repository root.
Entry: hw/fpga/htg940/run_single_no_ila.tcl.
OUTPUT_DIR=hw/fpga/htg940/build_full_single_all_main_no_ila_20261207
Historical firmware folder name does not enable dual MCU. Inputs remain
placeholders; patch intended MCU0 ROM after implementation.
No job submitted or hardware programmed; submitted dual-MCU build untouched.
Validation passed: exact source/patch checks, submit syntax, 28 tests and
actual Vivado RTL preflight. Single MCU/MCI/ROM, Core, AdamsBridge and USB
are bound; MCU1 and ILA/debug hubs are absent. No implementation launched.

Historical build: dual MCU, no ILA, four main selections, December 7, 2026
====================================================================
caliptra-ss main: e6997db36b8e85cae8cf3b679a3eafd930de9077
USB2 main: 5d0dacb2b76578cbca854d64bcecb6c46fffbb97
Caliptra Core RTL main: 39751d4d724f86aab9af0b4862348659121c920d
AdamsBridge main: 17c6aaa369be62a971c8291f0213e01f6862dcd5
Core and its AdamsBridge override parent gitlinks by explicit request.
Other recursive dependencies retain parent pins. Only the existing SS fuse,
Core AES and USB ULPI-only portability overlays are applied.
USB main includes merged PR130/131/141/142/143/145; no extra PR overlays.
Dual MCU with full Core/crypto, 60 MHz core/AXI, no ILA or debug hub.
Run bash submit_dual_all_main_20261207.sh from the repository root.
Entry: hw/fpga/htg940/run_dual_no_ila.tcl.
OUTPUT_DIR=hw/fpga/htg940/build_full_dual_all_main_no_ila_20261207
Firmware inputs remain placeholders; patch intended MCU0/MCU1 ROMs afterward.
Preparation does not submit jobs or program hardware. Old builds untouched.
Validation passed: exact pins/patch checks, remaining recursive parent pins,
portability-only overlay scope, submit syntax, 28 tests and actual Vivado
RTL preflight. Both MCU/MCI/ROM pairs, Core, AdamsBridge and USB are bound.
No ILA/debug hub is present. Full synthesis/implementation was not launched.

Historical build: single MCU, no ILA, four main selections, December 5, 2026
=====================================================================
caliptra-ss main: cba591738a1539730859b006e08fea20fd21ce04
USB2 main: ed2f0b81dd12eb3914031329d8f6ad8aaf4e6729
Caliptra Core RTL main: 6ed173027309bb3adc788cabbc20919e5cbc4044
AdamsBridge main: 9b8ed7bff9987ff9c7a9f07620da6a6778e237f7
Core and its AdamsBridge override parent gitlinks by explicit request.
Other nested dependencies retain their parent pins, including the USB2 and
I3C-local Core copies; the compiled Core/AdamsBridge use the mains above.
No extra USB PR overlays; latest USB main includes merged PR130.
Single MCU with full Caliptra Core/crypto, no ILA/debug-hub insertion.
Core/AXI 60 MHz; I3C 120 MHz. Board I/O/timing retained, debug XDC removed.
Run bash submit_single_all_main_20261205.sh from the repository root.
Entry: hw/fpga/htg940/run_single_no_ila.tcl.
OUTPUT_DIR=hw/fpga/htg940/build_full_single_all_main_no_ila_20261205
Firmware folder retains its historical dual name, but only Core ROM, MCU0
ROM and flash are used. Inputs are placeholders; patch the intended ROM.
Existing submitted dual-MCU job and other workspaces remain untouched.
Preparation does not submit jobs or program hardware.
Validation passed: exact source/patch checks, submit syntax, 28 focused
tests and real Vivado RTL preflight. Single MCU/MCI/ROM, Caliptra Core,
AdamsBridge and USB instances are bound; MCU1 and ILA/debug hubs are absent.
Full synthesis/implementation has not been launched.

Historical build: SS main + USB2 main, December 5, 2026
==================================================
caliptra-ss main: cba591738a1539730859b006e08fea20fd21ce04
USB2 main: ed2f0b81dd12eb3914031329d8f6ad8aaf4e6729
USB2 is the selected SS main's exact gitlink; other recursive pins unchanged.
No extra PR overlays. Only the existing ULPI-only wrapper overlay is applied.
Latest main includes merged PR130, PR131, PR141, PR143 and PR145.
PR130 inclusion was explicitly confirmed for this main-only build.
PR142 is not applied as an extra overlay.
Same dual MCU, 60 MHz core/AXI and 41 LPM/wake probes.
Preflight additionally checks the five new PR145 synchronizer bindings.
Run bash submit_main_20261205.sh from the repository root.
BUILD_NAME=build_full_dual_main_usb_main_20261205
Firmware inputs are placeholders; patch the intended ROMs after implementation.
Preparation does not submit jobs or program hardware.
Previous workspaces, running jobs and the CI branch remain untouched.
Validation passed: exact source/patch checks and recursive parent pins,
wrapper-only USB modifications, 28 debug tests, submit syntax, and actual
Vivado RTL preflight with both MCU/MCI pairs, all nine USB binding checks,
all 41 probes and both native clock pins. Implementation was not launched.

Historical build: SS main + USB2 main + PR131/141/142/143; NO PR130
===========================================================
caliptra-ss main: c88b807c6afc6c2db38b0195fb9567ec864bd602
Core RTL pin: 3b1c6546e6676d4fb3fd2886e721fba47848e00a
USB2 main: 653d89628c58934f3ca7e36e35a2387029591c90
PR131 head: 80c6dc346665720b72ff340d1582c668fbab8b45
PR141 head: 38cbef2540803272748215c158fb16ac5e67dd75
PR142 head: c43482d0df9e919ff3ddb90dd195a1dcf208da9b
PR143 head: 7aafdcbde95a567199e00e0f7d45e6e72417e0cf
PR130 is NOT applied. The hub implementation and descriptor retain main.
PR-only diffs use these actual merge bases, in the order above:
  PR131: 653d89628c58934f3ca7e36e35a2387029591c90
  PR141: 9ba543f63800f3f86a251bf7b82b4d80d660783c
  PR142: 2455fe49b4663561813095bf7e9235728ddc4505
  PR143: f067e0156b9c192936139ee2f1276c7ca7b7512b
Required FPGA portability overlays and ULPI-only wrapper are retained.
USB2 main already includes PR136 and PR144; neither is an extra overlay.
USB2's updated nested Core pin is 6851766e90a6fdbe7b1e565047810e1628a8af99,
with AdamsBridge 874bcedfe62d7dcf422315bc699bce2c1c3a6ee0.
The subsystem's direct Core pin remains 3b1c6546.
The FPGA wrapper omits cptra_ss_usb_ulpi_ddr_sel_i, removed by SS PR1566.
Same dual MCU and 41 LPM/wake probes; no VIO or mode/reset overrides.
Run bash submit_pr131_141_142_143.sh from the repository root.
BUILD_NAME=build_full_dual_main_usb_pr131_141_142_143_20261204
Keep matching BIT/MMI/LTX from the same impl_1 directory.
Firmware inputs remain placeholders. Patch intended ROMs before programming.
No new MCU firmware, scheduler submission or board programming is included.
Previous jobs, source workspaces and the published CI branch are untouched.
Validation passed: exact recursive pins and patch checks, explicit PR130
absence, 28 debug tests, submit-script syntax, and real Vivado RTL preflight
for both MCU/MCI pairs, the new clock mux binding, all 41 probes and both
native clock pins. Full synthesis/implementation has not been launched.

Historical build: caliptra-ss main, USB2 main plus PR141 only
======================================================
caliptra-ss main: 6a75be4e51fb3313ce45c52430a0a26a57785cd1
Core RTL pin: 3b1c6546e6676d4fb3fd2886e721fba47848e00a
USB2 main: 2455fe49b4663561813095bf7e9235728ddc4505
USB2 PR141 head: 38cbef2540803272748215c158fb16ac5e67dd75
PR141 branch: cwhitehead-msft-reduce-resp-sel-term (draft at preparation)
PR141 changes are applied from merge base
9ba543f63800f3f86a251bf7b82b4d80d660783c.
The checked USB2 patch combines PR141's single VHDL file with the existing
ULPI-only wrapper capability overlay. No PR130, PR142 or PR131 overlays.
USB2 main already includes merged PR136; no separate PR136 overlay is added.
All other recursive pins, dual-MCU integration and 41-probe LPM/wake
instrumentation remain unchanged from the previous preparation.
Run bash submit_pr141.sh from the repository root.
BUILD_NAME=build_full_dual_main_usb_pr141_20261203
Use the matching htg940_board_top.bit, htg940_board_top.mmi and
htg940_lpm_wake_ila.ltx in that build's impl_1 directory.
Firmware inputs remain placeholders; patch the desired ROMs before use.
No new MCU0 LPM-enabled diagnostic is included automatically.
Preparation does not submit jobs or program the board.
The separate PR130/142/131 workspace and submitted job are untouched.
Validation passed: exact recursive parent pins (except the requested USB2
override), PR141-only and combined patch checks, all 28 debug tests,
submit-script syntax, and real Vivado RTL preflight for both MCU/MCI pairs,
all 41 LPM/wake probes and both native clock pins.
Full synthesis/implementation was not launched.

Historical build: caliptra-ss main, USB2 main plus PR130
==================================================
caliptra-ss main: 6a75be4e51fb3313ce45c52430a0a26a57785cd1
Core RTL pin: 3b1c6546e6676d4fb3fd2886e721fba47848e00a
USB2 main: 9ba543f63800f3f86a251bf7b82b4d80d660783c
USB2 PR130 head: 87a5959ff9c8c49d526440090362bb2ad7dd0970
PR130 changes are applied from merge base bf16c782efb32a6bc458e1751276eacc7fd17ec1.
The checked USB2 patch combines all three PR files with the existing
ULPI-only wrapper capability overlay. No PR136 overlay is applied.
All other recursive pins, dual-MCU integration and 41-probe LPM/wake
instrumentation remain unchanged from the previous preparation.
Run bash submit_pr130.sh from the repository root.
BUILD_NAME=build_full_dual_main_usb_pr130_20261203
Use the matching htg940_board_top.bit, htg940_board_top.mmi and
htg940_lpm_wake_ila.ltx in that build's impl_1 directory.
Firmware inputs remain placeholders; patch the desired ROMs before use.
No new MCU0 LPM-enabled diagnostic is included automatically.
Preparation does not submit jobs or program the board.

Historical build: refreshed caliptra-ss main plus USB2 PR136
======================================================
caliptra-ss main: 6a75be4e51fb3313ce45c52430a0a26a57785cd1
USB2 PR136 head: a4f5f362dfb19123073c57879cab5adedd50edfc
https://github.com/chipsalliance/usb2/pull/136
Core RTL: 3b1c6546e6676d4fb3fd2886e721fba47848e00a
The Core and other recursive dependencies retain the refreshed subsystem's
pins; USB2 is intentionally replaced by the exact PR head above.
Prepared in a separate workspace based on the enumerating build 73.
Existing FPGA portability patches and the ULPI-only wrapper are retained.
No VIO, forced PLL_ON, PHY-mode override or reset override is added.
The same dual-MCU LPM/wake profile retains 41 probes and 4096 samples.
Run bash submit_pr136.sh from the repository root to submit the build.
BUILD_NAME=build_full_dual_main_usb_pr136_20261202
Output under ../htg940_usb_min_ila/<BUILD_NAME>/:
  caliptra_htg940_project.runs/impl_1/htg940_board_top.bit
  caliptra_htg940_project.runs/impl_1/htg940_board_top.mmi
  caliptra_htg940_project.runs/impl_1/htg940_lpm_wake_ila.ltx
The copied firmware inputs are ROM placeholders, not the stress ROMs.
Patch the desired ROMs using the matching MMI before programming.
Nothing is submitted or programmed during source preparation.

Historical paired build: dual MCU with expanded LPM/wake ILAs
========================================================
caliptra-ss main: 3b177cc6d3d1ef5dc8fac1296238a202ed6aae26
USB2 exact commit: 3df6b7118ee6a825a6a3e1e00959679995737442
Use DUAL_MCU LPM_ILA BUILD_NAME=build_full_dual_3df6_wake_20261202.
Both ILAs retain folder 72's clocks and 4096-sample depth; 41 probes now
include every set_clock_on_ulpi predicate input and all PLL_ON sources.
No PLL_ON, PHY mode or reset override is introduced.
See ../htg940_usb_min_ila/README.txt for current capture instructions.
Use the new matching htg940_lpm_wake_ila.ltx, not folder 72's probes file.

Historical isolated build: dual MCU with two LPM-debug ILAs
======================================================
caliptra-ss main: c28d15b46e4d86b2c52eefb3c47b9a86c38f765c
USB2 exact commit: 3df6b7118ee6a825a6a3e1e00959679995737442
Only the existing ULPI-only wrapper capability overlay is applied to
USB2; the old combined main-plus-PR116 patch is NOT applied.
Core and remaining manifest pins are unchanged.
Use ../htg940_usb_min_ila/run_dual_ila.tcl with DUAL_MCU LPM_ILA,
BUILD_NAME=build_full_dual_usb3df6_lpm_20261201 and IMPLEMENT.
See ../htg940_usb_min_ila/README.txt for the 22 probes and capture setup.
Existing single-MCU, dual-MCU and LPM build workspaces are untouched.

Historical baseline: upstream main dependencies plus USB2 PR116
=========================================================

Repository: faydn23/caliptra-mcu-sw
Local branch: htg940-dual-mcu-main-pr116
Board: HiTech Global HTG-940, XCVU13P-FHGB2104-3-E
Selected profile: two MCU/MCI pairs, full Caliptra Core/crypto, one USB/ULPI PHY.
Core clock: 60 MHz. External ULPI clock: 60 MHz. Debug clock: 120 MHz.

Prepared November 30, 2026 in an independent copy of the single-MCU
main-plus-PR116 preparation, with folder-69 dual-MCU integration.
Existing single-MCU and folder-69 source/builds are untouched.
  caliptra-ss main: 7709a1ddcf2de4a14ee1859a8451801d31f240fd
  Caliptra Core:    3b1c6546e6676d4fb3fd2886e721fba47848e00a
                   (the selected caliptra-ss main's recursive pin)
  usb2 main:       28a5145d31c80c0e5d1d1a8164a4cc6f44ed9809
  USB2 PR116 head: 2eea7a4eff131c2a1dc10de3c50e98381943841d
                   https://github.com/chipsalliance/usb2/pull/116
USB2 main already contains PR126. The checked patch applies all five PR116
files exactly, then the existing HTG940 wrapper capability setting.
The FPGA source list includes both SystemVerilog synchronizer modules added
by PR116, using the full system's existing Caliptra primitive source set.
No additional USB clock/mode/reset override is applied.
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
Select DUAL_MCU USB_PHY_ILA. Do not add MCU_USB_ONLY or BOOT_FLOW_ILA.
MCU0 initializes the shared hub/PHY and owns DEV0. MCU1 owns DEV1.
MCU1 has its own MCI, memories, mailboxes, reset/halt loops and ROM.
MCI1: 0xA9000000; MCU1 ROM: 0xB0060000.
Coordinated dual-MCU firmware is required; it is not supplied by this build.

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
approximately 8.53 us, matching folder 69. Probe order and widths are in:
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
For the ROM-placeholder synthesis flow, this workspace contains copied
zero-ROM/erased-flash inputs in firmware_dual_main_pr116_20261130.
MCU1 ROM is also zero-filled by the dual-MCU generator.
Patch the desired Core, MCU0 and MCU1 ROMs after generation.

  cd hw/fpga
  submit --timeout 1440 --memory 168 --name htg940_dual_main_pr116 \
    --project caliptra.fe.caliptra --licenses Synopsys_Vivado_Bundle \
    /home/cad/tools/synopsys/xilinx_vivado/2025.1_rel2/Vivado/bin/vivado \
    -mode batch -log htg940_dual_main_pr116.log \
    -journal htg940_dual_main_pr116.jou \
    -source "$PWD/htg940_usb_min_ila/run_dual_ila.tcl" \
    -tclargs VERSION=52a124ef DUAL_MCU USB_PHY_ILA \
    BUILD_NAME=build_full_dual_main_pr116_20261130 \
    FW_IMAGE_DIR="$PWD/htg940/firmware_dual_main_pr116_20261130" IMPLEMENT

VERSION is the retained FPGA identification value, not this branch's commit.
Output: htg940_usb_min_ila/build_full_dual_main_pr116_20261130/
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
Dependency patch application/check and exact comparison of all five PR116
files against its head passed, along with eight focused integration tests
and 24 debug-runner tests. Dual-MCU Vivado packaging, block-design validation
and full mixed-language RTL preflight passed. Checks confirmed two MCU/MCI
pairs, one MCU1 ROM, one Caliptra Core, one shared USB compound, all three
PR116 synchronizer instances bound (not black boxes), and all 29 internal
ILA probe widths resolved. Vivado emitted its add_files performance
advisory (12-3645); no preflight errors were reported.
These checks do not prove routed timing or operation on the board.
No implementation job is submitted and no hardware is programmed by preparation.
