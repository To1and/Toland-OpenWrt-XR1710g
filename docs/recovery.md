# XR1710G 收货检查、备份与恢复

**一台到货设备已经通过常规系统升级启动指定 performance 镜像，尚未验证救援写入或回退。** 以下基准来自 OpenWrt [机型支持提交](https://github.com/openwrt/openwrt/commit/980a7404d781222674d475d06ff44201760701ff) 和 [dc90bac4ce45](https://github.com/openwrt/openwrt/tree/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa)。每台设备都要重新确认当前系统及引导器。若到货仍是运营商系统，停止在机型核对阶段，本项目未提供初刷包。

## 1. 隔离与只读核对

先隔离光猫、其他上联和现有家庭 LAN，避免出现第二个 DHCP 服务器。确认电源、设备标签和原接线资料。优先用独立电脑直连 LAN3，核实该接口地址、到管理地址的实际路由、设备型号与 SSH 指纹。不要信任隧道默认路由，不在公共网络试登录网关。将 XR_HOST 设为已核实的 SSH 别名，分别执行下列命令，密码仅在本地受保护输入框输入。

```sh
ssh -o StrictHostKeyChecking=yes "$XR_HOST" 'sh -s' < tools/xr-preflight.sh
ssh -o StrictHostKeyChecking=yes "$XR_HOST" 'sh -s' < tools/xr-inventory.sh
```

- [预检](../tools/xr-preflight.sh)核对常规挂载、板名、首个 compatible、四个 MTD、绑定的 UBI 设备、必要卷名和两种已知端口布局。`result=review` 时不升级。自定义 VLAN、救援启动和不同分区均需单独分析。
- [扩展采集](../tools/xr-inventory.sh)在板名和 compatible 都为 `gemtek,xr1710g-ubi` 时才继续，输出允许的发行版字段、内核、CPU 数量、系统可见内存、启动路径匹配计数、分区和卷健康标志、配置及物理链路、模块存在性和升级脚本摘要。`mac_check` 仅报告本机接口之间的地址比较结果及接口索引，不输出 MAC。结合[端口来源](performance.md#lan4-与-br-lan-为何同址)和实际桥成员解释。脚本不执行版本文件，不读取原始分区、引导环境、订阅或私钥。两份脚本均不调用升级程序。
- `?`、`other`、`custom_or_unset`、字段缺失或命令不可用都需要现场确认。内核内建驱动可能不列在 /sys/module。UCI device 不一定是运行中的三层设备，需另用 LuCI 核对 WAN、WAN6、桥、VLAN 和防火墙。不要原样公开设备输出。
- 对照基准期望 `fit0=yes`、`ubi_block_0_fit=1`、`root_fit0=1`、`rootdisk_ubi_fit_matches=1`，还要确认 **ubi0 实际绑定下面的 ubi 分区**。最后一项比对运行中 chosen/rootdisk 和目标 fit 卷的四字节 phandle，缺失或不匹配要人工查明。不能由这些标志反推引导器版本。首批两个 ITB 的升级元数据均为 `compat_version=1.0`。此字段用于系统升级兼容性检查，不能拿来判定社区引导器的 UBI 布局版本。

### Mac 临时直连

仅供正常系统的隔离管理使用。确认 USB 网卡专用于这根直连线，系统设置中对应服务保持停用。先从可信渠道核实 SSH 主机公钥，将其固定在个人 known_hosts 内。SSH 别名需指向管理 IPv4，User 为 root，HostKeyAlias 与别名相同。选择同一私有 /24 内未占用的客户端地址，先排除本机、VPN 和远端路由冲突。

```sh
/usr/bin/python3 -I -B tools/xr-mac-ssh.py "$USB_DEVICE" "$CLIENT_IP" "$XR_HOST"
```

[工具](../tools/xr-mac-ssh.py)通过 sudo 仅在停用、无地址的 USB 接口添加临时地址，核对管理路由、默认路由和 DNS 后，由普通 Mac 用户启动 SSH。只采用别名解析出的地址、端口及固定主机名，禁用代理跳转和密钥代理，用终端输入密码。退出、认证失败或父进程断开时撤销地址。若链路或上网路径发生变化会中止。异常断电、拔出网卡或强杀特权进程后须自行复查。可在本机用私有脚本封装参数，勿将地址或凭据提交到仓库。更换系统、接口或主机密钥后重新核验，不要关闭指纹检查。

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

- 设备树 model 为 `Gemtek XR1710G`，缺少旧采集脚本预期的 `(UBI)` 后缀。现已同时识别这两种写法，仍须通过板名和首个 compatible 双重核对。四个 MTD 的起点和长度、ubi0 绑定 mtd2、常规挂载及四项 FIT 启动标志均符合上文基准。chosen 和 FIT 日志均报告 `XR1710G-2026-9-2-gf39d75bc85dc`。
- ubi0 有 3512 个 126976 字节的 LEB，已全部分配。fit 预留 440 个，rootfs_data 预留 2961 个，两个环境卷和 factory 各 9 个。未见 recovery 卷。没有检测到卷损坏、更新中标志或不可纠正 ECC 错误。当前计数只代表检查时刻。
- factory 静态卷报告 24582 字节。启动时三个以太网节点均出现指向 factory 的设备链接创建失败日志，随后可见 NVMEM 提供者及 EEPROM 和两个地址单元的定义。下文的内容比对不能解释这些警告，也不能验证驱动实际取值和射频校准效果。
- 将运行系统的五份升级脚本与 `dc90bac4ce45` 源码对照。`fit.sh` 和 `validate_firmware_image` 一致。当前 [platform.sh 的上游对照](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/target/linux/airoha/an7581/base-files/lib/upgrade/platform.sh)包含 XR1710G 的 `fit_check_image` 和 `gemtek_prepare_factory`，到货系统的对应分支均未调用，只在升级时调用 `fit_do_upgrade`。通用元数据检查仍在，不能用一次 `sysupgrade -T` 成功代替独立 FIT 检查和校准备份。
- 到货系统的 `sysupgrade` 默认不创建 provisioning 卷，`nand.sh` 中可选的 provisioning 创建逻辑未指定末尾卷号。配置归档也缺少上游对 `/etc/board-base.json` 的排除规则。跨发行版迁移前逐项审核需保留的配置，勿直接回灌整包。

### 2027-01-02 本机备份及兼容性检查

- 两个同机 AES-256 加密归档只读挂载后逐项校验。初次归档 12 项，包括 vendor 与 chainloader 主数据区（不含 OOB）、两个逻辑环境卷、factory、原 FIT 和 10 份 UCI 配置。补充归档 5 项，含主机名调整后的 10 份 UCI、357 个已安装包的清单和 6 份升级脚本摘要。两次 UCI 仅 system 不同。没有完整 overlay、shadow 或 SSH 私钥。两个归档共用同一密钥，仍缺独立介质副本和恢复实测。
- chainloader 分区 1,048,576 字节，前 929,290 字节与 [naoki66 发布件](https://github.com/naoki66/XR1710G-http-uboot/releases/tag/2026-9-2-f39d75bc85dc) 540811865 一致，尾部全为 0xff。发布件 SHA-256 为 `a38c54999d74364641f8fdbefdf148d41f9deb0f9b1b580bf2ed7ec36bfb0548`。偏移 8448 处的 920,842 字节亦与附件 540811867 一致。两次读取时该分区累计 corrected_bits 从 0 到 2，未见坏块或不可纠正错误，后续需按每次开机的基线复查。避免反复读写测试。
- 两个环境卷开头各 0x4000 字节全为 0xff，不能指望有可用的持久环境副本。[编译默认值](https://github.com/naoki66/XR1710G-http-uboot/blob/f39d75bc85dc6b090c86332828758326b24716bd/board/airoha/an7581/xr1710g.env)尝试从 fit 的 config-1 启动，命令失败后尝试 HTTP 救援。内核启动后卡住未必会返回到这个分支。
- 按[引导器实现](https://github.com/naoki66/XR1710G-http-uboot/blob/f39d75bc85dc6b090c86332828758326b24716bd/board/airoha/an7581/an7581_rfb.c#L445-L520)离线从本机 vendor 的 DSD、EEPROM、两处地址和填充数据重建预期内容，24,582 字节与 factory 备份完全一致。[启动顺序](https://github.com/naoki66/XR1710G-http-uboot/blob/f39d75bc85dc6b090c86332828758326b24716bd/board/airoha/an7581/an7581_rfb.c#L653-L709)中同步 factory 先于按键判断。源数据可读但目标读取失败或内容不同时可能自动写卷。即使只看救援页也不能承诺启动时零写入。
- 原 fit 与[到货系统公开发布件](https://github.com/naoki66/ImmortalWrt-for-Gemtek-brightspeed/releases/tag/20260923-ba2d9bc4) 583641094 相同，55,787,837 字节，SHA-256 为 `22e65c28c18d103d649f9896e36b0227f0fefa87fdf33c30f384bffa14c58410`。核对原 FIT、官方 initramfs 及[三个 CA 候选](project-status.md#首批带-ca-默认值的镜像)的内部哈希、config-1 关联的设备树和四个分区的 label、reg。部分树将末段节点命名为 reserved_bmt@1be00000，分区范围一致。
- 实机仅检查了 performance 附件 `18397800804`。ITB 临时放在内存文件系统，核对 47,329,547 字节及[完整 SHA-256](project-status.md#首批带-ca-默认值的镜像)。机型匹配，compat_version 为 1.0，到货系统 `sysupgrade -T` 返回 0，临时目录已移除。未见 ucert 字段，检查不证明签名、升级后启动或回退能力。后续获得单独授权，按实际安装参数重新检查并[完成升级](project-status.md#2027-01-02-performance-首次实机启动)。

### 此版本的 HTTP 救援边界

仅限核实过的上述引导器。先隔离上联，另获重启授权，按[该版按键说明](https://github.com/naoki66/XR1710G-http-uboot/blob/f39d75bc85dc6b090c86332828758326b24716bd/README.md#L54-L80)操作。正常运行时不要长按 RESET。LuCI 的软件触发会写引导环境，不用于只读演练。救援自带 DHCP，双网卡电脑应避免接收其默认路由和 DNS。检查 [HTTP 只读接口](https://github.com/naoki66/XR1710G-http-uboot/blob/f39d75bc85dc6b090c86332828758326b24716bd/net/lwip/httpd_recovery.c#L2641-L2704)时仅从隔离网线访问引导器默认地址 `192.168.255.1` 的首页、`/about` 和 `/status`，不提交表单。

**不能用上传测试识别镜像。** 此版本的 [firmware 写入逻辑](https://github.com/naoki66/XR1710G-http-uboot/blob/f39d75bc85dc6b090c86332828758326b24716bd/net/lwip/httpd_recovery.c#L3016-L3031)对 UBI 后端强制选择重建，uboot 目标会写原始引导槽。布局选择须匹配待写镜像的设备树。看到页面不能验证写入流程或证明它支持临时启动官方 initramfs。

**2027-01-02 现场结果**。上联隔离，Mac 千兆网卡接 LAN2。现场观察到流水灯，Mac 侧链路反复断开，连接救援地址超时或无可用路由，未收到 HTTP 页面。未上传文件、提交表单或调用软件重启。无法判定救援服务是否启动过。日常系统升级走现有系统的 sysupgrade，救援页仅作为故障时可能的恢复入口。

随后从 LAN2 按固定主机密钥登录，确认原发行版、常规挂载、原端口布局、四项 FIT 标志和预检均正常。三频 UCI 均为 CA 且禁用，内核报告 CA / DFS-FCC，无无线接口。factory、ubootenv、ubootenv2 逻辑卷的 SHA-256 与演练前的加密备份逐一匹配。重启后的 ECC 计数从零开始，三个 factory 链接警告仍在。摘要一致仅说明读到的内容相同。尚未验证经救援页恢复系统。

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

全新配置会重建 SSH 主机密钥。[默认 LAN 地址](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/base-files/files/bin/config_generate#L172)可能与电脑现用网关重叠。此次刷前先通过隔离有线接口验证带接口作用域的 IPv6 链路本地地址与已固定的 SSH 密钥相符。刷后对照同一物理链路、邻居地址、机型、版本和 FIT 内容，再核对新管理 IPv4 下的 SSH 密钥，仅更新该设备的主机记录。不能直接删除整份 known_hosts 或关闭主机密钥检查。此次 LAN 配置使用带前缀长度的 ipaddr 列表，调整时保留列表格式。

取得明确升级授权后再安排现场操作。保持可靠供电和独立有线管理，不依靠待切换的 Wi-Fi 或代理。跨发行版或切换端口时优先评估全新配置并选择性迁移，避免盲目恢复旧网络和防火墙。先验收本地管理与分区、校准和无线，再核实 WAN、WAN6、桥和隔离，最后按[性能计划](performance.md)接线。出现启动异常、校准丢失、持续 ECC 异常或上联进入内网时先隔离上联，保留现场信息，按已验证的对应救援路径评估回退。不得以强制升级或重新格式化替代排障。
