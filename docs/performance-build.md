# performance 首次云端和本地验证

2027-01-01（北京时间）。构建为实验镜像，未在真实路由器上启动或测量吞吐。首次刷入前先拔掉光猫，电脑接 LAN3，详见[接线和验收](performance.md)。

## GitHub Actions 构建

[构建记录 53022134108](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53022134108)使用项目提交 [adb43bb](https://github.com/To1and/Toland-OpenWrt-XR1710g/commit/adb43bbf18438c1c323ed27ba8dceb9e35e28086) 和 OpenWrt main `50ca576f4edb`，首次运行成功，全程 64 分 28 秒。该次[构建附件](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53022134108/artifacts/18356083239)按 14 天保留策略在北京时间 2027-01-15 04:08 到期。

| 云端文件 | SHA-256 |
|---|---|
| 原始 ZIP | `7c6ca5348c3b00c5cd7de33c0a19b265b6fe1ae67d4dbd5eba51e24a43b544b9` |
| 解压后的 sysupgrade ITB，47,345,931 字节 | `f68d5ce86d6854d5ebd8e46dbaf9e418e8dcb66c4d822b66a85f2cbaf24fe353` |

下载后核对了 GitHub 记录的 ZIP 摘要及包内 `SHA256SUMS` 的全部 7 项。对云端 ITB 重新检查了 FIT、设备树、网络配置、无线模块和升级元数据。用 QEMU 用户模式运行了镜像内的 ARM64 程序，验证了 Nikki 重复初始化、Mihomo 本地解析和 HTTP 直连。损坏副本被 fwtool 和 FIT 校验拒绝。

两次构建的内核、设备树、181 个软件包的清单和 feeds 版本逐字节一致。对照根文件系统时，有 11 个文件的内容不同，涉及 APK 公钥及数据库、Mihomo、Tailscale、yq、iperf3、相关库和 LuCI 版本信息。两份 ITB 的摘要因此不同，请按下载来源核对。后续构建应使用各自附件内的校验清单。

## 本地构建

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

## 验证结果

- 在锁定版本和本次主线上分别测试了三种源码配置，原有两种保持既有网口定义。
- 对已应用补丁的内核源码中的实际 C 函数做寄存器模拟。单、双 PPE、GDM4 槽位、QDMA 选择及不同 MTU 均通过。检查了实际 ARM64 编译目标。
- 验证 FIT 内核、设备树、根文件系统和升级元数据。SerDes 属性只在 PHY 5、8。最终镜像的 mt76 与 mt7996e 模块均包含 NPU 初始化和 PPE 检查符号。测试副本翻转一位后，fwtool 及 FIT 分别拒绝。
- 从最终 SquashFS 提取 ARM64 BusyBox、UCI、iperf3、iw、bridge、Mihomo、Tailscale 和 yq 后用 QEMU 用户模式执行。检查了分板逻辑、Nikki 初次及重复初始化、Mihomo 本机 Fake-IP 与 HTTP 直连。未代替真实订阅和 Tailscale 登录。
- 测速脚本只在宿主机回环上检查了正反、单流和多流流程。未给出实机跑分。WAN/LAN 实际隔离、无线监管域和客户端支持、L2 加速、持续速率及代理共存仍需现场验收。
