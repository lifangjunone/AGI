# 独立上游源码与本地适配

根仓库忽略以下独立克隆，避免误提交 gitlink、依赖和庞大的词库资产。
本目录保留确切上游提交和全部已跟踪文件的本地差异；补丁不含 `.git` 或构建输出。
补丁采用零上下文格式，应用时必须添加 `--unidiff-zero`，并使用表中的精确基准提交。

| 本地目录 | 上游仓库 | 基准提交 | 适配补丁 |
| --- | --- | --- | --- |
| `word-atlas/` | https://github.com/designfuchen/word-atlas | `a921543afba6b9600030f85617ef0a11c6f4ac55` | `word-atlas.patch` |
| `typewords/` | https://github.com/zyronon/TypeWords | `2365041420a50c4dc1c598a46b9527fbc5ee84e7` | `typewords.patch` |
| `english-lilinji/` | https://github.com/lilinji/English | `6996d60339f21501efb7796a959165e083b5a7f5` | 无修改；浏览界面位于 `deployments/apps/english-vault/` |

复现时，克隆对应仓库并检出表中提交，再应用补丁。例如在工作区根目录：

```bash
git clone https://github.com/designfuchen/word-atlas word-atlas
git -C word-atlas checkout a921543afba6b9600030f85617ef0a11c6f4ac55
git -C word-atlas apply --unidiff-zero --check ../deployments/upstreams/word-atlas.patch
git -C word-atlas apply --unidiff-zero ../deployments/upstreams/word-atlas.patch
```

已有且包含修改的克隆不要重复应用补丁。安装、构建、词库及音频准备按
`deployments/services/word-atlas.md`、`typewords.md`、`english-vault.md` 执行。
保留上游许可证和作者署名；此目录不向上游仓库提交或推送。
