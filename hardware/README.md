# XR1710G 有线链路实验

| 本地补丁 | 上游 | 修改范围 |
|---|---|---|
| 980-01 | [Wiro v2.02 620](https://github.com/orangeyoo/XR1710G-OpenWrt-iStoreOS-Community/blob/34330e96290a781dba2342aefb8de2be93123ea7/target/linux/airoha/patches-6.18/620-net-pcs-airoha-fix-USXGMII-rate-adaptation-on-speed.patch) | 更新 USXGMII 带内协商时的速率适配 |
| 981-01 | [Naoki 743](https://github.com/naoki66/ImmortalWrt-for-Gemtek-brightspeed/blob/de5254b81581ac9baaf3e6a8bd91d7e2ade0a211/target/linux/airoha/patches-6.18/743-net-phy-realtek-restore-optional-RTK-SerDes-patch.patch) | 通过设备树开启 RTL826x SerDes 调校 |
| 981-02 | [Naoki 744](https://github.com/naoki66/ImmortalWrt-for-Gemtek-brightspeed/blob/de5254b81581ac9baaf3e6a8bd91d7e2ade0a211/target/linux/airoha/patches-6.18/744-net-phy-realtek-reapply-RTK-SerDes-after-aneg.patch) | 铜缆协商后观察 carrier 并重试。为 6.18.71 更新了两处上下文 |
| xr1710g-dts.diff | [OpenWrt XR1710G](https://github.com/openwrt/openwrt/blob/218fac3ebf7d68c9277de724252215edafa3085f/target/linux/airoha/dts/an7581-gemtek_xr1710g-ubi.dts) | 只在此机型 PHY 5、8 开启属性 |

补丁不改分区、引导、EEPROM 或无线功率。620 未覆盖未知速率，744 在持续无 carrier 时可能多次重试。两家的 621 在链路建立时采取不同复位策略，暂不采用。未合并旧 NPU 补丁集及额外 PPE 规则。对 100 Mbps 入户宽带，链路稳定和代理规则正确更重要。

每次升级应先复核主线是否已吸收补丁。变更后重新生成 SHA256SUMS 并检查 tuned 和 baseline 两组。提交时保持补丁的原始空白字符。若上游变更破坏适用性，停止出包并查看日志，勿跳过补丁失败。
