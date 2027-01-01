# XR1710G 维护约定

用中文沟通。先读 [交接记录](docs/project-status.md)、[硬件来源](hardware/README.md) 和本次涉及的源码。先核实当前状态，旧报告只代表对应版本。

## 署名与同步

- 在项目目录先执行以下检查。只看必要配置，禁止输出完整 Git 配置、令牌和临时下载链接。

  ```sh
  git config --show-origin --get user.name
  git config --show-origin --get user.email
  git var GIT_AUTHOR_IDENT
  git var GIT_COMMITTER_IDENT
  git status -sb
  git fetch origin main
  git log --oneline --left-right origin/main...HEAD
  ```

- 继承维护者本机 Git 身份。不得改全局或仓库身份、用命令行或环境变量覆盖署名、添加 AI 作者、联合署名或宣传尾注。身份异常或平台强制署名时先告知维护者。保留真实第三方作者、来源、补丁原有签署行、版权和许可。
- 维护者本人日常改动在提交前及推送前各运行一次 `python3 tools/xr-git-check.py`，辅助核对 GitHub 公开账号及待推提交。遇到私人邮箱无法自动关联、第三方提交或分叉时，逐项人工复核，不能为了过检查改写他人贡献。旧历史与修复后历史的对应关系见交接记录。不要合并旧署名链。
- 提交前检查 `git status`、`git diff` 和 `git diff --cached`，仅按路径暂存相关文件，不动已有工作。用简洁英文提交说明。每个可独立验证的阶段及时提交和推送，日常验证通过的改动可直接进 main，高风险驱动实验使用独立远端分支。
- 提交后执行 `git log -1 --format=fuller`。推送前重新 fetch，检查基线和全部待推提交的作者、提交者及正文。发现自己未推送的署名错误要先修正。禁止强推、改写公开历史、硬重置、清理他人工作或擅删分支。
- 正常推送后用 `git ls-remote` 比对 SHA，并用 GitHub Commit API 核对作者与提交者账号。检查 Actions 是否触发、跟踪关键构建至结束。报告文件、测试、提交、远端、构建、未同步事项和下一步。不要把本地提交写成已推送。

## 构建与证据

- [无线设计与验收](docs/wireless.md)适用于所有现有及新增配置。仅由公共 `files/etc/board.d/90-xr-country` 设置加拿大（CA）三频默认值，不覆盖已有 UCI。升级无线栈须复核启动顺序、有效限制、数据库来源和镜像摘要，禁止绕过监管、改写校准或强开功率及带宽。开发时运行 `python3 tests/wireless.py`，出包前运行完整镜像测试。
- 官方 OpenWrt main + 独立配置和补丁。目标仅限 `airoha/an7581` 的 `gemtek_xr1710g-ubi`。main 在构建时固定上游提交，locked 读 `config/openwrt.ref`。feeds 单独锁定。区分项目 SHA、上游 SHA、运行 ID、附件 ID、ZIP 和 ITB 的摘要。
- baseline 保留上游驱动，tuned 加链路补丁，performance 再加 PPE MTU、端口预设和诊断工具。更新上游先审内核系列、补丁重复与顺序、DTS、升级和校准路径、mt76/NPU，三种配置各用干净树复核。优先用上游修复。保留补丁来源，更新对应 SHA256SUMS。不要整目录覆盖社区驱动或分区定义。
- 在仓库根目录执行 `bash tests/preflight.sh`、`bash tests/network.sh`。Mac 可做脚本、元数据、源码和模拟检查。完整构建使用 Linux，按 [工作流](.github/workflows/firmware.yml) 运行配置、编译、FIT、根文件系统、PPE、QEMU 用户态及损坏拒绝测试。不得放宽检查来通过测试。不要重复触发相同构建。
- 固件留在 Actions 或经校验的未发布归档。禁止把固件、私钥、令牌、订阅、MAC、序列号、校准数据、原始分区、私人网络配置和未脱敏日志提交到仓库。发布须另获确认并核对许可。

## 实机安全

- 先确认资产、物理路由、管理地址和 SSH 主机指纹。默认网关或网页标题不能单独证明机型。只在授权范围内读元数据，不扫描其他设备。不得读取或展示 SSH 私钥，不在聊天中索取密码。
- 未另获明确授权，不刷写、不重启、不改引导环境、分区、网络、防火墙、服务或无线，不运行会断网的调优操作。禁用强制升级。核对 [刷前清单](docs/home-network.md)，脚本匹配不能代替救援演练、备份验证及针对候选镜像的兼容性检查。
- 切换布局时先隔离上联，用 LAN3 管理，核实实时网桥、WAN/WAN6 和防火墙。保留旧配置可能沿用原端口。按 [验收方案](docs/performance.md) 分开测试二层、有线三层、无线与服务共存。离线通过不能证明设备启动、硬件卸载命中或万兆吞吐。
- 重要变更、失败、验证边界与待办写回 `docs/project-status.md` 和对应专题文档。保持技术结论可由新环境复核。
