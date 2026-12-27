# Gaokun3 / MateBook E Go：Codex 交接单

**2026-12-27 后续实测补充见第 10 节，其中记录了 run-34 入口探针的自动关机反馈。第 1–9 节保留原交接时间点的记录。**

本地截图/日志核对截至 **2026-12-27 18:40（Windows 本地时间，UTC+08:00）**。交接起点以本文件及其列出的证据为准。本文区分**已验证的产物**、**在日志中观察到的失败**和**尚未验证的目标**。没有为本次交接运行 GitHub Actions、修改 U 盘、启动真实 MateBook 或写入 NVM/UEFI 固件。

## 1. 目标与此刻状态

设备是 **Huawei MateBook E Go 2023（Gaokun3、SC8280XP）**。当前目标是先完成 Gaokun3 的 native XNU 内核，并让 `UniXNU UEFI → DarwinBoot → 最小 UEFI 启动链 → XNU` 能在真机开始执行。**当前选定的目标是 iPadOS 17.7.11 / 21H461 / XNU 10063.141.1 / plain arm64 / 16 KiB CPU 页大小。** 本轮从 iPadOS 27.0.1 / XNU 12377.121.6 切到 17；不要把旧的 27 基线、ADT、kernel 或 ESP 当成当前目标。不要在这个 bring-up 目标里同时处理 GPU、Wi‑Fi、音频、120 Hz 或完整 iPadOS 用户空间。

| 层级 | 已证实 | 仍未证实 |
|---|---|---|
| XNU 17 构建 | 本地已写入版本、补丁、链接及 DarwinBoot 配置修正；最后一次针对它的 Actions 失败在 UEFI 阶段，见下文 | 最近修订后的 DarwinBoot **尚未重新运行验证** |
| 最小 UEFI / DarwinBoot / XNU 入口 | 旧 run15/16 有 arm64e 链和入口探针证据；用户随后确认**最新版构建通过，新的真机照片显示 darwinboot 的 `hand-off to the kernel`、`Exiting boot services`**（截图见下文） | 新普通内核对照片之后控制流的证据；普通内核能否持续执行和进桌面 |
| XNU 早期初始化 | 一系列独立诊断镜像定位到 PAC 密钥初始化及 `PACIBSP` 指令附近停住。跳过已定位的初始化，并以 PSCI `SYSTEM_OFF` 作信号的 `_arm_init` 探针会关机 | 普通 `arm64e`、普通 iPadOS 17 内核持续执行；完整引导和桌面 |
| 最终用户态 | 无 | 文件系统、根挂载、驱动、显示、输入、桌面、已有 Android 双系统接入 |

**不要把 16 KiB 与 `arm64e` 绑定。** 17 是 plain arm64，`board.toml` 指定 16384 字节页。UEFI 转交照片曾显示 `TGran16 supported`、`RANGE 2`、`EL0 only`，这是固件/转交信息，不能替代配置或逐个 CPU 的运行验证。`platform/gaokun3/porting.toml` 还含旧的 `planned`、`pending` 说明和外设阶段的记录，不能把这些描述当成本次 17 构建的运行结果。

## 2. 仓库、分支、commit 及已修改文件/差异摘要（本地 vs 远端）

- GitHub：<https://github.com/happyday-spring/apple-clang-arm64e-check>，分支 **`main`**。工作流：<https://github.com/happyday-spring/apple-clang-arm64e-check/actions/workflows/gaokun3-kernel-build.yml>，显示名 `Build Gaokun3 minimal XNU kernel`，`on: workflow_dispatch`；只有一个 `build` job，`runs-on: macos-26`。没有从本环境拿到 GitHub 登录/token 或 `gh` 可执行文件。
- **本地不是可核对的 Git clone**。`E:\ipados\.git` 不存在（只是本地目录），不能给出可靠的本轮 `git rev-parse`、`git diff`、push 状态或本地 commit。不要把某个远端 SHA 当作本地 HEAD；也不要在本地盲目 `git reset --hard`。可拿 `E:\ipados\out\gaokun3-github-upload-20261226\` 下的同名文件对照历史上传快照。
- **历史远端参考，不是本轮 HEAD**：读到的 GitHub `main` 工作流至少到 `180ab8544aed26531762c000e07ff04b25c4ea45`；当时已读取该 SHA 的 workflow、board、series。Run 16 页面关联 `e91f7b32a59c641805949fcb2f65511e48004421`；Run 23 页面显示 `1552fbc`（只映射到该次页面，完整 SHA 未独立核实）。
- **交接时能直接确认的远端内容**：本轮用 `raw.githubusercontent.com/.../main/.github/workflows/gaokun3-kernel-build.yml` 成功读到了 `workflow_dispatch` 的完整 YAML，其 SHA-256 为 `7603B892553B85FA6D78D9F65228F0145C4FD95BA4B877529985F78FBB5D4CDEE`，与当前本地 `E:\ipados\.github\workflows\gaokun3-kernel-build.yml` **一致**。这只是该文件内容匹配；没有据此确定 `main` 的 commit SHA 或本地其他文件。GitHub Actions API 当时返回 HTTP 403 限流，不能据此断言有哪些新 run、哪个 job 已结束或哪份带 `CONF_PATH` 修复的历史日志归属。**不能仅凭一次远端读取推断后面的实时状态；先在本机/浏览器核对 run 编号，再重跑。**

- 构建锁定的 UniXNU：<https://github.com/UniXNU/UniXNU>，`UNIXNU_COMMIT=4a9aab78c1f42c1819ad8e994da7743e4ad1e14a`。本地 `E:\ipados\upstream\UniXNU` 是带有下载源码和本地构建输出的工作树，**不要当可变源码上传**。
- 构建锁定的 EDK2：<https://github.com/microsoft/mu_basecore>，`MU_BASECORE_COMMIT=cfb93724a06ff86ff5ba971413368a7809ee42a5`，Action 会 clone 到 runner 的 `$RUNNER_TEMP/Mu_Basecore`。Actions 也会初始化 UniXNU 的递归子模块。EDK2 和 XNU 源码由 runner 获取，不随 Gaokun3 设备仓库提交。
- 还留有社区参考：`C:\Users\99004\Documents\ChatGPT\ipados开发\refs\sheng-ipados27-porting`、`C:\Users\99004\Documents\ChatGPT\ipados开发\refs\UniXNU-tb710fu-ipados27`。另有 `E:\ipados\upstream\UniXNU-sheng`（`5f4c6cc02a9e8c7616d0d56ffba5e57ffb1ca1ae`）、`E:\ipados\upstream\UniXNU-sm8550-common`（`e595ea04228e89752c1081a75bdcdbc513c473d9`）、`E:\ipados\upstream\hakios-xnu-gaokun3-cd0835cb9e8acc5d54126f9ca5ed31101e5e5137`、`E:\ipados\upstream\gaokun3-linux` 等对照参考。`E:\ipados\docs\decisions\initial-porting-baseline.md` 记录其他归档和组件边界。这些内容不是当前 Gaokun3 17 workflow 的构建输入或本机驱动验证。

## 3. 当前工作流和构建配置

**唯一待继续使用的主工作流是 `E:\ipados\.github\workflows\gaokun3-kernel-build.yml`。** `E:\ipados\tools\gaokun3-kernel-build.yml` 是旧备份，不应上传覆盖。GitHub 上最初 `happyday-spring:main` 里的 `gaokun3-kernel-build.yml` 曾引用 `happyday-spring:main`，缺同名分支时出现 `repository ... not found`；不要把早期报错套在当前工作流上。
**继续使用的主工作流是 `E:\ipados\.github\workflows\gaokun3-kernel-build.yml`。** `E:\ipados\tools\gaokun3-kernel-build.yml` 是旧备份，不应上传覆盖。早期 workflow 的 `upstream/UniXNU` 曾被 clone 为 `happyday-spring:main` 且该 ref 不存在，出现 `repository ... not found`；当前已直接 clone 公开 UniXNU 仓库。
| 本地文件（完整路径） | 当前内容、修改点或用途 |
|---|---|
| `E:\ipados\.github\workflows\gaokun3-kernel-build.yml` | 锁定 `DEVELOPER_DIR=/Applications/Xcode_26.5.app/Contents/Developer`；`XNU_BUILD_WERROR=0`；`CCC_OVERRIDE_OPTIONS` 配置 `+-Wno-reserved-identifier` 和 `+-Wno-unused-but-set-variable`。没有用 `TARGET_CONFIGS=DEVELOPMENT ARM64 VMAPPLE` 这套旧基线。步骤依次检查 macOS/Xcode，`brew install dtc llvm lld`，clone 并固定 UniXNU 和子模块，调整 17 profile 的 series（移除其中不兼容的 `zzz-boot-progress.patch`，保留 `xnu-10063.141.1-security-init.patch`、`xnu-10063.141.1-sparse-index.patch`），`defconfig`/`fetch`/`status --json`/移植记录检查，dtc+ADT+验证，XNU 构建（`JOBS=1`，`--skip-prelink` 诊断绕过 `board.example=true`），UniXNU/DarwinBoot，staging ESP，上传 artifact。 |
| 同上 `Build UniXNU package and Gaokun3 DarwinBoot` | UEFI 用 Homebrew **LLVM + LLD**：由 `brew --prefix llvm`、`brew --prefix lld` 得各自 prefix，为 `clang clang++ llvm-ar llvm-ranlib llvm-nm llvm-objcopy llvm-objdump llvm-readobj ld.lld` 创建 runner 临时链接，放进 `$PATH`；`bash "$unixnu/package/build.sh" -b DEBUG -t CLANGDWARF`。XNU 本身仍由 Apple Clang/Xcode 构建。**本次交接前最后一轮本地改动**是修正 DarwinBoot 配置：等价的导出赋值 `export CONF_PATH="$WORKSPACE/Conf"` 已独立成一行，`mkdir -p "$CONF_PATH"`，从 `$EDK_TOOLS_PATH/Conf` 复制 `target.txt`、`tools_def.txt`、`build_rule.txt`（源分别为同名 `.template`），`test -s` 校验 `tools_def.txt`；以 `-m DarwinBootPkg/Driver/DarwinBoot.inf` 限定构建该驱动，`-a AARCH64 -b DEBUG -t CLANGDWARF -n "$JOBS"`；输出 `tee "$RUNNER_TEMP/gaokun3-darwinboot-build.log"`。该日志已加入 `gaokun3-kernel-build-evidence` 上传列表。YAML 可解析，13 步，且交接时该 YAML 与公开 `main` 文件同哈希；**未在交接会话里运行这个修订后的 workflow**。 |
| 上述 workflow 的 staging 路径 | UniXNU 编译输出 `$package_out="$RUNNER_TEMP/gaokun3-uefi-build/package/Build/Out/AARCH64-DEBUG/UniXNU.efi"`。DarwinBoot 输出在 `$darwinboot_out="$RUNNER_TEMP/gaokun3-uefi-build/darwinboot/Build/DarwinBoot/DEBUG_CLANGDWARF/AARCH64/DarwinBoot.efi"`。17 的 kernel 是 `$unixnu/out/gaokun3/ipados-17.7.11-21H461/gaokun3/kernel/kernel.macho`；ADT 取 `$RUNNER_TEMP/gaokun3-device-tree/gaokun3.adt`；ESP 为 `$RUNNER_TEMP/gaokun3-esp`，U 盘打包暂存 `$RUNNER_TEMP/gaokun3-chain`。 |
| `E:\ipados\platform\gaokun3\board.toml` | `schema_version=2`、`example=true`；`os_profile="ipados-17.7.11-21H461"`、`page_size=16384`、`include=["ArmDTPlatform","ArmCpu","SoftwareAES","XnuPrelink","DarwinBoot"]`、`defconfig="gaokun3_defconfig"`。`[payload]`：`volume="GAOKUN3ESP"`、`size_mib=192`、`loader="payload"`、`title="Gaokun3 UniXNU"`、`dram_size="0x8000"`、`kernel_args=["-v","boot-progress=1"]`。`[payload.adt]`：`owned_memory_size="0x100"`（256 MiB）、`owned_memory_excluded_ranges=64`、`loader_inputs=true`、`owned_memory_outside_ranges=64`。 |
| `E:\ipados\platform\gaokun3\porting.toml` | 切到同一 iPadOS 17 profile，登记 `SoftwareAES` 和 `XnuPrelink`；多个 `[[area]]` 仍为 `planned`，不是“已完成桌面”。 |
| `E:\ipados\platform\gaokun3\configs\gaokun3_defconfig` | `CONFIG_XNU_ARM64_16K_PAGES=y`、`CONFIG_XNU_NATIVE_CS_HASH_CACHE=n`。 |
| `E:\ipados\platform\gaokun3\dts\gaokun3.dts` | 最小真实设备输入：DRAM envelope `[0x800, 0x8800)`（`0x8000` 字节），8 CPU 节点（含 MPIDR affinities），PSCI SMC、GICv3、实测 timebase `19200000`，无完整外设。DRAM 是包络，不是连续可用内存声明；实际空洞/固件保留由 DarwinBoot 排除表处理。 |
| `E:\ipados\platform\gaokun3\scripts\package.sh` | 17 分支默认页大小改为 `$BOARD_PAGE_SIZE`（适用 16 KiB 板卡配置），保留 17 的 `OS_PROFILE="ipados-17.7.11-21H461"`，旧上传暂存副本中同一行原先写死 `4k`。当前脚本 SHA-256 `1343E87F6A330D2D545E27279CE2D963DE396040FEFA65FAFAA236062BC7F816`；是否已在某个远端 commit 是另一问题。这个脚本是 `unixnu release` 的后打包入口，当前 kernel/ESP 工作流直接用 `build kernel` 和 package/DarwinBoot/ESP 步骤。 |
| `E:\ipados\platform\gaokun3\patches\xnu\series` | 当前三行：`gaokun3-boot-progress-17.patch`、`gaokun3-platform-hooks-17.patch`、`gaokun3-panic-region-null-17.patch`。与 17 profile 系列的兼容处理相衔接，不删安全/sparse 补丁。 |
| `E:\ipados\platform\gaokun3\patches\xnu\gaokun3-boot-progress-17.patch` | 给 XNU 10063 带进度信息和支持头文件；历史失败显示来自较新 XNU 的共享 patch 不适用于 10063，需保留针对 10063 的版本与头文件片段。 |
| `E:\ipados\platform\gaokun3\patches\xnu\gaokun3-platform-hooks-17.patch` | 在 `osfmk/arm64/cpu.c` 提供 ArmCpu 需要的空平台 hook：`arm64_platform_idle_enter_hook`、`arm64_platform_idle_resume_hook`、`arm64_platform_sleep_hook` 及 sleeping/display 等状态符号；`sheng_sched_has_active_gpu_render()` 返回 `FALSE`。是 ABI 占位，未接入实际电源/显示驱动，不是这些功能的完成声明。 |
| `E:\ipados\platform\gaokun3\drivers\DarwinBoot\DarwinBootPkg\Driver\DarwinBoot.c` | 较旧版本的 DarwinBoot 已加无视频缓冲时的处理：当 GOP mode info 完整且 `FrameBufferBase==0` 打印 `GOP linear framebuffer unavailable (base 0); continuing headless` 并继续，使无可用线性 framebuffer 不会以 `Compromised Data` 卡回菜单。`PaintHandoffMarker()` 走 GOP Blt；`ReadMap` 最多 16 次重查，预分配多留内存描述符空间；已有 ADT timebase 修复、内存窗口排除表。**只改变 0-base 的容错/诊断，不等于修复 GOP 的显示路径。** |
| `E:\ipados\platform\gaokun3\drivers\DarwinBoot\DarwinBootPkg\DarwinBoot.dsc`、`...\Driver\DarwinBoot.inf` | 交接仅确认两者用于驱动构建：`PLATFORM_NAME=DarwinBoot`、`OUTPUT_DIRECTORY=build/DarwinBoot`，驱动 `BASE_NAME=DarwinBoot`、`MODULE_TYPE=UEFI_DRIVER`、`ENTRY_POINT=DarwinBootEntry`。不需要为此次 `CONF_PATH` 修改来动这两个文件；本次修法在工作流。 |
| `E:\ipados\tools\patch-gaokun3-xnu-progress.py` | 只写输出副本的早期诊断补丁脚本，输入镜像不改写。固定这版 `kernel.macho` 的入口与指令匹配，可选 checkpoint（entry、MMU 前后、`_arm_init`、`arm_init_pac_inline` 等），PSCI `SYSTEM_OFF=0x84000008` / `SYSTEM_RESET=0x84000009`，`smc` / `hvc`，以及 `--skip-pac-init`。`arm_init_inline` 与 `arm_init_pac_inline` 均为诊断探针；后者仍含原始 `PACIBSP`，在 **`0xFFFFFFF007BAF600`** 内联放入指令和关机序列（当前 `probe.json` 写 36 字节）。脚本当前 SHA-256 `6D488DA3D8A32C52E1D1885EA8E537470668233E9CE58E464D8F40A74D430E22`。 |
| `E:\ipados\tools\validate-gaokun3-adt.py` | ADT 结构验证，工作流用它检查 CPU/内存/PSCI/GIC 等预期字段。 |

未另行核实每个历史文件相对 `e91f7b3` 的完整差异；上表以当前本地内容、远端原始文件和已下载证据为主。所用上传快照是 `E:\ipados\out\gaokun3-github-upload-20261226\platform\gaokun3\...` 与 `E:\ipados\out\gaokun3-github-upload-20261226\.github\workflows\...`。快照比当前本地旧（例如它的 board/workflow 还含 17 切换前内容、series 只有占位注释、`package.sh` 没有上方 16 KiB 修改）。快照里的 `DarwinBoot.c` 与当前一致，不要用旧快照覆盖当前 `workflow`、`board.toml`、`series`。截图可见的 `gaokun3-github-upload-20261226/platform/gaokun3/tools` 等嵌套目录是历史误上传路径，不能把文件从那里当作最终模块路径。`E:\ipados\platform\gaokun3\soc\sc8280xp` 与 profile 的 XnuPrelink 补丁也是构建输入；未将本次未重新运行过的预打包路径误报成已经成功的 release。

**源树与归档边界：** 历史只读参考包括 `E:\ipados\upstream\UniXNU-sheng`（`5f4c6cc02a9e8c7616d0d56ffba5e57ffb1ca1ae`）、`E:\ipados\upstream\UniXNU-sm8550-common`（`e595ea04228e89752c1081a75bdcdbc513c473d9`）、`E:\ipados\upstream\hakios-xnu-gaokun3-cd0835cb9e8acc5d54126f9ca5ed31101e5e5137`、`E:\ipados\upstream\gaokun3-linux` 与 `E:\ipados\docs\decisions\initial-porting-baseline.md` 列出的其他归档。不能替代 17 Gaokun3 的构建源，也不是新的构建或真机证据。

## 4. Actions：已观察到的 run、job 和成功产物

站点：`https://github.com/happyday-spring/apple-clang-arm64e-check/actions/runs/<RUN_ID>`。下列“成功/失败”是**当时截图、浏览器页面或日志里的记录**，不是交接时新查询的状态。只有下文明确给到完整 run 链接时，才能按该 URL 找回原证据。窗口和证据可能过期，核对时以具体 run ID、时间和日志为准。

| run | 已观察到的状态及证据 | 关联/产物 |
|---|---|---|
| 基线 #4（VMAPPLE 工作流） | 历史截图绿色，约 7 分 17 秒；与 Gaokun3 的 #4 不是同一 workflow | 公开 XNU 12377.121.6 VMAPPLE 基线，ELF/Mach-O 验证证据，不是设备内核；基线链接未拿到本轮稳定 run ID |
| **#15** Gaokun3 | 真机投递的照片/文字记录显示运行成功；最新本地下载目录 `gaokun3-run-15` 三个 ZIP 的哈希见下；用户复制的 `SHA256SUMS` 和实际 ZIP 中内核哈希一致 | 三个 Gaokun3 artifact。**成功的公开参考是 iPadOS 27 / arm64e 这套**；没有完成 iPadOS 27 用户态启动 |
| **#16** Gaokun3 | 截图确认绿色、17/18 等后续 run 尚未开始的时间窗口里列表显示 `completed successfully`；操作于 2026-12-27 约 13:15（UTC+8）触发，17:24 左右下载产物 | [Run 16](https://github.com/happyday-spring/apple-clang-arm64e-check/actions/runs/52061524920) · [build job](https://github.com/happyday-spring/apple-clang-arm64e-check/actions/runs/52061524920/job/160975447877)。这是带 headless 修改的旧 **arm64e** 链，源关联 `e91f7b3`。ZIP `gaokun3-minimal-uefi-chain-run16.zip` 在 Run 16 页面下载；[UEFI chain artifact](https://github.com/happyday-spring/apple-clang-arm64e-check/actions/runs/52061524920/artifacts/17957490015)；从页面下载后保存到 `E:\ipados\out\run16-verify`，核对解出的五个文件哈希见下。**run 16 的 kernel 后来变异成 run 24 的探针，二者 ZIP 都仍留着，勿混用。** |
| #23 / 17 早期阶段 | 已确认在 `Build native Gaokun3 XNU kernel` 的 `installhdrs` 阶段失败（`installhdrs Error 2`，日志 `logs/kernel-bootstrap.log`，shell exit 1）；页面显示关联 `1552fbc`。后续上传/排队阶段显示页面 `failed` | [Run 23](https://github.com/happyday-spring/apple-clang-arm64e-check/actions/runs/52077671304) · [build job](https://github.com/happyday-spring/apple-clang-arm64e-check/actions/runs/52077671304/job/161026723449)。之后启动了 #24，属于再次尝试，未证实 #23 的成功重跑。不能把 #23 套在 #24 的 UEFI 错误上。 |
| #24 / 17 后续构建 | 操作记录显示排队；其后独立日志是 `llvm-lib: No such file or directory`、`CLANGPDB` 下 exit 127/1 | 从最后一次成功 `workflow_dispatch` 的 popup 到排队页，记录可追到 [Run 24](https://github.com/happyday-spring/apple-clang-arm64e-check/actions/runs/52079721688)；页面快照当时可能仍显示 `queued`。**未能读到 #24 真正的 build job 地址和终态。不能仅凭该 run 链接声称 #24 具体哪个阶段失败。** |
| #25 及之后（中间若干重跑/上传） | 有 `LLVM/LLD` 安装、`CLANGPDB → CLANGDWARF`、LLVM `llvm-ar`、`tools_def.txt`、`CONF_PATH` 等错误；部分失败日志或界面只有日志正文或截图，**run/job 编号与每次提交的对应关系未核实，不能硬填链接** | 下文按实际错误串定位，并用 `gaokun3-kernel-build.yml` 最新文件哈希、具体错误输出和下一步查证；不要将 #24 的链接当这些日志的链接。GitHub API 交接时返回 403 rate limit；不用匿名 API 结果推断私有/权限或实际执行状态。 |
| 界面截图中的 #1/#2/#3/#4 | #1/#3 失败、#4 绿色；#2/#4 多是 iPadorama/原 workflow 的故事，不能混用编号 | 没有另补造未核对的完整 URL |

- Actions 整体日志和下载的 `gaokun3-kernel-build-evidence.zip` 三文件(#15)不是同一位置。下载的 #15 证据包含 `gaokun3-status.json`、`gaokun3-kernel-build.log`、`gaokun3-adt-validation.log`、`gaokun3-porting-record.log`、`gaokun3-uefi-build.log` 五项。较新本地 workflow 的据证 zip 预期还含 `gaokun3-darwinboot-build.log`，但需按对应 run 的 ZIP 实际目录检查。
- #15 三份 ZIP 在 `C:\Users\99004\Downloads\gaokun3-run-15\`；原始入口是 <https://github.com/happyday-spring/apple-clang-arm64e-check/actions/workflows/gaokun3-kernel-build.yml>。`C:\Users\99004\Downloads` 顶层另有旧 ZIP；选择具体下载目录和哈希核对。下表是本次读取后计算的 ZIP 哈希。

| Artifact ZIP（#15） | 字节 | SHA-256（ZIP 文件本身） | 成功内容 |
|---|---:|---|---|
| `C:\Users\99004\Downloads\gaokun3-run-15\gaokun3-minimal-uefi-chain.zip` | 15191483 | `DFC90AC2F99B47D985205156BB94F1CBC548E2ADFB3DFD3082ACE54D786A2C2B` | `ESP/EFI/BOOT/BOOTAA64.EFI`、`ESP/EFI/UniXNU/unixnu.toml`、`ESP/EFI/UniXNU/Payloads/{DarwinBoot.efi,kernel.macho,kernel.macho.adt}`、`gaokun3-minimal-esp.zip`、`SHA256SUMS` |
| `...\gaokun3-run-15\gaokun3-minimal-kernel.zip` | 7634696 | `D98FB7A31F28EB5FBDBC9D5FF5832EE806506AD370799C9E76BBD019AC886B6E` | `kernel.macho`、`gaokun3.adt`、`gaokun3-hardware.dtb`、`SHA256SUMS` |
| `...\gaokun3-run-15\gaokun3-kernel-build-evidence.zip` | 33779 | `AF81AD6D93E7BA8F4682E269FD2536B818368DCB7DB69FD60CAD283CDA653F5E` | `gaokun3-status.json`、`gaokun3-kernel-build.log`、`gaokun3-adt-validation.log`、`gaokun3-porting-record.log`、`gaokun3-uefi-build.log`；可补查状态、验证和完整日志，非 ESP 启动链包 |

**#15 产物内的载荷哈希（旧 27 基线）**：`kernel.macho` 25475792 字节，`F875AF7C7F1263B90487FBF0C8E947A1F51A22183C3902D8666443AC93DB0F27`；`kernel.macho.adt` 15108 字节，`987DACE26B2B29776086AC54D57A5D5A30CCA490514F6F6FCE136A270B227C82`；`BOOTAA64.EFI` `07D83F598B8B17B9042890D2BBFF3E4AFCC99CE9AA49C36CBB473FCC2B950B5F`；`DarwinBoot.efi` `073FF7FDD7E908C142F6E220BD22636D143C64ACA25EEDCA7BA4A2ADDE9DD764`。这证明旧基线能构建，不能证明 iPadOS 17 能启动。

**#16 的五个真实文件（旧 27 / arm64e + headless）**：下载 ZIP 为 `E:\ipados\out\run16-verify\gaokun3-minimal-uefi-chain-run16.zip`，解出到 `E:\ipados\out\run16-verify\chain\ESP\`。下表相对该 ESP 根路径。用 `Get-FileHash -LiteralPath 'E:\ipados\out\run16-verify\chain\ESP\EFI\UniXNU\Payloads\DarwinBoot.efi','E:\ipados\out\run16-verify\chain\ESP\EFI\UniXNU\Payloads\kernel.macho' -Algorithm SHA256` 可复查其中两项。

| 相对 `chain\ESP\` 的文件 | SHA-256 |
|---|---|
| `EFI\BOOT\BOOTAA64.EFI` | `07D83F598B8B17B9042890D2BBFF3E4AFCC99CE9AA49C36CBB473FCC2B950B5F` |
| `EFI\UniXNU\Payloads\DarwinBoot.efi` | `4D1D6606C84F5051A709162A154682177242D867647B817C708E2805CD005608` |
| `EFI\UniXNU\Payloads\kernel.macho` | `9F8F628159E2F1B64EEB991AD856A6C847595EBF5BBEBB5F54A939D8A8400FD8` |
| `EFI\UniXNU\Payloads\kernel.macho.adt` | `2D11A9E123A0414A7FCD09BA8A128C6A3861E489289DBE3F55E6D1552D8589D0` |
| `EFI\UniXNU\unixnu.toml` | `BC5030BAC7C5638AE761B0F7D090010F7388E2DCF63DF024CABBCD450D4C08EB` |

首次转交参数为 `args = "-v boot-progress=1"`；run16 变体加入 `platform-sleep=0 armcpu-psci-idle=0`。`E:\ipados\out\run16-verify\chain\ESP\EFI\UniXNU\unixnu.toml` 是已验证文件。真机 U 盘文件位于 `G:\EFI\BOOT\BOOTAA64.EFI` 等位置。本地 `E:\ipados\out\run...` 是诊断编号，不是远程 Actions 编号。

## 5. 故障链：已证实原因、历史处理及边界

### A. 当前 #24 以后早期的工具链与配置失败

1. **Workflow 找不到同名仓库/分支**：旧 `Check out Gaokun3 board sources` 用 checkout 的 `repository` 指向 `happyday-spring/apple-clang-arm64e-check`，在 git 路径和 `main` ref 的 `git fetch` 上返回 `repository ... not found`，退出 128。应继续使用实际同仓的 `actions/checkout@v4` 默认设置（当前本地 workflow 已经如此）。这是 GitHub 仓库/ref 查找错误，不与 `kernel.macho` 缺失等同。
2. **EDK2 缺 `llvm-lib`**：`DEBUG_CLANGPDB` 调 `/usr/bin/llvm-lib`，`No such file or directory`、error 127，`UefiDriverEntryPoint` 等模块 `error 7000`/`F002`，最终 exit 1。macOS 工具链与 Windows-style 打包工具不匹配。
3. **缺 `llvm-ar`**：改 CLANGDWARF 后，`/bin/sh: llvm-ar: command not found`，`UefiApplicationEntryPoint.lib` 等打包失败，exit 127 / process 1。修法是在 Homebrew LLVM 的 `$llvm_prefix/bin/llvm-ar` 等工具生成 `$RUNNER_TEMP/llvm-bin` 链接并加入 `$PATH`。
4. **Clang 不认识 LLD**：继续用的是 Apple Clang 而非 Homebrew Clang，`-fuse-ld=lld` 报 `invalid linker name`，UniXNUDxe 等错 exit 1。随后 UEFI 阶段先放 Homebrew LLVM 到 `PATH`，XNU 进程仍用 Xcode 的 Apple Clang，不能据此声称 XNU 或整个 runner 都切换了编译器。
5. **LLD 不是 Homebrew llvm 同一 formula**：`brew install llvm` 没装 `ld.lld`，日志显示 `LLD and LLDB are now provided in separate formulae: brew install lld`。改 `brew install dtc llvm lld`，clang/ar/nm 等由 `$(brew --prefix llvm)` 找到，`ld.lld` 由 `$(brew --prefix lld)` 找，最终通过 `xcrun` 查 `llvm-ar` 失败也由此前的工具路径不足解释。工具测试失败应停在 `Check Apple build host`，别一直重编 XNU 排除。
6. **DarwinBoot 没找到 `tools_def.txt`**：UniXNU 的 `bash "$unixnu/package/build.sh"` 使用 `$UNIXNU_BUILD_DIR`，即 `$RUNNER_TEMP/gaokun3-uefi-build/package`，已把配置放到那里的 `Build/Conf/{target,tools_def,build_rule}.txt`。DarwinBoot 另设 `$WORKSPACE=$RUNNER_TEMP/gaokun3-uefi-build/darwinboot`，旧步骤错误放在 `darwinboot/Build/Conf`，且没生成模板；`build -p DarwinBootPkg/DarwinBoot.dsc` 随即在 0 秒报 **`error 000E ... darwinboot/Conf/tools_def.txt`**，exit 14。在它之前 UniXNU 已经是 **Built and outputs**，已生成 `UniXNU.efi` 139264 字节、`UniXNUDxe.efi`、`UniXNURamDiskDxe.efi`、`XnuTest.efi` 等，因此这个报错不是 XNU 或 `llvm-ar` 失败。
7. **最后一份用户日志 `CONF_PATH: unbound variable`**：上一版修改把 Bash 换行转义写成了反斜杠加反引号加 n 的字面文本，注释把紧随其后的 `export CONF_PATH=...` 也吞掉，启用了 `set -u` 的 `bash` 在 line 58 报未定义变量、exit 1。日志显示安装 PATH 后立即失败，**还没编译 DarwinBoot**。最新本地已更正为多行赋值，显式复制模板并编译目标驱动；下一次运行应把修复状态视作待验证，不把这一错误当作仍需再改一遍。

不影响结论的文本：`GenericShellWrapper: line 3: BASH_SOURCE: bad array subscript` 与 `cp: ...DEBUG/*.pdb: No such file or directory`，随后是 `make: ... Error 1 (ignored)`。当前用 CLANGDWARF，不要求 `.pdb`。这些警告没有触发失败；以之后真正未忽略的退出码为准。

### B. XNU 17 构建补丁问题

- 较新 XNU 的共享补丁不能直接打入 17：`zzz-boot-progress.patch` 在 `bsd/kern/bsd_init.c` 有上下文失配（`patch does not apply`），10063 的 boot-progress 版本还缺 `boot_progress.h` 头。当前 workflow 去掉 profile 中不兼容的 `zzz-boot-progress.patch`，保留 10063 的两个 XnuPrelink 补丁，并让板级补丁系列补上适配与头文件。
- `GUARD`/`porting-record.py check` 一度因为 `components without an area: ['XnuPrelink']` 失败；当前 `porting.toml` 的软件与预链接区已登记该项。`UniXNU distribution has no XnuPrelink` 类措辞须查具体 profile 和锁文件，不能套用到当前配置；下一轮以 `porting-record` 日志和包输入实测。
- iPadOS 17 版（ArmCpu 的可选 hook）曾出现 `_arm64_platform_idle_enter_hook`、`_arm64_platform_idle_resume_hook`、`_arm64_platform_sleep_hook`、`_native_external_display_active`、`_native_legacy_panel_off`、`_sheng_sched_has_active_gpu_render`、`_sheng_system_sleeping` 未定义的弱符号。**17 的修法**是该板 profile 的 `gaokun3-platform-hooks-17.patch` 的空 hook/零状态；只有回退又改 ArmCpu 版本才考虑 `libShengPlatformPower.a` 之类的其他方案，不要关闭链接检查或硬填 `sheng` 设备地址。该补丁当前版本未在本交接重新做整套 Actions 验证。
- 内核 `installhdrs` 在 #23 曾失败并保留 bootstrap 日志；逐步骤应看 `build-gaokun3-kernel.log`、证据中的完整日志和 `kernel-bootstrap.log`。`JOBS=1` 是排除并行头文件安装竞态。XNU 正常路径比工具链预检长，重复改工具链不必自动重跑所有 XNU 构建。
- 当前 `--skip-prelink` 是 bring-up 的诊断入口，不是完整最终 release/预链接产物。`board.example=true` 并非可直接交付正式产品。桌面目标还要接入真正需要的 bundle/prelink/内核缓存和用户空间输入。

## 6. 真机状态与停止点（旧链证据之后已补充最新版站内照片，见段末）

| 日期本地时间 | 观察到的结果与解释 |
|---|---|
| 13:16 左右 | UniXNU UEFI 菜单能显示，但选 `Gaokun3 XNU` 立即回菜单并显示 `returned: Compromised Data`。UEFI probe 中两个 GOP 均 `FrameBufferBase=0x0`，有 `2560×1600` 模式且 GOP `Blt` 能显示。应查 DarwinBoot 视频输入校验，勿当作 KASLR、ADT 或已进入 XNU。 |
| 约 13:30 起 | 调整 `DarwinBoot.c` 的零基址回退，把 `ReadBootVideo` 的零 base/有效 mode info 分支处理为 headless 继续；保留 `GOP Blt` 的 handoff 绿块等辅助诊断。闪存的是重新取得的 run16 链，不是一直刷原来的 run15。用户拷入 U 盘时看到“没反应”不等于这张旧图，要对照哈希/选屏流程。 |
| 13:3x–13:40 左右 | 真机屏幕显示 `GOP linearbuffer unavailable`/`GOP linear framebuffer unavailable (base 0); continuing headless`、`CurrentEL 1`、`ID_AA64MMFR0_EL1 ... TGran16 1 [supported]`、`Exiting boot services`、`hand-off to the kernel`。中继无 GOP 线性显存，图像与 magenta 文本作为手工证据，而不是伪称有串口输出或已经有正确图形驱动。images：用户会话中 `C:/Users/99004/xwechat_files/wxid_cav22v8rz85d22_0a70/temp/RWTemp/2026-12/19d2312b7fdb09be94764904aed27c81/c2675b6d61d5cb20675e1920ae654be8.jpg`、`.../813e1554a0187c677e37027419d028b5.jpg`。 |
| 入口探针 | `E:\ipados\out\run16-entry-probe\gaokun3-entry-probe-esp.zip`：旧 `kernel.macho` 入口小范围临时替换为 PSCI `SYSTEM_OFF`；MateBook 选条目后立即关机。这排除了“机器根本没到内核入口”，证明执行到了可发出 power-off 的入口代码。SMC 探针在当时未按预期关机，**仅 SMC 失败不能反推没到入口**。后续 Table 的 HVC/SMC 对照只能按具体包解读，不能宣称整个 UEFI 无 PSCI。 |
| MMU 与返回高地址 | 用独立探针在开启 MMU 前后、栈/映射等观察点放关机信号，顺序定位。后面在保留跳过 PAC 初始化的情况下，`run23` 探针在已执行的 `_arm_init` 内执行关机；用户反馈“自动关机”。这条证据依赖诊断补丁，不是普通内核成功。 |
| PAC 测试 | 跳过初始化后能到 `_arm_init`，但把原始 `PACIBSP` 放在关机动作前面的 **run 24** 探针用户反馈“停住”，没有走完关机。结论是当前观察到 PAC 初始化与 `PACIBSP` 附近都阻止后续执行，**没有验证具体异常码，也没有证明全路径所有 PAC 指令行为**。将 12377 `arm64e` 转 `plain arm64` 是受支持的后续路线之一；不能将 patch arm64e 产物换名成 arm64，不能把只跳过初始化裁成发布内核。 |
| 交接前旧链最后状态 | 没有见过 iPadOS 17.7.11 用户态或桌面；最新一次所见是 DarwinBoot 的 handoff（新增证据见本节“后续真机回报”）。没有证据需要重刷 PDraw/bootloader/NVR 或解除 Secure Boot 等来“修复”上述用户态。不要在早期依赖尚未就绪的 GPU、Wi‑Fi 上花时间。 |

### 后续真机回报：最新版构建后显示 DarwinBoot handoff

用户回报“最新版已经编译通过”，提供照片 `C:\Users\99004\xwechat_files\wxid_cav22v8rz85d22_0a70\temp\RWTemp\2026-12\19d2312b7fdb09be94764904aed27c81\963857455b7d95481b21757e9080809d.jpg`（拍摄时间未核实）。它替代旧结论“最新产物只完成编译，真机尚未显示 handoff”。照片是 **普通构建链的可视证据，不是之前的 PSCI 探针结果**。证据记录的是屏幕，不是串口或 ELF 检查工具：

- `DARWINBOOT: GOP linear framebuffer unavailable (base 0); continuing headless`
- `window auto 0x40000000 (config 0x10000000, ... high 0x100000000..0x880000000 ...)`、`window head=0x1132C000`，可见 `usable=0x33090D000 excluded ranges=6 of 64`。它是 DarwinBoot 选定窗口和排除表，不是 XNU 成功使用了所有物理内存的证明。
- `payload disk not located; disabling outside-bs for safety`、各输入 `0x0 + 0x0 ... usable 0x0`，以及 `video base=0x0 display=0 row=0 width=0 height=0 depth=0`。U 盘只提供启动载荷，尚未提供 payload disk/initrd。将磁盘与串口/视频同时可用归为启动后续项。
- `command line: -v boot-progress=1`；`inputs validated; exiting boot services`；`hand-off to the kernel`。
- `kernel va 0xFFFFFFF007004000 pa 0xCB004000`、`entry pa 0xCB3F0488`、`args pa 0xCC328000`、`entry words 140006F5 ...`。可见 `CurrentEL 1`、`SCTLR_EL1 0x30D0180D`、`TCR_EL1 0x2B0003518` 的十六进制字段和 `TGran4 0 / TGran16 1 [supported]`。
- `Exiting boot services` 和绿块提示文字。图中 **没显示成功绿色方块**，也没显示 XNU 自身日志、桌面或 launchd。这里主要确认的是新的真机已到 DarwinBoot handoff。入口指令看起来为合法 A64 分支；是否为普通内核入口之后执行到 C 代码，需下一项日志区分。原照片分辨率/反光使个别长行最右端可能被截断，别猜测未显示字段。

**下一次只补一个证据。** 若机器仍显示同一屏，具体看的是“**选择条目之后**是否立即黑屏/自动关机/重启，或过了一阵状态变化”，以及有无 `boot-progress` 诊断页或 `panic` 等 XNU 输出。请拍摄**最新屏幕照片/短视频**，如有两个稳定画面则分别拍；**同时把照片的一种可追溯依据（ESP 里的内核 SHA-256 或该次 GitHub run 链接）和实际反应**一起留下来。不要从这一帧就判断是 MMU、PAC、GIC、根文件系统或 GPU 的问题。XNU 17 发布构建是否显著改变前版 PAC 障碍，照片本身没有给出答案。实质下一步是可定位的 XNU 早期输出点；不盲目继续加载驱动、也不照抄照常运行的 `boot-progress=1` 说明页：**本项目的 `gaokun3-boot-progress-17.patch` 没有加入该整屏诊断实现**，它主要用钩子改 `kprintf`/控制台路径并包含 `XNU_BOOT_PROGRESS` 的条件宏。当前锁定的构建脚本默认将该宏设为零，不能仅凭参数 `=1` 假定已绘制 UniXNU 诊断页。串口/屏幕展示先验证打印通路，不要对无日志直接解释为没执行。

**诊断包操作参考**：`E:\ipados\out\run24-skip-pac-pacibsp-test\` 里有 `kernel.macho`、`probe.json`、`ESP\`、`ESP-SHA256SUMS`、`gaokun3-skip-pac-pacibsp-test-esp.zip`（7759449 字节，ZIP SHA-256 `589ED7B7E03BE305E7A5A270A1DC4DCA4FBB6E603B23237C870DC7CB4E5E80CA`）。`probe.json` 明确：`checkpoint="arm_init_pac_inline"`，`patch_va="0xfffffff007baf600"`，原指令 `0xd503237f`，`delay_seconds=0`，`psci_action="poweroff"`，`psci_functions=["0x84000008"]`，`conduit="smc"`，`skip_pac_init=true`，`pac_init_branch_word="0x1400002f"`；只改了 `start=5354340,size=4` 和 `start=12236288,size=36` 两处输出文件范围。对应的内核 SHA-256 为 `265D0848761F2A43FD95EC7720BB940695D8B4123B3076D7263CC05944F70D4E`。该 ZIP 的 BOOT、DarwinBoot、ADT、TOML 与 run16 一致。**这个包不是普通启动包**。别再把 run24 这类包当“最新正常的 iPadOS 17”；17 的 Adler／转交还需要看真正的 17 构建产物。

## 7. 已执行的重要命令与核验范围

**Windows（本地，路径 `E:\ipados` 的工作目录）**：用 PowerShell `Get-FileHash` 验证 #15、run16、run24 载荷和 ZIP；用 `Expand-Archive` 展开下载包；把旧 ESP 逐文件拷到 FAT32 U 盘 `G:` 曾发生于真机操作，最后一个有效启动链是 run16 的 ESP，后来用探针包测试。交接会话没操作 U 盘，不能保证当前 `G:` 是哪一个包。Git clone 参考资料、读取日志，Python 用 `yaml.safe_load` 实际检查 workflow，`shasum`/`Get-FileHash` 复核；Windows Python 工具试图找 Git MSYS bash 可执行时遇到本机路径/启动问题，不能把它说成 GitHub shell 语法已验证。相关 `py_compile` 与早期修补脚本已跑过，无法从当前环境回收所有历史 stdout。

**macOS runner（GitHub，各步 `bash` / `set -euxo pipefail`，工作路径 `$GITHUB_WORKSPACE`）**：

- 最新 YAML 现使用的环境与关键步骤可直接在 `E:\ipados\.github\workflows\gaokun3-kernel-build.yml` 看全文。重要调用有 `python3 "$unixnu/unixnu" defconfig gaokun3_defconfig -D "$device"`，`python3 "$unixnu/unixnu" fetch -D "$device"`，`status --json`，`porting-record.py check --device "$device"`，`dtc -I dts -O dtb ...`，`make-adt.py --dtb ... --os-profile .../ipados-17.7.11-21H461/profile.toml --board "$device/board.toml" --output ...`，以及 `python3 "$device/../tools/validate..."` 的实际位置以 workflow 准：`python3 "$GITHUB_WORKSPACE/tools/validate-gaokun3-adt.py" "$output/gaokun3.adt"`。上述接续以 workflow 的 logs 和退出码为准，不把未核实历史输出补造成功。
- **XNU**：用 `$RUNNER_TEMP/build-gaokun3-kernel.py` 加载 `$unixnu/scripts` 的 `unixnu.cli` / `unixnu.config.Context`，诊断 `Context.refuse_example=lambda self: None`，执行 `cli.main(["build","kernel","-D",str(device),"--skip-prelink"])`。通过 `JOBS=1` 与 Apple Clang/SDK 运行，输出保存、检查。
- **UniXNU**：`clone --recurse-submodules`、固定 `UNIXNU_COMMIT`；EDK2 `git clone --recurse-submodules ...mu_basecore.git "$edk2"`、固定 `MU_BASECORE_COMMIT`、子模块 `MdePkg/Library/BaseFdtLib/libfdt`、`MdePkg/Library/MipiSysTLib/mipisyst`、`BaseTools/Source/C/BrotliCompress/brotli`；`bash "$unixnu/package/build.sh" -b DEBUG -t CLANGDWARF`。UEFI 阶段路径用 `$RUNNER_TEMP` 内 EDK2，不改写 XNU 编译器。
- **DarwinBoot**：历史运行 `build -p DarwinBootPkg/DarwinBoot.dsc -a AARCH64 -b DEBUG -t CLANGDWARF -n "$JOBS"` 未进入驱动编译。最新 workflow 指定 `-m DarwinBootPkg/Driver/DarwinBoot.inf`。本地 YAML 解析通过，但 Bash 语法和 EDK2 编译要在 macOS runner 验证。

**本地诊断生成（旧 27 基线与人工核验）**：

- 本地已固定 `E:\Codex\toolchains\LLVM\bin\llvm-objdump.exe` 校验 A64 指令。历史诊断用 `python -m py_compile E:\ipados\tools\patch-gaokun3-xnu-progress.py` 检查脚本，并只改写 `E:\ipados\out\run...\kernel.macho` 输出副本。重做探针时先核对输入的 SHA-256，保存 `probe.json`，保留原镜像。已有 `E:\ipados\logs\*` 内有 Linux/WSL、QEMU 和工具链探针的历史记录，不能代替 macOS Actions 或 MateBook 当前 17 主内核的证据。
- 真机在 UniXNU 选中条目时用 `Esc` 停倒计时、方向键选择、Enter 启动。探针的英文错误画面没有提供；屏幕停住不等同于已经取得 CPU/异常日志。真机验证若仍停住，先保存输入版本、屏幕表现和供电结果，再提出下一诊断点。

## 8. 不重复做的操作

1. **不要反推或覆盖已确认的构建条件**。不重跑 VMAPPLE 基线、不再盲换 CLANGPDB/CLANGDWARF 或装 Windows `llvm-lib`、不重新做相同 DarwinBoot 模板排查，不丢当前的原始日志和 Artifact。
2. **不要用旧快照覆盖当前配置**。工作流当前文件与远端 `main` 同哈希（交接时），旧 `E:\ipados\tools\gaokun3-kernel-build.yml` 或 `E:\ipados\out\gaokun3-github-upload-20261226\` 的上传副本含旧 board/series/脚本，不能拿它们覆盖本地 `E:\ipados`。不要向错误嵌套路径 `platform\gaokun3\gaokun3-github-upload-20261226` 再传一遍。
3. **不要改变当前 bring-up 目标或扩大其硬件范围**。保持 iPadOS 17.7.11 profile、plain arm64、16 KiB 页和跳过 prelink 的当前诊断入口，直到有新产物证实。不要手改 16384 为 4096，不把 `board.example=true` 改成 false 后再当正式 release，不在这一阶段加 GPU/WiFi/音频/120 Hz。
4. **不要重新做尚未出新的错的工具链排障**。LLD 单独安装、Homebrew LLVM/LLD 工具检查、UniXNU CLANGDWARF 和 DarwinBoot 配置路径已修；新日志没有报错就不改。`BASH_SOURCE` 与 `.pdb` 警告可忽略。不要将无法找回 job 链接作为重跑理由，先核对 run、日志与文件 SHA。
5. **不要把探针当稳定内核，也不只凭一个检查点做无关修改**。PSCI reset/off、skip PAC、inline 替换、改 `PACIBSP` 都只用于定位。SMC 探针未关机或 PAC 探针停住，不能推出整个 UEFI/PAC 系统结论；具体异常和全路径未验证。不要修尚未证明有问题的 SCTLR、MMU、GIC、DarwinBoot handoff。若转入 plain arm64 的 12377 支持，另做构建输入与全内核适配。
6. **不要反复做旧镜像真机测试或动内部盘**。`E:\ipados\out\run16-verify`、`E:\ipados\out\run24-skip-pac-pacibsp-test`、`E:\ipados\out\run23-skip-pac-arm-init-inline` 是旧 27 诊断输入/输出，不能当新的 17 普通内核。保留可启动备份 U 盘；本轮只做 U 盘降维验证。不刷内部盘、不改 UEFI/NVRAM、不擦除已有系统或 Android 分区。
7. **不要把本地 runN 与 GitHub Actions #N 当作同一编号**。例如本地 `E:\ipados\out\run24-skip-pac-pacibsp-test` 是历史诊断包，远端在页面确认的是 Actions #24。本地脚本自检时，也避免把尝试运行 Python 子进程的错误当 GitHub Bash 校验通过。

## 9. 下一个 Codex：精确操作与完成条件

**可按顺序复制执行，`E:\ipados`、`C:\Users\99004\...` 是交接本机的完整路径，G 盘\uid 别在 Mac 照搬。** 以下每一步必要输入来自上表/working tree。不在本文顺带写入任何内部磁盘或 NVRAM。

### 步骤 1（Windows PowerShell）：验证交接起点

```powershell
$workflow = 'E:\ipados\.github\workflows\gaokun3-kernel-build.yml'
Get-FileHash -LiteralPath $workflow -Algorithm SHA256
Get-Content -LiteralPath $workflow
Test-Path -LiteralPath 'E:\ipados\.git'
```

期望交接时工作流 SHA-256 为 `7603B892553B85FA6D78D9F65228F0145C4FD95BA4B877529985F78FBB5D4CDEE`。若 `Test-Path` 输出 `False`，仍指本地无 Git 元数据，不计算本机 commit。若你确实改用 Git clone，新建工作目录、同步确认的配置文件，再算 diff；不要在含用户其它旧 `out`/日志的目录初始化后把整套文件提交。

期望交接时工作流 SHA-256 为 `7603B892553B85FA6D78D9F65228F0145C4FD95BA4B877529985F78FBB5D4CDEE`。若 `Test-Path` 输出 `False`，仍指本地无 Git 元数据，不计算本机 commit。若你确实改用 Git clone，新建工作目录、同步确认的配置文件，再算 diff；不要在含用户其它旧 `out`/日志的目录初始化后把整套文件提交。

### 步骤 2（显示器 / GitHub Actions，完全授权的上传与启动）

1. 打开 <https://github.com/happyday-spring/apple-clang-arm64e-check/blob/main/.github/workflows/gaokun3-kernel-build.yml>，核对仓库 `happyday-spring/apple-clang-arm64e-check`、分支 `main`、该文件内容与本地 SHA 相符。**如果已相同，不需要制作空提交。** 缺该文件或不同时，将 `$workflow` 上传到仓库 `.github/workflows/gaokun3-kernel-build.yml`，提交 `main`。不要上传整个 `E:\ipados`，仓库只需要 `E:\ipados\.github\workflows` 的最新 workflow 和 `E:\ipados\platform\gaokun3` 下按此前归档所需的非缓存源文件、`E:\ipados\tools\validate-gaokun3-adt.py`。若此前其它模块没上传成功，对照 `E:\ipados\out\gaokun3-github-upload-20261226` 中对应上传文件，不用快照覆盖已在远端的新配置。
2. 在 <https://github.com/happyday-spring/apple-clang-arm64e-check/actions/workflows/gaokun3-kernel-build.yml> 点 **Run workflow**，选 **main**，在后续弹出的确认中提交一次。记录新的 **run ID、Attempt、Action duration、实际 job ID**，别选取旧 run16。页面若因列表刷新/未登录拿不到新记录，手动刷新或从 work flow 页面点新 run；不要当日志轮询过载的 API 403 直接猜已有失败。
3. 只等当前 job。若 macOS runner 容量不足提示排队会延迟；先用页面状态确定，不重跑同一 job。如果以后授权可读 Actions 并安装 `gh`，经正常 `gh auth login` 后命令为 `gh run view '<RUN_ID>' --repo 'happyday-spring/apple-clang-arm64e-check' --json status,conclusion,headSha,jobs,url` 与 `gh run watch '<RUN_ID>' --repo 'happyday-spring/apple-clang-arm64e-check' --exit-status`。`<RUN_ID>` 填 **本页真实的新 run ID**，不是 `52079721688` 的旧探针。

### 步骤 3：工具和 DarwinBoot 修复是否真生效

在本次 run 的网页展开 `Build UniXNU package and Gaokun3 DarwinBoot` 与 `Stage minimal Gaokun3 ESP`。核对 `Check Apple build host` 的 Homebrew clang、llvm-ar、ld.lld，确认 UniXNU 编译输出与 `darwinboot/Conf/{target,tools_def,build_rule}.txt` 都已生成，再看 DarwinBoot 构建是否实际调用 `-m DarwinBootPkg/Driver/DarwinBoot.inf`，能走到 `Stage minimal Gaokun3 ESP`。若失败，先取该 run 真正完整日志和 `gaokun3-darwinboot-build.log`；可能的新失败（例如 DarwinBoot 自身编译、链接或路径前缀）尚未验证，不能预先写成“已成功”。

通过界面在同一个 run 的 **Artifacts** 区下载三个包（若相应下载在浏览器提示确认，选择单独目录）。本机 PowerShell 可用（目录 C:\Users\99004\Downloads\gaokun3-run-NEW 先建好）：

```powershell
$runDir = 'C:\Users\99004\Downloads\gaokun3-run-NEW'
New-Item -ItemType Directory -Path $runDir -Force | Out-Null
Get-ChildItem -LiteralPath $runDir -Filter '*.zip' | Select-Object Name,Length,LastWriteTime
Expand-Archive -LiteralPath (Join-Path $runDir 'gaokun3-minimal-uefi-chain.zip') -DestinationPath (Join-Path $runDir 'chain') -Force
Get-FileHash -LiteralPath (Join-Path $runDir 'chain\ESP\EFI\UniXNU\Payloads\kernel.macho') -Algorithm SHA256
Get-FileHash -LiteralPath (Join-Path $runDir 'chain\ESP\EFI\UniXNU\Payloads\DarwinBoot.efi') -Algorithm SHA256
Get-FileHash -LiteralPath (Join-Path $runDir 'chain\ESP\EFI\UniXNU\Payloads\kernel.macho.adt') -Algorithm SHA256
Get-FileHash -LiteralPath (Join-Path $runDir 'chain\ESP\EFI\BOOT\BOOTAA64.EFI') -Algorithm SHA256
Get-ChildItem -LiteralPath (Join-Path $runDir 'chain') -Recurse -File | Select-Object FullName,Length
```

这个解包路径只针对**新下载的 ZIP**，核对它的 `SHA256SUMS` 与上表同类项；未成功拿到新工件时两个二进制 Artifact 可能没有。不要混淆 `E:\ipados\out\run16-verify`。可用本机工具验证 Mach-O，例如：

```powershell
$objdump = 'E:\Codex\toolchains\LLVM\bin\llvm-objdump.exe'
& 'E:\Codex\toolchains\LLVM\bin\llvm-objdump.exe' --macho --private-headers (Join-Path $runDir 'chain\ESP\EFI\UniXNU\Payloads\kernel.macho') | Select-Object -First 20
```

核对 Mach-O 64、`arm64` 目标、bundle/版本与 SHA。文件在 ESP 中并不能证明它是 17，应以产物或构建 profile 实证。缺 DarwinBoot/内核或只生成了内核 Artifact 时，按真实日志排查，不要上机试旧包。新 `gaokun3-kernel-build-evidence.zip` 如有 `gaokun3-darwinboot-build.log`，先留在完整证据中，不误当 ESP 文件。

### 步骤 4：在真机上最小化验证（有成功的新产物才做）

在 **Windows PowerShell** 先用 `Get-Disk`/`Get-Volume` 核对 `G` 是本次使用的备用 FAT32 U 盘；确认后再拷贝。以下 `$esp` 取新下载的解包目录。

```powershell
$usb = 'G:'
$volume = Get-Volume -DriveLetter G | Select-Object DriveLetter,FileSystem,Size,DriveType
$volume
if ($volume.DriveType -ne 'Removable' -or $volume.FileSystem -notmatch '^FAT32$') { throw 'Verify that G: is the intended FAT32 removable USB drive' }
$esp = Join-Path $runDir 'chain\ESP'
Copy-Item -Path (Join-Path $esp '*') -Destination "$usb\" -Recurse -Force
Get-FileHash -LiteralPath "$usb\EFI\UniXNU\Payloads\kernel.macho","$usb\EFI\UniXNU\Payloads\kernel.macho.adt","$usb\EFI\UniXNU\Payloads\DarwinBoot.efi","$usb\EFI\BOOT\BOOTAA64.EFI" -Algorithm SHA256
Get-Content -LiteralPath "$usb\EFI\UniXNU\unixnu.toml"
```

不要直接往 C 盘/设备内置 ESP 写。如果 `G` 是系统安装盘或非清单 U盘，停止复制。若目标是更新旧 U盘，保留一份独立的备用启动 U 盘或 ZIP；显示或更新没有响应时，按硬件重启并选择备用 U 盘的实际结果继续。为安全保留备用 U盘与 Windows 盘，此阶段不刷内部盘、不改变 NVRAM；不在未验证普通 17 内核前用这些探针去动内部系统。

从备用 U盘 启动、在 UniXNU 选 `Gaokun3 XNU`，只验证一个新变量：**新 17.7.11 构建能否跨过早期 arm64 相关的阻塞**。做了这步之前不重跑旧的 UEFI/handoff 探针、不提前加 GPU/Wi-Fi。记录屏幕、自动关机/重启、停住时间等。“停住”可拍摄但不等同于 CPU fault；不要用电源长按作为结论。若还需要诊断 17，先用同源的 17 普通内核与已保存日志，然后重新做有 hash、参数、观察点的探针；不要拿 `E:\ipados\out\run24-skip-pac-pacibsp-test` 的 arm64e 文件冒充 17。本轮完全未验证普通 17 内核是否越过 PAC 障碍或开机到达用户态。

### 步骤 5：保留本次输入/输出

新 run 留存页面 URL 与 job、完整日志、`gaokun3-kernel-build-evidence.zip`、可用的成品 Artifact 和哈希。下载 ZIP 可通过网页或经正常 `gh auth login` 授权后的 `gh run download <RUN_ID> --repo happyday-spring/apple-clang-arm64e-check --dir E:\ipados\logs\gaokun3-run-NEW`；把 `<RUN_ID>` 与 `NEW` 换成本次实际值。不要为下载编排 token，不要用 GitHub REST 限流绕过。保留 `C:\Users\99004\Downloads\gaokun3-run-15`、`E:\ipados\out\run16-verify`，不要覆盖其二进制和 ZIP。下一个对话的具体完成条件：

- **构建完成证据**：新 run 绿色，DarwinBoot 日志/build 产物齐全，新 17 内核实际 Mach-O/架构及哈希与成功 artifact 一致，并且通过 UEFI 配置阶段。只看它是绿色的并不能断言目标为 17，必须看真实产物或该次构建的 `status` 和 `profile`。
- **下一真机判断点**：新普通 17 内核首次实际选择后的供电/重启/屏幕结果和后续调用堆栈。最小启动链已通过不等于桌面成功。首次显示器输出还没解决，GOP 线性 framebuffer 还是未知/零基址回退的证据应保留。后续技术分支由新 17 日志决定：若要继续支持旧 arm64e，那将涉及在构建与 XNU 代码中切到 plain arm64，并保持 16 KiB 页及版本匹配，不是重复安装 lld 或替换成旧基线。

## 10. Run-34 后续实测与下一检查点

### 10.1 已核对的本地产物与真机反馈

- 本地产物目录为 `E:\ipados\artifacts\run-34\uefi-chain\ESP`。BOOTAA64.EFI、DarwinBoot.efi、kernel.macho 和 kernel.macho.adt 均与随包 SHA256SUMS 一致。
- 内核为 Mach-O ARM64，CPU subtype 为 0。证据包的目标 profile 为 iPadOS 17.7.11 / 21H461 / XNU 10063.141.1，原始内核 SHA-256 为 `f97d0101701bcdcaeb14afe605da26fcf2c6fd29f77546b6bd7ff2778c5e703b`。
- 用户提供的普通启动照片停留在 DarwinBoot 交接提示，视频参数全为零。源码在调用 ExitBootServices 之前打印该提示。
- 入口关机诊断包为 `E:\ipados\out\run34-entry-probe\gaokun3-run34-entry-poweroff-smc.zip`，诊断内核 SHA-256 为 `9e70b6b55e692db62f458d160adaa19fd605f900b097751045e67da975f5d190`。该副本在入口 `0xfffffff0073f0488` 放入 PSCI SYSTEM_OFF / SMC 代码。
- 用户随后反馈“设备已经自动关机了”。据本次测试包上下文，确认执行链已到达入口探针并触发关机。用户反馈记录见 `E:\ipados\out\run34-entry-probe\hardware-result.json`。
- 普通内核在入口后的原始初始化、根卷挂载和用户态首启仍待验证。

### 10.2 启动页表粒度的静态核对

板级配置与构建状态记录声明 16384 字节页。run-34 二进制在 `0xfffffff0073f229c` 把启动常量 `0x22a51a251a` 写入 TCR_EL1，其中 TG0 为 0、TG1 为 2，对应 4 KiB 粒度。启动汇编还包含 0x1000 字节的页表步进与 21 位的块索引。16 KiB 配置的编译生效情况及对应源码适配需继续核对。

### 10.3 下一次真机测试

已准备 `E:\ipados\out\run34-before-mmu-probe\ESP`，菜单项为 `run-34 pre-MMU test - automatic power off`。

- 该副本从 run-34 原始内核生成，在 `0xfffffff0073f2350` 的 SCTLR_EL1 写入位置跳转到关机探针。
- 诊断内核 SHA-256 为 `292d98e850ac6d2fb532c2551452a076313554bc024bf9676a49f15828f525e8`，ZIP SHA-256 为 `d86484c1b364b131eff38f0a66d6f5d98131d58711f0d303c50585eb38f116f4`。
- 分支目标、关机指令、配置引用、ADT、清单和 ZIP 完整性检查通过。用户随后反馈“这次没有自动关机，还是停在原来的画面。”该检查点仍待确认，记录见 `E:\ipados\out\run34-before-mmu-probe\hardware-result.json`。
- 自动关机可确认原始启动汇编已执行到开启 MMU 前。若保持通电且画面停住，继续使用更早的检查点定位。

### 10.4 与 sheng 总结文档的验收点对照

参考文档为 `E:\ipados\SUMMARY.md`，内容记录 Xiaomi Pad 6S Pro / SM8550 / iPadOS 27 的移植过程。第 4 节把真机 UniXNU 菜单列为 Phase B 结果，把内核入口执行列为 Phase D 的一个结果。

Gaokun3 当前已达到菜单和内核入口诊断两个验收点，并有最小内核与 UEFI 链的成功构建产物。完整系统打包、根卷和 Data 初始化、launchd 与桌面仍待各自验证。

### 10.5 MMU 前探针停留画面后的页表容量核对

入口关机探针已有用户通过反馈，原始窗口下的 MMU 前关机探针随后收到停留原画面的反馈。当前继续定位两个检查点之间的启动代码。

本地反汇编与 `upstream/UniXNU/patches/xnu/native-4k-bootstrap-capacity.patch` 对照发现，run-34 以 0x1000 字节步进分配启动页表，并在页表游标达到起点加 0x10000 字节时跳往 `0xfffffff0073f2284` 的原地循环。用户之前照片显示自动内存窗口为 0x400000000 字节，即 16 GiB。后续 A 项关机反馈确认执行已进入这个页表池耗尽分支。

DarwinBoot 源码在 `window-auto=0` 参数出现时使用 ADT 配置的窗口。已核对 run-34 的 ADT 中 `darwinboot-memory-size` 为 0x10000000 字节，即 256 MiB，并确认已构建的 DarwinBoot.efi 含该参数字符串。

已准备 `E:\ipados\out\run34-memory-window-tests\ESP`，菜单倒计时为 15 秒，含两个诊断入口。

- `A run34 table-limit - power off` 在页表池耗尽路径设置关机信号。自动关机可确认进入该失败路径。其内核 SHA-256 为 `13aba2f4cc7ba2042a5d5774b410d073a4b3b3d941359f43767bc23dd3654e98`。
- `B run34 256MiB pre-MMU - power off` 使用 `window-auto=0` 和 ADT 中的 256 MiB 窗口，在开启 MMU 前设置关机信号。自动关机可确认该配置下已到达此检查点。其内核 SHA-256 为 `292d98e850ac6d2fb532c2551452a076313554bc024bf9676a49f15828f525e8`。

两个内核均从 run-34 原始内核制作，分支目标、探针指令、ADT、配置路径、磁盘及 ZIP 清单检查通过。组合 ZIP 的 SHA-256 为 `fa53d27d5988922e94f84e0319ad2082a9baf0ce13eaf31034f3fdfea1093b28`。

2026-12-27 用户反馈“都关机”，据本次 A/B 测试上下文将两项均记录为用户反馈通过。A 确认自动窗口下进入页表池耗尽路径，B 确认固定 256 MiB 后到达开启 MMU 前的检查点。记录在 `E:\ipados\out\run34-memory-window-tests\hardware-result.json`，包含所准备的两个内核及 ZIP 哈希。镜像关联依据为聊天测试上下文。

### 10.6 固定窗口配置与 MMU 后探针

本地 `platform/gaokun3/board.toml` 的 `payload.kernel_args` 和 `.github/workflows/gaokun3-kernel-build.yml` 的最小 ESP 模板均加入 `window-auto=0`。该参数使用 ADT 的 0x10000000 字节窗口，修正已验证的自动扩窗容量冲突。`platform/gaokun3/porting.toml` 的 memory 区域补充本次结果。工作流修改已通过 YAML 与内嵌 TOML 解析，后续 Actions 执行结果待验证。

下一份诊断包为 `E:\ipados\out\run34-after-mmu-probe\ESP`，ZIP 为 `E:\ipados\out\run34-after-mmu-probe\gaokun3-run34-after-mmu-poweroff-smc.zip`。菜单项为 `run34 256MiB post-MMU - power off`，倒计时 5 秒。

- 从 run-34 原始内核生成，参数为 `-v boot-progress=1 window-auto=0`。
- 检查点为 `0xfffffff0073f2358`，处于 SCTLR_EL1 写入与随后的 ISB 之后。原指令 `0xf2e00001` 替换为 `0x17fff86a`，跳往 `0xfffffff0073f0500` 的 PSCI SYSTEM_OFF / SMC 序列。
- 修改范围为文件偏移 `0x3ec500` 的 32 字节和 `0x3ee358` 的 4 字节，其余数据已逐段比对。内核 SHA-256 为 `e34132ff7124211428dfe338efadac075b9db158c209278725ab199b8be607f3`，ZIP SHA-256 为 `7a677dff88d0e753222fc586148b6886d7f10cc9872f2af5c054289eec0d048c`。
- 反汇编确认 MMU 开启指令、ISB、诊断分支和 SMC 序列。ADT 验证、文件清单、配置路径、ZIP CRC 与逐文件比对均通过，13 个结构化移植区域检查通过。

用户将此 ESP 中的整个 EFI 文件夹复制到 U 盘根目录后进行启动测试。2026-12-27 用户反馈“这次也自动关机了，接下来怎么做？”，据该测试上下文确认执行到达 MMU 开启与 ISB 之后的检查点。反馈及所准备的内核、ZIP 哈希记录在 `E:\ipados\out\run34-after-mmu-probe\hardware-result.json`。

run-34 启动页表使用 4 KiB 的配置差异仍待处理。本次使用同一内核基线继续推进检查点，后续需核对 16 KiB 配置进入编译的路径。

### 10.7 转入 arm_init 的双检查点

已准备 `E:\ipados\out\run34-arm-init-tests\ESP`，ZIP 为 `E:\ipados\out\run34-arm-init-tests\gaokun3-run34-arm-init-tests.zip`，SHA-256 为 `e3b2618eae1fffbd41feaebba8162016dfe18ee6bc80a2ff6372993e51cfb27d`。菜单倒计时 15 秒，默认选择 A。两个诊断内核均从原始 run-34 生成，使用 `-v boot-progress=1 window-auto=0` 和同一 256 MiB ADT 窗口。

| 菜单项 | 检查点 | 自动关机确认的执行范围 |
|---|---|---|
| `A run34 before arm_init - power off` | `0xfffffff0073f2388`，启动汇编末尾的 RET | 已走到转入 arm_init 之前的最后一条指令 |
| `B run34 arm_init stack - power off` | `0xfffffff0079b9c44`，arm_init 内第一次辅助函数调用前 | 已进入 arm_init，执行栈帧建立、寄存器保存、初始全局读取与栈写入 |

- A 原指令为 `0xd65f03c0`，替换为 `0x17fff85e`。内核 SHA-256 为 `06084062ab681cc7c1f6094e4e1c348704940e2398a4be2dc413ff10b3bcc05f`。
- B 原指令为 `0x97e8be3f`，替换为 `0x17e8da2f`。内核 SHA-256 为 `bc43837a56cf2f641ff4231db82bb71bf2c1bfec517880f05e905c160151156d`。
- 两个分支均跳往 `0xfffffff0073f0500` 的 32 字节 PSCI SYSTEM_OFF / SMC 序列。每个内核只修改检查点的 4 字节和该关机序列区域，其余内容逐段比对通过。
- 反汇编核对了 arm_init 目标地址、原始栈帧指令及两个诊断分支。配置引用、两份 ADT、256 MiB 窗口、文件哈希、ZIP CRC 和 ZIP 逐文件比对均通过。

用户将此 ESP 中的整个 EFI 文件夹复制到 U 盘根目录，分别启动 A 与 B，并反馈“都关机了”。A 确认已走到转入 arm_init 前的最后一条指令；B 确认已进入 arm_init 并完成初始栈帧、寄存器保存和栈访问。记录在 `E:\ipados\out\run34-arm-init-tests\hardware-result.json`。后续继续定位 arm_init 内部辅助调用的返回点。


### 10.8 arm_init 辅助调用返回点

用户已反馈 10.7 的 A、B 两项均自动关机。该结果把已确认范围推进到 `arm_init` 的第一个辅助调用入口。已准备下一包 `E:\ipados\out\run34-arm-init-return-tests\ESP`，ZIP 为 `E:\ipados\out\run34-arm-init-return-tests\gaokun3-run34-arm-init-return-tests.zip`，SHA-256 为 `45646da1089f91e5373cbca642681dbf284882a95b6cc230107543d771f163c8`。修正版已为四个诊断内核分别补齐匹配的 `.macho.adt` sidecar；四个菜单项均使用 `-v boot-progress=1 window-auto=0` 和 256 MiB ADT 窗口，默认选择 C。

| 菜单项 | 检查点 | 通过后确认的范围 |
|---|---|---|
| `C after arm_set_kernel_tbi - power off` | `0xfffffff0079b9c48` | `_arm_set_kernel_tbi` 返回 |
| `D after first PE_init_platform - power off` | `0xfffffff0079ba1bc` | 第一次 `_PE_init_platform` 返回 |
| `E after ml_parse_cpu_topology - power off` | `0xfffffff0079ba254` | `_ml_parse_cpu_topology` 返回 |
| `F after arm_vm_init - power off` | `0xfffffff0079ba380` | `_arm_vm_init` 返回 |

对应诊断内核 SHA-256 依次为 `da3533447439b627f84b1b854373ace6425670ce78f1e5e81d94f7abb201a89e`、`00b6108a7f010989c340da1c06592ed9286740ccf37e19e7eb25038d0ebbd279`、`4066efbbb23da0d992bdf31386005cff3d828b4bebe25de8f089da02c5630ec5`、`c3799a69354f65b75c9561f15643eb256c3400c16c8cb6de0ea9b0dd2e9654dd`。每个内核只修改关机探针区域和对应检查点的 4 字节，四份 ADT sidecar 均与已验证的 run-34 ADT 一致；生成包的清单、ZIP CRC、菜单和分支目标已复核。

用户按 C、D、E、F 顺序测试，四项均自动关机。C 确认 `_arm_set_kernel_tbi` 返回；D 确认第一次 `_PE_init_platform` 返回；E 确认 `_ml_parse_cpu_topology` 返回；F 确认 `_arm_vm_init` 返回。记录在 `E:\ipados\out\run34-arm-init-return-tests\hardware-result.json`。

### 10.9 arm_init 后半段检查点

10.8 的四个修正版检查点均已得到用户自动关机反馈，说明 `arm_init` 已完成 `_arm_vm_init` 并继续执行。下一包为 `E:\ipados\out\run34-arm-init-late-tests\ESP`，ZIP 为 `E:\ipados\out\run34-arm-init-late-tests\gaokun3-run34-arm-init-late-tests.zip`，SHA-256 为 `ad88414826e0b4f85a9309e6295a27a4c7c492653e5d58f5320394dfd403b721`。修正版为每个诊断内核配套 `.macho.adt` sidecar，菜单默认 G。

| 菜单项 | 检查点 | 通过后确认的范围 |
|---|---|---|
| `G after serial_init - power off` | `0xfffffff0079ba39c` | `_serial_init` 返回 |
| `H after PE_init_printf - power off` | `0xfffffff0079ba4d0` | `PE_init_printf` 返回 |
| `I after PE_init_cpu - power off` | `0xfffffff0079ba50c` | `PE_init_cpu` 返回 |
| `J after fiq_context_init - power off` | `0xfffffff0079ba514` | `fiq_context_init` 返回 |
| `K before machine_startup - power off` | `0xfffffff0079ba5b0` | 已执行到 `machine_startup` 调用点之前 |

用户按顺序测试到 H，并反馈“H 没关机”。照片仍停在 DarwinBoot hand-off 文本，说明没有到达 `PE_init_printf` 返回后的检查点。当前范围缩小到 `serial_init` 返回之后至 `PE_init_printf` 返回之前。

### 10.10 控制台初始化二分检查

H 检查点未关机，已准备 `E:\ipados\out\run34-console-init-bisect\ESP`，ZIP 为 `E:\ipados\out\run34-console-init-bisect\gaokun3-console-init-bisect.zip`，SHA-256 为 `743b849b9d73a2901f35b24eeef2f6256fbc2f3e45cd22120e3ecdc57b04f489`。每个诊断内核均有匹配的 `.macho.adt` sidecar，菜单默认 L。

| 菜单项 | 检查点 | 通过后确认的范围 |
|---|---|---|
| `L after kernel_startup_initialize_upto - power off` | `0xfffffff0079ba3a8` | `kernel_startup_initialize_upto` 返回 |
| `M after PE_create_console - power off` | `0xfffffff0079ba4c8` | `PE_create_console` 返回 |
| `N before PE_init_printf - power off` | `0xfffffff0079ba4cc` | 已到达 `PE_init_printf` 调用点 |
| `H after PE_init_printf - power off` | `0xfffffff0079ba4d0` | `PE_init_printf` 返回 |

用户反馈 L 自动关机、M 不关机；M 的照片仍停在 DarwinBoot hand-off 文本。L 确认 `kernel_startup_initialize_upto` 返回，M 未到达 `PE_create_console` 返回后的指令。记录在 `E:\ipados\out\run34-console-init-bisect\hardware-result.json`。当前范围缩小到串口参数解析/特性检查、`PE_create_console` 调用前后。

### 10.11 PE_create_console 调用前后二分

L 已通过而 M 未通过，已准备 `E:\ipados\out\run34-create-console-bisect\ESP`，ZIP 为 `E:\ipados\out\run34-create-console-bisect\gaokun3-create-console-bisect.zip`，SHA-256 为 `a05fc3e1fa93a4b219477b65e82ec915699ead09ea5bdd25ebdae9cb8be5b897`。每个诊断内核均有匹配的 `.macho.adt` sidecar，菜单默认 P。

| 菜单项 | 检查点 | 通过后确认的范围 |
|---|---|---|
| `P after serial argument parse - power off` | `0xfffffff0079ba3d4` | 串口 boot-arg 解析返回 |
| `Q after kern_feature_override - power off` | `0xfffffff0079ba490` | `kern_feature_override` 返回 |
| `R before PE_create_console - power off` | `0xfffffff0079ba4c4` | 已到达 `PE_create_console` 调用点 |
| `M after PE_create_console - power off` | `0xfffffff0079ba4c8` | `PE_create_console` 返回 |

用户反馈 P、Q、R 均自动关机，M 不关机；M 的照片仍停在 DarwinBoot hand-off 文本。P 确认串口参数解析返回，Q 确认 `kern_feature_override` 返回，R 确认已到达 `PE_create_console` 调用点。M 未到达 `PE_create_console` 返回后的指令，记录在 `E:\ipados\out\run34-create-console-bisect\hardware-result.json`。静态检查显示 `PE_create_console` 尾部跳转到 `_initialize_screen`。

### 10.12 PE_create_console 尾跳转检查

已准备 `E:\ipados\out\run34-pe-create-console-tail-test\ESP`，ZIP 为 `E:\ipados\out\run34-pe-create-console-tail-test\gaokun3-pe-create-console-tail-test.zip`，SHA-256 为 `468bbaa3036a90b133c91154b3bf2b2bcb6bdf7c5215665daebacd54c8ef1ba8`。菜单默认 S，两个诊断内核均有匹配的 `.macho.adt` sidecar。

| 菜单项 | 检查点 | 通过后确认的范围 |
|---|---|---|
| `S before initialize_screen - power off` | `0xfffffff0079486b8` | `PE_create_console` 前置逻辑已完成，已到达跳入 `_initialize_screen` 的尾分支 |
| `M after PE_create_console - power off` | `0xfffffff0079ba4c8` | `PE_create_console` 和 `_initialize_screen` 均返回 |

用户反馈 S 也不关机，照片仍停在 DarwinBoot hand-off 文本。因此执行没有到达 `PE_create_console` 尾部跳入 `_initialize_screen` 的分支，记录在 `E:\ipados\out\run34-pe-create-console-tail-test\hardware-result.json`。下一步改查 `PE_create_console` 内部的 `ml_io_map_wcomb` 和条件分支。

### 10.13 PE_create_console 内部映射检查

S 未到达尾分支，已准备 `E:\ipados\out\run34-pe-create-console-internal\ESP`，ZIP 为 `E:\ipados\out\run34-pe-create-console-internal\gaokun3-pe-create-console-internal.zip`，SHA-256 为 `072c259b86a895397ec4da8e822745dccbb4c45702b0fc8e9dcb2e484efdb10a`。每个诊断内核均有匹配的 `.macho.adt` sidecar，菜单默认 T。

| 菜单项 | 检查点 | 通过后确认的范围 |
|---|---|---|
| `T before ml_io_map_wcomb - power off` | `0xfffffff007948624` | 已到达 `PE_create_console` 内第一个 `ml_io_map_wcomb` 调用点 |
| `U after ml_io_map_wcomb - power off` | `0xfffffff007948628` | `ml_io_map_wcomb` 返回 |
| `V before PE_create_console printf - power off` | `0xfffffff007948684` | 已到达函数内部 printf 调用点 |
| `S before initialize_screen - power off` | `0xfffffff0079486b8` | 已到达跳入 `_initialize_screen` 的尾分支 |

用户反馈 V 不关机。由于 V 位于 `PE_create_console` 的条件 printf 分支上，它不是必经检查点，不能据此判断执行停在 V 之前。已改用条件分支汇合点 W、函数尾部状态选择点 X 和 S 重新定位。

### 10.14 PE_create_console 条件汇合点

V 不是必经路径，已准备 `E:\ipados\out\run34-pe-create-console-join-tests\ESP`，ZIP 为 `E:\ipados\out\run34-pe-create-console-join-tests\gaokun3-pe-create-console-join-tests.zip`，SHA-256 为 `e9c27cc81e9f22852deb33b4966ce6e3e9ef547f3c29d945ee364715da7b3817`。每个诊断内核均有匹配的 `.macho.adt` sidecar，菜单默认 W。

| 菜单项 | 检查点 | 通过后确认的范围 |
|---|---|---|
| `W after PE_create_console condition join - power off` | `0xfffffff007948698` | 条件分支和可选 `bzero` 路径汇合 |
| `X after PE_create_console state select - power off` | `0xfffffff0079486ac` | 最终状态计算完成，进入寄存器恢复 |
| `S before initialize_screen - power off` | `0xfffffff0079486b8` | 已到达跳入 `_initialize_screen` 的尾分支 |

用户反馈 W 不关机，照片仍停在 DarwinBoot hand-off 文本。执行没有到达 `PE_create_console` 条件分支和可选 `bzero` 路径的共同汇合点，记录在 `E:\ipados\out\run34-pe-create-console-join-tests\hardware-result.json`。下一步检查汇合点前的 `bzero` 调用。

### 10.15 PE_create_console bzero 检查

已准备 `E:\ipados\out\run34-pe-create-console-bzero-tests\ESP`，ZIP 为 `E:\ipados\out\run34-pe-create-console-bzero-tests\gaokun3-pe-create-console-bzero-tests.zip`，SHA-256 为 `00c354910dd3b6a8b55f8d229932b710c40f643e24ada496738b42d620713158`。每个诊断内核均有匹配的 `.macho.adt` sidecar，菜单默认 Z。

| 菜单项 | 检查点 | 通过后确认的范围 |
|---|---|---|
| `Y before bzero setup - power off` | `0xfffffff007948690` | 到达 bzero 参数设置前 |
| `Z before bzero - power off` | `0xfffffff007948694` | 到达 `bzero` 调用点 |
| `W after bzero - power off` | `0xfffffff007948698` | `bzero` 返回并到达共同汇合点 |
| `X after state select - power off` | `0xfffffff0079486ac` | PE_create_console 最终状态选择完成 |

用户反馈 Z 自动关机、W 不关机；Z 确认已到达 `bzero` 调用点，W 确认 `bzero` 没有返回。记录在 `E:\ipados\out\run34-pe-create-console-bzero-tests\hardware-result.json`。下一步制作跳过 `bzero` 的诊断版本，判断后续 PE_create_console 逻辑是否可以继续。

### 10.16 跳过 bzero 的诊断

已准备 `E:\ipados\out\run34-pe-create-console-skip-bzero\ESP`，ZIP 为 `E:\ipados\out\run34-pe-create-console-skip-bzero\gaokun3-pe-create-console-skip-bzero.zip`，SHA-256 为 `53bab266f8a43f419ca016839128bde8bdceaa8f7340c908a6483b6e2ccc60fe`。修正版包含匹配的 `.macho.adt` sidecar，菜单默认 AA。

| 菜单项 | 作用 |
|---|---|
| `AA skip bzero then tail probe - power off` | 跳过 bzero，若能到达 PE_create_console 尾分支则关机 |
| `AB skip bzero and return probe - power off` | 跳过 bzero，把尾跳转改为 RET，验证能否返回 `arm_init` |

用户反馈 AA、AB 均自动关机。AA 证明跳过 `bzero` 后可以到达 PE_create_console 尾部；AB 进一步证明跳过 `bzero` 后可以从 PE_create_console 返回到 `arm_init`。记录在 `E:\ipados\out\run34-pe-create-console-skip-bzero\hardware-result.json`。下一步保留真实 `_initialize_screen`，只跳过 `bzero`。

### 10.17 跳过 bzero 的真实屏幕初始化

已准备 `E:\ipados\out\run34-skip-bzero-real-screen\ESP`，ZIP 为 `E:\ipados\out\run34-skip-bzero-real-screen\gaokun3-skip-bzero-real-screen.zip`，SHA-256 为 `cb1680bd293a91d02168dc50859792a45a327d8d75f219a57cc4c21739e5bbb7`。两个诊断内核均跳过 bzero，但保留真实 `_initialize_screen`，并各有匹配的 `.macho.adt` sidecar。

| 菜单项 | 检查点 |
|---|---|
| `AC skip bzero after PE_create_console - power off` | `_initialize_screen` 返回并到达 PE_create_console 后续 |
| `AD skip bzero after PE_init_printf - power off` | `_initialize_screen` 和 `PE_init_printf` 均返回 |

用户反馈 AC、AD 均自动关机。AC 证明真实 `_initialize_screen` 返回；AD 进一步证明真实 `PE_init_printf` 返回。下一步继续跳过 `bzero`，测试 `arm_init` 后半段。

### 10.18 跳过 bzero 的 arm_init 后半段

已准备 `E:\ipados\out\run34-skip-bzero-late-arm-init\ESP`，ZIP 为 `E:\ipados\out\run34-skip-bzero-late-arm-init\gaokun3-skip-bzero-late-arm-init.zip`，SHA-256 为 `cfa3279295b0ed2374bd6aece5e5f2bc7a4648edd9b6dc7f0999408cc344339b`。五个诊断内核均跳过 bzero、保留真实屏幕初始化和 `PE_init_printf`，并有匹配的 `.macho.adt` sidecar。

| 菜单项 | 检查点 |
|---|---|
| `AE after cpu_machine_idle_init - power off` | `cpu_machine_idle_init` 返回 |
| `AF after late PE_init_platform - power off` | 第二次 `PE_init_platform` 返回 |
| `AG after PE_init_cpu - power off` | `PE_init_cpu` 返回 |
| `AH after fiq_context_init - power off` | `fiq_context_init` 返回 |
| `AI before machine_startup - power off` | 到达 `machine_startup` 调用点 |

用户反馈 AE、AF、AG、AH、AI 全部自动关机。这确认跳过 bzero 后已经通过 arm_init 后半段并到达 `machine_startup` 调用点。记录在 `E:\ipados\out\run34-skip-bzero-late-arm-init\hardware-result.json`。下一步进入 `kernel_bootstrap`。

### 10.19 kernel_bootstrap 早期阶段

已准备 `E:\ipados\out\run34-kernel-bootstrap-tests\ESP`，ZIP 为 `E:\ipados\out\run34-kernel-bootstrap-tests\gaokun3-kernel-bootstrap-tests.zip`，SHA-256 为 `4f9e45350143b55d3f0fd15e2b5d3cdb510d9e8d2b2a2d079637171e713b050c`。五个诊断内核均跳过 bzero、保留真实屏幕路径，并有匹配的 `.macho.adt` sidecar。

| 菜单项 | 检查点 |
|---|---|
| `AJ kernel_bootstrap entry - power off` | 进入 `kernel_bootstrap` |
| `AK after vm_mem_bootstrap - power off` | `vm_mem_bootstrap` 返回 |
| `AL after early startup init - power off` | 早期 `kernel_startup_initialize_upto` 返回 |
| `AM after console_init - power off` | `console_init` 返回 |
| `AN after sched_init - power off` | `sched_init` 返回 |

用户反馈 AJ 自动关机、AK 不关机。AJ 确认已进入 `kernel_bootstrap`；AK 未到达 `vm_mem_bootstrap` 返回后的指令，记录在 `E:\ipados\out\run34-kernel-bootstrap-tests\hardware-result.json`。下一步拆分 `vm_mem_bootstrap` 内部的 VM 初始化调用。

### 10.20 vm_mem_bootstrap 内部检查

已准备 `E:\ipados\out\run34-skip-bzero-vm-mem-bootstrap\ESP`，ZIP 为 `E:\ipados\out\run34-skip-bzero-vm-mem-bootstrap\gaokun3-skip-bzero-vm-mem-bootstrap.zip`，SHA-256 为 `05165bd0cf746ec849727de00e684df046bcd9a437a056de02993952ba650813`。五个诊断内核均跳过 bzero、保留真实屏幕和 kernel_bootstrap 路径，并有匹配的 `.macho.adt` sidecar。

| 菜单项 | 检查点 |
|---|---|
| `AO after vm_page_bootstrap - power off` | `vm_page_bootstrap` 返回 |
| `AP after zone_bootstrap - power off` | `zone_bootstrap` 返回 |
| `AQ after vm_object_bootstrap - power off` | `vm_object_bootstrap` 返回 |
| `AR after vm_map_init - power off` | `vm_map_init` 返回 |
| `AS after kmem_init - power off` | `kmem_init` 返回 |

用户反馈 AO、AP、AQ、AR、AS 全部自动关机。这确认 `vm_mem_bootstrap` 内部五个 VM 初始化阶段均返回，记录在 `E:\ipados\out\run34-skip-bzero-vm-mem-bootstrap\hardware-result.json`。下一步继续测试 kernel_bootstrap 后半段。

### 10.21 kernel_bootstrap 后半段

已准备 `E:\ipados\out\run34-skip-bzero-kernel-bootstrap-late\ESP`，ZIP 为 `E:\ipados\out\run34-skip-bzero-kernel-bootstrap-late\gaokun3-skip-bzero-kernel-bootstrap-late.zip`，SHA-256 为 `a9c2433143f59e65d557c85f46d0e5b1560e0027c77e1c304da31a01eef06f21`。六个诊断内核均跳过 bzero、保留真实 VM/console 路径，并有匹配的 `.macho.adt` sidecar。

| 菜单项 | 检查点 |
|---|---|
| `AL after early startup init - power off` | 早期 `kernel_startup_initialize_upto` 返回 |
| `AM after console_init - power off` | `console_init` 返回 |
| `AN after stackshot_init - power off` | `stackshot_init` 返回 |
| `AO after sched_init - power off` | `sched_init` 返回 |
| `AP after mac_policy_init - power off` | `mac_policy_init` 返回 |
| `AQ after mapping_free_prime - power off` | `mapping_free_prime` 返回 |

用户反馈 AL 卡住。AL 未到达早期 `kernel_startup_initialize_upto` 返回后的指令，记录在 `E:\ipados\out\run34-skip-bzero-kernel-bootstrap-late\hardware-result.json`。静态反汇编显示该函数通过 `blr` 间接执行 startup 回调，下一包改为检查函数入口、间接回调前和回调返回后。

### 10.22 kernel_startup_initialize_upto 回调循环

已准备 `E:\ipados\out\run34-skip-bzero-startup-loop\ESP`，ZIP 为 `E:\ipados\out\run34-skip-bzero-startup-loop\gaokun3-skip-bzero-startup-loop.zip`，SHA-256 为 `6635a67f2cbbef00ddd30624f5cd682aa32cee1f9bbc9cf9cf09b4eb12fafc8f`。三个诊断内核均跳过 bzero，并有匹配的 `.macho.adt` sidecar。

| 菜单项 | 检查点 |
|---|---|
| `AT startup function entry - power off` | 进入 `kernel_startup_initialize_upto` |
| `AU before startup callback - power off` | 到达间接 startup 回调调用前 |
| `AV after startup callback - power off` | 间接 startup 回调返回 |

用户按 AT、AU、AV 顺序测试，任一项不关机时停止并报告字母。

### 10.23 startup 初始化跳过对照包

为 AL 卡点另外准备了 `E:\ipados\out\run34-skip-bzero-skip-startup-init\ESP`，ZIP 为 `E:\ipados\out\run34-skip-bzero-skip-startup-init\gaokun3-skip-bzero-skip-startup-init.zip`，SHA-256 为 `52527fa67fe0e2e033df5a0eaab532d61e0074870f6b521fa57f860040b2940a`。该包跳过 `kernel_startup_initialize_upto` 的调用，保留 bzero 跳过和真实后续路径，用于判断 startup 回调问题是否阻止后面的 console/scheduler 初始化。

| 菜单项 | 检查点 |
|---|---|
| `AW skip startup init after console - power off` | 跳过 startup 初始化后到达 `console_init` 后 |
| `AX skip startup init after sched - power off` | 跳过 startup 初始化后到达 `sched_init` 后 |

该包是对照诊断，先使用 AT、AU、AV 定位 startup 回调；只有需要判断后续路径时再使用 AW/AX。

### 10.24 2026-12-28 离线准备

已增加 `gaokun3-panic-region-null-17.patch` 并加入板级 XNU series。该补丁
在没有有效固件 panic-log 区域时让 `check_for_panic_log()` 直接返回，修复了
诊断包中已由 `Z` 到达、但 `W` 未返回的 `bzero` 边界。工作流在内核编译后
验证 materialized XNU 源码和 `xnu-patches.list`，并把补丁清单与校验结果上传
到 build evidence。

已准备：

- `E:\ipados\docs\morning-runbook-2026-12-28.md`：新正常包和 `AT/AU/AV`
  的测试顺序；
- `E:\ipados\docs\gaokun3-desktop-inputs.md`：完整桌面包仍缺的 UFS、分区、
  根卷、Data seed 和显示输入；
- `E:\ipados\tools\verify-gaokun3-esp.ps1`：只读验证 U 盘文件和 SHA-256；
- `E:\ipados\out\gaokun3-prep-20261228.zip`：可覆盖到项目根目录的准备文件。

这些改动尚未证明已经进入 GitHub 远端或新的 Actions run。当前桌面目标仍未
完成；在得到新的普通 17.7.11 内核实测结果以及 MateBook 存储/根卷输入前，
不应照抄其他设备的 userdata 几何或把最小内核包当成可启动桌面包。
