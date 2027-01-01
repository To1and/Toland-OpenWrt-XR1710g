# XR1710G 项目交接与验证记录

记录日期为 2027 年 1 月 1 日。后续构建请查阅 [GitHub Actions](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/workflows/firmware.yml)。

**两版候选固件已通过离线检查，尚未实机验证。** 下一步是核对待升级设备的 OpenWrt 版本、引导方案、分区、校准数据备份和恢复路径。现有 OpenWrt 能启动，仍不足以确认它与官方 UBI 布局兼容。

## 在新电脑上继续

从仓库根目录运行以下命令。前两项仅查看代码状态，后两项使用模拟环境，无需连接路由器。

```sh
git status -sb
git log -3 --oneline
bash tests/preflight.sh
bash tests/network.sh
```

已有 OpenWrt 且有权通过 SSH 管理时，先读[刷前检查说明](home-network.md)。通过有线 LAN 核对管理地址和 SSH 主机指纹后，可从电脑运行下列命令。将示例地址替换为当前管理地址。

```sh
ssh root@192.168.1.1 'sh -s' < tools/xr-preflight.sh
```

脚本只读取系统和网口元数据。`result=review` 表示需要逐项核实差异。`result=metadata_match` 只表示检查项符合预期，仍需确认引导兼容性、备份和救援方案，并对具体镜像做 `sysupgrade -T` 检查。请勿强制升级。不要把订阅、密码、密钥、MAC、分区备份、个人设备配置或含临时下载凭据的日志提交到公开仓库。

## 两个可追溯的构建

| 项目 | [tuned](validation.md) | [performance](performance-build.md) |
|---|---|---|
| GitHub Actions | [52655309758](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/52655309758) | [53022134108](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53022134108) |
| 项目提交 | `9e50646` | `adb43bb` |
| OpenWrt main | `218fac3ebf7d` | `50ca576f4edb` |
| Linux 与软件包 | 6.18.71，179 个 | 6.18.71，181 个 |
| 全新配置上联 | 机身 WAN | LAN4 |
| 全新配置内网 | LAN2、LAN3、LAN4 | 机身 WAN、LAN2、LAN3 |

两版都有中文 LuCI、Nikki 1.27.0、Mihomo 1.19.35、Tailscale 1.106.7 和官方 MT7996 NPU 支持。Nikki 默认关闭。Docker 和 Samba 尚未集成。performance 新增跨 PPE 出口 MTU 修复和网络诊断工具。baseline 供后续对照。复现 performance 时使用上表对应的完整源码提交，详见构建记录。`config/openwrt.ref` 保留首轮 tuned 的基准。

构建工作流将附件保留 14 天。两版 ZIP 的原始 SHA-256 见[校验清单](checksums/2027-01-01.sha256)。本清单采用含配置名和 OpenWrt 提交前缀的归档文件名。**两份 ZIP 内的 ITB 同名，须分目录解压。** 在 macOS 上，可在两个归档 ZIP 所在目录执行 `shasum -a 256 -c /实际仓库路径/docs/checksums/2027-01-01.sha256`。在各自解压目录执行 `shasum -a 256 -c SHA256SUMS` 检查内容。后续重构建的镜像需使用对应附件的校验清单。

## 已完成的复核

- 核对两份原始 Actions ZIP 的 GitHub 摘要和内部共 13 项校验值，检查升级元数据、外层 CRC、FIT 内核、设备树、根文件系统。两版均仅声明支持 `gemtek,xr1710g-ubi`。另核对 performance 的无线模块架构、NPU 符号及诊断工具。
- 在 QEMU 用户模式运行镜像内 ARM64 程序。performance 通过端口映射、Mihomo 本地 DNS 和 HTTP 直连、Nikki 重复初始化和 Tailscale 版本检查。tuned 首次 HTTP 回环测试失败，之后连续 3 次完整复测及 15 次独立回环测试通过，初次失败原因未确定。
- 截至本轮检查，OpenWrt [dc90bac4ce45](https://github.com/openwrt/openwrt/commit/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa) 比 performance 使用的提交多 26 个提交。三种配置均能应用到该源码树。已在 Linux 6.18.71 上按 OpenWrt 顺序应用 performance 的 836 个补丁，PPE 源文件摘要与 performance 构建记录一致，单、双 PPE 模拟寄存器测试通过。此项检查未构建完整新镜像。
- [只读工具](../tools/xr-preflight.sh)和[配套测试](../tests/preflight.sh)已在主机 shell 和固件中提取的 ARM64 BusyBox ash 下通过两种正常端口布局与 12 种异常场景。网口保护测试及 iperf3 回环流程通过。

## 实机验收顺序

1. 核实机型和布局，单独安全保存本机配置、分区和无线校准数据，验证恢复途径。任何不一致均先停下核查。
2. 需要切换端口时，先断开光猫和所有上联，用 LAN3 管理。保留配置可能沿用旧布局。核对实时网桥、WAN、WAN6 和防火墙隔离后再接上联。
3. 按[有线、无线和服务共存测试](performance.md)先测万兆端点直连对照，再测通过路由器的两个方向。记录单流、8 流中位数、重传和 CPU。跨 PPE 的路由修复不能证明二层桥接已达到 8～9 Gbps。
4. 分别验证 Wi-Fi 7、IPv6、真实代理分流和 Tailscale 连接，最后进行持续负载和冷启动测试。将可复核的脱敏结果、版本变更和未解决的问题写回仓库。
