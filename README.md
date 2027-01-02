# Toland-OpenWrt-XR1710g

[![Firmware](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/workflows/firmware.yml/badge.svg)](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/workflows/firmware.yml)

基于 [OpenWrt main](https://github.com/openwrt/openwrt) 的 Gemtek / Brightspeed XR1710G 家用路由固件工程。保留官方 UBI 设备定义、校准流程、风扇控制、mt76 和 NPU 支持。适合需要中文 LuCI、Nikki 订阅管理、Mihomo 透明代理与 Tailscale 远程访问的家庭网络。

> **仅支持已确认兼容 OpenWrt UBI 布局的 XR1710G。** 机型标识为 `gemtek,xr1710g-ubi`。Web U-Boot 页面本身无法证明兼容。固件只用于已有兼容系统的升级。请先备份本机分区、MAC 和无线校准数据，验证恢复路径。切勿跨机型、跨布局强刷。本项目不自动刷机，不附带任何用户账号或订阅。

[项目交接与验证进度](docs/project-status.md) · [本地编译和验证记录](docs/validation.md) · [家庭网络与刷前验收清单](docs/home-network.md) · [硬件补丁明细](hardware/README.md)

## 无线默认地区

自 `2561894` 起，baseline、tuned、performance 和后续配置统一面向加拿大（Canada，CA）。2.4、5、6 GHz 新生成的 radio 都使用 `option country 'CA'`。保留配置升级不会改写已有 radio。启用前须在 LuCI 逐个确认国家与实际部署地一致，并核实设备认证及室内、DFS 等要求。参阅[监管数据库、可选迁移与实机验收](docs/wireless.md)。历史镜像不包含这项预设。

## 双万兆内网 performance

[performance 构建、历史验证与校验值](docs/performance-build.md)

**先断开光猫和其他上联，接 LAN3 管理。新配置会把机身 WAN 改为内网，LAN4 改为上联。** 在 LuCI 或用 `xr-netcheck` 核对实际桥成员和外网接口后再接光猫。保留旧配置升级不会强制交换角色，反向切换同样要核对。刷机前阅读[接线、切换、恢复与测速说明](docs/performance.md)。

此配置额外移植 Airoha 跨 PPE 出口 MTU 修复，提供完整 iw、iwinfo、bridge、`xr-netcheck`、`xr-tune` 和[终端测速工具](tools/xr-bench.py)。保留官方 MT7996 NPU 支持、Nikki 和 Tailscale。[一台实机](docs/project-status.md#2027-01-02-performance-首次实机启动)已验证启动、LAN3 管理及三频 CA 默认值。接上联前请核对 LAN4 与 br-lan 的 MAC 提示。万兆桥接、Wi-Fi 或代理转发吞吐仍待实测。

## 获取构建

打开 [Actions](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/workflows/firmware.yml)，选择成功运行的固件附件。下载解压后执行 `sha256sum -c SHA256SUMS`，查看 `build.json` 的源码提交、硬件组合和检查结果。候选镜像仍需实机验证。历史原始 ZIP 的归档、校验及取回方法见[固件归档](docs/archive.md)。

| 参数 | 行为 |
|---|---|
| main | 每次解析官方主线的完整提交号并固定到本次构建 |
| locked | 使用 config/openwrt.ref 中的可复现起点 |
| performance | 双万兆内网，LAN4 上联，含 tuned 和跨 PPE MTU 修复 |
| tuned | 使用 Wiro 620 加 Naoki 743、744 及 XR1710G 专用设备树增量 |
| baseline | 保留相同应用和网络预设，使用官方原始驱动 |

北京时间每周三、周日 03:23 检查 tuned，03:53 单独检查 performance，GitHub 可能延后执行。仅定时任务在检测到相同主线和相同构建输入的有效固件附件时跳过构建。配置、代码或工作流变动推送到 main 时自动编译 performance，也支持手动选择配置。两种布局的附件有独立名称。构建附件保留 14 天。定时任务不会改写主分支或自动部署，连续 60 天没有仓库活动时 GitHub 可能停用计划任务。

## 家庭网络预设

- 开机保留 OpenWrt 的 DNS 和地址分配。默认由 dnsmasq 缓存并转发到 WAN 下发的 DNS，家用移动宽带无需预先改成公共 DNS。
- Nikki 默认关闭。首次启动随机生成独立的管理凭据。设置管理密码后进入 LuCI 的「服务 → Nikki」，在配置文件页面添加自己的订阅，下载、检查、选择配置后再启用。默认只对 LAN 做 TCP/UDP TProxy，保留路由器自身网络和 Tailscale 地址段。启用时，Nikki 的 DNS 劫持与订阅中的解析规则会影响客户端解析。避免同时运行其他透明代理或 DNS 劫持服务。
- Mihomo 控制接口限路由器本机。LuCI 提供订阅和配置管理。若需要直连面板，可用受信任的 SSH 端口转发。不要把控制接口开放到公网。
- Tailscale 使用独立客户端。可从 LuCI 管理或在路由器上运行 `tailscale up --accept-dns=false` 并通过官方链接登录。默认不发布 LAN 子网和出口节点。访问其他 LAN 主机需另行配置子网路由、批准路由并设置访问控制。
- `xr-status` 在路由器本地显示固件来源、网口状态及服务运行情况。不会输出节点、认证信息或订阅内容。

## 本地构建

使用符合 [OpenWrt 构建环境要求](https://openwrt.org/docs/guide-developer/toolchain/install-buildsystem) 的 Linux 普通用户，在无空格路径构建。额外安装 device-tree-compiler、squashfs-tools 和 Python 3。建议至少 40 GiB 可用空间。可通过 XR_GO_ROOT 传入已有的 Go 1.26.12 作为引导工具。未指定时由 OpenWrt 自行构建 Go 引导工具。

```bash
rev=$(scripts/resolve.sh locked)
scripts/prepare.sh work/openwrt "$rev" performance
JOBS=4 scripts/build.sh work/openwrt out
(cd out && sha256sum -c SHA256SUMS)
```

工作目录和输出目录须为新路径。切换到 main 只需把 locked 改为 main。硬件补丁适用于 Linux 6.18，其他内核系列须复审。软件源逐一锁定提交，升级时独立评估，不跟随任意第三方仓库浮动。完整路径见 [硬件说明](hardware/README.md)。

## 验证边界

构建检查覆盖设备标识、FIT 组件哈希、设备树、根文件系统、软件包清单和二进制架构。它无法证明真实设备上的万兆链路、无线覆盖、Tailscale 直连、DNS 和订阅效果。日用前建议以 baseline 为对照，测试冷启动、WAN 和 LAN2 重插与切速、双向吞吐、IPv6、直连与代理出口、手机蜂窝网络回家访问。

如需在普通 Linux 用户环境复查自己构建的可信镜像，可在安装 qemu-user、squashfs-tools 和 Python 3 后，在项目根目录运行以下命令。请使用隔离的临时环境，QEMU 用户模式会执行包内代码。工作流也在上传固件前执行此测试和损坏镜像拒绝测试。

```bash
tests/smoke.sh out
```

脚本读取最终镜像，运行 ARM64 版 Mihomo、Tailscale、yq 和 UCI，用本机回环地址测试 DNS Fake-IP 与 HTTP DIRECT 规则，并检查初始化和重复运行时的密钥保留行为。无线部分用镜像内的 jshn、ucode、UCI 和模拟硬件检查三频生成、重建及已有设置保留。测试不使用真实订阅或 Tailscale 账号。

## 许可

本项目新增脚本按 GPL-2.0-only 提供。内核补丁保留作者和来源信息。OpenWrt、应用、固件及其素材遵循各自许可证，重新分发镜像前需履行对应的源码和许可义务。项目与相关设备厂商及上游社区无隶属关系。
