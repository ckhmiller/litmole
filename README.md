<div align="center">

# LitMole

**给 Codex 的轻量级文献调研 Skill**

A lightweight Codex skill for tracing scientific claims back to the evidence.

**约 3 KB 核心指令 · 7 个文件 · 零必装第三方依赖**

[简体中文](README.md) · [English](README.en.md) · [下载 v1.2.0](https://github.com/ckhmiller/litmole/releases/tag/v1.2.0) · [安装与配置](INSTALL.md)

[![Codex Skill](https://img.shields.io/badge/Codex-Skill-202124)](https://developers.openai.com/codex/skills/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3572A5)](INSTALL.md)
[![MIT](https://img.shields.io/badge/License-MIT-187554)](LICENSE)
[![Tests](https://github.com/ckhmiller/litmole/actions/workflows/ci.yml/badge.svg)](https://github.com/ckhmiller/litmole/actions/workflows/ci.yml)

</div>

**LitMole** 帮你从一句科研判断，追到原文里的那条公式、那组数据。名字里的 Lit 取自 literature（文献），Mole 是擅长挖掘的小鼹鼠。它复用 Codex 已有的搜索和阅读能力，适合冷门课题、实验复核和创新性调查。

## 项目优势

- **轻量，按需加载。** 整个技能约 50 KB，无需常驻服务或本地数据库。核对公式单位时，Codex 先按[核心指令](.agents/skills/litmole/SKILL.md)查看你给的论文，深度调研时再加载完整流程。
- **自动获取全文。** Codex 先查已有副本和开放版本，再按配置尝试[机构入口和备用文献库](#数据源与访问)。它会按需下载可访问的 PDF，重新打开核对题名、DOI 和正文。登录和验证由你完成。
- **深挖冷门课题。** 用旧称和相邻学科的术语补查容易漏掉的论文，沿参考文献追溯原始研究，再查后续论文有没有提出修正或报告反例。
- **关键结论可复核。** 标出原文页码、式号或图表号，列明实验条件，区分直接测量、反演拟合和模拟结果。只有摘要可读时会明确标注。
- **调研中断后可继续。** 深度调研的检索记录、证据和待查线索都[保存在项目里](#研究记录归你保管)。即使换个对话，也能按调研编号接着查。

## 一句话安装

在 Codex 中打开**要做研究的项目**，把下面这句话发给它。

```text
请按 https://github.com/ckhmiller/litmole/blob/v1.2.0/INSTALL.md 在当前项目安装 LitMole，自动配置并联网检查四个 API，保留已有设置，只告诉我检查结果和需要我本人完成的步骤。
```

需要 Python 3.11+。基础安装只用标准库，自动识别环境变量和可用的系统凭据，缺少密钥时尝试公开查询。需要密钥的功能、邮箱激活和机构登录会单独提示。**请勿把密钥发进对话。**

**已安装 LitMole？** 安装器会保留同名旧版。先按[升级与回滚指南](INSTALL.md#upgrade)处理独立安装或共享链接。仅装过 cite-it 的项目可直接使用上面的安装指令，再用 `$litmole` 续接原存档。

<details>
<summary>也可以下载单文件安装器，或完全离线安装</summary>

把 [litmole-1.2.0.pyz](https://github.com/ckhmiller/litmole/releases/download/v1.2.0/litmole-1.2.0.pyz) 和 [SHA256SUMS](https://github.com/ckhmiller/litmole/releases/download/v1.2.0/SHA256SUMS) 下载到本机，按[安装指南](INSTALL.md)核对校验值。以下命令假设安装器位于科研项目根目录。

```sh
python -E -B litmole-1.2.0.pyz --project . --online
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

科研攻关、判断规律是否普遍成立、核查创新性或研究空白时，LitMole 默认深挖。简单核实中一旦发现影响结论的证据缺口或分歧，也会在你指定的范围内深入核查。

深挖时，Codex 会从术语、机制和测量方法等角度检索，跨库核对题录，回到原文检查证据和反例。引用追踪默认进行两轮，每轮都查参考文献和施引文献。如果首轮双向核查后只剩重复转引，这条线可以提前结束。如果第二轮发现可能推翻结论的原始实验，Codex 会继续追查。

引用链查完仍有关键疑问时，Codex 会换方向或方法核查。它会分别记录仅见摘要、访问失败、覆盖不全和零命中，说明停止依据和仍缺的证据。

## 数据源与访问

| 服务 | 用途 | 自动读取的环境变量 |
| --- | --- | --- |
| [OpenAlex](https://help.openalex.org/api/authentication/) | 查论文、追踪引用。游标翻页需要密钥 | `OPENALEX_API_KEY` |
| [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/) | 核对 DOI、出版信息和更新关系。仅 Metadata Plus 用密钥 | `CROSSREF_API_KEY` |
| [NCBI](https://www.ncbi.nlm.nih.gov/sites/books/NBK25499/) | 通过 PubMed 查找生物医学文献 | `NCBI_API_KEY` |
| [openFDA](https://open.fda.gov/apis/authentication/) | 补查器械召回等监管记录 | `OPENFDA_API_KEY` |

如需 OpenAlex 密钥，可明确授权 Agent 用本人邮箱申请并保存到系统凭据库，由本人点击激活邮件。其他服务的申请、密钥录入和机构入口见[配置指南](INSTALL.md)。

全文优先查已有副本和开放版本，再尝试机构入口。仍缺全文时，可让 Codex 按顺序查询[自建库等多个备用站点](INSTALL.md#fallbacks)，找到所需版本即停。自定义列表会取代默认来源，也可停用备用检索。分发授权不明的材料会标注 **【授权状态未确认】**，内容核验另行记录。

## 研究记录归你保管

简单核实默认不建档。深度调研保存在当前项目的 `文献调研/课题名/编号/`，可以直接打开 Markdown 和 JSONL 文件。

```text
研究任务.md       问题、范围和排除条件
调研进度.md       已查方向、继续或停止的依据、待查线索和下一步
证据记录.md       逐条结论与原文定位
文献索引.jsonl    题录、版本和核验状态
原始文献/         本次保存的原件和必要截图
```

下次可以说「用 $litmole 列出调研存档，继续上次的界面热阻研究」。续接时会对照最新证据，接着查未完成的线索。独立重做会生成新编号。可以按需生成 `调研报告.md`。公开科研项目前，建议把 `文献调研/` 加入该项目的 `.gitignore`。

### 如何删除或恢复一次调研

在 Codex 中打开原科研项目，先查编号。

> 用 $litmole 列出当前项目的调研存档，显示课题、创建时间、进度和完整编号。

同一课题可能有多次调研。核对后，把下面的 `20261221-a1b2c3d4` 换成要操作的**完整调研编号**，每次只选一条。

| 想做什么 | 发给 Codex 的话 |
| --- | --- |
| 删除一次调研 | 用 $litmole 把调研 `20261221-a1b2c3d4` 移入回收站。 |
| 查看回收站 | 用 $litmole 列出当前项目回收站里的调研和完整编号。 |
| 撤销删除 | 用 $litmole 从回收站恢复调研 `20261221-a1b2c3d4`。 |
| 预览永久删除 | 用 $litmole 预览永久删除回收站里的调研 `20261221-a1b2c3d4`，等我确认。 |

**用 LitMole 移入回收站后可以恢复。** 整个存档会移到项目内的 `文献调研/.回收站/编号/`，不会自动清空，也不会释放磁盘空间。恢复时若原位置已被占用，LitMole 会停止，保留两边的文件。

**永久删除不可恢复。** LitMole 只允许永久删除回收站里的存档。核对预览中的完整路径、编号和文件数后，再明确回复「确认永久删除调研 `20261221-a1b2c3d4`」。文件清单有变化时，需重新预览并确认。

操作范围包括该编号目录内的报告、文献和截图。其他调研、目录外的原件和导出副本、聊天记录均不受影响。[查看存档命令](.agents/skills/litmole/references/research-workflow.md#存档操作)

> **也可以手动删除。** 如果调研还在进行，先停止它。然后在文件管理器中打开 `文献调研/课题名/`，只删除对应的**编号文件夹**。删除上一级课题文件夹会一并删除其中的所有调研。手动删除会绕过 LitMole 回收站，误删后能否恢复取决于系统回收站或备份。

## 参与开发

[技能指令](.agents/skills/litmole/SKILL.md) · [调研与存档流程](.agents/skills/litmole/references/research-workflow.md) · [全文访问](.agents/skills/litmole/references/fulltext-access.md) · [发布说明](RELEASE.md) · [提交问题](https://github.com/ckhmiller/litmole/issues)

```sh
python -B -m unittest discover -s tests
python -B build_release.py
python -B build_release.py --check
```

欢迎提交可复现的问题和改进建议。示例请使用虚构数据，移除个人信息、访问凭据和受限全文。

[MIT 许可证](LICENSE) 适用于项目代码与文档，引用的论文和第三方数据各自保留原有许可。
