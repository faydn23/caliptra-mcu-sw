# HTG940 dual-MCU pipeline handoff

This flow builds the full HTG940/XCVU13P system with two MCU/MCI instances,
one Caliptra Core, one shared USB compound/PHY, 60 MHz Core/MCU clocks and
120 MHz I3C. It does **not** insert ILAs, a debug hub, VIO, or debug aliases.
Existing UART log/entropy control and physical ULPI IOBUFs are retained.
It is a standalone Vivado entry point for an existing internal pipeline;
no GitHub Actions runner, scheduler submission, or board programming is added.

## HTG940 dual-MCU architecture

**This is HTG940, not VCK190.** There is no ARM processing system or
PetaLinux in this build. The legacy diagram in the parent FPGA guide applies
only to VCK190/Versal.

```mermaid
flowchart TB
    PC["Host PC / UART control and logs"]
    subgraph FPGA["HTG940 / XCVU13P - dual MCU, no ILAs"]
        UART["UART entropy/reset control<br/>and existing log bridge"]
        subgraph PAIR0["MCU0 subsystem"]
            MCU0["MCU0 + MCI0"]
            MEM0["Private MCU0 SRAM"]
            MCU0 --- MEM0
        end
        subgraph PAIR1["MCU1 subsystem"]
            MCU1["MCU1 + MCI1"]
            MEM1["Private MCU1 SRAM"]
            MCU1 --- MEM1
        end
        FABRIC["System interconnects"]
        ROM0["MCU0 ROM<br/>0xB0040000 / 128 KiB"]
        ROM1["MCU1 ROM<br/>0xB0060000 / 128 KiB"]
        CORE["One Caliptra Core<br/>with Core ROM"]
        USB["One shared USB compound<br/>Hub + DEV0 + DEV1"]
        OTHER["Shared wrapper / OTP / LCC / I3C"]
        CLOCKS["Board clock generation<br/>Core/MCU: 60 MHz<br/>I3C: 120 MHz"]
        MCU0 <--> FABRIC
        MCU1 <--> FABRIC
        FABRIC --- ROM0
        FABRIC --- ROM1
        FABRIC <--> CORE
        FABRIC <--> USB
        FABRIC <--> OTHER
    end
    PC <--> UART
    USB <--> PHY["External ULPI PHY"]
    PHY <--> HOST["USB host / test PC"]
```

This is a logical block diagram, not an exhaustive wiring or pinout drawing.
Clock, reset, interrupt and log connections are omitted for clarity.
MCU1 is an additional MCU/MCI with its own memories and local control
connections, not a second complete Caliptra subsystem. The USB compound,
external PHY and Caliptra Core remain single shared instances.
The UART bridge retains the existing MCU0/Core log path; the figure does not
imply a separate MCU1 UART log channel.

MCU0 ROM is initialized from the supplied firmware. MCU1 ROM is initially
a zero-filled placeholder and must be patched before programming, as described
below. This no-ILA profile produces BIT/MMI, not an LTX probe file.

## Build and firmware flow

```mermaid
flowchart TD
    MAIN["Official caliptra-ss main<br/>or recorded subsystem SHA"] --> RESOLVE["prepare_ci.py --resolve"]
    RESOLVE --> PINS["Exact recursive dependency pins<br/>including subsystem-pinned USB2"]
    PINS --> OVERLAYS["Three required HTG940 portability overlays"]
    OVERLAYS --> MANIFEST["Resolved source manifest"]
    MANIFEST --> BUILD["run_ci.tcl<br/>HTG940 dual MCU / no ILAs"]
    FW["External Core ROM, MCU0 ROM<br/>and flash image"] --> BUILD
    BUILD --> CHECK["PREFLIGHT=TRUE<br/>Package and RTL elaboration only"]
    BUILD --> FULL["Default path<br/>Synthesis and implementation"]
    FULL --> BIT["Matching BIT + MMI<br/>and timing / DRC reports"]
    BIT --> PATCH["htg940_update_roms.py"]
    ROMS["Intended MCU0 and MCU1 ROMs"] --> PATCH
    PATCH --> READY["ROM-patched BIT<br/>Board validation still required"]
```

The preflight and full-build boxes are alternative modes. Preflight alone
does not produce a BIT/MMI. Neither path submits a scheduler job or programs
the board.

## Requirements

- Linux, Git, Python **3.10+**, `patch`, `sed`, and Vivado with XCVU13P device
  support. The proven lab version is Vivado **2025.1_rel2**.
- A licensed machine with sufficient memory. Previous dual-MCU debug builds
  consumed about 49 GiB; allocate headroom (the lab requests 168 GiB).
- Network access to the official subsystem and its recursive Git dependencies.
- A fresh checkout/workspace per resolved source selection.
- External firmware inputs in an absolute, writable directory:
  `caliptra_rom.bin` (96 KiB), `mcu_rom.bin` (MCU0, 128 KiB), and
  `flash_image.bin` (at most 2 MiB). Converters write MEM/COE files there.
  Supply inputs through your pipeline's existing artifact mechanism; no ROMs,
  firmware, generated images, or tool licenses are published in this repository.

## 0. Check out the HTG940 branch

```bash
git clone --branch htg940-fpga_dual_mcu \
  https://github.com/faydn23/caliptra-mcu-sw.git htg940-fpga
cd htg940-fpga
```

The preparation step below initializes the subsystem dependencies; a recursive
clone is not required.

## 1. Resolve official main once

From the repository root, with the intended Python interpreter on PATH:

```bash
python3 hw/fpga/htg940/prepare_ci.py --resolve \
  --manifest /absolute/artifacts/resolved_sources.json
```

This fetches **official `chipsalliance/caliptra-ss` main**, resolves it to a
specific SHA, checks out **its exact recursive dependency pins**, then applies
only the required HTG940 overlays:

- Fuse access-table syntax workaround for Vivado.
- Core AES explicit bit-slice syntax workaround for Vivado.
- USB wrapper capability selection: ULPI enabled, UTMI disabled.

It does **not** select USB2 main, PR130, or PR136 independently. It preserves
whatever USB2 revision the selected subsystem pins. If a local overlay no
longer applies after upstream changes, preparation fails explicitly rather
than silently dropping it.

The manifest records every resolved dependency SHA and patch checksum. Archive
it with the BIT/MMI, firmware hashes, tool version and build log. A second
resolve refuses an existing manifest or dirty dependencies. Do not run
`git submodule update` after overlay application.

For reproducibility, a fresh checkout can resolve a recorded subsystem SHA:

```bash
python3 hw/fpga/htg940/prepare_ci.py --resolve \
  --ss-ref <recorded-caliptra-ss-sha> \
  --manifest /absolute/artifacts/resolved_sources.json
```

Subsequent checks do not fetch or advance branches:

```bash
python3 hw/fpga/htg940/prepare_ci.py --check \
  --manifest /absolute/artifacts/resolved_sources.json
```

## 2. Run Vivado

The pipeline should invoke Vivado directly; no `submit`, Docker, or site-specific
paths are embedded in the build entry point:

```bash
vivado -mode batch \
  -log /absolute/artifacts/htg940.log \
  -journal /absolute/artifacts/htg940.jou \
  -source "$PWD/hw/fpga/htg940/run_ci.tcl" \
  -tclargs OUTPUT_DIR=/absolute/artifacts/htg940_build \
  FW_IMAGE_DIR=/absolute/firmware \
  SOURCE_MANIFEST=/absolute/artifacts/resolved_sources.json JOBS=4
```

`OUTPUT_DIR` and its sibling `<OUTPUT_DIR>_constraints` must not exist.
The entry point verifies the resolved sources, removes saved debug commands
from a build-local board XDC while preserving pin/timing constraints, generates
the dual system, synthesizes, rejects debug cores, and implements the BIT.
The original Versal entry point is not used for HTG940.

For package/block-design generation and mixed-language RTL elaboration only,
use a fresh output directory and append `PREFLIGHT=TRUE`. This verifies both
MCU/MCI pairs, MCU1 ROM, Caliptra Core and USB bindings without launching FPGA
synthesis/implementation. It does not establish routed timing closure.

## Artifacts and ROM patching

Keep the following together:

```text
htg940_build/resolved_sources.json
htg940_build/htg_profile.txt
htg940_build/caliptra_htg940_project.runs/impl_1/
  htg940_board_top.bit
  htg940_board_top.mmi
  htg940_timing_summary.rpt
  htg940_drc.rpt
```

There is **no LTX** in this no-ILA profile. MCU1 ROM is initially a zero-filled,
patchable placeholder. Do not program until the intended MCU1 ROM is patched;
if other supplied inputs were placeholders, patch those too.

```bash
python3 hw/fpga/htg940_update_roms.py \
  --bit /absolute/impl_1/htg940_board_top.bit \
  --mmi /absolute/impl_1/htg940_board_top.mmi \
  --mcu-rom /absolute/mcu0_rom.bin --mcu1-rom /absolute/mcu1_rom.bin \
  --out /absolute/artifacts/htg940_patched.bit --dry-run
```

Then replace `--dry-run` with `--updatemem /absolute/Vivado/bin/updatemem`.
Add `--core-rom` only when intentionally replacing Core ROM. Never mix a BIT
and MMI from different implementations. Patching does not establish boot or USB
correctness. The build does not modify MCU firmware or automatically enable LPM.
Inspect the reports: successful bitstream generation is **not** timing closure.
Earlier lab builds had timing violations despite successful enumeration.

## Focused checks

After source preparation:

```bash
cd hw/fpga/htg940
python3 -m unittest test_ci
```

Validation on Vivado 2025.1_rel2 passed source-pin/overlay verification,
all six focused tests, and mixed-language RTL preflight for both MCU/MCI
pairs, MCU1 ROM, Caliptra Core and USB. Elaboration reported zero errors,
504 warnings and 160 critical warnings; this is not a warning-clean build.
Full FPGA synthesis, implementation, timing closure and board operation have
not been validated for this no-ILA entry point.

The original Versal entry point remains available, but its workflow was not
revalidated. The imported HTG940 source/packaging adaptations are shared and
need hardware validation before treating this handoff as a release-quality
FPGA platform.
