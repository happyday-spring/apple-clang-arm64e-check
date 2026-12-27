# Gaokun3 desktop phase inputs

This is the handoff list for the full iPadOS package. It deliberately keeps
unverified MateBook hardware facts out of `board.toml`.

## Already available from the iPadOS 17 profile

- KernelCache URL and SHA-256 pin.
- Static/System trust-cache components.
- OS and optional SystemOS IPSW components.
- iPadOS 17.7.11 XNU prelink roots and early security initialization.
- The profile's target OS volume UUID.

## Still required from the MateBook E Go

1. **Internal storage geometry**: the userdata device, block size, usable
   capacity, and the exact ranges reserved for OS, SystemOS, and Data.
2. **Storage controller facts**: UFS host compatible string, MMIO ranges,
   clocks, resets, interrupt, power domains, and whether the current board
   repository has a suitable XNU storage driver.
3. **Root handoff inputs**: the actual OS/SystemOS image UUIDs and the vroot
   objects generated from the selected IPSW. Do not replace these with the
   profile's iPad UUID unless the image validation confirms it.
4. **Data seed policy**: the desired Data size and whether the first boot is a
   setup boot or a preserved seed boot. A desktop package must carry the seed
   or an explicit installation flow.
5. **Display path**: GOP currently has no linear framebuffer on this device;
   the DarwinBoot handoff can be headless. A desktop requires a tested XNU
   display/GPU path or a separate external display path.

## Current repository gap

`platform/gaokun3/board.toml` has no Gaokun3-specific `[userdata]` geometry,
storage component, root-policy bundle, Data seed, or runtime userspace build.
Those fields must be added only after the inputs above are collected. The
current workflow therefore remains the correct early-kernel validation path;
the next full-package workflow should be added after storage and root inputs
are real rather than copied from another board.
