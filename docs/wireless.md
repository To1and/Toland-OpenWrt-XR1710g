# XR1710G 无线默认值与加拿大验收

**从项目提交 [2561894](https://github.com/To1and/Toland-OpenWrt-XR1710g/commit/256189463d827f0de256fdbdee8d214669423a9a) 起，面向加拿大部署。** baseline、tuned、performance 及今后新增配置共用 [90-xr-country](../files/etc/board.d/90-xr-country)。每个新建的 2.4、5、6 GHz `wifi-device` 默认得到 `option country 'CA'`（Canada，ISO 3166-1 alpha-2）。只在实际部署地为加拿大且设备和使用条件符合当地要求时使用 CA。部署到其他地方，先通过有线管理在 LuCI 逐个设置实际国家，再启用无线。

## 为什么放在 board.d

核查了 [OpenWrt dc90bac4ce45](https://github.com/openwrt/openwrt/tree/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa) 和 [locked 218fac3ebf7d](https://github.com/openwrt/openwrt/tree/218fac3ebf7d68c9277de724252215edafa3085f)，两者用相同的 [mac80211.uc 生成器](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/network/config/wifi-scripts/files/lib/wifi/mac80211.uc)。修改前没有项目指定的国家。没有板级或 provision 输入时，2.4 和 5 GHz 输出空值，6 GHz 回退到 `00`（世界域）。板级 defaults 存在时会重新取其中的 country。旧设备具体值取决于原配置和初始化输入。中文翻译、CA 证书包、TLS 证书主题、网络测试里的 US 和 00 均与无线默认值无关。

1. [preinit](https://github.com/openwrt/openwrt/tree/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/base-files/files/lib/preinit) 可预生成临时板级文件，[board_detect](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/base-files/files/bin/board_detect) 按顺序执行 board.d 并复用结果。上游 `05_fw_defaults` 可读取 `owrt_country`。本项目排在其后，仅匹配 `gemtek,xr1710g-ubi`，用 `ucidef_set_country CA` 设置 `wlan.defaults.country`。早期输入与此冲突时，新板级默认值以 CA 为准。不写 U-Boot 环境，不设置 SSID、密码、功率或带宽。
2. `/etc/board-base.json` 是基础数据。`wifi-detect.uc` 读取它并加入实测的 PHY 与 radio 信息，更新 `/etc/board.json` 指向的运行时文件。`/sbin/wifi config` 通过生成器和 UCI batch 只添加未识别为已有的 radio。启动的第一次调用在 kmodloader 和 uci-defaults 之前，后续 IEEE 802.11 热插拔也走同一入口。全新安装、恢复出厂和使用本版板级数据重建无线配置均适用。无需固定 radio 编号、预置整份 wireless 或定时改写。无 SSID 预置时沿用上游禁用新接口的行为。
3. [wifi-scripts](https://github.com/openwrt/openwrt/tree/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/network/config/wifi-scripts) 的 ucode schema 将 country 映射到 country_code。启用无线时，上游通过 `iw reg set` 提交国家提示，hostapd 也从无线状态读取国家。禁用无线时内核仍可能显示世界域。多个 radio 设置冲突时，后处理的值可能影响其他 radio。项目不直接运行 `iw reg set`，不写内核参数，不锁 LuCI。生成器还支持优先级更高的可选 provision 输入，已检查本版未打包该模块。引入它时须重新评审。
4. [公共覆盖层](../scripts/files.sh) 在所有配置生效。现有 98-toland-xr 只处理 Nikki、Tailscale，xr-tune 仅在用户手动切换带宽时检查国家码。系统语言、时区、NTP、软件源、DNS、网口和网络策略维持原状。

## 保留配置升级与可选迁移

- sysupgrade 保留的 `/etc/config/wireless` 优先。已有 radio 即使缺少 country 也不会自动补写。旧版备份、手工恢复的 board-base.json 或自定义脚本可能保留其他输入。变更识别路径或新增无线设备也可能产生新段，升级后逐项检查。不要为了迁移删除整份配置。
- 在加拿大且确认授权后，从 LAN3 有线管理进入 LuCI → 网络 → 无线，逐个编辑无线设备的国家代码为 Canada（CA），确认其余选项不变并在维护窗口保存应用。记录原值以便恢复。应用可能中断无线连接。保留配置时也要检查实际 WAN/LAN 布局。
- 单独重建或恢复出厂会丢失相应配置，仅在已备份、可恢复且另获授权的测试中进行。覆盖层保留旧 board-base.json 时需先查明来源。当前上游 sysupgrade 的 overlay 收集流程排除了 board.json 和 board-base.json，首次升级仍以原系统的脚本和备份内容为准。

## 复核的监管数据库

[OpenWrt wireless-regdb 配方](https://github.com/openwrt/openwrt/tree/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/firmware/wireless-regdb) 为 `2026.09.03-r1`。[上游源包](https://cdn.kernel.org/pub/software/network/wireless-regdb/wireless-regdb-2026.09.03.tar.xz) SHA-256 为 `b22e0901227b820cd1c280abe681a15b773a5103a5e10dc442e94ebb34cbf58d`。OpenWrt 自带 500 补丁只改世界域 36–48 的 NO-IR，不涉及 CA。保留其原始配方，没有新增监管补丁或替换数据库。按配方应用补丁，执行 `python3 db2fw.py regulatory.db db.txt`，结果与镜像内 `/lib/firmware/regulatory.db` 一致，SHA-256 为 `c682b8e0f2f61385929586409f092638ba84dd795503d220be15b5c3d16dd75d`。

下表由 db.txt 的 CA 段和实际 RGDB v20 文件交叉核对。按国家索引取 CA 规则集合，DFS 字节为 1，即 **DFS-FCC**，由 cfg80211 按库选择，项目不写死 DFS 区域。功率按二进制的百分之一 dBm 显示，带宽为单条规则字段。候选信道按 [mt76 信道表](https://github.com/openwrt/mt76/blob/8ff5a5a13ace9dc7156bd53644243b30d9ef7df9/mac80211.c) 与 20 MHz 占用范围估算，仍受下文条件限制。

| 频率范围 MHz | 20 MHz 候选信道 | 带宽 MHz | EIRP 上限 dBm | 标志 |
|---|---|---:|---:|---|
| 2400–2483.5 | 1–13（14 不在范围内） | 40 | 36.02（4000 mW） | 无 |
| 5150–5250 | 36、40、44、48 | 80 | 23.01（200 mW） | NO-OUTDOOR、AUTO-BW |
| 5250–5350 | 52、56、60、64 | 80 | 26.98（500 mW） | DFS、AUTO-BW |
| 5470–5730 | 100–144，步长 4 | 160 | 26.98（500 mW） | DFS |
| 5730–5850 | 149、153、157、161、165 | 80 | 36.02（4000 mW） | AUTO-BW |
| 5850–5895 | 173、177，另见跨界的 169 | 40 | 27.00 | AUTO-BW |
| 5925–7125 | 1–233，步长 4，中心 5955–7115 MHz | 320 | 12.00 | NO-OUTDOOR |

**这些数值不能用作发射功率设置。** 6 GHz 的 12 是数据库 EIRP 字段，单位为 dBm，不能按 dBm/MHz 外推。CA 七条规则均未单列 NO-IR。若有效 PHY 显示 `no IR`，不得主动发射或自行开 AP。还要遵守禁用、室内、带宽、雷达规避与其他限制。见 [Linux 监管机制](https://wireless.docs.kernel.org/en/latest/en/developers/regulatory/processing_rules.html)。

## 从数据库到实际能力

- **cfg80211 与 160 MHz。** Linux 6.18.71 使用 [OpenWrt backports 7.2-r26](https://github.com/openwrt/openwrt/tree/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/kernel/mac80211)。复核源包 SHA-256 `6ec76a4cb0988b5382b2fc5053610a56ada90b8ef6a5a4f2807cd433badb9454` 并按 Makefile 顺序无模糊应用 OpenWrt 补丁。`net/wireless/reg.c` 对 AUTO-BW 计算相邻连续范围，跨界 169（5845 MHz）可按相邻规则合并限制，监管功率取较小的 27 dBm。144 占用至 5730 MHz，库特意扩展了 DFS 规则的端点。`MBM_TO_DBM` 整数除以 100，单规则的 26.98 在此路径会得到 26，不能据此推算实际发射功率。OpenWrt 自带的 [404 补丁](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/kernel/mac80211/patches/ath/404-regd_no_assoc_hints.patch) 使关联时的 Country IE 提示与断开提示提前返回，不能依赖客户端关联自动纠正地区。
- **5 GHz 组合。** hostapd 配置生成器包含 36–64（中心 50，室内且涉及 DFS）、100–128（中心 114，DFS，见下方特别限制）和 149–177（中心 163，跨 5850 边界）三组 160 MHz 映射。MT7996 代码声明 160 MHz 和相应雷达检测宽度。每个子信道都要满足有效规则、整机认证和实际 PHY 能力。高段不能整组套用 36.02 dBm。
- **DFS 与 TPC。** 按 [ISED RSS-247 第 7.3 节](https://ised-isde.canada.ca/site/spectrum-management-telecommunications/en/devices-and-equipment/radio-equipment-standards/radio-standards-specifications-rss/rss-247-digital-transmission-systems-dtss-frequency-hopping-systems-fhss-and-licence-exempt-local)，检查对应设备类别、功率谱密度、发射功率控制、CAC、雷达避让及禁用期。例如相关 5250–5350、5470–5725 MHz 设备最大 EIRP 超过 500 mW 时有至少 6 dB 降功率能力要求。库的 DFS 标志没有表达所有 TPC 条件。保留原有 802.11d/h 和内核限制，实际 TPC 能力尚未验证。
- **特别注意 5600–5650 MHz。** ISED 对全部或部分落入此段的发射规定 ETSI EN 301 893 的 DFS 测试程序和 10 分钟 CAC。仅按 FCC KDB 905462 测试的设备不能使用这段。该库 CA 无单独的 CAC 时长，cfg80211 的缺省值为 60 秒。仅凭 DFS-FCC 无法证明满足 10 分钟要求。未核实认证和整机行为时，避开重叠信道，包括上述 100–128 的 160 MHz 组合。不要通过切换到别国监管域处理。
- **6 GHz 与 EHT。** 规则只允许室内使用。另核实 [ISED RSS-248](https://ised-isde.canada.ca/site/spectrum-management-telecommunications/en/devices-and-equipment/radio-equipment-standards/radio-standards-specifications-rss/rss-248-radio-local-area-network-rlan-devices-operating-5925-7125-mhz-band) 规定的设备类别、认证、天线、功率谱密度等条件，不能据此假设支持标准功率或 AFC。MT7996 的 EHT 代码只对 6 GHz 声明 320 MHz。[hostapd.uc](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/network/config/wifi-scripts/files-ucode/usr/share/ucode/wifi/hostapd.uc) 有 EHT320、操作类 137 和中心信道映射，并非任意主信道都能配成 320 MHz。自动生成器仍将 2.4 GHz 初始带宽限于 20 MHz，另两段不超过 80 MHz。
- **驱动和板卡。** [设备树](https://github.com/openwrt/openwrt/blob/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/target/linux/airoha/dts/an7581-gemtek-common.dtsi) 有三个 band 节点。[mt7996/init.c](https://github.com/openwrt/mt76/blob/8ff5a5a13ace9dc7156bd53644243b30d9ef7df9/mt7996/init.c) 的监管回调读取国家和 DFS 区域，按 PHY 重算功率和雷达状态。信道表初始 30 dBm 随后会更新。驱动用 EEPROM 目标、频段偏差、逐速率和天线链修正计算 target_power，再与 max_reg_power 取小值。板卡版本、前端、天线增益、校准、固件限制、温度和空间流仍影响实际结果。上述算法来自源码，实机报告见下文。未改动 EEPROM、校准或驱动。
- **Wi-Fi 7 和 MLO。** mt76 为 `2026.12.17~8ff5a5a1-r1`，带 EHT 能力和 WIPHY_FLAG_SUPPORTS_MLO。[wpad-basic-mbedtls 和 hostapd-common](https://github.com/openwrt/openwrt/tree/dc90bac4ce4525d56c87a16a49ea81c9a59a40aa/package/network/services/hostapd) 为 `2026.12.03~96e58eab-r6`，wifi-scripts 为 `1.0-r13`。包内 wpad 有 ieee80211be、eht_oper_chwidth 和 mld_ap 配置逻辑，脚本也处理多链路加密。默认按 radio 创建独立接口。未启用 MLO，未证实同时活动的链路组合、终端兼容性或聚合吞吐。

## 离线复核与后续维护

在仓库根目录执行 `python3 tests/wireless.py`，另跑原有的 preflight 和 network 测试。三种配置经相同的检查。新变体也必须复用公共层和下列验收，不得另写国家、监管数据库或驱动绕过规则。

- [构建配置](../scripts/check-config.sh) 和 [镜像检查](../scripts/verify.py) 分别核对展开后的配置、manifest、最终 FIT 内真实 SquashFS 的国家脚本及 regulatory.db 版本和摘要。结果在 build.json 的 wireless 字段。数据库变化应先中止出包，再按上面的源包与配方复核 CA、DFS、标志、宽度和功率，更新摘要与本文。
- [smoke.sh](../tests/smoke.sh) 在隔离 Linux 工作区提取镜像。检查启动顺序、生成入口和冲突，再运行 [wifi-config.sh](../tests/wifi-config.sh)。用宿主 Bash 和镜像函数，QEMU 运行镜像里的 jshn、ucode 和 UCI。用临时板级数据、三 radio 的单 PHY 和模拟 sysfs 替代硬件输入，重定向配置路径。比较全新配置、较早输入、清空后重建、手动改值及缺少 country 的保留配置，并检查其他机型无改动。未启动目标内核或实际执行恢复出厂。历史镜像应使用对应项目版本的验证脚本。
- 更新 OpenWrt、内核、backports、mt76、wpad、wifi-scripts、LuCI 或无线固件时，复查 preinit、board.d 顺序、provision、radio 识别、UCI 别名、hostapd、监管回调、信道/功率表、MLO 与 DFS。分别比较 main 和 locked。在干净树复核每个变体，检查最终镜像，不能只更新摘要让测试通过。

### 直接复核候选 ITB

在[核对来源和 ZIP 摘要](archive.md)后，将每个附件解压到独立目录。在该目录中运行下列命令，需 Python 3 和支持 `-offset` 的 unsquashfs。直接读取 FIT 中的 SquashFS，无需挂载、执行固件或连接设备。适用于本次 RGDB v20 格式，升级格式时先对照新版本的 db2fw.py。

```sh
shasum -a 256 -c SHA256SUMS && python3 - <<'PY'
import hashlib, json, struct, subprocess
from pathlib import Path

build = json.loads(Path("build.json").read_text())
root, = (v for k, v in build["components"].items() if k.startswith("rootfs"))
def read(name):
    return subprocess.check_output(["unsquashfs", "-offset", str(root["offset"]),
                                    "-cat", build["file"], name])

print(read("etc/board.d/90-xr-country").decode())
db = read("lib/firmware/regulatory.db")
digest = hashlib.sha256(db).hexdigest()
print("regulatory.db SHA-256", digest)
if digest != build["wireless"]["regulatory_db_sha256"] or db[:8] != b"RGDB\0\0\0\x14":
    raise SystemExit("Check database hash or format")
for i in range(8, len(db), 4):
    code, ptr = struct.unpack_from(">2sH", db, i)
    if not ptr:
        raise SystemExit("CA missing")
    if code == b"CA":
        break
size, count, dfs = struct.unpack_from("BBB", db, 4 * ptr)
if (size, count, dfs) != (3, 7, 1):
    raise SystemExit("Review CA collection and DFS region")
print("CA DFS-FCC | MHz | max BW (MHz) | EIRP (dBm) | flags")
for rule in struct.unpack_from(">7H", db, 4 * ptr + 4):
    length, flags, power, low, high, width = struct.unpack_from(">BBHIII", db, 4 * rule)
    if length != 16:
        raise SystemExit("Review extended rule")
    print(f"{low/1000:g}-{high/1000:g} {width/1000:g} {power/100:.2f} 0x{flags:02x}")
PY
```

将 SHA-256 与上文独立重建值比对，逐行核对表格。标志按位组合，`0x01` 为 NO-OFDM，`0x02` 为 NO-OUTDOOR，`0x04` 为 DFS，`0x08` 为 NO-IR，`0x10` 为 AUTO-BW。

## 实机验收

2027-01-02 [performance 首次全新启动](project-status.md#2027-01-02-performance-首次实机启动)时，未修改无线配置。radio0、radio1、radio2 分别对应 2.4、5、6 GHz，均生成 CA。内核报告 CA / DFS-FCC，`90-xr-country` 与仓库文件相同，设备内 `regulatory.db` 的 SHA-256 与上文重建值一致。三个 wifi-iface 的 disabled 均为 1，wifi-device 层未设置 disabled，`iw dev` 没有运行接口。

### 一台设备在 AP 停用时的驱动报告

使用同一镜像的 `iw phy phy0 info`，逐个读取频率条目并对照 `iw reg get`。下表为驱动在这台机器上列出的 dBm 字段。监管库给出的上限见上表。这些数据不能当作当前发射功率、天线口测量值或实测 EIRP。

| 频段 | 信道 | 驱动列值 | 说明 |
|---|---|---:|---|
| 2.4 GHz | 1–13 | 28 dBm | 14 禁用 |
| 5 GHz | 36–48 | 23 dBm | 限室内 |
| 5 GHz | 52–64、100–144 | 26 dBm | 所列 16 个信道均标记雷达检测 |
| 5 GHz | 149–165 | 28 dBm | 低于对应数据库上限 |
| 5 GHz | 169、173、177 | 27 dBm | 记录包含跨规则边界的 169 |
| 6 GHz | 1–233，步长 4 | 12 dBm | 共 59 个，限室内 |

三个频段均列出 EHT AP 能力。5 GHz 的 AP MCS 表含 160 MHz，6 GHz 含 160、320 MHz，所列 AP MCS 组的最大收发空间流数均为 4。UCI 初始带宽分别为 EHT20、EHT80、EHT80。没有开启 AP、强制带宽或调整功率，未测试发射、关联、实际 DFS、宽信道、MLO 或吞吐。

### 三频接入点启动验证

2027-01-02 在上述 performance 实机上另行启用三频。固件仍默认停用 AP，设备的网络名称和密钥仅在现场配置。内核保持 CA / DFS-FCC。三份 hostapd 运行配置均为 `country_code=CA`、`ieee80211be=1`、`wpa_key_mgmt=SAE`、`ieee80211w=2` 和 `ignore_broadcast_ssid=0`。逐个查询 hostapd 的 `get_status` 均为 `ENABLED`，并核对 br-lan 实际成员及 `iw dev`。

| 频段 | UCI 模式 | 当次主信道与频率 | 运行带宽 | iw 报告的 txpower |
|---|---|---|---|---|
| 2.4 GHz | EHT20 | 1，2412 MHz | 20 MHz | 28 dBm |
| 5 GHz | EHT80 | 36，5180 MHz | 80 MHz | 23 dBm |
| 6 GHz | EHT80 | 自动选至 113，6515 MHz | 80 MHz | 12 dBm |

6 GHz 保持自动选信道，后续结果可能变化。功率为接口报告值，未做射频测量。三个同名接入点独立运行，未配置 MLO。启动检查时尚无终端关联。未测试重启保留、160 或 320 MHz。

### 按终端确认频段

2027-01-02 随后复查时，三个接入点均保持 CA 和 WPA3-SAE。三台终端均在 5 GHz 信道 36 上，已认证、已授权且启用管理帧保护。电脑和手机的 `iw` 收发记录均出现 EHT、80 MHz、双空间流，采样中可见 1200.9 Mbit/s。该值是瞬时物理层速率，不能代替业务吞吐。2.4 和 6 GHz 当时没有关联终端。

同一 SSID 可以对应多个接入点。要判断具体频段，在 LuCI 的「网络 → 无线」关联列表中按设备地址找到终端，读取网络名旁括号中的接口名，再对照 `iw dev` 的频率。此机当前 `phy0.0-ap0`、`phy0.1-ap0`、`phy0.2-ap0` 分别对应 2.4、5、6 GHz。其他版本或配置须重新核对。信道号在不同频段可能重复，选择频段和协商 Wi-Fi 协议也应分别确认。

### 6 GHz 发现条件

2027-01-02 [停用光猫 WLAN 后](project-status.md#2027-01-02-停用上游无线)，2.4 GHz 有一台、5 GHz 有三台终端通过认证且启用了管理帧保护。6 GHz 接入点仍为 ENABLED，主信道 113，带宽 80 MHz。现场管理电脑的 CoreWLAN `supportedWLANChannels()` 两次只列出 2.4 和 5 GHz，`countryCode()` 未返回值。该结果反映当时系统接口提供的信道列表，无法推断终端硬件上限、实际国家代码或手机的选频原因。

先核对终端型号、实际使用地的频段支持和该网络的 [Wi-Fi 6E 模式](https://support.apple.com/zh-cn/102285)。[Apple 终端可通过低频段信标中的精简邻居报告（RNR）发现 6 GHz 接入点](https://support.apple.com/zh-cn/guide/deployment/dep98f116c0f/web)，也会扫描[首选扫描信道（PSC）](https://www.cisco.com/c/en/us/support/docs/wireless/catalyst-9166-series-access-points/220526-configure-and-verify-wi-fi-6e-band-opera.html)。只有在确认终端允许使用目标信道、部署合规且获准变更无线时，才考虑在同一 80 MHz 信道块内对比原主信道和 PSC。例如主信道 113 对比 117，主信道 1 对比 5。先核对当前频率与带宽，避免沿用自动选信道的旧结果。

### 在 Mac 上只读核对频段

在已安装 Swift 和 macOS SDK 的 Mac 上，从仓库根目录运行[本机检查工具](../tools/xr-mac-wifi.swift)。无需 sudo 或路由器密码。它只查询默认 Wi-Fi 接口，不扫描网络，不输出 SSID、设备地址或定位数据。

```sh
swift tools/xr-mac-wifi.swift
```

- `corewlan_country` 取自 CoreWLAN。`driver_country` 取自同一接口在 I/O Registry 中的 `IO80211CountryCode`。后者依赖系统和驱动版本。缺少任一字段时显示 `unknown`，不要用接入点国家码补值。
- 带有 `channel` 和 `width_MHz` 的行表示当前链路。下方按频段分别列出系统报告的信道，按信道号去重。信道列表整体不可用时返回 `supported_channels=unknown`，退出码为 2。能读取列表但 6 GHz 数量为零时，先查终端状态，不能由此断言硬件不支持。
- 2027-01-02 复查看到接入点为 CA，Mac 的驱动报告 CN，CoreWLAN 国家码为空。Mac 的 2.4、5、6 GHz 信道数分别为 13、13、0。其[网络和无线定位服务](https://support.apple.com/zh-cn/102766)已开启。Mac 和手机均使用 5 GHz EHT。6 GHz 的驱动发射时间计数持续增长，未观察到终端关联。未取得独立的空口测量或手机端监管域。不要据此推断设备所在地、销售版本的永久限制或其他终端状态。
- [Apple 的 6 GHz 可用性](https://support.apple.com/en-us/148165)取决于使用地区。客户端列表没有候选信道时，切换接入点主信道无法解决当前限制。先用在部署地明确列出目标信道的合规终端复测，再考虑调整接入点。5 GHz 信道 36 配合 160 MHz 会覆盖 52–64 的 DFS 子信道，须按[有线管理与测速方案](performance.md)另外验证。

### 在 Mac 上核对 6 GHz 通告

2027-01-02 再次核验 SSH 主机密钥、板型和实际接口。6 GHz 的 hostapd 自动选到信道 1（5955 MHz，中心 5985 MHz，操作类 133，80 MHz），状态为 ENABLED，无关联终端。2.4 GHz 的信道 1 为 2412 MHz，须结合频段和操作类区分。

经用户允许，临时本机应用获得 macOS 定位权限后，用 CoreWLAN 对目标网络做了两次定向扫描。未请求坐标。两次均在本机 2.4 GHz 信道 1 和 5 GHz 信道 36 的扫描结果中读到以下内容。

- [`CWNetwork.informationElementData`](https://developer.apple.com/documentation/corewlan/cwnetwork/informationelementdata) 中的国家信息元素（编号 7）为 CA，与接入点 `CWNetwork.countryCode` 一致。
- 两个低频段各有一个 RNR（编号 201）。其中操作类 133、信道 1、目标 BSSID 和短 SSID 都与当时的 6 GHz 接入点相符，同名和同址标志均已设置。复测须先在本地匹配各接口的实际 BSSID，逐项校验元素和 TBTT 字段长度，不保存设备地址或原始扫描数据。
- 同一时间，终端接口 `CWInterface.countryCode()` 和驱动均为 CN，[`supportedWLANChannels()`](https://developer.apple.com/documentation/corewlan/cwinterface/supportedwlanchannels%28%29) 没有 6 GHz 信道。无定位权限时部分字段可能为空，不能当作未广播。手机端已确认开启网络与无线定位服务，仍在 5 GHz，未取得手机的有效国家码。

这验证了 Mac 可以从低频段收到正确的 6 GHz 通告。CoreWLAN 返回的是信标或探测响应中的信息元素，不能区分此次来源，也不能证明已直接收到 6 GHz 信标或手机做出了相同判断。[本版 hostapd 的上游实现](https://w1.fi/cgit/hostap/tree/src/ap/ieee802_11.c?id=96e58eab7e597c0e4ba5cc5a931df9b4b20057e6#n12142)可自动通告同址的 6 GHz 接口，无须仅因缺少显式 `rnr=1` 修改配置。先用支持当前目标信道的合规终端验证 6 GHz 关联，再排查选频。5 GHz EHT160 是独立的带宽实验，不能改变终端可用频段。

### 后续设备的核对步骤

核实资产、系统、固件来源及有线管理路径后，在本机终端做只读检查。完整的 `uci show wireless`、接口信息和日志可能含密码、地址或设备标识，禁止直接上传。优先过滤输出。

```sh
uci -q show wireless | grep -E '=wifi-device$|\.(band|country|country_code|channel|htmode|disabled)='
iw reg get
iw phy
iw dev
logread | grep -Ei 'regulatory|regdomain|mt7996|mt76|dfs|cac'
```

1. 确认是新配置还是迁移配置。核对所有 radio、全局及每个 PHY 的有效域和 DFS 区域。普通版 iw 可能缺少部分解码，可用 `iwregget -v` 辅助，performance 含 iw-full。遇到数据库加载失败、域冲突、校准异常或缺少频段，先停测查证。
2. 确认部署与认证条件，核对各 PHY 的 disabled、no IR、indoor only、radar detection、有效 dBm、CAC 和支持带宽。不要仅凭 UCI 文字判断已生效。有效值与表格不同先查原因，禁止强开或绕过。
3. 仅在另行授权的维护窗口启用安全配置，验证 LuCI 修改后重启保留，再单独安排重建与恢复出厂验证。按[无线测速计划](performance.md)记录 AP 和终端的 EHT、带宽、NSS、MLO 链路 ID、重传、上下行和稳定性。驱动报告值、协商速率、业务吞吐及仪器测得的 EIRP 分开记录。
