# Gaokun3 UniXNU device repository

This is the format 2 device-repository scaffold for the MateBook E Go research
target. It is intentionally marked as an example while its source and hardware
inputs are incomplete. The full `unixnu release` path must not package it in
this state. The diagnostic GitHub Actions workflow deliberately overrides the
example guard to build only a minimal native kernel and DarwinBoot chain.

The project-level target remains iPadOS. The selected profile is
`ipados-17.7.11-21H461`, whose UniXNU profile uses plain arm64 and XNU
`10063.141.1`. The board selects 16 KiB CPU page tables based on same-SoC
SC8280XP references. TGran16 and EL2 checks remain necessary on the target
before boot validation.

## Build and hardware status

- `feeds.toml` resolves the local `soc/sc8280xp` source for the DTS-backed
  CPU, GICv3, and timer. The external SC8280XP component reference is
  recorded in `soc/sc8280xp/soc.toml` and remains under review.
- The iPadOS 17 plain arm64 profile avoids the arm64e PAC key and instruction
  path. The selected 16 KiB page mode requires TGran16. Core-source references
  support this choice, while the target per-core register and EL2 checks remain
  uncollected.
- A Gaokun3 Android UEFI boot-manager reference is available at
  `upstream/gk3boot-e4c9cf0de8fc50eab8e87ecc3fa859c1477ebae2`. It hands off
  Android/Linux through the Linux EFI Stub. UniXNU firmware integration with
  DarwinBoot and UniXNUDxe, including DSC/FDF entries and a target firmware
  manifest, remains unrecorded.
- `drivers/DarwinBoot` is a device-owned override based on the pinned UniXNU
  DarwinBoot revision `980cb3c640e5e3945384a42aef4b3e5173acbd07`. It reads
  `CNTFRQ_EL0` and patches the unique running CPU's four-byte
  `timebase-frequency` property in the ADT buffer before handoff. Malformed or
  ambiguous CPU paths and unusable counter values stop the handoff. A synthetic
  ADT host test in `drivers/DarwinBoot/Test/test-adt-timebase.py` passed on
  Ubuntu 22.04 WSL.
- The board DTS carries a source-backed SC8280XP CPU/PSCI/GICv3 subset and
  the 19.2 MHz counter frequency measured by the MateBook UEFI probe. The
  generated ADT contains that value on all eight CPU nodes. Its DRAM tuple now
  uses the probe-derived physical envelope `[0x80000000, 0x880000000)`. The
  disjoint-bank gaps and firmware-owned ranges still need to be emitted through
  DarwinBoot exclusion properties before a target handoff is attempted.
- `gaokun3_defconfig` generates the kernel configuration. ArmCpu,
  ArmDTPlatform, and DarwinBoot passed component preflight.
- Ubuntu 22.04 WSL passed the UniXNU Linux host dependency check and built
  the AvailabilityVersions headers. The cross-toolchain and kernel build
  are tracked in the [minimal-chain log](../../logs/gaokun3-minimal-chain.md).
- The target Windows inventory and USB probe log were received on 2026-12-26.
  The firmware exposes 43 UEFI memory descriptors and two GOP handles with
  a zero framebuffer base. The reference framebuffer is disabled in the DTS
  pending verification. The [capture guide](../../docs/hardware/gaokun3-uefi-capture.md)
  records the data and remaining firmware handoff inputs.
- The 2026-12-28 source preparation adds a null panic-region guard for the
  first console setup and records the selected patch in the Actions evidence.
  It removes the known diagnostic `bzero` stall; it does not supply storage,
  root-volume, Data, or native display support.

Detailed evidence and the next required inputs are in
[`../../docs/decisions/initial-porting-baseline.md`](../../docs/decisions/initial-porting-baseline.md)
and [`../../docs/hardware/dts-unixnu-component-matrix.md`](../../docs/hardware/dts-unixnu-component-matrix.md).

## Validation commands

From the UniXNU checkout, generate the board configuration and check the
porting record.

```sh
./unixnu defconfig gaokun3_defconfig -D ../../platform/gaokun3
./unixnu fetch -D ../../platform/gaokun3
./unixnu status --json -D ../../platform/gaokun3
./unixnu tree -D ../../platform/gaokun3
python3 scripts/porting-record.py check --device ../../platform/gaokun3
```

The repository-record check can run before hardware access. Configuration
resolution and build commands remain blocked until the missing SoC, board, and
host inputs are supplied.
