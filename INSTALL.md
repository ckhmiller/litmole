# Install LitMole · 安装指南

[中文首页](README.md) · [English overview](README.en.md) · [v1.2.0](https://github.com/ckhmiller/litmole/releases/tag/v1.2.0)

## Agent 安装步骤 · Agent instructions

**安装到用户正在研究的项目。** 默认只写入该项目的 `.agents/skills/litmole/`。使用 Python 3.11+，不需要注册账号、安装服务或修改全局 Codex 配置。用户要求联网时加 `--online`，离线时使用已有文件并省略该选项。

1. **Find the target.** Record the absolute path of the user's current research project before downloading anything. Use an available Python 3.11+ interpreter (`python`, `python3` or `py -3`). Keep the download in a separate temporary directory. Preserve other skills, settings and research files.
2. **Choose one source.** If the user supplied a trusted checkout or extracted source release, use its `install.py` below. Otherwise download [litmole-1.2.0.pyz](https://github.com/ckhmiller/litmole/releases/download/v1.2.0/litmole-1.2.0.pyz) and [SHA256SUMS](https://github.com/ckhmiller/litmole/releases/download/v1.2.0/SHA256SUMS) from the same release. Check the installer digest before running it. Stop on a mismatch. If GitHub release assets are unavailable, use the tagged [source tree](https://github.com/ckhmiller/litmole/tree/v1.2.0) and its `install.py`.
3. **Install and verify.** For an existing copy or link, see [upgrades](#upgrade) first. Run one command below from the download or source directory, replacing `PROJECT` with the recorded path. Include `--online` only when online checks were requested. Installation verifies every required file. A second run with `--check` only verifies the files and reports configuration.
4. **Read the JSON.** Report the installation location, each provider's key source and query status, institution status and fallback mode and count. A successful exit does not imply every service is reachable. Preserve existing credentials and library settings. Use the options below only for requested changes.
5. **Finish in the user's language.** Give the user a short summary, any necessary personal steps and one example using `$litmole`. If Codex has not detected the skill, restart it. Do not start a research run during setup.

### 核对安装器 · Verify the download

在下载目录执行以下命令。校验值应与 `SHA256SUMS` 中同名文件的记录一致。This checks file integrity. Use a release source you trust.

```sh
python -I -c "import hashlib,pathlib,sys; p=pathlib.Path('litmole-1.2.0.pyz'); line=hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name; sys.exit(0 if line in pathlib.Path('SHA256SUMS').read_text('ascii').splitlines() else 'Checksum mismatch')"
```

### 二选一 · Run one command

```sh
# Single-file installer
python -E -B litmole-1.2.0.pyz --project "PROJECT" --online

# Source checkout
python -E -B install.py --project "PROJECT" --online
```

`PROJECT` 是已有项目目录。默认目标为当前工作目录。若在科研项目中执行，用安装器绝对路径和 `--project .`。目标文件有差异、重定向或缺失时，已有安装会原样保留。退出码 `1` 表示安装或核验失败，`2` 表示文件已就绪但诊断失败。

The destination must exist as a project. Existing installations are preserved on conflicts. Exit code `1` means an installation or verification failure. Code `2` means files verified but diagnostics failed. If installation was interrupted, inspect the reported destination before retrying.

## API 与凭据 · API configuration

以下命令在科研项目根目录执行。Run from the research project root.

```sh
python -E -B -P .agents/skills/litmole/scripts/lit.py doctor
python -E -B -P .agents/skills/litmole/scripts/lit.py doctor --online
```

- 安装器和检索脚本优先读取下表的环境变量，再查系统凭据库，无密钥时尝试匿名查询。环境变量需要对运行 Codex 的进程可见。无需创建 `.env`。
- The installer and queries read environment variables first, then the system vault, then try anonymous access. `doctor` reports sources without values. `--online` makes one fixed request per service. It sends no project content, institution or research query. Normal research queries send your search terms to the selected provider.
- `reachable` 表示该次查询成功，不证明密钥有效或配额充足。`not checked` 表示未联网。`keyring not installed` 表示未安装可选凭据库组件。`vault unavailable` 表示凭据库不可用。HTTP 错误、网络错误与零命中分开报告。
- A successful probe confirms that query worked. It does not validate key ownership, remaining quota or access to full text. Report failures per provider. Never request keys, login codes, passwords or cookies in chat. Keep them out of commands, files and logs.

| Service | Environment variable | Access |
| --- | --- | --- |
| [OpenAlex](https://help.openalex.org/api/authentication/) | `OPENALEX_API_KEY` | 基础检索可匿名，游标翻页需密钥 · Key needed for cursor paging |
| [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/) | `CROSSREF_API_KEY` | 公共检索免密钥 · Keys for Metadata Plus only |
| [NCBI](https://account.ncbi.nlm.nih.gov/settings/) | `NCBI_API_KEY` | 可选，按用户账户申请 · Optional for PubMed |
| [openFDA](https://open.fda.gov/apis/authentication/) | `OPENFDA_API_KEY` | 建议申请免费密钥 · A free key is recommended |

### 可选的本机保存 · Optional secure storage

仅在用户要求保存新密钥或申请 OpenAlex 密钥时，才需要安装 `keyring` 并解锁系统凭据库。使用运行技能的同一 Python 环境。将下面第二条命令交给用户在本机交互终端执行，按回车跳过不需要的服务。也可以在 `setup` 后加单个服务名，例如 `ncbi`。

Only install the optional dependency if the user wants vault storage or an OpenAlex key request. Use the same interpreter that will run the skill. The user enters keys directly at a hidden prompt in a local terminal. Enter skips a service. Supported native stores are Windows Credential Manager, macOS Keychain and Linux Secret Service. If the vault is unavailable, keep using environment variables or anonymous access.

```sh
python -m pip install keyring
python -E -B -P .agents/skills/litmole/scripts/lit.py setup
```

### 授权申请 OpenAlex · Opt-in OpenAlex request

用户明确授权将本人邮箱提交给 OpenAlex 时，才可申请。脚本读取 `OPENALEX_EMAIL` 或提示用户在本机终端输入，先验证系统凭据库可写，再向 OpenAlex 申请一次并保存返回的密钥。请用户点击邮件中的激活链接，然后重跑 `doctor --online`。已有密钥不会被替换。

Only run this command with explicit permission to send the user's own email address to OpenAlex. A general setup request does not authorize registration. Use `OPENALEX_EMAIL` or let the user enter the address locally. Never guess an address. The user activates the key by email. Do not automatically retry a failed request.

```sh
python -E -B -P .agents/skills/litmole/scripts/lit.py request-openalex
```

## 机构访问 · Libraries

- **机构访问**只在用户明确要求时设置。用 `lit.py institution "校名" --portal "图书馆公开 HTTPS 入口"`，可附 `--openurl`。更换会替换当前用户的整份机构配置。登录、验证码和多因素验证由本人完成。
- **Libraries** are optional. Set or replace the entire per-user institution profile only on explicit request, using public HTTPS routes. The user handles sign-in and MFA. See [full-text access](.agents/skills/litmole/references/fulltext-access.md).

<a id="fallbacks"></a>

## 备用文献库 · Full-text fallbacks

可直接告诉 Codex「用 $litmole 把备用文献库依次设为 `https://papers.example/search?q={doi}` 和 `https://library.example/`」。换成你信任且有权访问的 HTTPS 地址。也可在项目根目录执行以下命令。

Replace the example URLs with trusted HTTPS sites you have permission to use. The commands below save the order, list the settings and preview links offline.

```sh
python -E -B -P .agents/skills/litmole/scripts/lit.py fallback set "https://papers.example/search?q={doi}" "https://library.example/"
python -E -B -P .agents/skills/litmole/scripts/lit.py fallback list
python -E -B -P .agents/skills/litmole/scripts/lit.py access 10.1234/example
```

| 入口示例 · Example | 用途 · Behavior |
| --- | --- |
| `https://papers.example/search?q={doi}` | 编码整个 DOI，示例为 `10.1234%2Fexample` · Encodes the entire DOI |
| `https://archive.example/paper/{doi_path}` | 保留斜杠，示例为 `10.1234/example` · Preserves slashes |
| `https://library.example/` | 无占位符时由 Codex 打开首页搜索 DOI · Opens the site for a DOI search |

已有副本、开放版本和机构途径均不可得时，Codex 按顺序逐站查找，核实所需全文后停止。自定义列表会取代默认来源（Sci-Hub），查完后不额外尝试默认站点。只用稳定地址，不填账号、密钥、临时登录链接或 `#` 片段。登录和验证由本人完成。脚本只生成链接，`doctor --online` 也不探测备用站。

After local, open and institutional options are exhausted, Codex tries only the configured sites in order until it verifies the requested version. A custom list replaces the default source (Sci-Hub). Keep credentials, signed links and URL fragments out of the settings. Handle sign-in yourself. Even `doctor --online` skips these sites.

| `lit.py` 后的参数 · Arguments | 操作 · Effect |
| --- | --- |
| `fallback set "URL1" "URL2"` | 替换或调整顺序 · Replace or reorder |
| `fallback add "URL"` | 追加一个或多个站点 · Append one or more sites |
| `fallback remove 2` | 删除第 2 项，删完即停用 · Remove by position starting at 1. Removing the last entry disables fallback |
| `fallback disable` | 清空并停用所有备用站 · Clear the list and disable fallbacks |
| `fallback reset` | 清空并恢复默认来源 · Clear the list and restore the default source |

配置按用户跨项目共享，保存在机构配置旁的 `fallbacks.json`。更换机构互不影响。配置无效时暂停备用检索，可用 `fallback set` 重新设置。**仍使用 v1.1.0 或更早版本的项目不会读取这份配置，停用设置对这些项目无效。**

The per-user list lives alongside `institution.json` in `%APPDATA%/literature-research/` or `~/.config/literature-research/` when `APPDATA` is unset. Changing institutions preserves the list. Invalid settings suspend fallback lookups until repaired. **Projects still running v1.1.0 or earlier ignore this file, even when you disable fallbacks.**

<a id="upgrade"></a>

## 升级与回滚 · Upgrading and rolling back

**cite-it 自 v1.1.0 起更名为 LitMole。** 项目里只有 `cite-it/` 或 `literature-research/` 时，可直接安装新版并用 `$litmole` 调用。旧目录、存档、机构配置和凭据均可保留。已有 `.agents/skills/litmole/` 时，先区分独立目录和共享链接。

**cite-it became LitMole in v1.1.0.** If you only have `cite-it/` or `literature-research/`, install in the same project and use `$litmole`. Your old directory, archives, institution profile and credentials stay in place. If `.agents/skills/litmole/` already exists, check whether it is an independent directory or a shared link.

### 独立安装 · Independent copies

1. 先用新版安装命令加 `--check` 核验。文件一致时无需升级。若确认为旧版且要升级，暂停使用该技能，检查本地改动，把整个 `litmole/` 目录移到 Codex 扫描技能的所有目录之外，单独备份。
2. 用上方已核验的安装器安装，再加 `--check` 复核。保留备份，按需比对并合并本地改动。合并后再次核验会报告文件差异。

**回滚与诊断。** 退出码 `1` 时先查明冲突或缺失。若需回滚，另行保存本次安装的新目录，确认原位置空出后再移回备份。若退出码为 `2` 且提示文件已核验，保留安装，单独运行 `lit.py doctor` 排查诊断问题。

1. Run the new installer with `--check` first. Matching files need no upgrade. To replace an older copy, pause use of the skill, review local edits and move the entire `litmole/` directory to a separate backup location outside all skill discovery directories.
2. Install from the verified release above and repeat with `--check`. Keep the backup and merge local edits as needed. Later checks will report those edits as differences.

**Rollback and diagnostics.** On exit `1`, inspect the conflict or missing files. To roll back, set the newly installed copy aside and restore the backup once the original path is vacant. On exit `2` with a files-verified message, keep the installation and run `lit.py doctor` separately.

### 共享链接 · Shared links

符号链接和 Windows 目录联接共用源码。先保存本地改动并记下原版本，在原路径更新源码，所有关联项目都会受影响。首次建链或从 cite-it 更名迁移时，在长期保留的源码根目录依次运行下面两条命令。已有同名链接只需用第二条逐项目核验。回滚时在同一路径恢复原源码版本与本地改动，重新核验。

Symlinks and Windows junctions share one checkout. Save local edits and record its revision before updating it in place. This affects every linked project. From the persistent checkout root, run both commands for a new link or migration from cite-it. For existing LitMole links, run only the second command for each project. To roll back, restore the original revision and edits in place and verify the links again.

```sh
python link_skill.py "PROJECT"
python link_skill.py --check "PROJECT"
```

### 纯技能 ZIP · Skill-only ZIP

仅在没有同名目录或链接时，将 [litmole.zip](https://github.com/ckhmiller/litmole/releases/download/v1.2.0/litmole.zip) 解压到项目的 `.agents/skills/` 下，确保只有一层 `litmole/`，再运行 `doctor`。Extract the ZIP into `.agents/skills/` only if no same-name item exists, then run `doctor`.
