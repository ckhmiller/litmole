## LitMole v1.1.0

**cite-it 更名为 LitMole。** 在原项目安装后使用 `$litmole`。已有调研存档、机构入口和凭据可直接沿用。旧版独立安装保持原样，使用共享链接的项目需按新路径重新链接。

**cite-it is now LitMole.** Install in the same project and use `$litmole`. Existing research runs, library settings and credentials carry over. Older independent copies stay intact. Recreate shared links after updating the source checkout.

**给 Codex 的轻量级文献调研 Skill。** 核心指令约 3 KB，完整技能只有 7 个文件，基础使用零第三方依赖。可以用它核对一条公式，也可以沿引用追溯实验数据和研究先例。深度调研可按编号续接。

**A lightweight literature research skill for Codex.** About 3 KB of core instructions, seven files, and no required third-party packages. Trace equations, compare experiments and resume longer reviews from local evidence records.

### 一句话安装 · Install with one prompt

在科研项目中打开 Codex，发送下面任意一句。Open your research project in Codex and send either prompt.

```text
请按 https://github.com/ckhmiller/litmole/blob/v1.1.0/INSTALL.md 在当前项目安装 LitMole，自动配置并联网检查四个 API，保留已有设置，只告诉我检查结果和需要我本人完成的步骤。
```

```text
Follow https://github.com/ckhmiller/litmole/blob/v1.1.0/INSTALL.md to install LitMole in this project, configure and test all four APIs online, preserve my settings and report the results and any steps that require me.
```

### 下载 · Downloads

| File | 用途 · Usage |
| --- | --- |
| `litmole-1.1.0.pyz` | 推荐，Python 3.11+ 单文件安装器 · Standalone installer |
| `litmole.zip` | 仅技能文件 · Extract into the project's `.agents/skills/` |
| `litmole-1.1.0-source.zip` | 源码、文档和测试 · Source, docs and tests |
| `SHA256SUMS` | 上述三个文件的 SHA-256 校验值 · Checksums for these three downloads |

自动识别 OpenAlex、Crossref、NCBI 和 openFDA 的已有凭据。缺少密钥时尝试公开查询。申请密钥、激活邮箱和机构登录可能需要本人操作。请勿在聊天中发送密钥。

Existing API credentials are detected automatically. Public queries are attempted when keys are missing. Some services need personal registration, email activation or institutional login. Keep secrets out of chat.

[中文](https://github.com/ckhmiller/litmole/blob/v1.1.0/README.md) · [English](https://github.com/ckhmiller/litmole/blob/v1.1.0/README.en.md) · [Setup](https://github.com/ckhmiller/litmole/blob/v1.1.0/INSTALL.md) · [MIT](https://github.com/ckhmiller/litmole/blob/v1.1.0/LICENSE)
