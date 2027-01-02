# XR1710G 万兆有线、无线和共存测试

**仅支持 gemtek,xr1710g-ubi。先拔掉光猫和所有上联线，只留电脑接物理 LAN3。** 不能从原厂系统直接套用此升级包。已有 Web U-Boot 也不能证明 UBI 布局相同。先按[刷前检查](home-network.md)确认机型、分区、备份和救援路径。请勿强刷，勿清除 factory。没有实机跑分前，将本版本作为实验固件。

## 先确认实际端口

| 机身标识 | performance 全新配置 | tuned 与 baseline 全新配置 |
|---|---|---|
| WAN 10G | 内网电脑 | 光猫 |
| LAN2 10G | 内网 NAS | 内网 |
| LAN3 1G | 有线管理，保留在内网 | 内网 |
| LAN4 1G | 光猫，默认 DHCP | 内网 |

新布局用一个千兆口承接 100 Mbps 宽带，两个万兆口都在 br-lan。物理口名仍为 wan、lan2、lan3、lan4。逻辑接口 wan 和 wan6 的上联网卡随新配置生成。更换上联网卡后可能需要更新光猫或运营商的 MAC 绑定，PPPoE 用户还需要在 LuCI 配置拨号。

2027-01-02 [首次实机启动](project-status.md#2027-01-02-performance-首次实机启动)时，LAN3 千兆管理和上表 performance 桥成员均已确认。断开上联时，LAN4 与 br-lan 使用相同的运行 MAC，机身 WAN 的地址不同。`xr-netcheck` 据此提示核对绑定。LAN4 未加入内网桥，地址相同本身不能证明二层串接或 DHCP 失败。保留默认值，接入前核对光猫或运营商的绑定条件，接入后分别验收 WAN/WAN6 租约和跨区隔离。不要直接克隆地址或改写 factory。

**保留旧配置升级或降回旧版本时，不会自动改写原来的网络配置。** 请先登录 LuCI，查看「网络 → 设备 → br-lan」及 WAN/WAN6 的设备。再用 SSH 运行 `xr-netcheck`，它同时查看实际桥成员与 WAN 设备。

- `live_layout=performance` 对应新布局。确认 WAN6 使用 LAN4 或跟随 WAN，防火墙 WAN 区绑定逻辑外网接口后，才接光猫到 LAN4。
- `live_layout=original` 表示旧布局仍生效，光猫仍应接物理 WAN。
- `live_layout=unknown` 表示需要核对自定义 VLAN、端口和实际桥成员。先保持光猫断开。只读脚本无法替你检查所有自定义防火墙规则。

保留旧配置时，若手动切换到新布局，先通过 LAN3 登录，单独备份现有配置。拔掉上联，先从 br-lan 移除 LAN4，将逻辑 WAN 和独立 WAN6 的设备一并切到 LAN4，再将物理 wan 加入 br-lan。保持 LAN3 和 LAN2 为内网成员，保留原有 WAN 防火墙区。使用 LuCI 自带的确认和超时回滚，确认新布局生效后才接光猫。定制 VLAN 或多拨需要单独设计。回退布局也要先拔光猫，逆序恢复并核对，单刷原版可能保留现有设置。

## 四个场景分开测

| 场景 | 客户端 → 服务端 | 主要观察 |
|---|---|---|
| A 有线 | 原 WAN 口的万兆电脑 → LAN2 上的万兆 NAS | 端口双向协商、网桥 CPU、丢包、重传 |
| B 无线 | 无线客户端 → LAN2 上的万兆 NAS | 客户端空间流、有效带宽、重试、上下行差异 |
| C 三层 | LAN 主机 → 隔离的模拟 WAN 私网服务器 | 不同网段、NAT、软硬件流量卸载及流命中证据 |
| D 共存 | 保持 A 或 B 的端点，同时启用 Nikki 和 Tailscale 并另开真实业务 | 与空闲对照时的吞吐差、延迟、CPU、分流正确性 |

同一子网的局域网访问使用 NAS 的真实 LAN 地址，测试期间禁用客户端另一张网卡或确认路由。不要把 iperf3 服务端放在路由器上测转发。请在可信内网使用，临时允许内网访问 TCP 5201，测试结束关闭服务端和临时放行规则，勿映射至公网。

在 NAS 或另一台万兆服务器安装 iperf3 并运行以下命令。

```sh
iperf3 -s
```

电脑安装 Python 3 和 iperf3。下列地址用实际内网地址替换。先保存当前的服务状态，再进行对照。如果你通过 Tailscale 管理设备，切勿在远程关闭自己的管理通道。

```sh
python3 tools/xr-bench.py 192.168.1.100 --path wired --services off --out wired-off.json
python3 tools/xr-bench.py 192.168.1.100 --path wifi --services off --out wifi-off.json
python3 tools/xr-bench.py 192.168.1.100 --path wired --services on --out wired-on.json
python3 tools/xr-bench.py 192.168.1.100 --path wifi --services busy --out wifi-busy.json
```

`off`、`on` 和 `busy` 只是实验标签，分别表示两项服务关闭、开启空闲、开启并有实际业务。脚本不会登录或修改路由器。每次测试三轮，每轮测单流、8 并发的正反向，跳过前 3 秒，取后续 30 秒接收端吞吐。每次完整测试约 7 分钟，会产生大量局域网流量。JSON 不记录端点地址，包含各轮速率、TCP 重传、两端 CPU 和中位数。两个方向依次测试。先用 `--repeat 1 --seconds 5` 预检。每次用新的输出文件。

**A 的目标**是 8 路并发两个方向的接收端中位数分别 ≥ 9 Gbps。先用同一对电脑直连或经独立万兆交换机建立对照，确认两台主机能达到此速度。若测网很快而文件复制较慢，再分别测磁盘、SMB 和加密开销。9 Gbps 相当于约 1125 MB/s，单块机械硬盘通常会先成为瓶颈。

直连对照用 `--path control`，经 br-lan 才标记 `wired`。JSON 保留各轮 `receiver_bps` 及 `medians_bps`，判定使用未舍入的接收端 bit/s。界面显示到小数点后四位，接近临界值时以原值为准。仅 wired、至少 3 轮、每轮至少 20 秒时输出双向达标判定。场景标签由操作者提供，工具不会识别实际路径。接收吞吐和 TCP 重传不能直接换算为链路丢包率。

**B 按客户端能力判断。** 先按[无线监管与验收](wireless.md)确认实际部署地区、设备认证和全部子信道。三频默认加拿大（CA），保留配置可能沿用旧值。特别检查 160 MHz 是否覆盖 5600–5650 MHz，未经核实不得使用重叠组合。固定客户端、位置、信道和频段，关闭客户端有线连接。在路由器上运行 `xr-tune show` 确认频段和无线配置。通过 LuCI 设置真实使用地区、合法信道、加密和强密码。使用有线 LAN3 管理，在已启用的 5 GHz Wi-Fi 7 AP 上对比 EHT80 和 EHT160，将 radio1 替换成实际设备名。

```sh
xr-tune show
xr-tune width radio1 EHT80
xr-netcheck
xr-tune width radio1 EHT160
xr-netcheck
```

每次只运行一条切换命令，等无线恢复、完成必要的 DFS 检测后再测。命令会持久保存宽度并重载无线，修改前打印恢复命令。若当前信道或客户端不支持 160 MHz，或吞吐变差，恢复先前设置。以实际协商和接收端结果为准。6 GHz 可用性取决于所在地规则、驱动和终端。无需强开 6 GHz、MLO、320 MHz 或修改发射功率。单台 2×2 手机或笔记本不能直接套用整机标称速率。

**C 测三层转发。** 在获授权的隔离台架上使用两个不同私网，服务端只接独立模拟 WAN，客户端从 LAN 主动连接，反向用已有会话的 `-R`。确认服务器看到的源地址符合预期 NAT 策略，不对公网开放端口。不改变家庭上联进行此项测试。

```sh
python3 tools/xr-bench.py "$TEST_SERVER" --path routed --services off --out routed-off.json
```

performance 默认 LAN4 上联的物理上限是 1 Gbps。要测双万兆路由，另设实验窗口，在 baseline 或 tuned 的原布局上用物理 WAN 和 LAN2，两端协商均须为 10G。按无卸载、软件卸载、硬件卸载分别复测，记录实际 nftables、流标志、PPE 计数增量和 CPU。不支持某模式或无法关联到测试流时标记未验证。IPv4 NAT 和 IPv6 路由分开。C 不计入 A 的二层目标。

**D 保持服务正常使用。** 配置自己的 Nikki 订阅，测试局域网直连、普通网站、代理网站、DNS 与 IPv6。Tailscale 登录后通过手机蜂窝网读取测试文件，记录 direct 或 relay。另开真实的代理流量，重跑 A 或 B，同时观察路由器 `top`、`xr-status` 和 `xr-netcheck`。局域网测速不等于代理吞吐或远程传输速度。100 Mbps 入户和运营商上行仍会限制外网。脚本不会生成代理流量或代替登录。

先验证无代理基线，再分别开 Nikki、Tailscale、两者空闲和两者带载。单服务组在文件名及记录里注明，`--services` 仅标记总体状态。逐项核对 TCP/UDP、DNS、IPv4/IPv6、LAN 与 Tailscale 目的地址绕行、控制面不暴露到 WAN。用可控目标核对出口及规则命中，避免把缓存或已有连接误作新规则生效。只有证实代理流量未被卸载旁路，才保留对应加速模式。

## 实机记录与停止条件

- 各组固定项目和 OpenWrt 提交、ITB 摘要、端点、网卡驱动、线材、MTU、接线与服务状态。跨 profile 对比要让实际网络布局相同，原版和 performance 新装默认布局不同。每次只改变一项变量。
- 授权维护窗口内，先观察冷启动、重新插拔和 1G、2.5G、5G、10G 对端切换。记录重新协商耗时、最终速率、carrier 中断与 SerDes 重试。没有对应设备时标记未测。无线另记频段、信道、距离、NSS、协商带宽、重试和监管域。
- 每组保存测试前后端口错误、丢弃及 CPU/softirq，单独用低频 ping 记录空闲和负载下的丢包率及延迟分位数。按固定间隔记录温度、风扇、降频和内存。ping 丢包仅代表探测流量。测速 JSON 不含路由器温度、路由器 CPU 或延迟，需要另记。
- 建议先短测，再进行 30 分钟持续传输，稳定后安排 24 小时混合负载。发现管理失联、上联串入 LAN、流量绕过代理、温控告警、设备复位或连续链路抖动时停止负载，保留证据并回到已验证配置。

| 镜像与组别 | 端口 / 无线参数 | 单流正反向 | 8 流正反向中位数 | 重传 / 丢弃增量 | 探测丢包 / 延迟 p95 | 路由器 CPU / 最高温 | 服务与卸载证据 | 结论 |
|---|---|---|---|---|---|---|---|---|
| 待测 | — | — | — | — | — | — | — | 未验收 |

## 硬件加速与可回退实验

- 本版按 XR1710G 的 GDM2/GDM4 路径移植跨 PPE 出口 MTU 修复，保留 OpenWrt 920-13 的 QDMA 选择。它改善特定路由转发路径，不能证明 Linux 二层网桥已获硬件加速。Wiro 的 9.835 Gbps 是独立测试的 LAN → WAN 8 路 TCP 成绩。
- MT7996 使用官方 mt76 + Airoha NPU。默认保持常规 MTU 1500，PPPoE 由系统协商。只有确认整条路径都支持时才考虑巨帧。保留内核对 LRO 的动态限制。没有强开全局硬件流量卸载或固定 IRQ 亲和性。
- `xr-netcheck` 显示每口协商速率、MTU、错误及丢弃、网卡卸载特性、RPS 掩码、系统卸载设置、可用时的 conntrack 卸载计数，以及无线实际信道、关联速率和重试。计数器要比较测试前后的增量，系统全局计数不能证明某条二层流通过了 PPE。
- 比较 CPU 分配可先用 `xr-tune show` 保存原值。通过 LAN3 单独比较 `xr-tune steering 0` 和 `xr-tune steering 1`，分别调用 OpenWrt 的 packet_steering 服务并检查 RPS 掩码。恢复第一次输出的原值。没有经验数据时无需修改。避免在测试期间同时改动多个设置。
- 双万兆桥接若持续受 CPU 限制，先用同一对终端、同一根线分别直连排查。需要稳定同网段大流量时，独立万兆交换机可使电脑与 NAS 间的二层转发避开路由器。无需为 100 Mbps 宽带单独更换路由器。

## 参考与验证范围

- [Wiro v2.1 实测条件](https://github.com/orangeyoo/XR1710G-OpenWrt-iStoreOS-Community/releases/tag/v2.1)
- [Yanghan Ye 提交的跨 PPE MTU 修复 v2 及讨论](https://lore.kernel.org/netdev/20261227180136.75068-1-yyh94306@gmail.com/)
- [iperf3 参数说明](https://software.es.net/iperf/invoking.html)
- [Linux Netfilter flowtable](https://docs.kernel.org/networking/nf_flowtable.html)
- 项目对补丁、端口定义、模拟寄存器、固件内容和用户态程序进行检查。未进行真机吞吐测试。若主线吸收或改变 PPE 实现，先人工复核再重新编译。
