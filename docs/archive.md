# 固件候选归档

Actions 附件默认保留 14 天。每次以 API 的 `expires_at` 为准，选择首次成功、关键硬件修复、准备实测或实测通过的版本归档。保留原始 ZIP。重新编译、解压后重新打包、下载相同文件名的另一版都可能改变摘要。

## 2027-01-01 归档

[GitHub Release 草稿](https://github.com/To1and/Toland-OpenWrt-XR1710g/releases/tag/untagged-cf6a84324464e4034b06)仅限有权限的维护者查看。ID 为 `506023770`，`draft=true`，`prerelease=true`，未发布、未创建 Git 标签。草稿使用 GitHub 分配的 `untagged-cf6a84324464e4034b06`。旧说明中的 `archive-xr1710g-20270101` 仅是拟用名称。归档锚点已从旧 `5df8993` 移到同树的 `9d8ccbb`。复现时按下表取实际运行对应的项目树。

| 配置 | Run / Artifact | Actions 到期（北京时间） | 项目树 | Release Asset |
|---|---|---|---|---|
| tuned | [52655309758](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/52655309758) / 18205675979 | 2027-01-13 10:37:39 | [9e50646](https://github.com/To1and/Toland-OpenWrt-XR1710g/tree/9e506464165de6fb5d5e71c2bbbecba9b4cbf6f6) | 981293117 |
| performance | [53022134108](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53022134108) / 18356083239 | 2027-01-15 04:08:20 | adb43bb 对应 [0ef3bec](https://github.com/To1and/Toland-OpenWrt-XR1710g/tree/0ef3bec58c9c909e3870e4fce16ca2eaa6da13cc) | 981291952 |
| performance | [53071230455](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53071230455) / 18378095000 | 2027-01-15 11:02:24 | 5df8993 对应 [9d8ccbb](https://github.com/To1and/Toland-OpenWrt-XR1710g/tree/9d8ccbb57a7468743550d83366a2ec55b32993ea) | 982767748 |
| performance | [53072115184](https://github.com/To1and/Toland-OpenWrt-XR1710g/actions/runs/53072115184) / 18383150259 | 2027-01-15 13:01:22 | [9d8ccbb](https://github.com/To1and/Toland-OpenWrt-XR1710g/tree/9d8ccbb57a7468743550d83366a2ec55b32993ea) | 982767768 |

[首批 ZIP 清单](checksums/2027-01-01.sha256)的 Asset ID 为 `981291733`，[两次 dc90bac4ce45 构建的 ZIP 清单](checksums/2027-01-01-performance-dc90bac4ce45.sha256)为 `982771244`。四份 ZIP 和两份清单均从草稿重新下载，与原件逐字节一致。包内共 27 项摘要均匹配。ITB 的不同来源分别见 [tuned](validation.md) 与 [performance](performance-build.md)。**所有 ITB 同名，务必分目录解压。** 后两次运行的 Actions 附件名和大小也相同，归档名额外带上了 Artifact ID。

有草稿读取权限的维护者可在新的空目录运行以下命令。使用 `gh api` 的原始二进制响应。不要复制带签名的重定向地址。

```sh
set -eu
repo=To1and/Toland-OpenWrt-XR1710g
gh api "repos/$repo/releases/506023770" --jq '{draft,prerelease,target_commitish,assets:[.assets[]|{id,name,digest}]}'
for id in 981291733 981293117 981291952 982771244 982767748 982767768; do
    case "$id" in
        981291733) name=2027-01-01.sha256 ;;
        981293117) name=XR1710G-tuned-218fac3ebf7d.zip ;;
        981291952) name=XR1710G-performance-50ca576f4edb.zip ;;
        982771244) name=2027-01-01-performance-dc90bac4ce45.sha256 ;;
        982767748) name=XR1710G-performance-dc90bac4ce45-18378095000.zip ;;
        982767768) name=XR1710G-performance-dc90bac4ce45-18383150259.zip ;;
    esac
    (set -C; gh api -H 'Accept: application/octet-stream' "repos/$repo/releases/assets/$id" > "$name")
done
echo '275f1b31d6dca7e724e882c730bb26d2daae61b8b3a80b5ffb515980c2da157e  2027-01-01.sha256' | shasum -a 256 -c -
echo '9d69177a903d1821b6c5fbefc68f4189c11bc91eb647f3cdf3bc82210ab2d947  2027-01-01-performance-dc90bac4ce45.sha256' | shasum -a 256 -c -
shasum -a 256 -c 2027-01-01.sha256
shasum -a 256 -c 2027-01-01-performance-dc90bac4ce45.sha256
```

## 后续归档流程

1. 在仓库根目录运行 `gh api repos/To1and/Toland-OpenWrt-XR1710g/actions/artifacts --jq '.artifacts[]|[.workflow_run.id,.id,.name,.expired,.expires_at,.digest]'`。核对目标 Run 和 Artifact ID，排除诊断附件、未完成和失败的运行。
2. 使用 Python 3 和已认证的 GitHub CLI，运行 `python3 tools/xr-archive.py <Artifact-ID>`。已有原件可加 `--zip <本地原始ZIP路径>`，仍需访问尚未过期的 Actions 元数据。工具检查仓库、工作流、运行结果、附件摘要、包内文件集合与校验清单、设备、上游前缀、包数、必要包和 feeds 锁定格式。它不会解压执行镜像、写 Git、上传或发布。输出目录为 `dist/archive/<Run-ID>-<Artifact-ID>/`，拒绝覆盖。离线测试用 `python3 -B -m unittest discover -s tools/tests`。
3. 独立核对 `source.json` 与原件中的 `build.json`、`metadata.json`、manifest、`feeds.buildinfo`。核实全部 feeds 提交与当次项目树的 `config/feeds.conf` 一致。保留项目 SHA、OpenWrt 完整 SHA、运行链接、内核、配置种子、硬件补丁、工具链和验证结果。工作流导出的是配置来源和清单，未保存最终展开的完整 .config。需要时另存审阅脱敏后的 diffconfig。源码标识足以定位构建输入，无法保证重建的镜像逐字节一致。
4. 经复核后在指定的未发布草稿内归档。用 Release 数字 ID 读取 `draft`、`target_commitish` 及已有资产，确认目标版本正确，上传前再核对草稿状态。仅追加经核验的原始 ZIP、来源和校验文件，多版本使用唯一文件名。不要覆盖同名资产或上传诊断日志。归档清单同步写入 `docs/checksums/`，按实际保存的 ZIP 文件名生成。
5. 对照 Release API 的 `state=uploaded`、大小、`digest`，按资产 ID 回下载并与原件执行 `cmp`。更新交接文档。归档和发布分开审批。公开再分发前还需核对 GPL 对应源码、各包和第三方固件许可及再分发条件。只有校验值和 Git 链接不足以完成许可审查。

工作流的去重条件只在定时运行时生效，push 和手动运行仍可能产生相同输入的不同镜像。保留各次独立摘要，勿用相同的层摘要替代原始附件校验。
