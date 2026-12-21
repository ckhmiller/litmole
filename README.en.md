<div align="center">

# LitMole

**A lightweight literature research skill for Codex.**

**~3 KB of core instructions · 7 files · Zero required third-party packages**

[简体中文](README.md) · [English](README.en.md) · [Download v1.1.0](https://github.com/ckhmiller/litmole/releases/tag/v1.1.0) · [Setup guide](INSTALL.md)

[![Codex Skill](https://img.shields.io/badge/Codex-Skill-202124)](https://developers.openai.com/codex/skills/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3572A5)](INSTALL.md)
[![MIT](https://img.shields.io/badge/License-MIT-187554)](LICENSE)
[![Tests](https://github.com/ckhmiller/litmole/actions/workflows/ci.yml/badge.svg)](https://github.com/ckhmiller/litmole/actions/workflows/ci.yml)

</div>

**LitMole** traces a scientific claim to the equation, experiment or figure behind it. Its name pairs *literature* with a mole, a small animal that digs deep. It uses the search and reading tools already available in Codex to investigate niche questions, compare experiments and check prior work.

The entire skill is about **42 KB**. To check a formula in a paper you supply, Codex can follow the [core instructions](.agents/skills/litmole/SKILL.md) without creating an archive. For a deeper review, it loads the relevant workflow, runs queries and saves evidence as needed. No background service or local database is required.

## Install with one prompt

Open **your research project** in Codex and send this prompt.

```text
Follow https://github.com/ckhmiller/litmole/blob/v1.1.0/INSTALL.md to install LitMole in this project, configure and test all four APIs online, preserve my settings and report the results and any steps that require me.
```

Requires Python 3.11+. The basic installation uses only the standard library. It picks up existing environment variables and available system credentials, then tries public queries where keys are missing. Some features need a key, email activation or an institutional login. **Keep keys out of chat.**

**Upgrading from cite-it?** Run the same prompt in your existing project and use `$litmole` to resume your review. Your archives and credentials carry over. [Upgrade and shared links](INSTALL.md#upgrade)

<details>
<summary>Single-file and offline installation</summary>

Download [litmole-1.1.0.pyz](https://github.com/ckhmiller/litmole/releases/download/v1.1.0/litmole-1.1.0.pyz) and [SHA256SUMS](https://github.com/ckhmiller/litmole/releases/download/v1.1.0/SHA256SUMS). Follow the [setup guide](INSTALL.md) to check the digest. Run this from your project root with the installer in the same directory.

```sh
python -E -B litmole-1.1.0.pyz --project . --online
```

Omit `--online` for offline installation. The installed copy lives in `.agents/skills/litmole/` and works after you move the installer. A repeat run verifies the files and stops if it finds a different version. If the skill does not appear, restart Codex.

</details>

## Try a research question

> Use $litmole to investigate whether increasing the contact pressure between two metals always reduces thermal contact resistance. Include only direct measurements. Give the materials, pressure ranges and original figure or table numbers. List counterexamples, inverse estimates and abstract-only papers separately.

A paper might measure temperature directly and infer resistance from a model. To answer this question, Codex needs to check the methods and equations before it decides which results qualify.

| Task | What you can inspect |
| --- | --- |
| Trace a formula | Earliest verified version, page and equation number, units, assumptions and corrections |
| Compare experiments | Conditions, figures and tables, with direct measurements separated from fitted, simulated or graph-derived values |
| Check prior work | Closest precedents, first public versions, feature overlap, counterexamples and gaps in coverage |
| Resume a review | Searches already run, citation trails followed, evidence to check and the next step for each run |

For deep investigations, LitMole guides Codex to search across terminology, mechanisms and measurement methods, cross-check records and follow both references and citing papers for two rounds. It can stop early when no new high-relevance work turns up. Abstract-only evidence, failed access and zero results are recorded separately.

## Sources and access

| Service | Purpose | Environment variable |
| --- | --- | --- |
| [OpenAlex](https://help.openalex.org/api/authentication/) | Discover papers and trace citations. Cursor paging requires a key | `OPENALEX_API_KEY` |
| [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/) | Verify DOIs, metadata and updates. Keys are for Metadata Plus | `CROSSREF_API_KEY` |
| [NCBI](https://www.ncbi.nlm.nih.gov/sites/books/NBK25499/) | Search PubMed for biomedical literature | `NCBI_API_KEY` |
| [openFDA](https://open.fda.gov/apis/authentication/) | Check regulatory records such as device recalls | `OPENFDA_API_KEY` |

You can explicitly authorize a request for an OpenAlex key using your email address. The helper saves the key in your system vault. Activate it via the email from OpenAlex. See the [setup guide](INSTALL.md) for local key entry, other services and institutional access.

Codex looks for local and open copies before trying a configured library portal. Availability depends on access rights. A source with uncertain redistribution rights gets a separate **【授权状态未确认】** label, meaning authorization is unconfirmed.

## Keep your research in your project

Quick checks usually leave no archive. Deep reviews use `文献调研/<topic>/<run-id>/`. Ask for results in English. Archive filenames and structural labels stay in Chinese so existing runs remain readable.

| File | Contents |
| --- | --- |
| `研究任务.md` | Question, scope and exclusions |
| `调研进度.md` | Progress, open questions and next steps |
| `证据记录.md` | Claims and locations in the original text |
| `文献索引.jsonl` | Records, versions and verification status |
| `原始文献/` | Saved copies and relevant screenshots |

Ask Codex to “Use $litmole to list my reviews and resume the thermal contact resistance study.” A fresh investigation gets its own ID. Normal deletion is reversible. You can request a report in `调研报告.md`. Consider adding `文献调研/` to your research project's `.gitignore` before sharing it.

## Contributing

[Skill](.agents/skills/litmole/SKILL.md) · [Research workflow](.agents/skills/litmole/references/research-workflow.md) · [Full-text access](.agents/skills/litmole/references/fulltext-access.md) · [Release notes](RELEASE.md) · [Issues](https://github.com/ckhmiller/litmole/issues)

```sh
python -B -m unittest discover -s tests
python -B build_release.py
python -B build_release.py --check
```

Reproducible issues and improvements are welcome. Please use synthetic examples and remove personal data, credentials and restricted full texts.

The [MIT license](LICENSE) covers this project's code and documentation. Papers and third-party data retain their own terms.
