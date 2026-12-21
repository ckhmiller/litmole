# Install LitMole · 安装指南

[中文首页](README.md) · [English overview](README.en.md) · [v1.1.0](https://github.com/ckhmiller/litmole/releases/tag/v1.1.0)

## Agent 安装步骤 · Agent instructions

**安装到用户正在研究的项目。** 默认只写入该项目的 `.agents/skills/litmole/`。使用 Python 3.11+，不需要注册账号、安装服务或修改全局 Codex 配置。用户要求联网时加 `--online`，离线时使用已有文件并省略该选项。

1. **Find the target.** Record the absolute path of the user's current research project before downloading anything. Use an available Python 3.11+ interpreter (`python`, `python3` or `py -3`). Keep the download in a separate temporary directory. Preserve other skills, settings and research files.
2. **Choose one source.** If the user supplied a trusted checkout or extracted source release, use its `install.py` below. Otherwise download [litmole-1.1.0.pyz](https://github.com/ckhmiller/litmole/releases/download/v1.1.0/litmole-1.1.0.pyz) and [SHA256SUMS](https://github.com/ckhmiller/litmole/releases/download/v1.1.0/SHA256SUMS) from the same release. Check the installer digest before running it. Stop on a mismatch. If GitHub release assets are unavailable, use the tagged [source tree](https://github.com/ckhmiller/litmole/tree/v1.1.0) and its `install.py`.
3. **Install and verify.** Run one command below from the download or source directory, replacing `PROJECT` with the recorded path. Include `--online` only when online checks were requested. Installation verifies every required file. A second run with `--check` only verifies the files and reports configuration.
4. **Read the JSON.** Report the installation location, each provider's key source and query status, and whether an institution is configured. A successful exit does not imply every service is reachable. Preserve existing credentials and library settings. Use the options below only for requested changes.
5. **Finish in the user's language.** Give the user a short summary, any necessary personal steps and one example using `$litmole`. If Codex has not detected the skill, restart it. Do not start a research run during setup.

### 核对安装器 · Verify the download

在下载目录执行以下命令。校验值应与 `SHA256SUMS` 中同名文件的记录一致。This checks file integrity. Use a release source you trust.

```sh
python -I -c "import hashlib,pathlib,sys; p=pathlib.Path('litmole-1.1.0.pyz'); line=hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name; sys.exit(0 if line in pathlib.Path('SHA256SUMS').read_text('ascii').splitlines() else 'Checksum mismatch')"
```

### 二选一 · Run one command

```sh
# Single-file installer
python -E -B litmole-1.1.0.pyz --project "PROJECT" --online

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

<a id="upgrade"></a>

## 升级与共享链接 · Upgrading and shared links

**cite-it 自 v1.1.0 起更名为 LitMole。** 在原科研项目安装新版后，用 `$litmole` 调用。安装器只写入 `.agents/skills/litmole/`，保留原有的 `cite-it/` 或 `literature-research/`。存档、机构配置与凭据无需搬移。两版并存时建议显式指定 `$litmole`。旧版共享链接指向已改名的源码目录，更新源码后请重新建立链接。

**cite-it is now LitMole.** Install v1.1.0 in the same research project. Use `$litmole` explicitly if both versions are present. The installer leaves the old skill intact and reuses your research archives, institution profile and vault entries. Shared links point to a specific source directory. After updating an older checkout, recreate the link under the new name.

- **多项目共享**时，请在长期保留的源码仓库根目录运行下面两条命令。For a persistent checkout shared across projects, run these commands from its root and keep the checkout in place.

```sh
python link_skill.py "PROJECT"
python link_skill.py --check "PROJECT"
```

- **纯技能 ZIP** 可解压到项目的 `.agents/skills/` 下，确保只有一层 `litmole/`，自行运行 `doctor`。**Skill-only ZIP** users can extract [litmole.zip](https://github.com/ckhmiller/litmole/releases/download/v1.1.0/litmole.zip) into `.agents/skills/` if no same-name item exists, then run `doctor`.
