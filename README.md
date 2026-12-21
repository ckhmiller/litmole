<div align="center">

# LitMole

**给 Codex 的轻量级文献调研 Skill**

A lightweight Codex skill for tracing scientific claims back to the evidence.

**约 3 KB 核心指令 · 7 个文件 · 零必装第三方依赖**

[简体中文](README.md) · [English](README.en.md) · [下载 v1.1.0](https://github.com/ckhmiller/litmole/releases/tag/v1.1.0) · [安装与配置](INSTALL.md)

[![Codex Skill](https://img.shields.io/badge/Codex-Skill-202124)](https://developers.openai.com/codex/skills/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3572A5)](INSTALL.md)
[![MIT](https://img.shields.io/badge/License-MIT-187554)](LICENSE)
[![Tests](https://github.com/ckhmiller/litmole/actions/workflows/ci.yml/badge.svg)](https://github.com/ckhmiller/litmole/actions/workflows/ci.yml)

</div>

**LitMole** 帮你从一句科研判断，追到原文里的那条公式、那组数据。名字里的 Lit 取自 literature（文献），Mole 是擅长挖掘的小鼹鼠。它复用 Codex 已有的搜索和阅读能力，适合冷门课题、实验复核和创新性调查。

整个技能约 **42 KB**。查一条公式时，Codex 只需按[核心指令](.agents/skills/litmole/SKILL.md)核对你给的论文，默认不建档。要追踪几十篇引用时，再按需读取调研流程、调用检索脚本、保存证据与进度。无需常驻服务或本地数据库。

## 一句话安装

在 Codex 中打开**要做研究的项目**，把下面这句话发给它。

```text
请按 https://github.com/ckhmiller/litmole/blob/v1.1.0/INSTALL.md 在当前项目安装 LitMole，自动配置并联网检查四个 API，保留已有设置，只告诉我检查结果和需要我本人完成的步骤。
```

需要 Python 3.11+。基础安装只用标准库，自动识别环境变量和可用的系统凭据，缺少密钥时尝试公开查询。需要密钥的功能、邮箱激活和机构登录会单独提示。**请勿把密钥发进对话。**

**从 cite-it 升级**时，在原项目运行同一句安装指令，再用 `$litmole` 继续调研。已有存档和凭据可直接沿用。[旧版与共享链接说明](INSTALL.md#upgrade)

<details>
<summary>也可以下载单文件安装器，或完全离线安装</summary>

把 [litmole-1.1.0.pyz](https://github.com/ckhmiller/litmole/releases/download/v1.1.0/litmole-1.1.0.pyz) 和 [SHA256SUMS](https://github.com/ckhmiller/litmole/releases/download/v1.1.0/SHA256SUMS) 下载到本机，按[安装指南](INSTALL.md)核对校验值。以下命令假设安装器位于科研项目根目录。

```sh
python -E -B litmole-1.1.0.pyz --project . --online
```

去掉 `--online` 即可离线安装。文件位于 `.agents/skills/litmole/`，安装后可以移走安装器。重跑会核验已有文件，发现不同版本会停止并保留原文件。若技能列表未刷新，重启 Codex。

</details>

## 先试一个问题

> 用 $litmole 调研，金属接触面的压力升高时，界面热阻一定会下降吗？只纳入直接测量的实验。列出材料、压力范围和原文图表号，单独列出反例、反演结果和仅见摘要的论文。

这个问题里，**温差是直接测得的，热阻也一定是直接测得的吗？** LitMole 会让 Codex 回到实验方法和计算公式，核对作者究竟测了什么、又推算了什么。

| 研究任务 | 你可以检查的结果 |
| --- | --- |
| 追溯公式 | 最早可核实的版本、原页与式号、符号和单位、适用条件及后续修正 |
| 比较实验 | 材料与工况、数据来源、原文图表，分开记录实测、拟合、模拟和读图估算 |
| 核查创新性 | 最接近的先例、首次公开时间、相同与不同的技术特征、反例和检索盲区 |
| 续接长调研 | 已查范围、引用追踪进度、待核证据和下一步，可按编号继续或另开一次 |

深度调研会从不同术语、机制和测量方法入手，跨库核对题录，沿参考文献和施引文献双向追踪两轮。没有新增高相关论文时可以提前结束。仅见摘要、访问失败和检索无结果分别记录。

## 数据源与访问

| 服务 | 用途 | 自动读取的环境变量 |
| --- | --- | --- |
| [OpenAlex](https://help.openalex.org/api/authentication/) | 查论文、追踪引用。游标翻页需要密钥 | `OPENALEX_API_KEY` |
| [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/) | 核对 DOI、出版信息和更新关系。仅 Metadata Plus 用密钥 | `CROSSREF_API_KEY` |
| [NCBI](https://www.ncbi.nlm.nih.gov/sites/books/NBK25499/) | 通过 PubMed 查找生物医学文献 | `NCBI_API_KEY` |
| [openFDA](https://open.fda.gov/apis/authentication/) | 补查器械召回等监管记录 | `OPENFDA_API_KEY` |

如需 OpenAlex 密钥，可明确授权 Agent 用本人邮箱申请并保存到系统凭据库，由本人点击激活邮件。其他服务的申请、密钥录入和机构入口见[配置指南](INSTALL.md)。

全文优先查已有副本和开放版本，再尝试用户配置的机构入口。访问权限由来源决定。分发授权不明的材料会标注 **【授权状态未确认】**，内容核验另行记录。

## 研究记录归你保管

简单核实默认不建档。深度调研保存在当前项目的 `文献调研/课题名/编号/`，可以直接打开 Markdown 和 JSONL 文件。

```text
研究任务.md       问题、范围和排除条件
调研进度.md       已查内容、遗留问题和下一步
证据记录.md       逐条结论与原文定位
文献索引.jsonl    题录、版本和核验状态
原始文献/         本次保存的原件和必要截图
```

下次可以说「用 $litmole 列出调研存档，继续上次的界面热阻研究」。独立重做会生成新编号，普通删除可恢复。可以按需生成 `调研报告.md`。公开科研项目前，建议把 `文献调研/` 加入该项目的 `.gitignore`。

## 参与开发

[技能指令](.agents/skills/litmole/SKILL.md) · [调研与存档流程](.agents/skills/litmole/references/research-workflow.md) · [全文访问](.agents/skills/litmole/references/fulltext-access.md) · [发布说明](RELEASE.md) · [提交问题](https://github.com/ckhmiller/litmole/issues)

```sh
python -B -m unittest discover -s tests
python -B build_release.py
python -B build_release.py --check
```

欢迎提交可复现的问题和改进建议。示例请使用虚构数据，移除个人信息、访问凭据和受限全文。

[MIT 许可证](LICENSE) 适用于项目代码与文档，引用的论文和第三方数据各自保留原有许可。
