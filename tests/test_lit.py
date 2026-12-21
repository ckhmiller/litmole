"""Offline regression tests for the optional literature helper."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, quote, quote_plus, urlsplit


ROOT = Path(__file__).resolve().parents[1]
SKILL = Path(os.getenv("LITERATURE_SKILL_DIR", ROOT / ".agents/skills/litmole"))
spec = importlib.util.spec_from_file_location("lit", SKILL / "scripts/lit.py")
lit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lit)


class LitTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(lit, "PROFILE", Path(directory) / "profile.json"))
        self.real_credential = lit.credential
        self.keys = self.enterContext(patch.object(lit, "credential", return_value=(None, "not set")))
        self.https = self.enterContext(patch("http.client.HTTPSConnection"))
        self.conn = self.https.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200

    def invoke(self, *args, output=None):
        output = output or io.StringIO()
        with patch.object(sys, "argv", ["lit.py", *args]), contextlib.redirect_stdout(output):
            lit.main()
        return output.getvalue()

    def assert_fallback_rejected(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stderr(output), self.assertRaises(SystemExit) as error:
            self.invoke("fallback", *args, output=output)
        self.assertNotIn("secret", output.getvalue())
        self.assertNotIn("secret", str(error.exception))

    def query(self, payload, *args):
        self.response.read.return_value = json.dumps(payload).encode()
        return json.loads(self.invoke("api", *args))

    def sent_params(self):
        return parse_qs(urlsplit(self.conn.request.call_args.args[1]).query)

    def test_doctor_offline_status_does_not_disclose_private_data(self):
        self.keys.return_value = ("fake-key", "environment")
        self.invoke("institution", "private-school", "--portal", "https://private-school.example")
        output = self.invoke("doctor")
        self.assertNotIn("private-school", output)
        self.assertNotIn("fake-key", output)
        result = json.loads(output)
        self.assertEqual(result["institution"], "configured")
        self.assertEqual(set(result["apis"]), {"ncbi", "openalex", "openfda", "crossref"})
        for name, item in result["apis"].items():
            self.assertEqual(item["source"], "environment")
            self.assertEqual(item["env"], name.upper() + "_API_KEY")
            self.assertEqual(item["status"], "not checked")
            self.assertTrue(item["setup_url"].startswith("https://"))
        lit.PROFILE.write_text('{"name":"private-school","portal":"http://private-school.example"}')
        self.assertEqual(lit.doctor()["institution"], "invalid")
        self.https.assert_not_called()

    def test_doctor_checks_all_apis_even_after_errors(self):
        self.invoke("fallback", "set", "https://private-library.example/search?q={doi}")
        self.keys.side_effect = lambda name: ("private-" + name, "environment")
        def response(status, payload):
            result = Mock(status=status)
            result.read.return_value = json.dumps(payload).encode()
            return result
        responses = {
            "openalex": response(403, {"error": "private-openalex"}),
            "ncbi": TimeoutError("private-ncbi"),
            "openfda": response(200, {"wrong": ["private-openfda"]}),
            "crossref": response(200, {"message": {"total-results": 1, "items": ["private-crossref"]}}),
        }
        self.conn.getresponse.side_effect = [responses[name] for name in lit.APIS]
        output = self.invoke("doctor", "--online")
        self.assertNotIn("private-", output)
        report = json.loads(output)["apis"]
        self.assertEqual({name: item["status"] for name, item in report.items()},
                         {"openalex": "HTTP 403", "ncbi": "network error",
                          "openfda": "invalid response", "crossref": "reachable"})
        self.assertEqual(self.conn.close.call_count, 4)
        self.assertEqual(self.conn.request.call_count, 4)
        for name, call, connection in zip(lit.APIS, self.conn.request.call_args_list, self.https.call_args_list):
            self.assertEqual(connection.args, (lit.APIS[name][1],))
            self.assertEqual(call.args[0], "GET")
            if name in ("ncbi", "openfda"):
                self.assertEqual(parse_qs(urlsplit(call.args[1]).query)["api_key"], ["private-" + name])
            else:
                self.assertNotIn("private-", call.args[1])
                field = "Authorization" if name == "openalex" else "crossref-api-key"
                self.assertEqual(call.kwargs["headers"][field], "Bearer private-" + name)

    def test_credential_precedence_and_missing_backend(self):
        with patch.dict(os.environ, {"NCBI_API_KEY": "from-env"}), patch.object(lit, "vault") as vault:
            self.assertEqual(self.real_credential("ncbi"), ("from-env", "environment"))
            vault.assert_not_called()
            del os.environ["NCBI_API_KEY"]
            vault.return_value.get_password.return_value = None
            self.assertEqual(self.real_credential("ncbi"), (None, "not set"))
            vault.side_effect = ModuleNotFoundError(name="keyring")
            self.assertEqual(self.real_credential("ncbi"), (None, "keyring not installed"))
            vault.side_effect = RuntimeError("locked")
            self.assertEqual(self.real_credential("ncbi"), (None, "vault unavailable"))

    def test_setup_requires_hidden_input_and_native_vault(self):
        with patch.object(sys.stdin, "isatty", return_value=False) as tty, \
                patch.object(lit, "vault") as vault, patch.object(lit.getpass, "getpass") as prompt:
            with self.assertRaisesRegex(SystemExit, "interactive"):
                self.invoke("setup", "ncbi")
            vault.assert_not_called()
            tty.return_value = True
            vault.side_effect = ModuleNotFoundError(name="keyring")
            with self.assertRaisesRegex(SystemExit, "pip install keyring"):
                self.invoke("setup", "ncbi")
            prompt.assert_not_called()
            vault.side_effect = None
            prompt.side_effect = lit.getpass.GetPassWarning()
            with self.assertRaisesRegex(SystemExit, "Hidden input"):
                self.invoke("setup", "ncbi")
            vault.return_value.set_password.assert_not_called()

    def prepare_openalex(self):
        self.enterContext(patch.dict(os.environ, {"OPENALEX_API_KEY": "", "OPENALEX_EMAIL": "user@example.org"}))
        store = self.enterContext(patch.object(lit, "vault")).return_value
        self.saved = {}
        store.get_password.side_effect = lambda service, account: self.saved.get(service)
        store.set_password.side_effect = lambda service, account, key: self.saved.update({service: key})
        store.delete_password.side_effect = lambda service, account: self.saved.pop(service)
        self.response.status = 201
        self.response.read.return_value = b'{"api_key":"fake-private-key","status":"pending_activation"}'
        return store

    def test_openalex_request_is_opt_in_and_saves_only_in_vault(self):
        self.prepare_openalex()
        self.invoke("doctor")
        self.https.assert_not_called()
        output = self.invoke("request-openalex")
        self.assertNotIn("user@example.org", output)
        self.assertNotIn("fake-private-key", output)
        self.assertIn("email", output)
        self.assertEqual(self.saved, {"codex.literature-research.OPENALEX_API_KEY": "fake-private-key"})
        self.assertEqual(self.https.call_args.args, ("api.openalex.org",))
        self.assertEqual(self.conn.request.call_args.args[:2], ("POST", "/api-keys"))
        self.assertEqual(json.loads(self.conn.request.call_args.args[2]), {"email": "user@example.org"})
        with self.assertRaisesRegex(SystemExit, "already configured"):
            self.invoke("request-openalex")
        self.conn.request.assert_called_once()

    def test_openalex_requires_email_and_available_vault_without_existing_key(self):
        store = self.prepare_openalex()
        with patch.dict(os.environ, {"OPENALEX_API_KEY": "already-set"}), self.assertRaisesRegex(
                SystemExit, "already configured"):
            self.invoke("request-openalex")
        with patch.dict(os.environ, {"OPENALEX_EMAIL": ""}), patch.object(sys.stdin, "isatty", return_value=False), \
                self.assertRaisesRegex(SystemExit, "OPENALEX_EMAIL"):
            self.invoke("request-openalex")
        store.set_password.side_effect = PermissionError()
        with self.assertRaisesRegex(SystemExit, "No request sent"):
            self.invoke("request-openalex")
        self.https.assert_not_called()

    def test_openalex_failure_does_not_leak_save_or_retry(self):
        self.prepare_openalex()
        for status in (301, 400, 409, 429, 201):
            self.response.status = status
            self.response.read.return_value = b'{"message":"private-server-content"}'
            with self.subTest(status=status), self.assertRaises(SystemExit) as exc:
                self.invoke("request-openalex")
            self.assertNotIn("private-server-content", str(exc.exception))
            self.assertEqual(self.saved, {})
            self.conn.request.assert_called_once()
            self.conn.request.reset_mock()

    def test_reject_duplicates_and_keys_before_authentication(self):
        for args in (["filter=cites:W1", "filter=from_publication_date:2020-01-01"],
                     ["per_page=2", "per-page=1"], ["api-key=secret"], ["authorization=secret"]):
            with self.subTest(args=args), self.assertRaises(SystemExit) as err:
                self.invoke("api", "openalex", *args)
            self.assertNotIn("secret", str(err.exception))
        self.keys.assert_not_called()
        self.conn.request.assert_not_called()

    def test_pagination_fields_are_not_credentials(self):
        portal = "https://library.example/catalog?pageToken=next"
        self.invoke("institution", "Library", "--portal", portal)
        self.assertEqual(lit.access("10.1234/test")["portal"], portal)
        params = lit.query_params("crossref", ["next_page_token=next"])
        self.assertEqual(params["next_page_token"], "next")

    def test_openalex_combined_filter_and_cursor(self):
        combined = "cites:W1,from_publication_date:2020-01-01"
        payload = {"meta": {"count": 17, "next_cursor": "cursor+/="}, "results": [{"id": "W8"}]}
        for alias in ("per-page", "per_page"):
            result = self.query(payload, "openalex", "filter=" + combined, alias + "=1", "cursor=*")
            self.assertEqual(result, {"count": 17, "returned": 1, "next_cursor": "cursor+/=",
                                      "results": [{"id": "W8"}]})
            params = self.sent_params()
            self.assertEqual(params["filter"], [combined])
            self.assertEqual(params["per_page"], ["1"])
            self.assertNotIn("per-page", params)
        result = self.query(payload, "openalex", "cursor=cursor+/=", "--legacy")
        self.assertEqual(self.sent_params()["cursor"], ["cursor+/="])
        self.assertEqual(result, {"count": 17, "results": payload["results"]})

    def test_openalex_grouping(self):
        groups = [{"key": "2025", "count": 4}]
        result = self.query({"meta": {"count": 4}, "group_by": groups, "results": []},
                            "openalex", "group_by=publication_year")
        self.assertEqual(result["results"], groups)
        self.assertNotIn("select", self.sent_params())

    def test_crossref_count_only_zero_and_cursor(self):
        for total in (0, 183):
            result = self.query({"message": {"total-results": total, "items": []}}, "crossref", "rows=0")
            self.assertEqual(result, {"count": total, "returned": 0, "next_cursor": None, "results": []})
        payload = {"message": {"total-results": 3, "items": [{"DOI": "10.1234/x"}], "next-cursor": "n"}}
        result = self.query(payload, "crossref", "rows=1", "cursor=*")
        self.assertEqual(result["next_cursor"], "n")
        self.assertEqual(self.query(payload, "crossref", "rows=1", "--legacy"), payload["message"]["items"])

    def test_errors_are_not_missing_results(self):
        for service, result in (("openalex", {"results": []}), ("crossref", {"message": {"items": []}}),
                                ("ncbi", {"esearchresult": {"ERROR": "bad search"}}),
                                ("ncbi", {"error": "API rate limit exceeded"})):
            with self.subTest(service=service), self.assertRaisesRegex(SystemExit, "unverified"):
                self.query(result, service, "term=trial")
        for status in (302, 401, 403, 429, 500):
            self.response.status = status
            with self.assertRaisesRegex(SystemExit, "HTTP " + str(status)):
                self.query({}, "openalex", "search=trial")
        self.conn.request.side_effect = TimeoutError("secret")
        with self.assertRaisesRegex(SystemExit, "network request failed") as err:
            self.invoke("api", "ncbi", "term=trial")
        self.assertNotIn("secret", str(err.exception))
        self.conn.close.assert_called()

    def test_fda_requires_explicit_zero(self):
        self.response.status = 404
        args = ("openfda", "endpoint=device/recall", "search=none")
        with self.assertRaisesRegex(SystemExit, "404"):
            self.query({"error": {"code": "NOT_FOUND", "message": "Endpoint missing"}}, *args)
        result = self.query({"error": {"code": "NOT_FOUND", "message": "No matches found!"}}, *args)
        self.assertEqual(result["meta"]["results"]["total"], 0)
        self.assertEqual(result["results"], [])

    def test_secret_and_url_encoded_echoes_redacted(self):
        secret = 'dummy +/"&='
        self.keys.return_value = (secret, "environment")
        result = self.query({"results": [secret, quote(secret, safe=""), quote_plus(secret)]},
                            "openfda", "limit=1")
        self.assertEqual(result["results"], ["[redacted]"] * 3)
        self.assertNotIn(secret, self.invoke("status"))

    def test_url_doi_decodes_once_and_bare_doi_retains_literals(self):
        self.invoke("institution", "学校", "--openurl", "https://resolver.example/path?sid=local")
        pairs = [
            ("https://doi.org/10.1234/a%2Bb%281%29?utm_source=abc#page=2", "10.1234/a+b(1)"),
            ("http://dx.doi.org/10.1234/x%252Fy", "10.1234/x%2Fy"),
            ("10.1234/raw+%3F#foo?bar", "10.1234/raw+%3F#foo?bar"),
        ]
        for url, expected in pairs:
            result = lit.access(url, None)
            self.assertEqual(result["article"], "https://doi.org/" + quote(expected, safe="/"))
            params = parse_qs(urlsplit(result["lookup"]).query)
            self.assertEqual(params["rft_id"], ["info:doi/" + expected])
            self.assertEqual(params["sid"], ["local"])
        with self.assertRaises(SystemExit):
            lit.access("https://example.org/10.1234/other", None)

    def test_access_is_offline_even_with_legacy_provider(self):
        portal, resolver = "https://library.example/", "https://resolver.example/open"
        self.invoke("institution", "学校", "--portal", portal, "--openurl", resolver)
        self.response.read.return_value = b'<a href="/platform">Platform</a>'
        doi = "10.1234/test"
        result = json.loads(self.invoke("access", doi))
        warning = io.StringIO()
        with contextlib.redirect_stderr(warning):
            legacy = json.loads(self.invoke("access", doi, "Platform"))
        self.conn.request.assert_not_called()
        self.assertEqual(legacy, result)
        self.assertTrue(warning.getvalue().strip())
        lookup = urlsplit(result.pop("lookup"))
        self.assertEqual(lookup._replace(query="").geturl(), resolver)
        self.assertEqual(parse_qs(lookup.query)["rft_id"], ["info:doi/" + doi])
        self.assertEqual(result, {"name": "学校", "portal": portal, "openurl": resolver,
                                  "article": "https://doi.org/" + doi})

    def test_ordered_fallbacks_survive_institution_change_and_expand_doi_offline(self):
        query = "https://private-library.example/search?type=paper&q={doi}"
        path = "https://archive.example:8443/pdf/{doi_path}"
        home = "https://catalog.example/"
        self.invoke("institution", "旧单位")
        self.invoke("fallback", "set", query, home)
        self.invoke("fallback", "add", path)
        self.invoke("institution", "新单位")
        self.assertEqual(json.loads(self.invoke("fallback", "list")),
                         {"mode": "custom", "sites": [query, home, path]})
        doi = "10.1234/a+b/c%2F?#&="
        result = json.loads(self.invoke("access", "https://doi.org/" + quote(doi) + "?ref=old"))
        self.assertEqual(result["name"], "新单位")
        self.assertEqual(result["fallbacks"], [
            {"mode": "direct", "url": query.replace("{doi}", quote(doi, safe=""))},
            {"mode": "search", "url": home},
            {"mode": "direct", "url": path.replace("{doi_path}", quote(doi, safe="/"))},
        ])
        self.keys.assert_not_called()
        report = self.invoke("doctor")
        self.assertNotIn("private-library", report)
        self.assertEqual(json.loads(report)["fallbacks"], {"mode": "custom", "count": 3})
        self.https.assert_not_called()

    def test_fallback_replacement_removal_disable_and_reset(self):
        first, second = "https://one.example/", "https://two.example/"
        doi = "10.1234/test"
        self.assertEqual(json.loads(self.invoke("fallback", "list"))["mode"], "default")
        self.invoke("fallback", "add", first)
        self.invoke("fallback", "set", second, first)
        for index in ("0", "3"):
            with self.assertRaises(SystemExit):
                self.invoke("fallback", "remove", index)
        self.invoke("fallback", "remove", "1")
        self.assertEqual(json.loads(self.invoke("fallback", "list"))["sites"], [first])
        self.invoke("fallback", "remove", "1")
        self.assertEqual(lit.access(doi)["fallbacks"], [])
        self.invoke("fallback", "add", second)
        self.invoke("fallback", "disable")
        self.assertEqual(json.loads(self.invoke("fallback", "list")), {"mode": "disabled", "sites": []})
        self.assertEqual(lit.access(doi)["fallbacks"], [])
        self.invoke("fallback", "reset")
        self.assertNotIn("fallbacks", lit.access(doi))

    def test_invalid_fallbacks_never_replace_existing_sites(self):
        first, second = "https://one.example/", "https://two.example/"
        self.invoke("fallback", "set", first)
        config = lit.PROFILE.with_name("fallbacks.json")
        saved = config.read_bytes()
        credential_fields = ("refresh_token", "auth_token", "session_token", "X-API-Key", "id_token",
                             "api_token", "ReFrEsH-ToKeN", "session%5Ftoken", "x_api_key",
                             "session_id", "session-id", "x_amz_signature")
        for url in ("http://library.example", "https://user:secret@library.example/",
                    "https://library.example/?api_key=secret", "https://library.example:65536/",
                    "https://library.example/?X-Amz-Signature=secret", "https://library.example/?sig=secret",
                    "https://library.example/?%74oken=secret", "https://library.example/#token=secret",
                    *(f"https://library.example/?q={{doi}}&{key}=secret" for key in credential_fields),
                    "https://library.example/?{doi}=x", "https://library.example/\n{doi}",
                    "https://{doi}.example/", "https://library.example/{unknown}", second):
            with self.subTest(url=url):
                self.assert_fallback_rejected("set", second, url)
                self.assertEqual(config.read_bytes(), saved)
        with self.assertRaises(SystemExit):
            self.invoke("fallback", "add", second, first)
        self.assertEqual(config.read_bytes(), saved)
        self.https.assert_not_called()

    def test_broken_fallback_config_blocks_default_until_reset(self):
        config = lit.PROFILE.with_name("fallbacks.json")
        self.invoke("fallback", "set", "https://private-library.example/")
        for contents in (config.read_bytes().replace(b"https:", b"http:"), b"{", b"null", b"[123]",
                         b'["https://library.example/?refresh_token=secret"]'):
            config.write_bytes(contents)
            report = self.invoke("doctor")
            self.assertNotIn("secret", report)
            self.assertEqual(json.loads(report)["fallbacks"]["mode"], "invalid")
            output = self.invoke("access", "10.1234/test")
            self.assertNotIn("secret", output)
            result = json.loads(output)
            self.assertEqual(result["fallbacks"], [])
            self.assertIn("fallback_error", result)
            self.assert_fallback_rejected("list")
            self.assert_fallback_rejected("add", "https://another.example/")
            self.assertEqual(config.read_bytes(), contents)
        self.invoke("fallback", "reset")
        self.assertNotIn("fallbacks", lit.access("10.1234/test"))
        self.https.assert_not_called()

    def test_missing_fallback_target_does_not_restore_default(self):
        self.invoke("fallback", "disable")
        # Simulate a dangling link without needing symlink privileges on Windows.
        with patch.object(Path, "read_text", side_effect=FileNotFoundError):
            self.assertEqual(lit.doctor()["fallbacks"]["mode"], "invalid")
            result = lit.access("10.1234/test")
            self.assertEqual(result["fallbacks"], [])
            self.assertIn("fallback_error", result)

    def test_institution_cannot_supply_unvalidated_fallbacks(self):
        lit.PROFILE.write_text('{"name":"School","fallbacks":[{"url":"https://unselected.example/"}],'
                               '"fallback_error":"stale"}', encoding="utf-8")
        self.assertEqual(lit.access("10.1234/test"), {"name": "School", "article": "https://doi.org/10.1234/test"})

    def test_institution_replaced_and_no_key_in_url(self):
        self.invoke("institution", "旧单位", "--portal", "https://old.example", "--federation", "Old")
        self.invoke("institution", "新单位")
        self.assertEqual(lit.profile(), {"name": "新单位"})
        for url in ("https://user:pass@portal.example", "https://portal.example/?api_key=secret"):
            with self.assertRaises(SystemExit):
                self.invoke("institution", "单位", "--portal", url)
        self.assertEqual(lit.profile(), {"name": "新单位"})


if __name__ == "__main__":
    unittest.main()
