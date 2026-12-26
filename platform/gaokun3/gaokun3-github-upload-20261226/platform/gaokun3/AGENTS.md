# Gaokun3 device work

Read this repository's `README.md`, the project DTS/UniXNU comparison, and the
UniXNU device-repository and device-tree guides before changing board files.

Keep every hardware value tied to a source path, revision, and verification
level. The Linux Gaokun3 DTS is a hardware-reference source. It is not an Apple
ADT and its runtime addresses are not approved XNU handoff values.

Do not add a SoC source pin until the repository and commit have been reviewed.
Do not select page size, firmware paths, partition geometry, or component support
from the SM8550 `sheng` example. Keep `board.example = true` until required
inputs and build configuration are complete.
