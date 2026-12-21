## LitMole v1.2.0

**可按顺序查询多个备用文献库。** 本地、开放和机构途径都未取得所需版本时，Codex 才按列表查找，核实全文后停止。自定义列表取代默认来源。`fallback disable` 停用备用检索，`fallback reset` 恢复默认。设置按用户跨项目共享。脚本离线生成链接，拒绝常见凭据参数，配置损坏时暂停备用检索。

**深挖会追踪可能改变结论的线索。** 默认双向追踪引用两轮，双向核查后没有新增高相关线索的分支可提前结束。关键线索仍值得追查时会继续，并记录取舍依据、证据缺口和续接位置。README 补充了删除和恢复调研的示例。

**Choose your full-text sources.** After local, open and institutional options, Codex tries your fallback libraries in order until it verifies the requested version. Your list replaces the default. Use `fallback disable` to stop or `fallback reset` to restore the default. Settings apply across projects for the same user. The helper generates links offline, rejects common credential parameters and suspends fallbacks if the settings are damaged.

**Follow evidence beyond two rounds.** Deep reviews trace references and citing papers for two rounds by default. A branch can end earlier when both directions yield no relevant leads. Codex pursues leads that could change the conclusion and records remaining gaps and where to resume. The README now includes examples for deleting and restoring reviews.

### 升级 · Upgrade

已有 v1.1.0 独立安装时，请先按[升级指南](https://github.com/ckhmiller/litmole/blob/v1.2.0/INSTALL.md#upgrade)备份再重装。安装器会保留不同版本的同名目录。旧版不识别[备用库设置](https://github.com/ckhmiller/litmole/blob/v1.2.0/INSTALL.md#fallbacks)，包括停用设置。

For an independent v1.1.0 installation, follow the [upgrade guide](https://github.com/ckhmiller/litmole/blob/v1.2.0/INSTALL.md#upgrade) to back up the existing copy before reinstalling. The installer leaves differing files intact. Older versions ignore the new [fallback settings](https://github.com/ckhmiller/litmole/blob/v1.2.0/INSTALL.md#fallbacks), including the option to disable them.

### 一句话安装 · Install with one prompt

在科研项目中打开 Codex，发送下面任意一句。Open your research project in Codex and send either prompt.

```text
请按 https://github.com/ckhmiller/litmole/blob/v1.2.0/INSTALL.md 在当前项目安装 LitMole，自动配置并联网检查四个 API，保留已有设置，只告诉我检查结果和需要我本人完成的步骤。
```

```text
Follow https://github.com/ckhmiller/litmole/blob/v1.2.0/INSTALL.md to install LitMole in this project, configure and test all four APIs online, preserve my settings and report the results and any steps that require me.
```

### 下载 · Downloads

| File | 用途 · Usage |
| --- | --- |
| `litmole-1.2.0.pyz` | 推荐，Python 3.11+ 单文件安装器 · Standalone installer |
| `litmole.zip` | 仅技能文件 · Extract into the project's `.agents/skills/` |
| `litmole-1.2.0-source.zip` | 源码、文档和测试 · Source, docs and tests |
| `SHA256SUMS` | 上述三个文件的 SHA-256 校验值 · Checksums for these three downloads |

自动识别 OpenAlex、Crossref、NCBI 和 openFDA 的已有凭据。缺少密钥时尝试公开查询。申请密钥、激活邮箱和机构登录可能需要本人操作。请勿在聊天中发送密钥。

Existing API credentials are detected automatically. Public queries are attempted when keys are missing. Some services need personal registration, email activation or institutional login. Keep secrets out of chat.

[中文](https://github.com/ckhmiller/litmole/blob/v1.2.0/README.md) · [English](https://github.com/ckhmiller/litmole/blob/v1.2.0/README.en.md) · [Setup](https://github.com/ckhmiller/litmole/blob/v1.2.0/INSTALL.md) · [MIT](https://github.com/ckhmiller/litmole/blob/v1.2.0/LICENSE)
