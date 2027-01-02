# XR1710G 收货检查、备份与恢复

**首次只读核对已完成，尚未验证救援和升级，禁止据此刷机。** 以下基准来自 OpenWrt [机型支持提交](https://github.com/openwrt/openwrt/commit/980a7404d781222674d475d06ff44201760701ff) 和 [dc90bac4ce45](https://github.com/openwrt/openwrt/tree/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa)。每台设备都要重新确认当前系统及引导器。若到货仍是运营商系统，停止在机型核对阶段，本项目未提供初刷包。

## 1. 隔离与只读核对

先隔离光猫、其他上联和现有家庭 LAN，避免出现第二个 DHCP 服务器。确认电源、设备标签和原接线资料。优先用独立电脑直连 LAN3，核实该接口地址、到管理地址的实际路由、设备型号与 SSH 指纹。不要信任隧道默认路由，不在公共网络试登录网关。将 XR_HOST 设为已核实的 SSH 别名，分别执行下列命令，密码仅在本地受保护输入框输入。

```sh
ssh -o StrictHostKeyChecking=yes "$XR_HOST" 'sh -s' < tools/xr-preflight.sh
ssh -o StrictHostKeyChecking=yes "$XR_HOST" 'sh -s' < tools/xr-inventory.sh
```

- [预检](../tools/xr-preflight.sh)核对常规挂载、板名、首个 compatible、四个 MTD、绑定的 UBI 设备、必要卷名和两种已知端口布局。`result=review` 时不升级。自定义 VLAN、救援启动和不同分区均需单独分析。
- [扩展采集](../tools/xr-inventory.sh)在板名和 compatible 都为 `gemtek,xr1710g-ubi` 时才继续，输出允许的发行版字段、内核、CPU 数量、系统可见内存、启动路径匹配计数、分区和卷健康标志、配置及物理链路、模块存在性和升级脚本摘要。不执行版本文件，不读取原始分区、引导环境、订阅或私钥。两份脚本均不调用升级程序。
- `?`、`other`、`custom_or_unset`、字段缺失或命令不可用都需要现场确认。内核内建驱动可能不列在 /sys/module。UCI device 不一定是运行中的三层设备，需另用 LuCI 核对 WAN、WAN6、桥、VLAN 和防火墙。不要原样公开设备输出。
- 对照基准期望 `fit0=yes`、`ubi_block_0_fit=1`、`root_fit0=1`、`rootdisk_ubi_fit_matches=1`，还要确认 **ubi0 实际绑定下面的 ubi 分区**。最后一项比对运行中 chosen/rootdisk 和目标 fit 卷的四字节 phandle，缺失或不匹配要人工查明。不能由这些标志反推引导器版本。首批两个 ITB 的升级元数据均为 `compat_version=1.0`。此字段用于系统升级兼容性检查，不能拿来判定社区引导器的 UBI 布局版本。

## 2. 分区、引导与升级路径

[官方公共设备树](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/target/linux/airoha/dts/an7581-gemtek-common.dtsi)按 512 MiB SPI-NAND 定义如下。按名、起点和长度比对，不依赖 mtd 序号。

| 分区 | 起点 | 长度 | 用途 |
|---|---|---|---|
| vendor | 0x00000000 | 0x00600000 | 厂商引导和本机识别、校准源数据，只读 |
| chainloader | 0x00600000 | 0x00100000 | 第二级引导，只读 |
| ubi | 0x00700000 | 0x1b700000 | 环境、系统和设备数据卷 |
| reserved_bmt | 0x1be00000 | 0x04200000 | 厂商坏块管理保留区，只读 |

1. 对照 `ubootenv`、`ubootenv2`、`fit`、`factory`。检查 `rootfs_data` 的实际挂载、可选的 `recovery` 卷及其他自定义卷。只读模式、卷损坏或更新标志、空 factory、不可纠正 ECC 错误、突然增长的坏块计数都要先调查。记录 LEB 大小、总量、各卷预留和可释放空间。仅看当前 free_leb 无法判断能否容纳新镜像。
2. [XR1710G 官方引导补丁](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/boot/uboot-airoha/patches/403-add-gemtek-xr1710g.patch#L172-L200)的默认路径在 UBI 初始化后尝试 fit、可选 recovery、TFTP。**挂载 UBI 失败时会走擦除重建分支**，缺卷时还可能创建卷和写环境。反复重启、试按 reset、替换引导器都可能改变状态。第三方 HTTP U-Boot 的分区范围和按键语义可能不同。先取安装记录或经授权的串口启动日志，确认引导器来源、版本、启动目标、救援入口和地址。不要凭网页名称或卷名判断。
3. [平台升级脚本](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/target/linux/airoha/an7581/base-files/lib/upgrade/platform.sh)会检查 factory 的 EEPROM 魔数和两处 MAC。校验不通过时可能从 vendor 尝试重建并写入 factory。源数据缺失时有跳过重建并继续的路径。EEPROM 起始区和 MAC 偏移分别为 0、0x5000、0x6000。卷存在或魔数匹配都不足以保证射频校准正确。
4. [fit.sh](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/utils/fitblk/files/fit.sh)由 rootdisk 选择升级位置。[nand.sh](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/base-files/files/lib/upgrade/nand.sh#L183-L268)会删除并重建相关卷，包括 fit 和 rootfs_data。不能假设保留设置就能保留整个 overlay 或回到原系统。
5. 首次升级由**当前运行系统**的脚本执行。以下为首批两个云端 ITB 内实际文件的 SHA-256，与上述主线源码一致。当前系统不一致时先审查差异，包括 /sbin/sysupgrade、validate_firmware_image 和平台钩子。即使这三项匹配仍需确认其他依赖及实际启动路径。

| /lib/upgrade 下的文件 | SHA-256 |
|---|---|
| platform.sh | `ef1eca528ed6d56c1d1f6c89e3588db1426c1653164b370490e4cda627025d22` |
| fit.sh | `fe76027ce9266c2d195cddae9767baea6cff02c4c55fc5f73a71bded29ef55e7` |
| nand.sh | `12670c32def9c8f1b7215d391e704803450af678e4f0c83a316dc8bbd5695b82` |

### 到货系统与上游的差异

2027-01-02 通过隔离的有线管理口读取一台[到货设备](project-status.md)的元数据。双网卡管理时，避免让未接上联的设备接管电脑的默认路由和 DNS。可在授权后仅为有线接口临时指定同网段的空闲地址，确认管理路由走有线、原上网路径不变，结束后恢复。拔掉上联不会关闭已有无线 AP。

- 设备树 model 为 `Gemtek XR1710G`，缺少采集脚本预期的 `(UBI)` 后缀，故显示 `model=unconfirmed`。另核对了板名、compatible、四个 MTD 的起点和长度、ubi0 绑定 mtd2、常规挂载及四项 FIT 启动标志，均符合上文基准。chosen 和 FIT 日志均报告 `XR1710G-2026-9-2-gf39d75bc85dc`，未验证这版引导器的救援入口和失败分支。
- ubi0 有 3512 个 126976 字节的 LEB，已全部分配。fit 预留 440 个，rootfs_data 预留 2961 个，两个环境卷和 factory 各 9 个。未见 recovery 卷。没有检测到卷损坏、更新中标志或不可纠正 ECC 错误。当前计数只代表检查时刻。
- factory 静态卷报告 24582 字节。启动时三个以太网节点均出现指向 factory 的设备链接创建失败日志，随后可见 NVMEM 提供者及 EEPROM 和两个地址单元的定义。尚未确认警告原因，未读校准内容。下次需结合本机备份验证数据来源和有效性。
- 将运行系统的五份升级脚本与 `dc90bac4ce45` 源码对照。`fit.sh` 和 `validate_firmware_image` 一致。当前 [platform.sh 的上游对照](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/target/linux/airoha/an7581/base-files/lib/upgrade/platform.sh)包含 XR1710G 的 `fit_check_image` 和 `gemtek_prepare_factory`，到货系统的对应分支均未调用，只在升级时调用 `fit_do_upgrade`。通用元数据检查仍在，不能用一次 `sysupgrade -T` 成功代替独立 FIT 检查和校准备份。
- 到货系统的 `sysupgrade` 默认不创建 provisioning 卷，`nand.sh` 中可选的 provisioning 创建逻辑未指定末尾卷号。配置归档也缺少上游对 `/etc/board-base.json` 的排除规则。跨发行版迁移前逐项审核需保留的配置，勿直接回灌整包。

## 3. 备份与救援验收

| 关卡 | 操作前应持有的证据 | 停止条件 |
|---|---|---|
| 原系统 | 发行版、版本、内核、软件包清单、安装方式、相同布局可用的原系统镜像及摘要 | 只有另一机型固件或无法确认回退镜像来源 |
| 配置 | 审查 sysupgrade 备份范围，私下导出配置和另装服务所需数据，离线检查归档可读性及关键文件 | 仅有 LuCI 截图、备份不可读或无法恢复管理连接 |
| 本机数据 | 独立保存 vendor、chainloader、环境双卷、factory、原 fit 和可用 recovery，记录卷表、NAND 几何、坏块、ECC 与 OOB 策略。按实际设备选择支持坏块的工具 | 数据缺失、长度异常、两次稳定区读取不一致、错误计数增加 |
| 救援 | 针对实际引导器准备串口或可验证的救援入口、隔离有线网络、匹配的 initramfs、原镜像和备用联网方式。维护窗口内另获授权后演练进入及返回 | 只确认文件存在、无现场控制、无回到原系统的已验证路径 |
| 候选 | 对照 ZIP、包内 SHA256SUMS 和 ITB、机型及兼容版本。审查当前系统后再对存放于临时内存中的具体 ITB 做 `sysupgrade -T`，保留退出码与脱敏结果 | 脚本拒绝、缺少备份、恢复未确认、任何关键差异未解释 |

配置归档通常含密码和密钥。备份经授权后直接存入独立加密私有位置，在另一处受控介质留副本，记录每份长度和 SHA-256 并回读复核。不要把数据放在待升级的闪存上、公开仓库、Actions 或 Release 中。动态卷可能持续变化，要记录一致性条件。逻辑 UBI 卷和含坏块的 NAND 原始镜像不可互换，不可用其他机器的 factory，也不要整盘盲写。上游未给出可靠的原厂回退流程。

**救援文件复核记录**（2027-01-01）。[官方快照目录](https://downloads.openwrt.org/snapshots/targets/airoha/an7581/) 当时的 profiles.json 为 `r39961-50ca576f4e`。使用 [OpenWrt 固定的 keyring](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/system/openwrt-keyring/Makefile) 中的快照公钥 `b5043e70f9a75cde` 验证 sha256sums.sig，再核对 profiles.json 和下列文件，FIT 中的内核、DTB 哈希及机型均通过。快照地址会滚动，下载新版本时须重新验证签名及记录，不能沿用旧摘要。

- 文件为 `openwrt-airoha-an7581-gemtek_xr1710g-ubi-initramfs-recovery.itb`，11,796,480 字节。
- SHA-256 为 `ba6b302cddebe1ad34727e64cf8104e1d357f2807e3d7fbb21b302975dff642e`。
- 这是备选的内存救援系统。它与 chainloader、日常 sysupgrade 及本项目的 ITB 用途不同。尚未证明目标机能加载，不能代替原系统备份。勿把下载目录中的其他同名固件当作定制包。

## 4. 条件满足后的维护窗口

取得明确升级授权后再安排现场操作。保持可靠供电和独立有线管理，不依靠待切换的 Wi-Fi 或代理。跨发行版或切换端口时优先评估全新配置并选择性迁移，避免盲目恢复旧网络和防火墙。先验收本地管理与分区、校准和无线，再核实 WAN、WAN6、桥和隔离，最后按[性能计划](performance.md)接线。出现启动异常、校准丢失、持续 ECC 异常或上联进入内网时先隔离上联，保留现场信息，按已验证的对应救援路径评估回退。不得以强制升级或重新格式化替代排障。
