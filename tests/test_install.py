"""Offline end-to-end checks for the source installer and standalone zipapp."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import build_release
import link_skill
from link_skill import NAME, REQUIRED_FILES, SOURCE, VERSION


ROOT = Path(__file__).resolve().parents[1]
SKILL = Path(".agents", "skills", NAME)
SERVICES = ("openalex", "crossref", "ncbi", "openfda")
KEYS = {name.upper() + "_API_KEY": "private-fixture-" + name for name in SERVICES}


class Installer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = Path(cls.enterClassContext(TemporaryDirectory()))
        cls.pyz = directory / f"{NAME}-{VERSION}.pyz"
        with TemporaryDirectory() as release:
            build_release.build(Path(release))
            shutil.copyfile(Path(release) / cls.pyz.name, cls.pyz)

    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.project = self.root / "科研项目 A"
        self.project.mkdir()
        self.dest = self.project / SKILL
        self.home = self.root / "home"
        self.home.mkdir()
        self.env = dict(os.environ, **KEYS, APPDATA=str(self.home), HOME=str(self.home),
                        USERPROFILE=str(self.home))
        self.env.pop("PYTHONPATH", None)

    def invoke(self, *args, installer=None, code=0):
        result = subprocess.run(
            [sys.executable, "-B", str(installer or self.pyz), *args], env=self.env,
            cwd=self.project, capture_output=True, stdin=subprocess.DEVNULL, timeout=15,
        )
        for value in (*KEYS.values(), "private-institution", "private-library.example"):
            self.assertNotIn(value.encode(), result.stdout + result.stderr)
        self.assertEqual(result.returncode, code, result.stderr.decode("utf-8", "replace"))
        if code:
            return
        return json.loads(result.stdout)

    def test_standalone_install_check_and_reuse_from_checkout(self):
        self.invoke("--check", code=1)
        self.assertEqual(list(self.project.iterdir()), [])
        profile = self.home / "literature-research" / "institution.json"
        profile.parent.mkdir()
        profile.write_text('{"name":"private-institution"}', encoding="utf-8")
        sites = profile.with_name("fallbacks.json")
        original = b'["https://private-library.example/search?q={doi}"]'
        sites.write_bytes(original)
        report = self.invoke()
        self.assertEqual((report["skill"], report["version"], report["installation"]),
                         (NAME, VERSION, "installed"))
        self.assertEqual(Path(report["location"]), self.dest)
        self.assertEqual(report["institution"], "configured")
        self.assertEqual(report["fallbacks"], {"mode": "custom", "count": 1})
        self.assertCountEqual(report["apis"], SERVICES)
        for service, info in report["apis"].items():
            self.assertEqual(info["env"], service.upper() + "_API_KEY")
            self.assertEqual((info["source"], info["status"]), ("environment", "not checked"))
        self.assertCountEqual([p.relative_to(self.dest).as_posix() for p in self.dest.rglob("*")
                               if p.is_file()], REQUIRED_FILES)
        for relative in REQUIRED_FILES:
            copy = self.dest / relative
            self.assertEqual(copy.read_bytes(), (SOURCE / relative).read_bytes())
            self.assertFalse(copy.samefile(SOURCE / relative))
        self.assertEqual(self.invoke("--check")["installation"], "verified")
        self.assertEqual(self.invoke(installer=ROOT / "install.py")["installation"], "verified")
        self.assertEqual(sites.read_bytes(), original)

    def test_same_name_upgrade_after_backing_up_the_previous_copy(self):
        self.invoke()
        old = b"# LitMole v1.1.0\n"
        (self.dest / "SKILL.md").write_bytes(old)
        settings = self.home / "literature-research"
        settings.mkdir()
        profile = b'{"name":"private-institution"}'
        (settings / "institution.json").write_bytes(profile)
        (settings / "fallbacks.json").write_bytes(b"[]\n")

        self.invoke("--check", code=1)
        self.invoke(code=1)
        self.assertEqual((self.dest / "SKILL.md").read_bytes(), old)
        backup = self.root / "previous-copy"
        self.dest.rename(backup)
        self.assertEqual(self.invoke()["installation"], "installed")
        report = self.invoke("--check")
        self.assertEqual(report["installation"], "verified")
        self.assertEqual(report["fallbacks"], {"mode": "disabled", "count": 0})
        self.assertEqual((settings / "institution.json").read_bytes(), profile)
        self.assertEqual((settings / "fallbacks.json").read_bytes(), b"[]\n")
        self.assertEqual((backup / "SKILL.md").read_bytes(), old)

    def test_install_preserves_cite_it_and_resumes_existing_research(self):
        old = self.dest.parent / "cite-it"
        run = self.project / "文献调研" / "旧课题" / "20260101-1234abcd"
        meta = {"id": run.name, "topic": run.parent.name, "created": "2026-01-01T10:00:00+08:00"}
        files = {
            old / "SKILL.md": "# 旧版技能",
            old / "notes.md": "用户笔记",
            run / ".research.json": json.dumps(meta),
            run / "研究任务.md": "追溯公式来源",
            run / "调研进度.md": "继续核对 P001",
            run / "文献索引.jsonl": '{"id":"P001","title":"示例","status":"仅见摘要"}',
            run / "证据记录.md": "## P001",
        }
        for path, text in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.assertEqual(self.invoke()["installation"], "installed")
        result = self.invoke("resume", run.name, installer=self.dest / "scripts" / "research.py")
        self.assertEqual((result["id"], Path(result["path"])), (run.name, run))
        self.assertEqual((result["task"], result["progress"]), ("追溯公式来源", "继续核对 P001"))
        for path, text in files.items():
            self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_modified_local_helper_is_neither_executed_nor_replaced(self):
        self.invoke(installer=ROOT / "install.py")
        helper = self.dest / "scripts" / "lit.py"
        original = b"from pathlib import Path\nPath('unexpected-run').touch()\n"
        helper.write_bytes(original)
        for args in [(), ("--check",)]:
            self.invoke(*args, code=1)
            self.assertEqual(helper.read_bytes(), original)
            self.assertFalse((self.project / "unexpected-run").exists())

    def test_diagnostics_ignore_project_and_script_directory_imports(self):
        self.invoke()
        for directory in (self.project, self.dest / "scripts"):
            (directory / "http.py").write_text("raise RuntimeError('unexpected import')", encoding="utf-8")
        self.env["PYTHONPATH"] = str(self.project)
        self.assertEqual(self.invoke("--check")["installation"], "verified")

    def test_existing_link_is_preserved_even_if_payload_matches(self):
        self.invoke("--project", str(self.root))
        other = self.root / SKILL
        self.dest.parent.mkdir(parents=True)
        with patch.object(link_skill, "SOURCE", other):
            link_skill.create_link(self.dest)
        self.invoke(code=1)
        self.assertTrue(self.dest.samefile(other))

    def test_redirected_parent_never_receives_a_copy(self):
        other = self.root / "other"
        other.mkdir()
        with patch.object(link_skill, "SOURCE", other):
            link_skill.create_link(self.project / ".agents")
        self.invoke(code=1)
        self.assertEqual(list(other.iterdir()), [])

    def test_reject_invalid_projects(self):
        regular = self.root / "file"
        regular.touch()
        nested = self.dest / "scripts"
        nested.mkdir(parents=True)
        for project in ("", self.root / "missing", regular, self.home, self.dest, nested):
            with self.subTest(project=project):
                self.invoke("--project", str(project), code=1)
        self.assertFalse((self.root / "missing").exists())
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertEqual(list(nested.iterdir()), [])

    def test_online_flag_forwarded_only_on_request_and_diagnostic_errors_are_safe(self):
        # Use a separate trusted checkout with a stub doctor, never a live API.
        checkout = self.root / "checkout"
        installer = checkout / "install.py"
        for name in ("install.py", "link_skill.py", *(SKILL / p for p in REQUIRED_FILES)):
            (checkout / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, checkout / name)
        helper = checkout / SKILL / "scripts" / "lit.py"
        helper.write_text("import json, sys\nprint(json.dumps({'argv': sys.argv[1:]}))\n", encoding="utf-8")
        self.assertEqual(self.invoke(installer=installer)["argv"], ["doctor"])
        self.assertEqual(self.invoke("--check", "--online", installer=installer)["argv"], ["doctor", "--online"])
        helper.write_text("import os\nraise SystemExit(os.environ['NCBI_API_KEY'])\n", encoding="utf-8")
        other = self.root / "second"
        other.mkdir()
        self.invoke("--project", str(other), installer=installer, code=2)
        self.assertTrue((other / SKILL / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
