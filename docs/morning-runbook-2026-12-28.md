# Gaokun3 07:00 runbook

目标：在 MateBook E Go 上继续把启动链从 DarwinBoot hand-off 推进到 XNU
初始化，并为进入 iPadOS 桌面准备完整打包条件。

## 今晚已经准备好的内容

- `platform/gaokun3/patches/xnu/gaokun3-panic-region-null-17.patch`：没有
  固件 panic-log 区域时直接返回，避免首次控制台初始化在无效地址上执行
  `bzero`。
- `.github/workflows/gaokun3-kernel-build.yml`：内核编译成功后检查该补丁已经
  进入 materialized XNU 源码和 `xnu-patches.list`，避免继续打包旧内核。
- `out/run34-skip-bzero-startup-loop/ESP`：保留给 startup 回调二分定位，
  检查点顺序是 `AT`、`AU`、`AV`。

## 明早只需要做的事

1. 在 GitHub Actions 运行 `Build Gaokun3 XNU kernel`，首次保持 `build_mode=minimal`。
2. 等待成功后下载新的 `gaokun3-minimal-uefi-chain` Artifact，解压到 U 盘，
   保持 `EFI/BOOT/BOOTAA64.EFI`、`EFI/UniXNU/Payloads/kernel.macho` 和
   `kernel.macho.adt` 来自同一个 Actions run。
   在启动前可执行：
   `powershell -ExecutionPolicy Bypass -File E:\ipados\tools\verify-gaokun3-esp.ps1 -EspRoot G:\`
3. MateBook E Go 选择 U 盘启动，等待最多五分钟。
4. 记录三项结果：是否出现新的文字、是否自动关机、是否停留在屏幕上。
   如果有变化，拍完整屏幕；如果无变化，再使用 startup-loop 诊断包。

## 结果判断

| 结果 | 下一步 |
| --- | --- |
| 正常包越过原来的 hand-off | 继续记录新的最后一行，下一次按新边界做二分 |
| 正常包仍停在原画面 | 用 `AT → AU → AV`，每次只测一个点 |
| `AT` 关机、`AU` 不关机 | 首个 startup callback 不返回，优先定位该回调 |
| `AU` 关机、`AV` 不关机 | callback 已返回，检查 startup 循环的下一个条目 |
| 能继续到 console/scheduler | 再准备包含 prelink、OS volume 和 Data seed 的完整包 |

## 关于“进入桌面”

当前 Actions 工作流生成的是最小 native XNU + DarwinBoot 链，刻意跳过
prelink（workflow 默认的 `minimal` 模式），因此即使内核继续向后运行，也还没有完整 iPadOS 用户态。桌面目标
需要随后补齐：原始 iPadOS KernelCache 的 prelink、OS/SystemOS 输入、Data
seed、trust cache，以及能工作的存储和显示路径。明早先验证源修复和 startup
边界，避免在未确认内核可继续运行前直接制作大包。

当普通 `minimal` 包已经越过当前 hand-off 并确认需要继续推进时，Actions
可以选择 `prelinked` 模式。它会使用 iPadOS profile 的 KernelCache prelink
配置，但仍只生成当前最小 UEFI chain；它不是完整桌面包，也不应在没有新的
内核实测证据时替代默认模式。
