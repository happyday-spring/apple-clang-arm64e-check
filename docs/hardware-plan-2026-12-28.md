# Gaokun3 hardware plan

## Current boundary

The verified diagnostic chain reaches `kernel_bootstrap` and completes
`vm_mem_bootstrap` when the invalid panic-log `bzero` path is bypassed. The next
unresolved boundary is `kernel_startup_initialize_upto`, whose startup entries
are invoked indirectly through `blr x8`.

## Test order

1. Use `E:\ipados\out\run34-skip-bzero-startup-loop\ESP\EFI` and test:
   `AT`, `AU`, `AV`.
2. If `AT` powers off but `AU` does not, the callback loop is reached but the
   selected callback does not return.
3. If `AU` powers off but `AV` does not, the selected callback returned and the
   failure is in the loop bookkeeping or the next callback.
4. Use `E:\ipados\out\run34-skip-bzero-startup-callback-functions\ESP\EFI` and
   test `AY`, `AZ`, `BA` to identify the likely callback family.
5. Use `E:\ipados\out\run34-skip-bzero-skip-startup-init\ESP\EFI` only as a
   comparison. `AW` and `AX` skip the startup phase and show whether later
   console/scheduler stages can run independently.

## Source fix ready for the next rebuild

`platform/gaokun3/patches/xnu/gaokun3-panic-region-null-17.patch` guards
`check_for_panic_log()` when no valid panic region exists. The patch is listed
in the Gaokun3 XNU series and passes `git apply --check` against the current
XNU source tree.

The GitHub Actions workflow now also checks that this patch is present in the
materialized XNU tree and in `xnu-patches.list` after the kernel compile.
The next successful run should therefore produce a kernel that no longer
requires the diagnostic `skip-bzero` modification.

## Goal for the 07:00 test window

The first test after the rebuild is the normal ESP from the new Actions run,
with its matching `kernel.macho.adt`. Do not mix the kernel, ADT, and
`BOOTAA64.EFI` from different runs. Keep `window-auto=0` in the boot arguments.

Use the existing diagnostic package only if the normal package still stops
before a useful kernel progress point:

1. Test the new normal package and wait up to five minutes.
2. If it reaches a new progress line or changes power behavior, photograph the
   final screen and record whether it stays on, reboots, or powers off.
3. If it still stops at the same DarwinBoot hand-off, use
   `out/run34-skip-bzero-startup-loop/ESP` and test `AT`, `AU`, `AV` in order.
4. If `AT` powers off but `AU` does not, the first startup callback is the
   next kernel source boundary. If `AV` powers off, the callback returned and
   the loop bookkeeping is the next boundary.

The current Actions artifact is a minimal native kernel package. It is useful
for reaching later XNU initialization, but it does not yet contain the
prelinked iPadOS kernel extensions, OS volume, or Data seed required for a
desktop. Reaching the desktop is the next packaging phase after this source
fix and kernel-startup boundary are verified.
