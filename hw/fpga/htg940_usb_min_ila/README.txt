This workspace selects dual MCU, NO ILA, all-main December 11.
Run submit_dual_all_main_no_ila_20261211.sh, not the debug commands below.
See ../htg940/README.txt for exact current pins and output directory.

Historical build: all-main dual-MCU endpoint debug, December 10, 2026
================================================================
Use submit_dual_all_main_ep_debug_20261210.sh at the repository root.
Two ILAs, ep_pie_ila and ep_core_ila, each 4096 samples, native 60 MHz
PIE and hclk respectively. Full Core/crypto and both MCU/MCI/ROM pairs.
PIE: 23 probes / 102 bits. Core: 38 probes / 605 bits.
No VIO, forced PHY mode, forced PLL, reset override or TR/toggle fix.
Source selections and integration notes: ../htg940/README.txt and
../htg940/submodule_pins.json. USB main is 31610d28 (not PR157).
The older debug profiles and instructions below are historical.

Build and outputs
-----------------
Entry: run_dual_ila.tcl DUAL_MCU EP_DEBUG_ILA IMPLEMENT
BUILD_NAME=build_full_dual_all_main_ep_debug_20261210
The guarded submit script checks pins/patches and refuses an existing output.
Nothing is submitted by source preparation; run the submit script manually.
Output below hw/fpga/htg940_usb_min_ila:
  build_full_dual_all_main_ep_debug_20261210/
    caliptra_htg940_project.runs/impl_1/
      htg940_board_top.bit
      htg940_ep_debug_ila.ltx
      htg940_board_top.mmi
      htg940_timing_summary.rpt
      htg940_drc.rpt
Load only the matching BIT/LTX pair from this implementation. ROM patching
preserves probe placement; patch intended ROMs, not the placeholder images.
ILA routing can change timing. A generated BIT does not imply timing closure.
preflight_ep.tcl performs RTL elaboration without launching implementation.
The full build fails before implementation if probes or native clocks are
missing/ambiguous or clock periods are not 60 MHz. It verifies exactly 2 ILAs.
Validation: 60 applicable tests passed, one existing board simulation skipped;
four inherited obsolete-PHY diagnostic tests excluded. Actual Vivado RTL
preflight passed all 61 probes, both native pins, full dual-MCU/Core/crypto
hierarchy and 11 USB bindings. Full synthesis/implementation is not submitted.
Preflight log: ../htg940_ep_debug_preflight_28ep.console.log

Probe map
---------
ep_probes.tcl is the ordered schema: per domain, entries become probe0,1,...
Only build-local copies of usb_pie, shared usb_dma and compound structure
gain marked observation aliases. Removing the alias blocks reproduces the
original source. No functional USB source is edited for instrumentation.
Probe signal names begin htg_ep_; schema labels below omit that prefix.

PIE ILA (usb_pie_1):
  device[1:0]: internal selection 0=hub, 1=DEV0/MCU0, 2=DEV1/MCU1;
    these are not host-assigned USB addresses.
  address[6:0], endpoint[3:0], direction (0=OUT,1=IN), setup.
  pid[3:0], new_pid, ignore_data; current and next packet FSM state[5:0].
  rxdata[7:0]; rx_flags[2:0]={rxerror,rxactive,rxvalid}.
  txdata[7:0]; tx_flags[1:0]={txready,txvalid}.
  ep_flags[6:0]={valid,active,disabled,toggle,stall,iso,txdata_valid}.
  ep_nbytes[14:0], ep_maxpacket[1:0], ep_req.
  rx_nbytes[11:0], data_events[1:0]={rxdatavalid,txdata_fetched}.
  completion[3:0]={endtransfer,success,error,sentNAK}, error_type, reset_n.
  Bytes are internal normalized packet-path observations, not analog or
  direct ULPI pin samples. PID needs its accompanying validity/state.
  Current enum positions: 12=TX ACK, 14=TX NAK, 16=TX STALL, 18=TX NYET,
  20=wait OUT DATA PID, 24=IN data, 29=wait host IN handshake.
  Other FSM states follow the exact pinned usb_pie declaration.

Core ILA (u_hub_compound and usb_dma_1):
  device[1:0] is synchronized device ownership; skip_owner[1:0] packs
    {skip_ongoing,skip_device}, skip_device=0/1 for DEV0/DEV1.
    During skip handling use skip_owner, not the last packet's device.
  ahb_selected distinguishes hub-owned work from software-device RAM.
  dev0_toggle/dev1_toggle[29:0]: EPTOGGLE values; EP1 OUT/IN bits 2/3.
  Both devices' bufinuse and skip masks; dev0_events/dev1_events[3:0]
    ={clear_toggle,set_toggle,set_int,usb_irq}.
  Per-device CSR addr[3:0] is HADDR[5:2]; EPTOGGLE 0x34 appears as 0xD.
  csr_ctrl[7:0]={hsel,hwrite,htrans[1:0],hreadyin,hreadyout,hresp[1:0]}.
  csr_wdata/rdata[31:0]. Address/control and data are different AHB phases:
    accept selected active addresses with HREADYIN high, then associate
    data/response with that address, allowing waits, not the current HADDR.
  Shared DMA state[3:0]: 0=idle,1=read skip,2=read EP info,3=check,
    4=fetch IN,5=wait OUT,6=skip update,7=update,8=wait end/no update.
  req, endpoint, direction, physical_ep (2*EP+direction);
    config_addr, word_number, mem_addr[31:0],
    mem_ctrl[2:0]={req,gnt,write}, mem_rdata/wdata[63:0], word_enable[1:0].
  Interpret RAM data only with req+gnt and the relevant DMA state/address.
    Config address bit 2 chooses low/high 32-bit lane within the 64-bit
    RAM beat; word enables identify lanes written. Capture both the initial
    EP-entry read and retirement writeback, not arbitrary payload words.
    Per 32-bit EP entry: ACTIVE31, D30, stall29, TR28, RF/TV27, T26,
    NBytes25:11, offset10:0 for this fixed C_DALB=17 build.
  ep_flags[7:0]={valid,active,disabled,stall,periodic,rf_tv,
    ratefeedbackmode,epinfo_sync_toggle}; ep_nbytes[14:0].
  completion[3:0]={endtransfer,success,sentNAK,set_int},
    toggle_actions[1:0]={clear,set}, rx_nbytes, data_events and reset_n.
  This is ONE shared DMA, not one engine per MCU. Match device/skip owner
    to every EP read/update and distinguish firmware CSR accesses per port.
  Probe widths target the FPGA wrapper's C_DEVx_NBPHYSEP=28 configuration
    (30 toggle/mask bits including EP0), not the IP default of 14, and
    64-bit RAM. Another configuration requires schema/preflight updates.

Capture procedure and limits
----------------------------
1. Use identical firmware except TR for the comparison; keep T=1, RF/TV=1
   for the regular interrupt endpoint. Start each TR=0/TR=1 run with fresh
   reset/re-enumeration and record EP entries plus EPTOGGLE.
2. Arm both ILAs before issuing the host transaction. For initial OUT, PIE:
   endpoint=1, direction=0, device=1 or 2, ep_req=1. Use a pre-trigger region
   (for example 1024 samples) to retain token decoding.
   Core: endpoint=1, selected device=1 or 2, state=2 (READ_EPINFO),
   mem_ctrl=0b110 (accepted read). Include pre-trigger history.
3. If IN is delayed beyond the capture window, rerun with direction=1
   triggers to inspect IN arming, data and ACK/completion separately.
   For an unexpected handshake, trigger PIE endpoint=1, state=18 (NYET)
   or 14 (NAK). Use ignore_data, expected toggle and received DATA PID
   to distinguish data-toggle handling from an unarmed endpoint.
4. Compare the raw TR/RF-TV/T fields fetched by DMA, toggle_actions,
   both EPTOGGLE vectors, PIE ep_flags.toggle, the received PID and
   completion/IRQ/writeback. In the reported working TR=0 case,
   EPTOGGLE went 0x3 -> 0x7 -> 0xF across OUT and IN.
5. Storage qualification is enabled in the cores, but defaults to all
   samples until configured in Hardware Manager. At 60 MHz, 4096 continuous
   samples span only 68.27 us, NOT 1 ms polling or a 5 s timeout.
   Optional sparse captures can qualify on ep_req/new_pid/completion
   (PIE) or memory grants/CSR transfers/completions (Core); this omits idle
   and intervening cycles and cannot preserve exact elapsed time.
   Prefer continuous captures of a single transaction for cycle analysis.
6. There is no cross-trigger or common timestamp between the native-clock
   ILAs. They are asynchronous even though both nominally run at 60 MHz.
   Correlate by device/endpoint/direction/data and transaction order,
   not by matching sample indices. Separate triggers need not correspond
   to the same retry if configured/armed late.
7. The supplied host reproducer does ONE OUT->IN then exits. No second OUT
   is expected. Capture both devices separately before continuous stress.

Historical profile selection
============================

Historical dual-MCU main-only selection: December 5, 2026
===========================================
SS main cba59173; USB2 main ed2f0b81, the SS parent gitlink.
No extra PR overlays; existing ULPI-only wrapper portability overlay retained.
Merged PR130 is included in main, explicitly confirmed for this build.
Same dual MCU, 60 MHz core/AXI, 41 probes, depths and trigger limitations.
Preflight checks the five new PR145 synchronizers and existing mux/captures.
Run submit_main_20261205.sh from the repository root.
BUILD_NAME=build_full_dual_main_usb_main_20261205
Patch intended MCU ROMs after implementation; input firmware is placeholder.
28 debug tests and actual Vivado RTL preflight passed, including all nine
USB binding checks, all 41 probes and both native clock pins.

Historical PR131/141/142/143 selection: December 4, 2026; NO PR130
===========================================================
SS main c88b807c; USB2 main 653d8962.
Exact PR heads and recursive pins: ../htg940/submodule_pins.json.
Use DUAL_MCU LPM_ILA
BUILD_NAME=build_full_dual_main_usb_pr131_141_142_143_20261204.
Run submit_pr131_141_142_143.sh at the repository root.
The same 41 probes, native clocks, depths and trigger limitations remain.
PR130 is excluded; hub implementation/descriptor remain identical to main.
Main includes PR136 and PR144. Preflight additionally checks that the new
u_pie_clk_mux instance is bound, alongside the PR116 synchronizer instances.
No VIO or forced PLL/mode/reset overrides are introduced.
Patch the intended ROMs after implementation; firmware inputs are placeholders.
Validation passed: 28 debug tests and real dual-MCU RTL preflight, including
the new clock mux binding, all 41 probes and both native clock pins.
The FPGA wrapper drops the obsolete SS PR1566 ULPI DDR select connection.

Historical PR141-only LPM/wake debug selection: December 3, 2026
=========================================================
caliptra-ss main: 6a75be4e51fb3313ce45c52430a0a26a57785cd1
USB2 main: 2455fe49b4663561813095bf7e9235728ddc4505
PR141 patch head: 38cbef2540803272748215c158fb16ac5e67dd75 (draft)
Use DUAL_MCU LPM_ILA BUILD_NAME=build_full_dual_main_usb_pr141_20261203.
Use submit_pr141.sh at the repository root.
The same 41 probes, native clocks, depths and trigger limitations are retained.
Only PR141's PR-only diff and the required ULPI-only wrapper are overlaid.
No PR130, PR142 or PR131 overlays are selected.
Merged PR136 is already present in USB2 main, not a separate overlay.
No VIO, forced PLL_ON, PHY-mode override or reset override is selected.
See ../htg940/README.txt and submodule_pins.json for exact patch provenance.
Patch the desired ROMs after implementation; copied inputs are placeholders.

Historical PR130 LPM/wake debug selection: December 3, 2026
=====================================================
caliptra-ss main: 6a75be4e51fb3313ce45c52430a0a26a57785cd1
USB2 main: 9ba543f63800f3f86a251bf7b82b4d80d660783c
PR130 patch head: 87a5959ff9c8c49d526440090362bb2ad7dd0970
Use DUAL_MCU LPM_ILA BUILD_NAME=build_full_dual_main_usb_pr130_20261203.
Use submit_pr130.sh at the repository root, not the historical commands below.
The 41-probe instrumentation and native clocks/depths are retained.
PR130 modifies the underlying hub behavior; aliases remain observation-only.
There is no new LPM-token trigger in the hub ILA and no cross-trigger wiring.
No separate PR136 patch, VIO, forced mode or reset override is selected.
See ../htg940/README.txt and submodule_pins.json for exact patch provenance.
Patch the desired ROMs after implementation; copied inputs are placeholders.

Historical PR136 LPM/wake debug selection: December 2, 2026
=====================================================
caliptra-ss main: 6a75be4e51fb3313ce45c52430a0a26a57785cd1
USB2 PR136 head: a4f5f362dfb19123073c57879cab5adedd50edfc
Core RTL remains the subsystem pin 3b1c6546e6676d4fb3fd2886e721fba47848e00a.
Use DUAL_MCU LPM_ILA BUILD_NAME=build_full_dual_main_usb_pr136_20261202.
The submit_pr136.sh entry point at the repository root selects this build.
The profile, probe schema, clocks and depths below are unchanged from 73.
Only the selected upstream subsystem and USB2 revisions are refreshed.
Existing ULPI-only capability and FPGA portability overlays are retained.
No VIO, forced PLL_ON, PHY-mode override or reset override is selected.
Use htg940_lpm_wake_ila.ltx from this exact implementation with its BIT.
The copied firmware inputs remain placeholders; patch ROMs before use.

Historical paired LPM/wake debug selection: December 2, 2026
================================================
caliptra-ss main: 3b177cc6d3d1ef5dc8fac1296238a202ed6aae26
USB2 exact commit: 3df6b7118ee6a825a6a3e1e00959679995737442
Use DUAL_MCU LPM_ILA BUILD_NAME=build_full_dual_3df6_wake_20261202.
The paired USB2-main workspace uses the same subsystem and debug sources,
with USB2 6950a0bdde8f9fec777a70d2db254e0f4ebcf6c7 instead.
Neither build adds a PR116 patch or forces PLL_ON, PHY mode or resets.

Both use folder 72's native clocks/depth, expanded to 41 probes:
  lpm_pie_ila: 11 probes, pie_clk, 4096 samples
  lpm_hub_ila: 30 probes, hclk, 4096 samples
The original 22 LPM probes retain their per-core order. The hub ILA adds
set_clock_on_ulpi and EVERY input of its RTL predicate:
sys_donotwakeup_n, usbreg_pll_on, dp_s, dp, dm_s, dm,
sync_usbreg_dev_connect, usb_dev_connect, usbreg_phy_mode, phy_mode,
sys_dev_wakeup_n, ulpi_int_lp, usbreg_phy_start and reset_n.
It also captures hresetn and all three OR sources of usbreg_pll_on:
hub_pll_on, dev0_usbreg_pll_on and dev1_usbreg_pll_on.
See lpm_probes.tcl for aliases and probe order. These are observation-only
build-local aliases; no functional clock/reset/wakeup logic is changed.

The saved profile is LPM_WAKE_ILA_DUAL_4096; older LPM builds cannot be
resumed as this profile. Use the NEW matching htg940_lpm_wake_ila.ltx.
For wake investigation, use hub-ILA immediate capture or a rising-edge
trigger on htg_lpm_set_clock_on_ulpi; trigger position 2048 (50%).
Raw asynchronous inputs are hclk snapshots, not synchronized events.
This capture cannot guarantee observation of a short asynchronous pulse.
PIE capture still requires pie_clk running. If it stops, use the hub ILA.
No clock-activity counter was added; a sampled clock level is not proof
that a clock is running. Both ILAs have independent, unaligned triggers.
sys_donotwakeup_n and sys_dev_wakeup_n are tied high by the subsystem;
constant probe values are expected, not evidence that the ILA is broken.
Pin existence/widths are checked in RTL preflight; synthesized probe
retention and native clock periods are checked before implementation.
Firmware inputs keep the copied firmware_dual_main_pr116_20261130 name.
See preflight_lpm.tcl and test_boot_flow_probes.py for validation.

Historical dependency selection: December 1, 2026
=============================================
caliptra-ss main: c28d15b46e4d86b2c52eefb3c47b9a86c38f765c
USB2: 3df6b7118ee6a825a6a3e1e00959679995737442
The supplied 39-character USB2 prefix resolves to the full SHA above.
No separate PR116 patch is applied; the selected commit is used directly
with only the existing ULPI-only wrapper capability overlay.
Core and other dependency pins are unchanged in submodule_pins.json.
Use DUAL_MCU LPM_ILA BUILD_NAME=build_full_dual_usb3df6_lpm_20261201.
The firmware_dual_main_pr116_20261130 directory name is retained for the
copied firmware inputs; it does not select dependency revisions.

LPM debug profile (isolated workspace)
=====================================

Use DUAL_MCU LPM_ILA instead of DUAL_MCU USB_PHY_ILA, with a fresh
BUILD_NAME=build_full_dual_usb3df6_lpm_20261201. Dependencies are selected
above; firmware inputs are copied from the previous build. No functional USB
logic, PHY-mode selection or reset behavior is changed.

This profile replaces the old PHY ILA with exactly two 4096-sample ILAs:
  lpm_pie_ila: 11 probes on usb_pie_1/pie_clk
  lpm_hub_ila: 11 probes on usb_app_hw_hub_1/sys_clk (hclk)
The debug hub uses the free-running 60 MHz Core BUFG. The schema and
probe order are in lpm_probes.tcl. All three VHDL sources are instrumented
only in generated build-local copies, including the five two-bit
hub-port change/status vectors. Original dependency files are untouched.
Widths, clock pins and clock periods must resolve before ILA insertion;
missing probes stop the build rather than producing a partial capture.
The output probes file is htg940_lpm_ila.ltx; use only the matching BIT.

PIE capture: set trigger position to 2048 (50%) and configure
htg_lpm_dbg_lpm_token rising edge. This marks the validated extended-token
FSM state USB_PROT_EXT_TOKEN_WF_EOP. htg_lpm_dbg_lpm_nyet additionally
requires rxactive=0 and the actual RTL NYET predicate. The six-bit FSM
probes encode t_packet_handling_state'pos: EXT_TOKEN_WF_EOP=36,
WF_TX_NYET_HANDSHAKE=17, WF_TX_STALL_HANDSHAKE=15,
WF_TX_ACK_HANDSHAKE=11. This is debug encoding, not synthesis encoding.
linkstate_r is the received token's requested link state, NOT a monitor
of the device's current power state.

Hub capture: set trigger position to 2048 and trigger on
htg_lpm_hub_epin_enable_buffer rising edge to investigate pending-data
assertion, or use immediate capture to inspect an already-stuck value.
The two ILAs have independent triggers and are not time-aligned.
Do not compare their sample indices as simultaneous observations.
PIE capture can stop filling if its native clock stops during L1;
the independently clocked hub capture/debug hub remains available.

Despite its name, sync_usbreg_lpm_nyet is a direct passthrough in the
selected usb_synchronizer.m.vhdl, not a registered synchronizer. Its
core-domain sample is a source-side snapshot; the PIE probe shows the
value sampled at the consumer. hub_dev_status_change is tied to zero in
this RTL; all variable EPIN pending causes are in the requested vectors.
These probes diagnose a response decision, not proof of a transmitted
wire-level handshake. No NYET root cause is asserted before capture.

Package/RTL preflight is available via:
  vivado -mode batch -source htg940_usb_min_ila/preflight_lpm.tcl
This elaborates all aliases but does not replace post-synthesis probe
validation or routed timing checks. Run from hw/fpga.

Historical baseline: dual MCU / main dependencies plus USB2 PR116
==========================================================

Use ../htg940/README.txt for this branch's dependency pins and build command.
DUAL_MCU USB_PHY_ILA selects two MCU/MCI pairs and the full Caliptra Core,
one usb_phy_ila with 30 probes and 1024 samples at 120 MHz, plus dbg_hub.
USB2 main 28a5145d plus PR116 head 2eea7a4e is selected by the checked patch
manifest. caliptra-ss main 7709a1dd supplies the subsystem and recursive Core.
No forced mode, direct clock or additional reset override is selected.
ULPI-only hardware retains upstream capability-controlled PHY_MODE behavior.

The following inherited alternate-profile reference is historical context,
not the current branch's build selection.

HTG940 build profiles and dual-ILA reference
==========================================

This historical directory name does not select an MCU-only design.
The supported flow is the full HTG940 system at 60 MHz core, external
60 MHz ULPI and separately generated 120 MHz I3C, with two ILAs.
Start with ../README.md for the diagram, current build command, address
map and required external firmware inputs.

Current branch: htg940_dual_mcu_shared_usb
Current dual-MCU build selection: DUAL_MCU FORCE_ULPI_MODE
Both flags must be passed explicitly; neither is enabled by default.

Dual-MCU profile
----------------
DUAL_MCU adds MCU1/MCI1 for DEV1, keeping MCU0/MCI0 for DEV0 and common
hub/PHY initialization. There is one Caliptra Core, one USB compound,
one hub/PIE, one USB3320 PHY and the existing shared OTP/lifecycle/I3C.
The dual-MCU generator changes no USB/ULPI sources or mode selection.

Generated subsystem instances:
  mcu0 / mci0
  soc_controller.mcu1 / soc_controller.mci1
MCU1 has private CPU memories, MCI SRAM, ROM-patch SRAM, mailboxes and
local reset/halt loops. It receives DEV1's USB IRQ. Its MCI observes real
shared lifecycle/OTP completion/status without driving shared control.
MCU1 JTAG is inactive. No additional MCU1 UART logging is introduced.

MCU1 IFU/LSU/system AXI managers connect to S05/S06/S07 of the common
arbitrated main fabric. That fabric has 8 inputs and 16 outputs. A 1-to-3
M15 branch serves firmware flash, MCI1 and MCU1 ROM: SmartConnect above
16 outputs forces a single-manager topology. The USB bridge is unchanged.

Existing addresses are preserved. Added windows:
  MCI1:     0xA9000000 .. 0xA9FFFFFF
  MCU1 ROM: 0xB0060000 .. 0xB007FFFF (also MCU1's reset vector)
MCU1 AXI USER is 2. MCI1 SoC-configuration USER is 1.

Shared USB ownership is a firmware contract, not an AXI permission
boundary. MCU0 must initialize common hardware and leave DEV1 available.
MCU1 must use its own MCI base/reset vector and must not repeat shared
hub/PHY initialization. Coordinated firmware is not supplied here.

MCU1 ROM is zero-filled as a patchable MMI placeholder, not a boot image.
Before programming, use ../htg940_update_roms.py with matching new BIT/MMI
and --core-rom <core.bin> --mcu-rom <mcu0.bin> --mcu1-rom <mcu1.bin>.
MCU1 uses mcu1_rom; existing Core and MCU0 MMI names are retained.

Full build entry point
---------------------
Use ../htg940/run_full.tcl after preparing the pinned dependencies.
From the repository root, with Vivado on PATH:

  vivado -mode batch -source hw/fpga/htg940/run_full.tcl \
    -tclargs DUAL_MCU FORCE_ULPI_MODE \
    BUILD_NAME=build_full_dual_mcu_shared_usb \
    FW_IMAGE_DIR=/absolute/path/to/writable/firmware IMPLEMENT

The firmware directory must contain caliptra_rom.bin (98304 bytes),
mcu_rom.bin (131072 bytes, MCU0) and flash_image.bin (at most 2 MiB).
MEM/COE generation writes into that directory. Firmware and generated
FPGA outputs are not committed.

Always use a fresh BUILD_NAME=build_full_<suffix>. DUAL_MCU is not
compatible with MCU_USB_ONLY. MCU-only preparation helpers are not part
of this source handoff. Keep the full-system profile.

Without DUAL_MCU, the existing single-MCU build is preserved.
run_dual_ila.tcl is the low-level entry point; for a Gitless source
snapshot it accepts VERSION=<1-to-8 hexadecimal digits>. The frozen
snapshot value 52a124ef identifies the old FPGA version, not the new
branch commit or provenance. Use run_full.tcl for a prepared Git clone.

Outputs are under build_full_<suffix>/caliptra_htg940_project.runs/impl_1/:
  htg940_board_top.bit
  htg940_board_top.mmi
  htg940_usb_dual_ila.ltx
The full build must be submitted by the user. Source preparation does
not submit a scheduler job or program the FPGA.

Resume/restart guards
---------------------
The November 15 MCI isolation correction requires a fresh synthesis.
The first dual-MCU implementation failed DRC MDRV-1 because MCI1 reused
MCI0's AXI interface and final security-state output. MCI1 now uses its
own AXI connection and all its outputs are local. SRAM/patch/mailbox
interfaces have unique names and are declared before use to avoid
binding to parent MCU0 memory interfaces. Regression tests and
full-package SV driver analysis check the corrected isolation.
Do not RESUME/RESTART_IMPL an old synthesized checkpoint for this fix.
USB/ULPI and shared read-only lifecycle/OTP inputs are unchanged.

RESUME and RESTART_SYNTH preserve existing outputs and require matching
60 MHz clock, ULPI profile and MCU count. htg_phy_mode.txt records PHY
selection; htg_mcu_count.txt records the added pair. Missing MCU-count
markers mean one MCU. Never resume an old build as a dual-MCU project.
RESTART_SYNTH also requires the explicit HTG_SYNTH_RESTART_ARCHIVE path.
RESTART_IMPL requires RESUME IMPLEMENT.

Forced-ULPI profile (current)
----------------------------
FORCE_ULPI_MODE modifies only generated compound RTL. The hub's mode
output is disconnected and usbreg_phy_mode is tied to 1 from reset.
Existing clock/reset logic and mode-register readback remain unchanged.
The core ILA mode probe sees the forced effective mode. The hub register
bit still reports software's requested value, not that forced connection.
This profile requires a separate full BUILD_NAME.
Without either ULPI flag, the existing register-controlled mode remains.

Software-selected startup experiment (optional)
-----------------------------------------------
SOFTWARE_ULPI_STARTUP is mutually exclusive with FORCE_ULPI_MODE.
It requires ULPI-only hardware, with C_ULPI_SUPPORT enabled and UTMI off.
The hub retains software control of ULPIDEBUG.PhyMode bit 31.
PIE uses the external ULPI clock directly. Its two-edge local reset
synchronizer is held until hresetn AND (PhyMode OR testmode) is high.
Configuration/AHB register resets and physical PHY reset are unchanged.
testmode is the existing scan/DFT input, not a USB scratch-test mode.

This experiment supports selecting ULPI at boot, not mode switching
during active transfers. Clearing PhyMode reasserts local USB reset.
Firmware must retain bit 31 in subsequent ULPIDEBUG writes. The PHY
must provide the external clock for reset release and progress.
The core ILA appends htg_pie_reset_n and the synchronized PIE reset.
This does not prove a root cause, safe arbitrary clock switching,
enumeration or recovery. It is not the selected forced-ULPI profile.

Debug and optional timing tools
-------------------------------
Only two ILAs are inserted. The ULPI-clock ILA covers physical data,
DIR/NXT/STP, output enable, PHY transaction state and access completion.
The core ILA covers common hub PHY controls, synchronized readback,
clock/reset requests, external-clock heartbeat and PHY reset signals.
The heartbeat only proves activity while its subsystem reset is released.
FPGA reset-output probing does not measure voltage at the daughtercard.
Use the new LTX matching the programmed BIT; old probe indices differ.

optimize_routed_timing.tcl accepts INPUT_ROUTED_DCP NEW_OUTPUT_DIRECTORY.
It preserves the source and timing constraints, applies physical/routing
optimization and collects setup/hold/CDC/DRC/clock/I/O reports.
It generates no bitstream. Passing slack alone is not full qualification.
The output directory must not exist; failing timing retains reports and
the candidate checkpoint with a failing status.

generate_debug_candidate.tcl accepts the same two arguments. It can write
a TIMING_FAILED_DEBUG_ONLY BIT/MMI/LTX from the supplied checkpoint,
without relaxing timing constraints or DRC severities. Such output is
diagnostic only and is not a timing-qualified fix. ROM contents are
inherited and must be patched/verified separately. It does not program
hardware.

Checks
-------
  python3 -m unittest hw.fpga.htg940.test_fpga_integration
  python3 -m unittest discover -s hw/fpga/htg940_usb_min_ila -p 'test_*.py'

Dual-MCU source tests, SV elaboration and Vivado block-design/address-map
checks passed. SV elaboration treats unchanged USB VHDL as external.
Full dual-MCU synthesis, timing/resource closure, three-ROM MMI generation
and actual USB enumeration/recovery require separate validation.
