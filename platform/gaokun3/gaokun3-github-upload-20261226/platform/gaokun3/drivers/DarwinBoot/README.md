# DarwinBoot

UEFI XNU loader with packed RAM disk, trustcache, and multi-bank memory window handoff.

This device-owned override is based on UniXNU DarwinBoot revision
`980cb3c640e5e3945384a42aef4b3e5173acbd07`. `AdtTimebase.h` adds a Gaokun3
handoff fixup. It reads `CNTFRQ_EL0`, requires one root `/cpus` node and one
direct child with `state = "running"`, validates that child's four-byte
`timebase-frequency` property, and writes the runtime counter value into the
ADT buffer. Missing or ambiguous inputs, zero frequency, and values above
`UINT32_MAX` reject the handoff.

Run `python3 Test/test-adt-timebase.py` on a host with Python and Clang to test
the production fixup against synthetic ADTs. The test has not yet run in this
workspace because Clang is unavailable.

- Boots `arm64` and `arm64e` `MH_EXECUTE` XNU kernels in both 16 KiB and 4 KiB CPU page modes with 16 KiB-aligned ADT, ramdisk, trustcache, and boot-args layout.
- Supports dynamic high-bank memory windows up to 16 GiB, `/chosen/darwinboot-memory-floor`, relocated HOB recovery, and outside-window memory adoption.

Build and interface details: [documentation](https://unixnu.com/drivers/darwin-boot). Component sources and dependencies: [catalog](https://unixnu.com/reference/components).
