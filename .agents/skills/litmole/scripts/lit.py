"""Optional helper for LitMole. Use --help for commands."""
import argparse
import getpass
import http.client
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
import uuid
import warnings
from urllib.parse import parse_qsl, quote, quote_plus, unquote, urlencode, urlsplit

# Share the earlier skill's institution profile and vault entries across upgrades.
PROFILE = Path(os.getenv("APPDATA") or Path.home() / ".config") / "literature-research" / "institution.json"
# environment variable, API host, path, key management
APIS = {
    "openalex": ("OPENALEX_API_KEY", "api.openalex.org", "/works", "https://openalex.org/settings/api-key"),
    "ncbi": ("NCBI_API_KEY", "eutils.ncbi.nlm.nih.gov", "/entrez/eutils/esearch.fcgi", "https://account.ncbi.nlm.nih.gov/settings/"),
    "openfda": ("OPENFDA_API_KEY", "api.fda.gov", "", "https://open.fda.gov/apis/authentication/"),
    "crossref": ("CROSSREF_API_KEY", "api.crossref.org", "/works", "https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/"),
}
PROBES = {
    "openalex": ("per_page=1", "select=id"),
    "ncbi": ("term=1[uid]", "retmax=0"),
    "openfda": ("endpoint=device/recall", "limit=1"),
    "crossref": ("rows=0", "select=DOI"),
}
VAULT_NAMES = {"win32": "Windows vault", "darwin": "macOS Keychain", "linux": "Secret Service"}
VAULT_HELP = ("Install keyring with 'python -m pip install keyring' and unlock Windows Credential "
              "Manager, macOS Keychain or Linux Secret Service. For queries you can also use "
              "environment variables. Never send keys to chat.")
SERVICE_PREFIX = "codex.literature-research."


def vault():
    # Select a native backend directly. Never fall back to an arbitrary plugin or plaintext file.
    if sys.platform == "win32":
        from keyring.backends.Windows import WinVaultKeyring as Keyring
    elif sys.platform == "darwin":
        from keyring.backends.macOS import Keyring
    elif sys.platform == "linux":
        from keyring.backends.SecretService import Keyring
    else:
        raise RuntimeError("Unsupported platform")
    if Keyring.priority <= 0:
        raise RuntimeError("Native vault unavailable")
    return Keyring()


def credential(name):
    env = APIS[name][0]
    if os.environ.get(env):
        return os.environ[env], "environment"
    try:
        key = vault().get_password(SERVICE_PREFIX + env, "local")
        return key, VAULT_NAMES[sys.platform] if key else "not set"
    except ModuleNotFoundError as exc:
        return None, "keyring not installed" if exc.name == "keyring" else "vault unavailable"
    except Exception:
        return None, "vault unavailable"


def save(store, service, key):
    store.set_password(service, "local", key)
    if store.get_password(service, "local") != key:
        raise RuntimeError("Vault verification failed")


def setup(names):
    if not sys.stdin.isatty():
        sys.exit("Run setup in a local interactive terminal. Do not send keys to chat.")
    try:
        store = vault()
    except Exception:
        sys.exit(VAULT_HELP)
    for name in names:
        env, _, _, link = APIS[name]
        print(env, link, "(Metadata Plus only)" if name == "crossref" else "")
        if os.environ.get(env):
            print("Environment variable takes precedence.")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                key = getpass.getpass("Key (hidden, Enter skips): ").strip()
            except getpass.GetPassWarning:
                sys.exit("Hidden input unavailable. Use a local interactive terminal.")
        if key:
            try:
                save(store, SERVICE_PREFIX + env, key)
            except Exception:
                sys.exit("Could not verify storage. " + VAULT_HELP)
            print("Saved.")


def request_openalex():
    """Explicit opt-in only. Send the user's own email, never a research topic or an existing key."""
    env, host, _, settings = APIS["openalex"]
    service = SERVICE_PREFIX + env
    if os.environ.get(env):
        sys.exit("OpenAlex key already configured. No request sent.")
    email = os.environ.get("OPENALEX_EMAIL", "").strip()
    if not email and sys.stdin.isatty():
        email = input("Your email to send to OpenAlex for activation: ").strip()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        sys.exit("Set OPENALEX_EMAIL or enter your email in a local terminal. No request sent.")
    try:
        store = vault()
        if store.get_password(service, "local"):
            sys.exit("OpenAlex key already configured. No request sent.")
        # Verify write access before asking for a key that only appears in the response once.
        probe = SERVICE_PREFIX + "probe." + uuid.uuid4().hex
        try:
            save(store, probe, "probe")
        finally:
            store.delete_password(probe, "local")
    except Exception:
        sys.exit("No request sent. " + VAULT_HELP)

    conn = http.client.HTTPSConnection(host, timeout=18)
    try:
        conn.request("POST", "/api-keys", json.dumps({"email": email}).encode(),
                     {"Content-Type": "application/json", "Accept": "application/json"})
        response = conn.getresponse()
        if response.status != 201:
            hint = {400: "Check the provided email.", 409: "Check your inbox and existing keys.",
                    429: "Rate limited. Wait before retrying."}.get(response.status, "Check your inbox.")
            sys.exit(f"OpenAlex HTTP {response.status}. {hint} No key saved.")
        key = json.loads(response.read(16384)).get("api_key")
        if not isinstance(key, str) or not re.fullmatch(r"[!-~]+", key):
            raise ValueError("Missing or invalid key")
    except (OSError, http.client.HTTPException, ValueError, AttributeError):
        sys.exit("OpenAlex request unverified. Check your inbox and settings before retrying. " + settings)
    finally:
        conn.close()
    try:
        if store.get_password(service, "local"):
            raise RuntimeError("Credential changed")
        save(store, service, key)
    except Exception:
        sys.exit("Could not confirm storage of the requested key. Review or revoke it at " + settings)
    print("Saved to the system vault. Click the link in your OpenAlex email, then run doctor --online.")


def normalized_field(field):
    return re.sub(r"[\s_.-]", "", field).lower()


def auth_field(field):
    # Match credential names without rejecting pagination fields like pageToken.
    key = normalized_field(field)
    return key.endswith("apikey") or key in {
        "key", "authorization", "password", "token", "accesstoken", "refreshtoken",
        "sessiontoken", "authtoken", "xauthtoken", "oauthtoken", "idtoken", "apitoken", "bearertoken",
    }


def query_params(name, args):
    params = {}
    for item in args:
        field, sep, value = item.partition("=")
        if not sep or not field.strip() or field != field.strip() or auth_field(field):
            sys.exit("Use field=value. Use setup for authentication.")
        if name == "openalex" and field in {"per-page", "group-by"}:
            field = field.replace("-", "_")
        if field in params:
            sys.exit("Duplicate parameter. Combine filters in one field, e.g. filter=cites:W123,from_publication_date:2020-01-01")
        params[field] = value
    if name == "openalex":
        params.setdefault("per_page", "5")
        if "group_by" not in params:
            params.setdefault("select", "id,doi,title,publication_year")
    elif name == "crossref":
        params = {"select": "DOI,title,published,container-title", "rows": "5", **params}
    elif name == "ncbi":
        params = {"db": "pubmed", "retmax": "5", **params, "retmode": "json"}
    return params


class QueryError(Exception):
    def __init__(self, name, message, status="invalid response"):
        super().__init__(f"{name}: {message}; results unverified.")
        self.status = status


def response_data(name, res, state):
    if res.status != 200:
        if name == "openfda" and res.status == 404:
            # Unknown endpoints can also be 404, so require a positive no-match signal.
            try:
                error = json.loads(res.read(4096)).get("error", {})
                if error.get("code") == "NOT_FOUND" and error.get("message") == "No matches found!":
                    return {"meta": {"results": {"total": 0}}, "results": []}
            except (ValueError, AttributeError):
                pass
        reason = {401: "authentication required", 403: "access denied", 429: "rate limited"}
        status = f"HTTP {res.status}"
        raise QueryError(name, f"{status} ({state}), {reason.get(res.status, 'request failed')}", status)
    try:
        data = json.loads(res.read())
    except ValueError:
        raise QueryError(name, "invalid JSON") from None
    if not isinstance(data, dict) or data.get("error") or data.get("status") == "failed":
        raise QueryError(name, "query failed")
    if name == "ncbi":
        search = data.get("esearchresult")
        if not isinstance(search, dict) or search.get("ERROR") or not str(search.get("count")).isdigit():
            raise QueryError(name, "query failed")
    if name == "openfda" and not isinstance(data.get("results"), list):
        raise QueryError(name, "incomplete response")
    return data


def page_data(name, data, grouped, legacy):
    if name == "openalex":
        meta = data.get("meta")
        if not isinstance(meta, dict):
            raise QueryError(name, "incomplete response")
        count, cursor = meta.get("count"), meta.get("next_cursor")
        items = data.get("group_by" if grouped else "results")
    else:
        message = data.get("message")
        if not isinstance(message, dict):
            raise QueryError(name, "incomplete response")
        count, cursor = message.get("total-results"), message.get("next-cursor")
        items = message.get("items")
    if not isinstance(items, list) or not isinstance(count, int):
        raise QueryError(name, "incomplete response")
    if legacy:
        return {"count": count, "results": items} if name == "openalex" else items
    return {"count": count, "returned": len(items), "next_cursor": cursor, "results": items}


def fetch(name, params, key, state, legacy=False, timeout=18):
    _, host, path, _ = APIS[name]
    if name == "openfda":
        endpoint = params.pop("endpoint", "device/recall")
        if not re.fullmatch(r"[a-z0-9_-]+/[a-z0-9_-]+", endpoint):
            sys.exit("Expected endpoint=group/dataset")
        path = "/" + endpoint + ".json"
        params.setdefault("limit", "1")

    headers = {"Accept": "application/json", "User-Agent": "litmole/1.2.0"}
    if key:
        if name in ("ncbi", "openfda"):
            params = {"api_key": key, **params}
        else:
            headers["Authorization" if name == "openalex" else "crossref-api-key"] = "Bearer " + key
    # Never forward authentication to redirect targets or print request URLs.
    conn = http.client.HTTPSConnection(host, timeout=timeout)
    try:
        conn.request("GET", path + "?" + urlencode(params), headers=headers)
        data = response_data(name, conn.getresponse(), state)
    except (OSError, http.client.HTTPException):
        raise QueryError(name, "network request failed", "network error") from None
    except ValueError:
        raise QueryError(name, "invalid request or credential", "invalid request") from None
    finally:
        conn.close()
    if name in {"openalex", "crossref"}:
        return page_data(name, data, "group_by" in params, legacy)
    return data


def api(name, args, legacy=False):
    params = query_params(name, args)
    key, state = credential(name)
    try:
        data = fetch(name, params, key, state, legacy)
    except QueryError as exc:
        sys.exit(str(exc))
    out = json.dumps(data, ensure_ascii=False)
    if key:
        for value in (key, quote(key, safe=""), quote_plus(key)):
            out = out.replace(json.dumps(value, ensure_ascii=False)[1:-1], "[redacted]")
    print(out)


def doctor(online=False):
    """Report key sources and optional query reachability. Never emit response data or user info."""
    apis = {}
    for name, (env, _, _, url) in APIS.items():
        key, source = credential(name)
        status = "not checked"
        if online:
            try:
                fetch(name, query_params(name, PROBES[name]), key, source, timeout=8)
                status = "reachable"
            except QueryError as exc:
                status = exc.status
            except Exception:
                status = "check failed"
        apis[name] = {"env": env, "source": source, "status": status, "setup_url": url}
    try:
        info = profile()
        institution_status = "not configured"
        if PROFILE.exists():
            name = info.get("name")
            institution_status = "configured" if isinstance(name, str) and name.strip() else "invalid"
    except (Exception, SystemExit):
        institution_status = "invalid"
    mode, sites = fallback_config()
    return {"apis": apis, "institution": institution_status,
            "fallbacks": {"mode": mode, "count": len(sites)}}


def https(url):
    u = urlsplit(url)
    if (u.scheme != "https" or not u.hostname or u.username is not None
            or any(auth_field(key) for key, _ in parse_qsl(u.query, keep_blank_values=True))):
        sys.exit("Expected a public HTTPS address with no credentials.")
    return u


def profile():
    info = json.loads(PROFILE.read_text(encoding="utf-8-sig")) if PROFILE.exists() else {}
    for field in ("portal", "openurl"):
        if info.get(field):
            https(info[field])
    return info


def institution(args):
    for url in (args.portal, args.openurl):
        if url:
            https(url)
    # Replace the whole profile so changing institutions also clears old routes.
    config = {k: v for k, v in vars(args).items() if k != "command" and v}
    PROFILE.parent.mkdir(parents=True, exist_ok=True)
    PROFILE.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(PROFILE)


def validate_sites(sites):
    if not isinstance(sites, list) or not all(isinstance(s, str) for s in sites):
        sys.exit("Expected a list of fallback URLs.")
    if len(set(sites)) != len(sites):
        sys.exit("Duplicate fallback URL.")
    for index, site in enumerate(sites, 1):
        try:
            u = https(site)
            if u.port == 0:
                raise ValueError
        except ValueError:
            sys.exit(f"Invalid HTTPS address or port at fallback {index}.")
        fields = [normalized_field(key) for key, _ in parse_qsl(u.query, keep_blank_values=True)]
        if any(re.fullmatch(r"sig|signature|x(?:amz|goog)(?:signature|credential|securitytoken)"
                            r"|clientsecret|auth|session(?:id)?|jwt", key) for key in fields):
            sys.exit(f"Use a stable fallback URL without credentials or a signature at position {index}.")
        literal = site.replace("{doi}", "").replace("{doi_path}", "")
        if (re.search(r"[\s\\{}#\x00-\x1f\x7f]", literal) or "{" in u.netloc
                or any("{" in key for key in fields)):
            sys.exit(f"Invalid fallback {index}. Only use {{doi}} or {{doi_path}} in paths or query values. "
                     "Omit fragments.")


def fallback_config():
    path = PROFILE.with_name("fallbacks.json")
    # Only a missing directory entry enables the default. A dangling symlink
    # or a file that disappears during the read must suspend fallback lookups.
    try:
        path.lstat()
    except FileNotFoundError:
        return "default", []
    except OSError:
        return "invalid", []
    try:
        sites = json.loads(path.read_text(encoding="utf-8-sig"))
        validate_sites(sites)
    except (OSError, ValueError, RecursionError, SystemExit):
        return "invalid", []
    return ("custom" if sites else "disabled"), sites


def fallback(args):
    path = PROFILE.with_name("fallbacks.json")
    action = args.action
    if action == "reset":
        path.unlink(missing_ok=True)
        return "default", []
    if action in ("list", "add", "remove"):
        mode, sites = fallback_config()
        if mode == "invalid":
            sys.exit("Invalid or unreadable fallbacks.json. Check the file or use fallback set, disable or reset.")
        if action == "list":
            return mode, sites
        if action == "remove":
            if not 1 <= args.index <= len(sites):
                sys.exit("No such fallback. Positions start at 1. See fallback list.")
            sites.pop(args.index - 1)
        else:
            sites.extend(args.urls)
    else:
        sites = args.urls if action == "set" else []
    validate_sites(sites)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(json.dumps(sites, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return ("custom" if sites else "disabled"), sites


def fallback_route(site, doi):
    if "{" not in site:
        return {"mode": "search", "url": site}
    url = site.replace("{doi}", quote(doi, safe="")).replace("{doi_path}", quote(doi, safe="/"))
    return {"mode": "direct", "url": url}


def access(doi, provider=None):
    doi = doi.strip()
    if re.match(r"^https?://(?:dx\.)?doi\.org/", doi, flags=re.I):
        doi = unquote(urlsplit(doi).path[1:], errors="strict")
    if not re.fullmatch(r"10\.\d{4,9}/[^\s\x00-\x1f\x7f]+", doi):
        sys.exit("Expected a DOI.")
    info = profile()
    # Only the separate, validated site list may supply fallback routes.
    info.pop("fallbacks", None)
    info.pop("fallback_error", None)
    info["article"] = "https://doi.org/" + quote(doi, safe="/")
    if "openurl" in info:
        u = https(info["openurl"])
        params = dict(parse_qsl(u.query, keep_blank_values=True))
        params.update(url_ver="Z39.88-2004", rft_id="info:doi/" + doi)
        info["lookup"] = u._replace(query=urlencode(params)).geturl()
    mode, sites = fallback_config()
    if mode != "default":
        info["fallbacks"] = [fallback_route(site, doi) for site in sites]
    if mode == "invalid":
        info["fallback_error"] = "Invalid or unreadable fallbacks.json. No fallback sites will be used."
    if provider:
        print("Platform matching retired. Open the configured portal in a browser.", file=sys.stderr)
    return info


API_HELP = """示例（接在 lit.py 后，替换关键词和编号）
  api openalex "search=关键词"                         查作品 ID
  api openalex "filter=cited_by:W123"                  反向查参考文献
  api openalex "filter=cites:W123"                     正向查施引文献
  api openalex "filter=cites:W123,from_publication_date:2020-01-01" "cursor=*"
  api crossref "filter=doi:10.1234/example"            核题录，作者对照原文
  api ncbi "term=关键词"                               查 PubMed 的 PMID
  api openfda endpoint=device/recall limit=1           查器械召回

同名参数只能传一次，多个筛选条件用逗号合并。OpenAlex 和 Crossref 默认每页 5 条。
对照总命中数 count 和当页条数 returned。游标分页以 "cursor=*" 开始，
保留其他条件，将返回的 next_cursor 原样填入下一次的 "cursor=值"。
仅凭一页结果或缺少游标不能认定查全。

密钥优先取环境变量，其次取系统凭据库，未设置时尝试匿名请求。OpenAlex 游标翻页需密钥。
用 lit.py doctor 查看来源，添加 --online 检查连通性。本机交互终端用 lit.py setup [服务名] 配置。"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="show key sources and institution, never values of keys")
    diag = sub.add_parser("doctor", help="check key sources, institution and fallback status without showing values")
    diag.add_argument("--online", action="store_true", help="try one fixed query per API, without verifying key ownership")
    sub.add_parser("setup", help="enter keys in a local terminal and save to the OS vault").add_argument(
        "service", nargs="?", choices=APIS)
    sub.add_parser("request-openalex", help="with explicit consent, send OPENALEX_EMAIL or a locally entered "
                   "email to OpenAlex to request a key and save it to the OS vault")
    api_cmd = sub.add_parser("api", help="query a fixed endpoint with field=value arguments",
                             formatter_class=argparse.RawDescriptionHelpFormatter, epilog=API_HELP)
    api_cmd.add_argument("service", choices=APIS)
    api_cmd.add_argument("params", nargs="+", metavar="field=value")
    api_cmd.add_argument("--legacy", action="store_true", help="use original OpenAlex/Crossref output without paging metadata")
    inst = sub.add_parser("institution", help="replace this user's institution profile (public data only)")
    inst.add_argument("name")
    for opt in ("english", "federation", "portal", "openurl"):
        inst.add_argument("--" + opt)
    fb = sub.add_parser("fallback", help="manage ordered full-text sites for this user",
                        description="Use stable HTTPS URLs without credentials. Use {doi} for an encoded DOI, "
                                    "{doi_path} to retain slashes, or a homepage for manual search. "
                                    "A custom list replaces the skill default. No requests are made.")
    actions = fb.add_subparsers(dest="action", required=True)
    actions.add_parser("list", help="show the current mode and ordered URLs")
    for action, help_text in (("set", "replace or reorder the list"), ("add", "append to the custom list")):
        actions.add_parser(action, help=help_text).add_argument("urls", nargs="+", metavar="URL")
    remove = actions.add_parser("remove", help="remove by position starting at 1. Removing the last site disables fallback")
    remove.add_argument("index", type=int)
    actions.add_parser("disable", help="clear the list and stop after institution access")
    actions.add_parser("reset", help="clear the list and restore the skill default")
    route = sub.add_parser("access", help="show DOI, portal, OpenURL and ordered fallback links offline")
    route.add_argument("doi")
    route.add_argument("provider", nargs="?", help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.command == "setup":
        setup([args.service] if args.service else APIS)
    elif args.command == "request-openalex":
        request_openalex()
    elif args.command == "doctor":
        print(json.dumps(doctor(args.online), ensure_ascii=False, indent=2))
    elif args.command == "api":
        api(args.service, args.params, args.legacy)
    elif args.command == "institution":
        institution(args)
    elif args.command == "fallback":
        mode, sites = fallback(args)
        print(json.dumps({"mode": mode, "sites": sites}, ensure_ascii=False, indent=2))
    else:
        data = access(args.doi, args.provider) if args.command == "access" else {
            "keys": {name: credential(name)[1] for name in APIS}, "institution": profile()}
        print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except PermissionError:
        sys.exit("Permission denied. Check access to the user profile or network for this command.")
    except Exception as err:
        sys.exit(f"Failed ({type(err).__name__}). Check network, local keyring and configuration.")
