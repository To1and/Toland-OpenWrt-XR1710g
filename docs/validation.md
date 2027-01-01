# XR1710G 本地编译记录

本页保留原始 tuned 的历史结果。本次记录的旧固件未包含后续新增的[加拿大无线默认值](wireless.md)。新构建及验证范围见[交接记录](project-status.md)。

本记录对应 tuned 配置的本地候选镜像，构建日期为 2026-12-30。GitHub Actions 会独立编译，具体状态以[运行记录](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/workflows/firmware.yml)为准。构建时间及签名材料等差异可能改变镜像哈希，请按各自的 SHA256SUMS 验证。

| 项目 | 值 |
|---|---|
| OpenWrt main | [218fac3ebf7d68c9277de724252215edafa3085f](https://github.com/openwrt/openwrt/commit/218fac3ebf7d68c9277de724252215edafa3085f) |
| 目标 | airoha / an7581 / gemtek,xr1710g-ubi |
| 系统升级镜像 | openwrt-airoha-an7581-gemtek_xr1710g-ubi-squashfs-sysupgrade.itb |
| 大小 | 47,284,491 字节，约 45.09 MiB |
| SHA-256 | `6b25cceb05ad812910a32c3528d3a03f50a330c264b97d6704bc91e4e44864df` |
| 清单包数 | 179 |
| kernel | 6.18.71~c5825a207d5d1625d7ccda5b3f64a5a3-r1 |
| nikki | 2026.12.12-r1 |
| luci-app-nikki | 1.27.0-r1 |
| mihomo-meta | 1.19.35 |
| tailscale | 1.106.7-r1 |
| luci-app-tailscale-community | 26.363.61699~ff50f32 |
| yq | 4.54.3-r1 |
| kmod-mt7996e | 6.18.71.2026.12.17~8ff5a5a1-r1 |
| rtl826x-firmware | 2026.01.24~0cd4abe2-r4 |

## GitHub Actions 独立验证

[首次云端工作流](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/52655309758)于北京时间 2026-12-30 10:37 完成，结果为 success。构建代码提交为 `9e506464165de6fb5d5e71c2bbbecba9b4cbf6f6`。本地测试和说明在之后补充，未变更固件构建输入。

- [首轮云端附件](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/52655309758/artifacts/18205675979)按工作流策略保存 14 天。之后可用相同项目版本和 locked、tuned 重新构建。
- 云端 ITB 为 47,284,491 字节，SHA-256 为 `be983f5a6eec55429481e20445d80577eb91f1452c083ab4dd7941201e832d79`。下载后独立核对了全部 SHA256SUMS。对下载的云端镜像重跑了下方 ARM64 与损坏检测，两组均通过。
- 两次构建的内核与设备树字节一致，179 个软件包及其版本、软件源记录、升级元数据也一致。根文件系统的普通文件内容和符号链接目标共比较 1,226 项，10 项不同，涉及 APK 公钥和数据库、iperf3、libelf、yq、Mihomo、Tailscale 等。两次运行的 Mihomo 内嵌构建时间也不同。整份镜像无法逐字节复现，应使用各自附带的校验值。

## 构建范围

在 x86-64 Linux 上复用 OpenWrt 官方 airoha/an7581 SDK 的主机工具和 GCC 15.3.0 musl 交叉工具链。SDK 压缩包 SHA-256 为 `18ba3ddc4ff874a2e15542c9d7f58dfe439bb561ce042fc775af207751794160`。本地构建在不支持直接修改属主的环境中使用 fakeroot 的 FAKEROOTDONTTRYCHOWN=1，复核 SquashFS 内 /etc/shadow 与 /etc/config/nikki 均为 root:root、0600。基于上方固定源码和项目锁定的软件源，依次编译内核、驱动、用户空间和应用，生成根文件系统与最终 FIT 镜像。GitHub 工作流则从源码构建工具链。项目只导出 sysupgrade，不提供厂商系统初刷包。

## 已完成

- 从干净的源码重放硬件层。baseline 无改动，tuned 结果与本地编译树一致，重复应用被拒绝。五个软件源提交逐一相符。
- 提取升级元数据与设备树，核对机型标识。检查 FIT 内核、设备树、根文件系统每项哈希。确认 SerDes 属性只出现在 PHY 5 和 8。
- 检查 SquashFS 内的 ARM64 ELF、LuCI 订阅和管理页面、初始化脚本及固件版本记录。对临时镜像副本的根文件系统翻转一个比特后，检查程序按预期拒绝导出。
- 运行 tests/smoke.sh，从最终镜像提取并执行程序。QEMU 用户模式下检查 Mihomo 配置与 Tailscale 客户端及守护程序版本，回环测试 Fake-IP 与 HTTP DIRECT。用宿主 shell 调用镜像内 ARM64 UCI，在临时配置中执行两遍初始化，确认新机默认代理关闭、TCP/UDP TProxy、凭据独立、已有配置保持。

## 复查方法

在仓库根目录运行以下命令。work/openwrt 指实际构建目录，out 是该次构建的已验证输出。临时副本测试会分别检查外层 CRC 和根文件系统的 FIT 校验。仅对可信的本地构建运行。

```bash
(cd out && sha256sum -c SHA256SUMS)
tests/smoke.sh out
python3 tests/reject-corrupt.py work/openwrt out
```

## 未验证

没有在物理 XR1710G 上刷写或启动，未验证实际分区、网口协商、无线、硬件加速、端到端 nftables 透明代理、真实订阅与 Tailscale 登录。baseline 只检查过源码层，尚未进行双镜像实机对比。请先按家庭网络验收清单检查。
