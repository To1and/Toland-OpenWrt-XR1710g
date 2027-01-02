# XR1710G 项目交接与验证记录

更新于 2027 年 1 月 2 日（北京时间）。先读[维护约定](../AGENTS.md)，后续构建请查阅 [GitHub Actions](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/workflows/firmware.yml)。

**一台 XR1710G 已全新刷入 performance，光猫保留路由并关闭双频 WLAN。** 三频接入点均已启动，2.4 和 5 GHz 已有终端关联，5 GHz 已验证 Wi-Fi 7 和无线管理。已验证电脑经 Tailscale 访问本机 SSH、HTTPS。6 GHz 终端接入、独立介质副本和[实际恢复验证](recovery.md)仍待完成。

## 2027-01-02 Tailscale 仅开放路由器管理

- 体检后，使用已预装且开机启动的 Tailscale 1.106.7，经本人网页登录授权，状态从 NeedsLogin 变为 Running、Online，无健康告警。未接受 DNS 或其他子网路由，未选择或发布出口节点，未发布 LAN 前缀，未启用 Tailscale SSH 或自带 Web 管理器。
- 按[仅管理路由器方案](home-network.md#只管理路由器)设置独立防火墙区域。变更前后均通过 `fw4 check`，回读确认策略已生效。WAN 未增加管理入口，未配置 Tailscale 与 LAN、WAN 区域间的转发。网络、无线、DHCP、Tailscale UCI 文件摘要未变，登录状态由守护进程单独保存。复测 LAN 管理和双栈 HTTPS 均可达。
- 在同一局域网内，电脑沿用已有 Tailscale 通道。经隧道 IPv4 实际登录 Dropbear，主机密钥与已核验记录一致，SSH 服务端确认连接目标为本机隧道地址，采样路径为 direct。经隧道 IPv4 和 IPv6 均取得 LuCI 未登录表单，服务器证书与通过已核验 SSH 查得的证书摘要匹配，未提交管理口令。明文 HTTP 未取得响应，拒绝规则计数增长。未做外部公网端口测试、手机蜂窝网络或重启持久性验收。

## 2027-01-02 performance 日常负载体检

通过 Wi-Fi 核验已知 SSH 主机密钥、设备树、板型和实际网桥。上游 `dc90bac`，内核 6.18.71，已运行约两小时。以下为同一次启动的短时观察，未重启、压测或调整 CPU、驱动、射频及卸载参数。

- 四核在线，3 秒样本 CPU 忙约 1.1%，可用内存约 1.57 GiB，overlay 可用约 332 MiB。CPU 两个温区 48.8 和 53.8 °C，MT7996 三个传感器 45、39、41 °C，风扇约 914 RPM。未见内核崩溃、内存耗尽或无线固件超时。
- `cpufreq-dt` 注册失败（-19），没有 cpufreq 策略目录。后续核对上游设备树和时钟驱动，不能据此推断实际主频或已降频。启动时看门狗未接受 30 秒设置，`ubus call system watchdog` 报告运行中，超时 24 秒、喂狗间隔 5 秒。未触发复位测试。
- 本次启动 MTD 纠错、不可纠正和坏块计数均为零，五个 UBI 卷均未标记损坏或更新中。仍有三条以太网与 factory 供应方的设备链接告警。保留刷前 chainloader 已纠正两位的历史记录，跨启动复查趋势。
- LAN4 千兆全双工，采样时收包约 194 万，`rx_dropped` 从 1464 增至 1472，CRC、接收错误、漏收和发送错误均为零。后续对比同一时间窗的收包、丢弃及端到端丢包，勿将[接口丢弃计数](https://docs.kernel.org/networking/statistics.html)直接当作业务丢包。无线管理端至路由器短测 12 次全部收到，平均 2.96 ms。
- 三频 CA，2.4、5、6 GHz 各有 3、3、0 台终端，六台均已授权且启用管理帧保护。NPU 报告固件 0.1111，fw4 无 flowtable，连接跟踪的 OFFLOAD 和 HW_OFFLOAD 计数均为零。未证实 PPE 或无线硬件加速命中。Nikki 未启用。WAN 与 WAN6 均经 LAN4，DNS 及双栈 HTTPS 校验通过。

## 2027-01-02 核对终端监管域与 6 GHz 通告

- [两次定向扫描](wireless.md#在-mac-上核对-6-ghz-通告)均从本机的 2.4 和 5 GHz 接入点读到 CA 和指向同一台路由器的 6 GHz 精简邻居报告（RNR）。本次 6 GHz 自动选到信道 1（5955 MHz，EHT80），与早先的 113 不同。复测先查实时信道。
- 获授权的 Mac 接口与驱动均报告 CN，当前可用的 6 GHz 信道仍为零。手机仍在 5 GHz，未读取手机监管域。低频段通告已验证，6 GHz 直接接收、关联和吞吐待测。没有修改路由器、重载无线或调整终端地区。下一步优先在同一地点用能使用目标信道的合规终端交叉测试。

## 2027-01-02 终端频段与上联复查

- [Mac 只读核查](wireless.md#在-mac-上只读核对频段)发现终端驱动与接入点报告的国家码不同，终端当前未列出 6 GHz 信道。路由器维持三频 CA 和原带宽，未切换信道、重载无线或修改终端设置。保留 5 GHz EHT80 作为当前基准。
- 电脑经 5 GHz 信道 36 向路由器管理地址发送 20 次 ICMP 请求，间隔 0.5 秒，全部收到响应，平均往返 3.118 ms。这是短时局域网延迟样本，吞吐和负载下延迟仍待测。
- 停用上游无线约 12 分钟后，LAN4 出现一次持续 19 秒的物理掉线，与现场移动设备或网线的时间吻合。恢复载波后约 3 秒 WAN 上线，约 15 秒 WAN6 上线。管理电脑与手机保持无线关联。复查已恢复千兆，收发错误均为零，IPv4 和 IPv6 HTTPS 请求通过。与保存光猫配置时的两次 WAN6 事件分开记录。

## 2027-01-02 停用上游无线

- 管理电脑经 Wi-Fi 连接，LAN3 已断开，LAN4 仍为上联。现场确认其他设备已迁移并授权后，核对光猫标签、管理页面和上联路径，仅在光猫上提交一次 WLAN 总开关变更。回读发现两个频段均已关闭，未重复提交。基本配置、快捷配置和链路状态页结果一致，两个频段受检的原有 SSID 设置保留。未改拨号、LAN、DHCP、IPv6 或 XR1710G 配置。
- 保存期间光猫管理页曾超时，XR1710G 的 WAN6 日志有两次失联后恢复，LAN4 未记录掉线，IPv4 租约保持。最后一次恢复后观察超过两分钟，路由器分别经 IPv4、IPv6 访问两个 HTTPS 站点均返回 200 且证书校验通过。电脑和手机仍有双栈连接。未验证光猫重启保留、长时稳定性或其他业务的端到端表现。
- 复测时 [2.4 GHz 有一台终端、5 GHz 有三台、6 GHz 暂无关联](wireless.md#6-ghz-发现条件)。当前没有有线管理会话，做可能中断无线的实验前先备好 LAN3 直连。

## 2027-01-02 无线管理与终端接入

- 管理电脑的 USB 网卡仍停用，未添加临时地址。管理地址的路由经过 Wi-Fi，本机无线接口、路由器邻居表和关联表相符。通过既有 SSH 别名登录并核验主机密钥、机型和端口。LuCI 的 HTTPS 证书与此前 LAN3 上核验的一致，登录表单可达。无线查询本机路由器得到 A 和 AAAA 记录。
- [5 GHz 终端实测](wireless.md#按终端确认频段)中，电脑和手机均有 EHT 速率记录。按租约和邻居表核对连接跟踪，两个终端均有经 LAN4 源 NAT 的 IPv4 连接及与外部全局 IPv6 地址建立的双向 TCP 连接。仅观察已有连接，未绕开电脑隧道或测试宽带吞吐。
- 本次只读，保留光猫 WLAN。日常管理可经 Wi-Fi，刷写、变更管理路径和恢复仍按[有线维护说明](home-network.md#从光猫无线迁移到路由器)准备。其余设备迁移、2.4 和 6 GHz 终端关联、长时稳定性及吞吐待验。

## 2027-01-02 三频接入点启动

- 在现场确认加拿大室内使用、适用认证和开播授权后，仅在该设备上配置三个同名 AP，使用 WPA3-Personal（SAE）和强制管理帧保护。沿用 CA 及原有信道、带宽和功率策略。[三频实测记录](wireless.md#三频接入点启动验证)区分固件默认状态、运行状态与终端测试。
- 首次用 UCI 临时变更目录提交后，回读发现正式配置仍为停用状态，未加载该草稿。随后使用标准 UCI 提交，独立回读三组密钥匹配、加密、国家码及启用状态后才重载。最终无待提交变更，已清除临时副本。
- 三个 AP 均加入 br-lan，检查时关联终端数均为零。通过已核对主机密钥的 SSH 取得 LuCI 公开证书，与 LAN3 上 HTTPS 返回的证书匹配，未登录请求显示登录表单。路由器经 LAN4 用 IPv4、IPv6 分别访问两个 HTTPS 站点，四次均返回 200 并通过证书校验。
- 已撤销 Mac 临时有线地址，USB 网络服务恢复停用。未切换管理电脑 Wi-Fi，未改光猫。下一步按[分阶段切换说明](home-network.md#从光猫无线迁移到路由器)验证独立终端、无线管理与旧设备兼容性，再决定何时关闭光猫无线。

## 2027-01-02 光猫接入

- 按当前 performance 布局，光猫的上网 LAN 口接路由器 LAN4，管理电脑保留 LAN3，两个万兆口未接线。两端口各协商 1000 Mbps 全双工，短时观察无收发错误。LAN4 与 br-lan 仍同址，无需为此次联网改写 MAC。
- LAN4 的 DHCP 客户端取得上游私网 IPv4 /24，和管理网段不同。DHCPv6 获得全局地址和 /62 前缀委派，br-lan 上可见全局地址。两协议均有经 LAN4 的默认路由和 DNS，系统时间已同步。以上仅代表这次上游路由模式，不能推断桥接拨号、公网 IPv4 或其他运营商的绑定条件。
- 路由器分别强制 IPv4、IPv6 访问 example.com 和 openwrt.org，4 次 HTTPS 请求均返回 200 且证书验证通过。Mac 从 LAN3 查询路由器 dnsmasq 得到公网域名的 A 和 AAAA 记录。
- 客户端验证仅为一个 IPv4 目标设置有线接口作用域的临时主机路由，普通流量继续走原路径。Mac 绑定该接口与管理网段源地址，验证 HTTPS 证书、状态码 200 和预期页面。路由器连接跟踪中匹配该连接的源端口、目标和协议，回复方向的目的地址与 LAN4 地址相同，确认 LAN3 → LAN4 的 IPv4 转发及源 NAT。已撤销临时路由和地址，复核默认路由、DNS 和网卡停用状态。
- 接线时由现场人员断电或重启，恢复后 SSH 指纹、主机名、管理地址和端口布局匹配，三个 radio 保持 CA，未启用 AP。双栈上联持续超过 11 分钟，期间 LAN3、LAN4 均无再次掉线记录。Nikki 未启用，Tailscale 处于 NeedsLogin。未调整光猫、无线、代理、NAT 或防火墙策略。尚未实测下游 IPv6、外网主动入站隔离、长时稳定性和吞吐。

## 2027-01-02 地址与端口复核

- [LAN4 与 br-lan 的地址来源](performance.md#lan4-与-br-lan-为何同址)已通过实机、引导器、设备树、DSA 和 netifd 交叉核对。两组运行地址与本机加密备份的 vendor DSD 及 factory 对应字段匹配。LAN4、LAN3 经 eth0 继承 LAN 地址，LAN2 也使用该地址。独立的出厂 WAN 地址仍属于机身 WAN。未发现网络 UCI 覆盖。保留出厂地址，未改引导、驱动或校准数据。
- 实际桥成员仅 lan2、lan3、wan。fw4 分别按 br-lan 和 lan4 进入 LAN 与 WAN 的 input、forward 链。WAN 输入最终拒绝，未见管理端口放行，转发有 IPv6 ICMP、IPsec ESP 和 UDP 500 等特例。LAN 到 WAN 有转发与 IPv4 伪装规则。规则检查不能代替跨网段实测。
- 隔离状态下 LAN3 为 1 Gbps 全双工，Mac 直连 5 次 ICMP 均收到响应，本地 DNS 对设备名的解析匹配管理地址。此时 LAN4 无载波、无租约，系统时间尚未同步。接入结果见上方记录。

## 2027-01-02 performance 首次实机启动

- 使用下表 [performance 附件 18397800804](#首批带-ca-默认值的镜像)，项目 `2561894`，构建输入摘要前缀 `98cd3d899ae7`。从到货系统经 LAN3 升级，仅此端口有载波。复核离线归档、FIT 的 6 项内部校验、分区、内存文件的字节数及 SHA-256，`sysupgrade -n -T` 返回 0。经授权执行一次 `sysupgrade -n`，未导入旧配置，未使用强制参数。
- 旧会话在提示开始升级后报告 ubus 连接失败，不能据此判断结果或重复刷写。随后链路重协商，启动 ID 和主机密钥改变。隔离网线上的链路本地地址及物理地址与刷前记录相符。新系统为 OpenWrt SNAPSHOT `r0-dc90bac`、Linux 6.18.71，机型、SquashFS、overlay、四项 FIT 启动标志和预检均通过。回读 fit 卷前 47,329,547 字节，SHA-256 与下表 ITB 完全一致。卷报告 47,362,048 字节，不将尾部空间计入 ITB。
- 两个环境卷和 factory 的逻辑内容摘要与刷前相同。未见卷损坏、更新中标志或不可纠正 ECC 错误，仍有三条 factory 设备链接警告。此前的 chainloader 纠错记录不能用本次启动的零计数抵消。未验证回退或冷启动。
- 原配置已清空。按授权单独初始化管理员密码、主机名和 LAN 地址，核对新密钥后更新 Mac 上对应的 SSH 记录。空密码 SSH 被拒绝，设置的新密码登录成功，LuCI 返回登录表单。临时管理工具完成登录与退出，网卡恢复停用。旧固件的网页用户名定制未迁移。
- `xr-netcheck` 和预检均确认 performance 布局，WAN/WAN6 指向 LAN4，机身 WAN、LAN2、LAN3 属于 br-lan。LAN3 协商 1000 Mbps。fw4 中 WAN 区含 wan、wan6，输入 REJECT，转发 DROP。**LAN4 与 br-lan 的运行 MAC 相同**，见[端口核查](performance.md#先确认实际端口)。未接光猫或修改 MAC。防火墙实际隔离、地址租约和上网能力待测。
- [无线核查](wireless.md#实机验收)确认新生成的三频 CA、内核 DFS-FCC 及监管库摘要。NPU 日志报告固件 0.1111，Nikki 默认关闭。未验证实际硬件卸载、射频、双万兆、代理或 Tailscale 业务。

## 2027-01-02 恢复准备

- [备份和候选核查](recovery.md#2027-01-02-本机备份及兼容性检查)覆盖原系统 FIT、引导槽、环境双卷、vendor、factory 和两次配置快照。与公开发布件及引导器源码交叉比对，原 FIT 和引导槽内容匹配，factory 与本机 vendor 推导结果一致。chainloader 读取期间有 2 个已纠正位，未见不可纠正错误。环境双卷未见有效持久设置。须跟踪 ECC 和 NVMEM 警告。
- 刷写前，下表 performance 附件 `18397800804` 的 ITB 在到货系统内存中通过 `sysupgrade -T`，退出码 0。到货系统不做上游完整的 XR1710G FIT 检查，已另行检查内部哈希、设备树和分区。兼容性检查本身不能证明能启动。
- [临时管理工具](recovery.md#mac-临时直连)适用于隔离 LAN3 和停用的 Mac USB 网卡。扩展采集现识别该机的 model、发行版与引导版本，另报 corrected_bits 及六份升级相关文件的摘要。设备私有参数和备份留在本地。
- [救援入口演练](recovery.md#此版本的-http-救援边界)未读到页面。已确认原系统正常运行，固定 SSH 指纹匹配，factory 和两个环境卷与演练前备份一致，三频 CA 且均停用。不得将灯态或原系统可用记作救援成功。临时管理命令已在 Mac 验证 SSH 成功和超时两种退出路径，均自动移除临时地址。

## 2027-01-02 到货系统实测

- 拔开上联，通过 LAN3 直连。现有系统为 ImmortalWrt naoki66 XR1710G `20260923-ba2d9bc4`，Linux 6.18.52，四核 Cortex-A53，系统可见内存 1,866,076 KiB。板名和设备树首个 compatible 均为 `gemtek,xr1710g-ubi`。预检返回 `metadata_match`。引导版本、分区及升级脚本差异见[实机核对](recovery.md#到货系统与上游的差异)。
- 检查时为原布局，WAN 与 WAN6 均使用机身 WAN，LAN2、LAN3、LAN4 在 br-lan。只有 LAN3 有载波，双方协商 1000 Mbps 全双工。机身 WAN 和 LAN2 识别为 RTL8261BE，未接万兆对端。平台驱动绑定及启动日志确认 Airoha NPU 初始化，不能据此判断实际卸载命中。
- MT7996 驱动报告单个 PHY 下的三频 EHT AP 能力。现场系统的 mt76 为 `2026.09.01~be5ce791`，wireless-regdb 为 `2026.05.30-r1`。这次没有改无线配置或做射频、吞吐测试。每次接入网络前先核实管理认证、无线接入范围及部署地监管域。
- 首次只读阶段未读取原始分区、上传镜像、执行升级检查或重启。当时重新核对了下方三个归档的 ZIP 和 ITB 摘要。后续检查见上方恢复准备记录。

## 当前候选与下一步

- 项目 `2561894` 起，所有配置采用[加拿大（CA）三频默认值](wireless.md)，原有无线 UCI 不自动迁移。新机部署先核实实际地点、认证、信道和有效功率。禁止仅凭 CA 或 EHT 能力标志启用高功率、宽信道或 MLO。
- 1 月 1 日的离线验证在 main `dc90bac4ce45` 和 locked `218fac3ebf7d` 各三份独立源码树复核公共覆盖层、硬件补丁及无线生成器。六份脚本相同。用旧版 tuned 和 performance 镜像提取的生成器、加入新脚本的临时目录和相同上游版本的 Mac 原生 jshn、ucode、UCI 模拟三频创建、已有设置保留、重建及其他机型。另检查冲突输入和错误数据库被拒绝。
- performance 新配置仍将机身 WAN 桥入 LAN，LAN4 用作上联。切换前拔掉上联，核对实际布局后再接线。

## 首批带 CA 默认值的镜像

项目 [2561894](https://github.com/To1and/Toland-OpenWrt-XR1710g/commit/256189463d827f0de256fdbdee8d214669423a9a)，构建输入摘要前缀 `98cd3d899ae7`，OpenWrt [dc90bac4ce45](https://github.com/openwrt/openwrt/commit/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa)，Linux 6.18.71。下表只列出验证成功的附件。[原始 ZIP 校验清单](checksums/2027-01-01-ca.sha256)使用归档工具的文件名。固件保存在 Actions 和本地已核验的归档中，未发布。不同配置的 ITB 同名，须分目录解压。

| 配置 | Run | Artifact | 包数 | ITB 字节数 | ITB SHA-256 |
|---|---|---|---:|---:|---|
| baseline | [53117091743](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53117091743) | [18396483395](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53117091743/artifacts/18396483395) | 179 | 47,264,011 | `69d4227c69b1adcf4541c5b6de58024bda0119ad6f2c53e3544816357ed314a6` |
| tuned | [53117087474 第 2 次](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53117087474/attempts/2) | [18400017999](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53117087474/artifacts/18400017999) | 179 | 47,268,107 | `7f50e2dd676afc06314224a767b1a8ad070a2200e6195760bb5893bd7387e479` |
| performance | [53117051681](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53117051681) | [18397800804](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53117051681/artifacts/18397800804) | 181 | 47,329,547 | `f5422c70d2239d51cb788adb6bbb93e16f41bb7689bd2065b55ea0cc711e68c4` |

- [tuned 第一次运行](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53117087474/attempts/1)的镜像检查、三频生成、保留配置和 Fake-IP DNS 均通过，随后 Mihomo HTTP 回环报 `Loopback proxy failed`。日志无法区分状态码和响应体不匹配，原因未定。该次仅产生诊断附件。仅重试失败作业，同一项目和上游版本在未改测试的情况下完整通过，包括 HTTP DIRECT。若复现，需先记录脱敏状态码和返回长度再定位。
- 三份最终 SquashFS 中逐字节对照了 19 项，全部一致。包括板级默认值、启动和热插拔入口、无线生成器、hostapd 配置、wpad、regulatory.db、cfg80211、mac80211、mt76、mt7996e 及原有 98-toland-xr。baseline 与 tuned 的 179 包清单也相同，均使用机身 WAN 上联。performance 保留原有端口和诊断工具差异。
- 上表各版通过 Linux 构建和 QEMU 用户态测试。Mac 下载原始 ZIP，独立核对 GitHub 摘要、内部清单、feeds、升级元数据、FIT、DTB、端口及损坏拒绝。在 SquashFS 中核实 CA 脚本和无线模块，解码的 7 条 CA 规则与[独立重建的监管库](wireless.md)一致。另见 [performance 修改前后对照](performance-build.md)。仅上表 performance 在本机验证了启动，三版均未完成实机射频或吞吐验收。

## CA 预设之前的历史候选

- performance，OpenWrt `dc90bac4ce45`，Linux 6.18.71，181 个包。署名修复前的 [53071230455](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53071230455) 与修复后的 [53072115184](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53072115184) 都已成功。两次的项目文件树、上游、feeds、内核、DTB 和包清单相同，根文件系统有 4 项文件内容不同。见[构建与差异复核](performance-build.md)。
- 修复后的历史 Artifact `18383150259`，ITB 为 47,329,547 字节，SHA-256 为 `76846860a93f86a01f3673418cb44890f1ceb874c77e7da5f460826a5cad50ce`。仅作修改前对照。
- [未发布草稿](archive.md)已保存四份云端原始 ZIP 和两份校验清单，全部回下载核验。后两份 ZIP 同名同大小，按[带 Artifact ID 的清单](checksums/2027-01-01-performance-dc90bac4ce45.sha256)区分。独立验证过官方 initramfs 救援文件的签名清单、FIT 及机型，尚未验证实际救援入口或启动。
- 下一步先离线核对到货设备、原系统及恢复条件，之后才安排另行授权的维护窗口。尚无基于这台设备的硬件优化数据，暂不调整驱动、默认卸载、射频或 IRQ 策略。

## 在新电脑上继续

从仓库根目录运行以下命令。前两项仅查看代码状态，其余为静态和模拟测试，无需连接路由器。

```sh
git status -sb
git log -3 --oneline
bash tests/preflight.sh
bash tests/network.sh
python3 tests/wireless.py
python3 -B -m unittest discover -s tools/tests
```

已有 OpenWrt 且有权通过 SSH 管理时，先读[刷前检查说明](home-network.md)。通过有线 LAN 核对管理地址和 SSH 主机指纹后，可从电脑运行下列命令。将示例地址替换为当前管理地址。

```sh
ssh root@192.168.1.1 'sh -s' < tools/xr-preflight.sh
```

再按[恢复清单](recovery.md)使用[扩展采集](../tools/xr-inventory.sh)核对启动卷关联、UBI 健康标志和当前升级脚本摘要。脚本只读取系统和网口元数据。`result=review` 表示需要逐项核实差异。`result=metadata_match` 只表示检查项符合预期，仍需确认引导兼容性、备份和救援方案，并对具体镜像做 `sysupgrade -T` 检查。请勿强制升级。不要把订阅、密码、密钥、MAC、分区备份、个人设备配置或含临时下载凭据的日志提交到公开仓库。

## 项目历史与构建来源

2027-01-01 已完成一次署名修复。接管时本地克隆仍在旧提交 `5df8993`，与 GitHub 各有 6 个不同提交。逐对比较全部 9 个提交的 tree、正文、作者日期和提交日期，结果完全一致。GitHub Commit API 确认修复后的 9 个提交均关联维护者账号。本地已对齐 `9d8ccbb`。遇到相同分叉先逐项确认没有独有工作，勿合并旧链或再次重写公开历史。

| 旧项目提交（历史运行保留原值） | 修复后同树提交 |
|---|---|
| `27e901e098d3f7be71ef961d1cbbcbc3e92f7ff7` | `f220e6c2ba1b1a0ba1f73dd0557943a328c32a3c` |
| `54e381de9fb8eee0ba88739e9ce0ee3fe4153596` | `047d00ec6bc61d992e553eb4379d9b8069c62bee` |
| `adb43bbf18438c1c323ed27ba8dceb9e35e28086` | `0ef3bec58c9c909e3870e4fce16ca2eaa6da13cc` |
| `48877a9299ef744deef44737137261bced585193` | `340352df44696b1d785fb0fe5a285715cec85e5d` |
| `df9ca6cf750cf5c74ae529ab3e6bd8dbc4c8197d` | `0dd82269b3ae6cacc8f4436616cc5c78ba2d9bbc` |
| `5df8993a72b60a0f5012becd6e73cc9e5798d562` | `9d8ccbb57a7468743550d83366a2ec55b32993ea` |

上表只映射项目历史。OpenWrt、feeds 及原始二进制摘要保持各次运行的真实值。相同项目树的两次构建仍可能解析到不同主线，或因签名材料、构建时间而产生不同镜像。

## 首批两个可追溯的构建

| 项目 | [tuned](validation.md) | [performance](performance-build.md) |
|---|---|---|
| GitHub Actions | [52655309758](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/52655309758) | [53022134108](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53022134108) |
| 实际项目提交 → 同树提交 | `9e50646`（未变） | `adb43bb` → `0ef3bec` |
| OpenWrt main | `218fac3ebf7d` | `50ca576f4edb` |
| Linux 与软件包 | 6.18.71，179 个 | 6.18.71，181 个 |
| 全新配置上联 | 机身 WAN | LAN4 |
| 全新配置内网 | LAN2、LAN3、LAN4 | 机身 WAN、LAN2、LAN3 |

两版都有中文 LuCI、Nikki 1.27.0、Mihomo 1.19.35、Tailscale 1.106.7 和官方 MT7996 NPU 支持。Nikki 默认关闭。Docker 和 Samba 尚未集成。performance 新增跨 PPE 出口 MTU 修复和网络诊断工具。baseline 供后续对照。复现 performance 时使用上表对应的完整源码提交，详见构建记录。`config/openwrt.ref` 保留首轮 tuned 的基准。

首批两个原始 ZIP 和清单已存入[未发布的 Release 草稿](archive.md)，回下载逐字节核对通过。构建工作流将附件保留 14 天。两版 ZIP 的原始 SHA-256 见[校验清单](checksums/2027-01-01.sha256)。本清单采用含配置名和 OpenWrt 提交前缀的归档文件名。**两份 ZIP 内的 ITB 同名，须分目录解压。** 在 macOS 上，可在两个归档 ZIP 所在目录执行 `shasum -a 256 -c /实际仓库路径/docs/checksums/2027-01-01.sha256`。在各自解压目录执行 `shasum -a 256 -c SHA256SUMS` 检查内容。后续重构建的镜像需使用对应附件的校验清单。

## 主线与本地复核（2027-01-01）

- 官方 Git 与 GitHub 均解析到 [dc90bac4ce45](https://github.com/openwrt/openwrt/commit/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa)。比首版 performance [多 26 个提交](https://github.com/openwrt/openwrt/compare/50ca576f4edb29e0f486fba7dd94db558dc13cb3...dc90bac4ce4525d56c87a16a49ea81c9a59a40aa)，未改 Airoha 平台目录和 mt76 包。新增通用 VSC73xx DSA 补丁不针对本机。dnsmasq 涉及本机名、ULA、hostsdir 和 jail，后续重点验证本地解析、IPv6 和 Nikki 接管前后行为。另有 Python 构建检查、ucode、libunwind 及其他平台变动。
- [mt76 配方](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/kernel/mt76/Makefile)固定 [8ff5a5a13ace](https://github.com/openwrt/mt76/commit/8ff5a5a13ace9dc7156bd53644243b30d9ef7df9)，本次对应 mt76 的 pending 分支。AN7581 + MT7996 同时打开 MT76_NPU 和 MT7996_NPU。后续按配方 SHA 检查，不能直接用 mt76 默认分支代替。
- 在 Mac 的三份独立源码树验证 baseline 无修改，tuned 和 performance 补丁应用及重复应用拒绝。复核 [Linux 6.18.71 源包](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/target/linux/generic/kernel-6.18)摘要，按 backport、pending、hack、平台次序用 GNU patch 禁用模糊匹配，分别应用 270、284、78、204 个补丁。共 836 个，存在行号偏移，未放宽上下文。PPE C 文件 SHA-256 为 `08faf919f5ecf02e302330a7edce0dc99df754d8583e1e09698c4cbb2d018fd0`，与首版 performance 一致。`tests/ppe-mtu.py` 经宿主编译器模拟通过。现有[硬件增量](../hardware/README.md)暂保留，继续关注 620 的未知速率分支和 744 无 carrier 时的重复恢复。
- 首批 ZIP 在 macOS arm64 复核 fwtool CRC 和升级元数据、FIT 组件、DTB 四分区、PHY 5/8、SquashFS 中的 ARM64 程序与模块、NPU 符号、端口预设、Nikki 默认关闭和升级脚本。两份镜像各自的损坏副本均被 fwtool、FIT 检查拒绝。未在 Mac 上完整编译 OpenWrt 或运行 ARM64 Linux 程序，QEMU 结果取自 Linux 验证。
- macOS 自带 Bash 3.2、BSD 工具及 Python 3.9 可运行上述模拟测试。Python 3.14 也通过 tools/tests。原生 realpath 不支持 `-m`，不要照搬 Linux 的 prepare/build 流程。iperf3 3.22.2 仅做了本机回环正反、单流与 8 流检查。[四场景计划](performance.md)已把二层、无线、三层和服务共存分开，9 Gbps 判定使用舍入前的接收端值。

## 首批固件的历史复核

- 核对两份原始 Actions ZIP 的 GitHub 摘要和内部共 13 项校验值，检查升级元数据、外层 CRC、FIT 内核、设备树、根文件系统。两版均仅声明支持 `gemtek,xr1710g-ubi`。另核对 performance 的无线模块架构、NPU 符号及诊断工具。
- 在 QEMU 用户模式运行镜像内 ARM64 程序。performance 通过端口映射、Mihomo 本地 DNS 和 HTTP 直连、Nikki 重复初始化和 Tailscale 版本检查。tuned 首次 HTTP 回环测试失败，之后连续 3 次完整复测及 15 次独立回环测试通过，初次失败原因未确定。
- [只读工具](../tools/xr-preflight.sh)和[配套测试](../tests/preflight.sh)已在主机 shell 和固件中提取的 ARM64 BusyBox ash 下通过两种正常端口布局与 12 种异常场景。网口保护测试及 iperf3 回环流程通过。

## 实机验收顺序

1. 核实机型和布局，单独安全保存本机配置、分区和无线校准数据，验证恢复途径。任何不一致均先停下核查。
2. 需要切换端口时，先断开光猫和所有上联，用 LAN3 管理。保留配置可能沿用旧布局。核对实时网桥、WAN、WAN6 和防火墙隔离后再接上联。
3. 按[有线、无线和服务共存测试](performance.md)先测万兆端点直连对照，再测通过路由器的两个方向。记录单流、8 流中位数、重传和 CPU。跨 PPE 的路由修复不能证明二层桥接已达到 8～9 Gbps。
4. 分别验证 Wi-Fi 7、IPv6、真实代理分流和 Tailscale 连接，最后进行持续负载和冷启动测试。将可复核的脱敏结果、版本变更和未解决的问题写回仓库。
