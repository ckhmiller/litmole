<div align="center">

# LitMole

**A lightweight literature research skill for Codex.**

**~3 KB of core instructions · 7 files · Zero required third-party packages**

[简体中文](README.md) · [English](README.en.md) · [Download v1.2.0](https://github.com/ckhmiller/litmole/releases/tag/v1.2.0) · [Setup guide](INSTALL.md)

[![Codex Skill](https://img.shields.io/badge/Codex-Skill-202124)](https://developers.openai.com/codex/skills/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3572A5)](INSTALL.md)
[![MIT](https://img.shields.io/badge/License-MIT-187554)](LICENSE)
[![Tests](https://github.com/ckhmiller/litmole/actions/workflows/ci.yml/badge.svg)](https://github.com/ckhmiller/litmole/actions/workflows/ci.yml)

</div>

**LitMole** traces a scientific claim to the equation, experiment or figure behind it. Its name pairs *literature* with a mole, a small animal that digs deep. It uses the search and reading tools already available in Codex to investigate niche questions, compare experiments and check prior work.

## Why use LitMole?

- **Lightweight setup.** The entire skill is about 50 KB and needs no background service or local database. For a quick unit check, Codex starts with the [core instructions](.agents/skills/litmole/SKILL.md) and your paper. It loads the full workflow for deeper research.
- **Automated full-text retrieval.** Codex checks local and open copies first, then tries [institutional access and fallback libraries](#sources-and-access) according to your settings. It downloads accessible PDFs as needed and reopens them to verify the title, DOI and text. You handle sign-in and verification.
- **Deeper searches for niche topics.** Codex tries older names and terms from related fields to find papers a keyword search might miss. It follows references back to original studies and checks later papers for corrections and counterexamples.
- **Evidence you can verify.** Key claims come with page, equation, figure or table numbers. Codex records experimental conditions and distinguishes direct measurements from inverse estimates, fitted values and simulations. It flags papers where only the abstract was available.
- **Reviews you can resume.** Search history, evidence and open leads [stay in your project](#keep-your-research-in-your-project). Use the run ID to pick up where you left off, even in a new conversation.

## Install with one prompt

Open **your research project** in Codex and send this prompt.

```text
Follow https://github.com/ckhmiller/litmole/blob/v1.2.0/INSTALL.md to install LitMole in this project, configure and test all four APIs online, preserve my settings and report the results and any steps that require me.
```

Requires Python 3.11+. The basic installation uses only the standard library. It picks up existing environment variables and available system credentials, then tries public queries where keys are missing. Some features need a key, email activation or an institutional login. **Keep keys out of chat.**

**Already using LitMole?** The installer preserves existing copies. Follow the [upgrade and rollback guide](INSTALL.md#upgrade) for independent installations or shared links. If you only have cite-it, use the prompt above and resume your existing reviews with `$litmole`.

<details>
<summary>Single-file and offline installation</summary>

Download [litmole-1.2.0.pyz](https://github.com/ckhmiller/litmole/releases/download/v1.2.0/litmole-1.2.0.pyz) and [SHA256SUMS](https://github.com/ckhmiller/litmole/releases/download/v1.2.0/SHA256SUMS). Follow the [setup guide](INSTALL.md) to check the digest. Run this from your project root with the installer in the same directory.

```sh
python -E -B litmole-1.2.0.pyz --project . --online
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

LitMole defaults to a deep investigation for difficult research problems, questions about whether a finding holds generally, novelty checks and research gaps. If a quick check reveals missing or conflicting evidence that could affect the answer, Codex investigates further within your stated scope.

Codex searches by topic, mechanism and measurement method, cross-checks records across databases and examines the original papers for evidence and counterexamples. It traces citations for two rounds by default, checking both references and citing papers in each round. A branch can end early if both directions yield only repeated citations. If the second round uncovers an original experiment that could overturn the conclusion, Codex keeps following that lead.

If the citation trail ends with a key question unresolved, Codex tries another search strategy or method. It distinguishes abstract-only evidence, access failures, partial coverage and zero results, and explains why it stopped and what evidence is still missing.

## Sources and access

| Service | Purpose | Environment variable |
| --- | --- | --- |
| [OpenAlex](https://help.openalex.org/api/authentication/) | Discover papers and trace citations. Cursor paging requires a key | `OPENALEX_API_KEY` |
| [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/) | Verify DOIs, metadata and updates. Keys are for Metadata Plus | `CROSSREF_API_KEY` |
| [NCBI](https://www.ncbi.nlm.nih.gov/sites/books/NBK25499/) | Search PubMed for biomedical literature | `NCBI_API_KEY` |
| [openFDA](https://open.fda.gov/apis/authentication/) | Check regulatory records such as device recalls | `OPENFDA_API_KEY` |

You can explicitly authorize a request for an OpenAlex key using your email address. The helper saves the key in your system vault. Activate it via the email from OpenAlex. See the [setup guide](INSTALL.md) for local key entry, other services and institutional access.

Codex checks local copies, open versions and institutional access first. You can [configure multiple fallback sites](INSTALL.md#fallbacks), including self-hosted libraries. Codex checks them in order until it verifies the requested version. Your list replaces the default source. You can also disable fallbacks. A source with uncertain redistribution rights gets a separate **【授权状态未确认】** label, meaning authorization is unconfirmed.

## Keep your research in your project

Quick checks usually leave no archive. Deep reviews use `文献调研/<topic>/<run-id>/`. Ask for results in English. Archive filenames and structural labels stay in Chinese so existing runs remain readable.

| File | Contents |
| --- | --- |
| `研究任务.md` | Question, scope and exclusions |
| `调研进度.md` | Searches, reasons for continuing or stopping, open leads and next steps |
| `证据记录.md` | Claims and locations in the original text |
| `文献索引.jsonl` | Records, versions and verification status |
| `原始文献/` | Saved copies and relevant screenshots |

Ask Codex to “Use $litmole to list my reviews and resume the thermal contact resistance study.” Codex checks the latest evidence and picks up open leads. A fresh investigation gets its own ID. You can request a report in `调研报告.md`. Consider adding `文献调研/` to your research project's `.gitignore` before sharing it.

### How to delete or restore a review

Open the original research project in Codex and ask for the run ID.

> Use $litmole to list the reviews in this project. Show the topic, creation time, progress and full run ID for each.

One topic can have several runs. Identify the one you want and replace `20261221-a1b2c3d4` below with its **full run ID**. Select one run at a time.

| Action | Prompt for Codex |
| --- | --- |
| Delete a review | Use $litmole to move run `20261221-a1b2c3d4` to the trash. |
| View the trash | Use $litmole to list the reviews in this project's trash with their full run IDs. |
| Undo deletion | Use $litmole to restore run `20261221-a1b2c3d4` from the trash. |
| Preview permanent deletion | Use $litmole to preview permanent deletion of run `20261221-a1b2c3d4` from the trash. Wait for my confirmation. |

**You can restore a run from LitMole's trash.** LitMole moves the entire run to `文献调研/.回收站/<run-id>/` in your project. This frees no disk space, and the trash never empties automatically. If the original location is occupied, LitMole stops the restore and leaves both locations untouched.

**Permanent deletion cannot be undone.** LitMole can permanently delete only runs in its trash. Check the full path, run ID and file count in the preview before replying “I confirm permanent deletion of run `20261221-a1b2c3d4`.” If the file list changes, preview and confirm again.

These actions cover everything in the run folder, including reports, papers and screenshots. Other runs, originals and exports outside that folder, and chat history stay intact. [Archive commands (in Chinese)](.agents/skills/litmole/references/research-workflow.md#存档操作)

> **You can also delete a run manually.** If the review is still running, stop it first. Open `文献调研/<topic>/` in your file manager and delete only the **folder named after the run ID**. Deleting the parent topic folder removes every run inside it. Manual deletion bypasses LitMole's trash, so recovery depends on your system's trash or backups.

## Contributing

[Skill](.agents/skills/litmole/SKILL.md) · [Research workflow](.agents/skills/litmole/references/research-workflow.md) · [Full-text access](.agents/skills/litmole/references/fulltext-access.md) · [Release notes](RELEASE.md) · [Issues](https://github.com/ckhmiller/litmole/issues)

```sh
python -B -m unittest discover -s tests
python -B build_release.py
python -B build_release.py --check
```

Reproducible issues and improvements are welcome. Please use synthetic examples and remove personal data, credentials and restricted full texts.

The [MIT license](LICENSE) covers this project's code and documentation. Papers and third-party data retain their own terms.
