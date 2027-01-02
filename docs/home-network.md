# XR1710G 家用网络验收清单

## 1. 先确定机型和布局

先读[收货检查、备份与恢复](recovery.md)。其中列出完整分区基准、扩展只读检查、引导器擦除风险和各阶段的停止条件。

本项目导出的是 OpenWrt UBI 系统升级镜像。若当前机器仍运行运营商固件、只知道能进入 Web U-Boot、使用其他分区布局，或没有校准数据备份和可验证的救援路径，先不要刷。官方将 chainloader、recovery 和 sysupgrade 分开发布，三者功能不同。不要改后缀、强制升级或从别的机器复制 factory。

已运行 OpenWrt 时，可以从电脑通过有线 LAN 运行[只读检查脚本](../tools/xr-preflight.sh)。在项目根目录执行下列命令，替换成当前路由器的管理地址。先核对 SSH 主机指纹，密码只在本机终端输入。

```sh
ssh root@192.168.1.1 'sh -s' < tools/xr-preflight.sh
```

脚本读取系统挂载、机型、设备树、MTD 分区、对应的 UBI 卷名、上联配置和网桥成员，无需上传镜像。输出不包含 IP、MAC、序列号、订阅或密码。脚本不修改配置，不调用升级程序，不读取分区原始内容。

- `result=review` 表示缺少证据或发现差异。先不要升级，核对每行 `CHECK`。救援模式、自定义布局或 VLAN 也可能触发该结果。
- `result=metadata_match` 仅表示脚本检查的项目符合预期。它无法验证引导器、校准数据内容、备份、恢复路径或待刷镜像。
- `current_layout` 反映当前接口配置和网桥。选用 [performance](performance.md) 时，首次切换前请拔掉上联线并通过 LAN3 管理。保留配置可能延续旧的端口角色。

如需手动核对，可在路由器上查看以下信息。输出可能有设备标识，公开分享前先脱敏。

```sh
ubus call system board
cat /proc/mtd
for v in /sys/class/ubi/ubi*/name; do echo "$v $(cat "$v")"; done
```

检查 board_name 是否为 `gemtek,xr1710g-ubi`。构建基准的[设备树](https://github.com/openwrt/openwrt/blob/218fac3ebf7d68c9277de724252215edafa3085f/target/linux/airoha/dts/an7581-gemtek-common.dtsi)将 UBI 设在 0x700000，长度 0x1b700000，声明 ubootenv、ubootenv2、fit、factory。需要同时核对分区、引导器文档、校准数据和恢复办法。校验下载包后，在已兼容的 OpenWrt 上还可对本地文件运行 `sysupgrade -T /tmp/固件文件名.itb` 进行不执行正式升级的兼容性检查。任何一项不一致都应停止。检查通过也无法保证实际开机成功。

## 2. 直连作为基准

启用 Wi-Fi 前按[监管域清单](wireless.md)核对部署地、各 radio 的国家代码、实际 PHY 限制和设备认证。新版三频默认 Canada（CA），保留配置升级后须核对旧值。加拿大以外先在 LuCI 改为实际国家。

用网线连接 LAN 设置管理密码，按光猫的实际模式选择 DHCP 或 PPPoE，再检查 IPv4、IPv6、Wi-Fi 和 WAN 速率。初次测试保持 Nikki 关闭。用 `xr-status` 看网口和服务。断电冷启动后，记录 WAN 与 LAN2 的速率和错误计数。重复拔插和不同链路速率的测试，测速时先固定一台有线电脑和同一台测速服务器。内网多千兆测试须使用能达到相应速率的两端设备。100 Mbps 宽带本身无法检验万兆口吞吐。

[实机首次接入记录](project-status.md#2027-01-02-光猫接入)使用光猫路由模式和 performance 新配置。LAN4 与 br-lan [共享地址](performance.md#lan4-与-br-lan-为何同址)时也取得了双栈租约。复测时分别核对路由器和下游客户端，避免把电脑原有 Wi-Fi、隧道或代理的联网结果算成路由器转发。路由器收到 IPv6 前缀后，还要检查客户端是否获得全局地址、默认路由及实际 IPv6 连通性。

如果掉速或重连异常，在 Actions 里选相同的 OpenWrt 提交和 baseline，复测相同线缆、对端和端口。两次测试的 build.json 应包含相同 openwrt 字段。要严格对照，请选 locked 并固定相同的项目版本。

### 从光猫无线迁移到路由器

以下步骤适用于已核实 LAN4 上联的 performance 新配置，光猫仍承担路由功能。先保留原 Wi-Fi 和 LAN3 管理线，待维护者确认切换时再逐步进行。

1. 用一台测试终端接入新 SSID，排除蜂窝数据等备用路径。确认地址和网关来自 XR1710G，检查 DNS、IPv4、IPv6、常用应用和重新连接。对照路由器的关联记录确认频段和协商协议。仅支持 WPA2 的终端无法接入仅限 SAE 的网络，迁移前逐台核对。
2. 管理电脑先退出临时有线会话，再接入新 Wi-Fi，核实到管理地址的路由确实经过无线。通过 HTTPS 打开 LuCI，核对证书，使用 `root` 和管理员密码。SSH 使用同一管理员和已核验的主机指纹。入网密码单独保管。验证通过即可拔下电脑到 LAN3 的线，保留光猫到 LAN4 的线。
3. 迁移其他终端并确认仍能管理光猫。保留恢复原无线的有线入口，经确认后关闭光猫各频段的 WLAN 服务，复测上网和管理。仅隐藏 SSID 仍会保留无线服务。保留光猫的上网连接、NAT、DHCP、IPv6 及其他业务。改桥接和迁移拨号需另行规划。

验证[无线管理](project-status.md#2027-01-02-无线管理与终端接入)后，日常查看状态、使用 LuCI 或 SSH、更新不影响管理路径的应用配置都可经 Wi-Fi。修改无线、LAN 或防火墙可能让管理会话中断，先准备 LAN3 直连。刷写固件优先使用有线，清空配置后本项目默认停用无线，须重新接线初始化。无法启动时按[恢复清单](recovery.md)确认引导器支持的端口。

[一次实机迁移](project-status.md#2027-01-02-停用上游无线)中，光猫在单次保存后两个频段都变为禁用。每次保存后先等管理页面恢复，逐频段核对 WLAN 总开关、链路状态和原 SSID 设置，再决定是否需要下一次操作。保留的 SSID 配置项可能仍显示启用。复核下游路由器的 WAN、WAN6 和终端业务，尤其注意 IPv6 是否重新获得前缀和默认路由。

## 3. DNS 和透明代理

手机访问网站时先把域名解析成 IP 地址，再与对应服务器交换数据。默认用 dnsmasq 在路由器上缓存结果，转发到 WAN 获得的解析器。光猫路由模式下显示的可能是光猫的地址。移动宽带可以保留这一路径，运营商的本地解析有时有利于 CDN 调度。100 Mbps 理论约 12.5 MB/s，DNS 会影响首次解析和选到的节点，无法提高签约带宽。

1. 保持客户端 DNS 自动获取，在路由器上用 `cat /tmp/resolv.conf.d/resolv.conf.auto` 看 WAN 下发的服务器。用 `nslookup` 测试常访问的域名，记录网页首开速度和下载速度。
2. 进入 LuCI → 服务 → Nikki → 配置文件，添加受信任的 Mihomo 订阅，下载并检查配置。选择该配置后启用 Nikki。订阅 URL 和调试日志可能包含身份信息，请勿提交到仓库。
3. 新装预设只代理来自 LAN 的 TCP 和 UDP，路由器自身不接管。Nikki 启用时可接管 LAN 的普通 53 端口查询。Fake-IP 会给域名分配临时地址，Mihomo 用它找回域名并匹配规则。客户端返回 198.18 段地址可能是预期行为。测试时应从 LAN 客户端发起请求，路由器本机的 nslookup 走的是另一条路径。
4. 在配置中确认国内直连域名和代理域名的解析路径，确保订阅节点本身可以先解析。浏览器安全 DNS 或客户端加密 DNS 可能绕过普通 DNS 接管。优先检查规则、IPv6 和客户端 DNS，再决定是否更换上游。不要同时启用多套 DNS 劫持。
5. 测试普通网站、代理站点、IPv6、家中设备和远程连接。若异常，先停 Nikki、让客户端刷新 DNS 缓存，再对照直连结果。

## 4. 远程访问

### 只管理路由器

先在 LAN 核对主机密钥、`tailscale status`、`/etc/init.d/tailscale enabled` 和现有访问策略。对尚未注册的新设备，通过 LuCI → VPN → Tailscale 登录，或在受信终端运行 `tailscale up --accept-dns=false --accept-routes=false --ssh=false --advertise-exit-node=false`，用本人账号在官方页面确认设备。已加入的设备先检查现有设置，避免重复注册或覆盖原有路由。不要分享登录链接、密钥或状态文件。

2027-01-02 的实机管理规则仅在该设备生效，未改变镜像默认值。防火墙区域 `tsmgmt` 仅绑定 `tailscale0`。规则 `xr_ts4` 和 `xr_ts6` 对源和目标均在对应 Tailscale 地址段内且符合[访问策略](https://tailscale.com/docs/features/access-control)的连接，放行路由器自身的 TCP 443 和 22。使用原有 LuCI HTTPS 和 Dropbear 登录。隧道不开放明文 HTTP，未启用 Tailscale SSH、子网路由或出口节点。不要为远程管理直接将虚拟接口并入 LAN。此版 LuCI 的自动配置按钮还会建立 LAN 和 WAN 转发，不适用于仅管理路由器的需求。

1. 在局域网内记下路由器的 `tailscale ip -4`、已核验的 SSH 主机指纹和 HTTPS 证书指纹。确认 `tailscale status` 在线、无待审批提示。不要把地址或对端列表放进项目记录。
2. 手机登录同一私人网络，确认获准访问，关掉手机 Wi-Fi 后在蜂窝网络上测试。先查 `https://<路由器的 Tailscale IPv4>/` 是否可达。遇到证书警告时先比对证书，未验证前不输入口令。LAN 管理地址不能代替 Tailscale 地址。
3. 核对 `nft list chain inet fw4 input_tsmgmt` 的对应计数增长和手机端实际响应。分别记录 HTTPS、SSH、[直连或中继](https://tailscale.com/docs/reference/connection-types)。`tailscale netcheck` 成功不能代替两端的业务测试。确认 LAN 与 WAN 原有管理边界、默认路由、DNS 和 IPv6 仍正常。
4. 后续升级检查 `/etc/init.d/tailscale-settings`、`tailscale.settings.dns_mode` 和防火墙区域。全新刷写不会还原现场规则。若要撤销远程管理，在本地管理路径可用时先断开路由器的 Tailscale 会话，核实规则归属后移除 `firewall.xr_ts4`、`firewall.xr_ts6` 和 `firewall.xr_tsmgmt`，经 `fw4 check` 核验再应用。不要在唯一的远程连接上执行。

### 手机已有代理时的验收

若手机正在使用 Clash 的系统 VPN，先保留当前连接。[Tailscale 的共存说明](https://tailscale.com/docs/reference/faq/other-vpns)指出，iOS 同时只能运行一个此类 VPN，切换可能中断原有代理、DNS 规则和活动连接。不要把独立 Tailscale App 的连接作为前置条件。

对支持内置 Tailscale 出站的 [Project Clash](https://clash.md/guide/config/outbound/tailscale)，可在配置副本中添加一个专用节点，按目标 IPv4 地址加一条优先的 /32 规则，仅用于直访路由器的 Tailscale 地址。保留原有规则与默认策略，使用规则模式。1.0.22 起可通过节点的网页登录授权，不在配置中写入密钥。验证管理页面和原有代理路径，不能用公网节点延迟测试判断管理连接是否成功。此方法仅为可选方案，未在手机端实测。

### 将来访问其他设备

访问家中 8 TB 硬盘还需要提供文件服务。若硬盘接在另一台主机上，优先在该主机装 Tailscale，只授权自己的设备访问对应服务。若无法安装，可另行配置子网路由、批准路由并检查访问规则。此镜像未预装 Samba、Docker 或自动挂载脚本。远程读取的速度主要受家中上行、两端链路、存储与中继影响。先实测上行，再决定是否增购文件服务器。

## 参考资料

- [OpenWrt 官方机型镜像](https://downloads.openwrt.org/snapshots/targets/airoha/an7581/)
- [Nikki 项目](https://github.com/nikkinikki-org/OpenWrt-nikki)
- [dnsmasq 手册](https://thekelleys.org.uk/dnsmasq/docs/dnsmasq-man.html)
- [DNS 与 CDN 选址](https://developers.google.com/speed/public-dns/faq)
- [Tailscale 连接类型](https://tailscale.com/docs/reference/connection-types)
- [Tailscale 命令行](https://tailscale.com/docs/reference/tailscale-cli)
