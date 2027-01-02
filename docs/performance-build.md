# performance 构建与离线验证

2027-01-01 完成离线构建，2027-01-02 下方带 CA 默认值的镜像已在一台设备上[完成首次启动](project-status.md#2027-01-02-performance-首次实机启动)，尚未测量吞吐。首次刷入前先拔掉光猫，电脑接 LAN3，详见[接线和验收](performance.md)。

## 三频 CA 默认值的首次 performance 构建

[运行 53117051681](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53117051681) 使用项目 `2561894`，通过[无线默认值测试](wireless.md)、PPE 模拟、ARM64 用户态测试和损坏镜像拒绝测试。附件与 ITB 摘要见[交接记录](project-status.md)。新配置仍为 LAN4 上联。下方更早的镜像没有项目级国家预设。

与同一 OpenWrt 提交的历史运行 `53072115184` 比较，内核、DTB、181 个软件包及版本和 feeds 清单逐字节相同。比较解包后的普通文件内容与符号链接目标，1,230 项增至 1,231 项，唯一新增项为 `etc/board.d/90-xr-country`。其余差异仅见于 APK 公钥、安装数据库、scripts.tar.gz 和 Mihomo。忽略归档成员名中的包校验字段后，364 份 APK 脚本内容一致。Mihomo 有 65 个字节不同，集中在 GNU 与 Go 构建标识和内嵌时间。无线生成器、wpad、regulatory.db、mt76 和 mt7996e 模块均未变动。

## CA 预设前 dc90bac4ce45 的两次完整构建

2027-01-01 两次运行都成功。项目提交位于署名修复前后，Git tree 均为 `04b7068afcb3271225d821618b939d3f831e43f0`，工作流输入摘要前缀均为 `b8191a237349`。两份 build.json 中的上游均为 [dc90bac4ce4525d56c87a16a49ea81c9a59a40aa](https://github.com/openwrt/openwrt/commit/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa)。`config/openwrt.ref` 仍指向首次 tuned 的基准。

| 项目 | 修复前构建 | 修复后构建 |
|---|---|---|
| Run | [53071230455](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53071230455) | [53072115184](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53072115184) |
| 实际项目提交 | `5df8993a72b60a0f5012becd6e73cc9e5798d562` | [9d8ccbb57a7468743550d83366a2ec55b32993ea](https://github.com/To1and/Toland-OpenWrt-XR1710g/tree/9d8ccbb57a7468743550d83366a2ec55b32993ea) |
| compile 作业（北京时间） | [09:45:58–11:03:02](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53071230455/job/164339003851) | [11:03:11–13:02:28](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53072115184/job/164365981340) |
| Artifact ID | `18378095000` | `18383150259` |
| ITB SHA-256 | `9d9f94f00fe18aabb1a5bc0861b90cbc75a96c9043b90ca6743d015c273d15b6` | `76846860a93f86a01f3673418cb44890f1ceb874c77e7da5f460826a5cad50ce` |

两个原始 ZIP 均为 47,340,597 字节，两个 ITB 均为 47,329,547 字节。按 [ZIP 清单](checksums/2027-01-01-performance-dc90bac4ce45.sha256) 和附件 ID 区分，分目录解压并核对各自的 SHA256SUMS。后续现场评估以修复后的 **18383150259** 为首选对照，理由是源码可直接追溯到当前项目历史。没有实测证据表明它比另一个镜像更快或更稳定。

### 证据与差异

- 逐项核对两次 Linux Runner 日志。端口保护、补丁和 feeds、完整编译、PPE 寄存器模拟、BusyBox 分板、Mihomo Fake-IP 和 HTTP DIRECT 回环、ARM64 程序、UCI 重复初始化、fwtool 与 FIT 损坏拒绝均通过。ARM64 测试使用 QEMU 用户模式。
- 在 Mac 上分别复核 GitHub ZIP 摘要和包内各 7 项校验、fwtool 元数据及 CRC、三个 FIT 组件的 CRC32 与 SHA-1、设备树分区、PHY 5/8、SquashFS 中的应用与驱动、配置和端口脚本，再分别对损坏副本执行拒绝测试。元数据仅支持 `gemtek,xr1710g-ubi`。三份升级脚本摘要与[恢复清单](recovery.md)相同。
- 两次构建的内核和 DTB 分别逐字节一致，SHA-256 为 `56204a4e57bb0156227fa09043a72a54e29a5581fea8374bf6d2c7b7066a810f` 和 `5d5207571f98875c05534f7116bb3d7bbd196909307928ac5999d888351bf234`。mt76、mt7996e 的模块摘要与首版 performance 一致，均有 NPU 符号。两次 build.json 记录的 PPE 源码和目标文件摘要也与首版一致。
- 差异位于根文件系统。每份比较 998 个普通文件内容和 232 个符号链接目标，仅 `etc/apk/keys/public-key.pem`、`lib/apk/db/installed`、`lib/apk/db/scripts.tar.gz`、`usr/libexec/mihomo` 四项不同。APK 脚本归档去掉成员名中的校验字段后，364 个脚本的名称及内容摘要一致。Mihomo 的不同字节位于 GNU/Go 构建标识和内嵌构建时间。字符设备 /dev/console 仅比对 SquashFS 目录元数据。整包不可混用摘要。
- 两次的五个 feeds 锁定提交与项目配置相符，manifest 完全一致。与首版 performance 相比，仍为 181 个包，包名集合不变，14 个版本字段变化，涉及 base-files、dnsmasq（2.93-r29）、fit-check-sign、uboot-envtools 及 ucode 系列。系统内工具包版本变化不能证明目标机的引导器发生变化。

| 关键组件 | 两次 manifest 中的版本 |
|---|---|
| kernel | `6.18.71~c5825a207d5d1625d7ccda5b3f64a5a3-r1` |
| nikki / luci-app-nikki / mihomo-meta | `2026.12.12-r1` / `1.27.0-r1` / `1.19.35` |
| tailscale / luci-app-tailscale-community | `1.106.7-r1` / `26.363.61699~ff50f32` |
| kmod-mt7996e / Airoha MT7996 NPU 固件 / RTL826x 固件 | `6.18.71.2026.12.17~8ff5a5a1-r1` / `20261124-r7` / `2026.01.24~0cd4abe2-r4` |
| iperf3 / iw-full / ip-bridge / ethtool | `3.22.2-r1` / `6.17-r3` / `7.3.0-r1` / `7.2-r1` |

## 首版 performance 的 GitHub Actions 构建

[构建记录 53022134108](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53022134108)使用项目提交 [adb43bb](https://github.com/To1and/Toland-OpenWrt-XR1710g/commit/adb43bbf18438c1c323ed27ba8dceb9e35e28086) 和 OpenWrt main `50ca576f4edb`，首次运行成功，全程 64 分 28 秒。该次[构建附件](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53022134108/artifacts/18356083239)按 14 天保留策略在北京时间 2027-01-15 04:08 到期。

| 云端文件 | SHA-256 |
|---|---|
| 原始 ZIP | `7c6ca5348c3b00c5cd7de33c0a19b265b6fe1ae67d4dbd5eba51e24a43b544b9` |
| 解压后的 sysupgrade ITB，47,345,931 字节 | `f68d5ce86d6854d5ebd8e46dbaf9e418e8dcb66c4d822b66a85f2cbaf24fe353` |

下载后核对了 GitHub 记录的 ZIP 摘要及包内 `SHA256SUMS` 的全部 7 项。对云端 ITB 重新检查了 FIT、设备树、网络配置、无线模块和升级元数据。用 QEMU 用户模式运行了镜像内的 ARM64 程序，验证了 Nikki 重复初始化、Mihomo 本地解析和 HTTP 直连。损坏副本被 fwtool 和 FIT 校验拒绝。

两次构建的内核、设备树、181 个软件包的清单和 feeds 版本逐字节一致。对照根文件系统时，有 11 个文件的内容不同，涉及 APK 公钥及数据库、Mihomo、Tailscale、yq、iperf3、相关库和 LuCI 版本信息。两份 ITB 的摘要因此不同，请按下载来源核对。后续构建应使用各自附件内的校验清单。

## 首版 performance 的 Linux 本地构建

| 项目 | 本次记录 |
|---|---|
| OpenWrt main | [50ca576f4edb29e0f486fba7dd94db558dc13cb3](https://github.com/openwrt/openwrt/commit/50ca576f4edb29e0f486fba7dd94db558dc13cb3) |
| 固件源配置 | 27e901e098d3f7be71ef961d1cbbcbc3e92f7ff7，之后仅增加验证和文档 |
| 目标 | airoha / an7581 / gemtek,xr1710g-ubi |
| 内核和用户空间 | Linux 6.18.71，ARM64 musl，181 个包 |
| 固件类型 | SquashFS sysupgrade ITB |
| 大小 | 47,345,931 字节，45.15 MiB |
| ITB SHA-256 | `a97755498425091bb5724840a9a4c30cdca5b3f26efda8049780066be10e71fa` |
| 全新配置 | 上联 LAN4，内网为 LAN2、LAN3、机身 WAN |
| 管理与应用 | 中文 LuCI、Nikki 1.27.0、Mihomo 1.19.35、Tailscale 1.106.7 |
| 测速与诊断 | iperf3 3.22.2、iw-full 6.17、iwinfo、ip-bridge 7.3.0、ethtool |

本地使用 OpenWrt 官方 AN7581 SDK 的主机工具和 GCC 15.3.0 交叉工具链。SDK 压缩包 SHA-256 为 `f006948fd4e5e748f70055cd49e424f12ef445dd099486c7e1698460ecb1bf49`。在 Linux x86-64 上从源码编译内核、驱动和应用后生成固件。编译时的主线提交见上表，config/openwrt.ref 仍保留首版基准提交。复查此版时可将完整提交号直接传给 scripts/prepare.sh 的第二个参数，第三个参数使用 performance。使用不同编译时间或本机 APK 公钥时，整份镜像校验值可能变化。

## 首版验证结果

- 在锁定版本和本次主线上分别测试了三种源码配置，原有两种保持既有网口定义。
- 对已应用补丁的内核源码中的实际 C 函数做寄存器模拟。单、双 PPE、GDM4 槽位、QDMA 选择及不同 MTU 均通过。检查了实际 ARM64 编译目标。
- 验证 FIT 内核、设备树、根文件系统和升级元数据。SerDes 属性只在 PHY 5、8。最终镜像的 mt76 与 mt7996e 模块均包含 NPU 初始化和 PPE 检查符号。测试副本翻转一位后，fwtool 及 FIT 分别拒绝。
- 从最终 SquashFS 提取 ARM64 BusyBox、UCI、iperf3、iw、bridge、Mihomo、Tailscale 和 yq 后用 QEMU 用户模式执行。检查了分板逻辑、Nikki 初次及重复初始化、Mihomo 本机 Fake-IP 与 HTTP 直连。未代替真实订阅和 Tailscale 登录。
- 测速脚本只在宿主机回环上检查了正反、单流和多流流程。未给出实机跑分。WAN/LAN 实际隔离、无线监管域和客户端支持、L2 加速、持续速率及代理共存仍需现场验收。
