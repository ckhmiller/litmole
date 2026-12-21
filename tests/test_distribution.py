"""校验可分发文件、可重复构建、独立解压及存档位置。"""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import build_release
from link_skill import NAME, REQUIRED_FILES, SOURCE, VERSION


class Distribution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output = Path(cls.enterClassContext(TemporaryDirectory())) / "release"
        cls.prefix = f"{NAME}-{VERSION}"
        build_release.build(cls.output)

    def test_installation_links_and_filenames_match_release(self):
        for name in ("README.md", "README.en.md", "INSTALL.md", "RELEASE.md"):
            with self.subTest(document=name):
                doc = (build_release.ROOT / name).read_text(encoding="utf-8")
                tags = re.findall(rf"/{NAME}/(?:blob|tree|releases/(?:download|tag))/(v[\w.-]+)", doc)
                self.assertEqual(set(tags), {f"v{VERSION}"})
                installers = re.findall(rf"{NAME}-[\w.-]+\.pyz", doc)
                self.assertEqual(set(installers), {f"{self.prefix}.pyz"})
                if name == "RELEASE.md":
                    self.assertIn(f"{self.prefix}-source.zip", doc)

    def test_release_contents_and_checksums(self):
        expected = {f"{NAME}.zip", f"{self.prefix}.pyz", f"{self.prefix}-source.zip"}
        self.assertEqual({p.name for p in self.output.iterdir()}, expected | {"SHA256SUMS"})
        checksums = (self.output / "SHA256SUMS").read_bytes().decode("ascii")
        for name in sorted(expected):
            digest = sha256((self.output / name).read_bytes()).hexdigest()
            self.assertIn(f"{digest}  {name}\n", checksums)
        self.assertEqual(len(checksums.splitlines()), len(expected))

        root = Path(__file__).resolve().parents[1]
        common = {f".agents/skills/{NAME}/{p}" for p in REQUIRED_FILES}
        common.update({"link_skill.py", "install.py", "LICENSE"})
        with ZipFile(self.output / f"{self.prefix}.pyz") as installer:
            self.assertCountEqual(installer.namelist(), common | {"__main__.py"})
            for name in common:
                self.assertEqual(installer.read(name), (root / name).read_bytes())
        public = common | set(build_release.REPOSITORY_FILES)
        with ZipFile(self.output / f"{self.prefix}-source.zip") as source:
            self.assertCountEqual(source.namelist(), [f"{self.prefix}/{p}" for p in public])
            for name in public:
                self.assertEqual(source.read(f"{self.prefix}/{name}"), (root / name).read_bytes())

    def test_clean_rebuild_ignores_private_files_and_check_is_read_only(self):
        with TemporaryDirectory() as temp:
            with ZipFile(self.output / f"{self.prefix}-source.zip") as source:
                source.extractall(temp)
            root = Path(temp) / self.prefix
            output = root / "release files"
            for name in (".env", "output/pdf/private.pdf", "tests/test_private.py",
                         f".agents/skills/{NAME}/scripts/institution.json",
                         f".agents/skills/{NAME}/scripts/fallbacks.json"):
                private = root / name
                private.parent.mkdir(parents=True, exist_ok=True)
                private.write_text("private fixture", encoding="utf-8")
            command = [sys.executable, "-B", "build_release.py", "--output", str(output)]
            subprocess.check_output(command, cwd=root, timeout=15)
            self.assertCountEqual([p.name for p in output.iterdir()], [p.name for p in self.output.iterdir()])
            for reference in self.output.iterdir():
                self.assertEqual((output / reference.name).read_bytes(), reference.read_bytes(), reference.name)
            subprocess.check_output([*command, "--check"], cwd=root, timeout=15)
            stale = output / f"{NAME}.zip"
            stale.write_bytes(b"stale")
            result = subprocess.run([*command, "--check"], cwd=root, capture_output=True, timeout=15)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(stale.name.encode(), result.stderr)
            self.assertEqual(stale.read_bytes(), b"stale")

    def test_zip_contents_and_independent_install(self):
        package = self.output / (NAME + ".zip")
        with TemporaryDirectory() as project, ZipFile(package) as archive:
            root = Path(project).resolve()
            install = root / ".agents" / "skills"
            self.assertCountEqual(archive.namelist(), [f"{NAME}/{p}" for p in REQUIRED_FILES])
            for relative in REQUIRED_FILES:
                self.assertEqual(archive.read(f"{NAME}/{relative}"), (SOURCE / relative).read_bytes())
            archive.extractall(install)
            cli = install / NAME / "scripts" / "research.py"

            def invoke(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable, "-B", str(cli), *args], cwd=root, timeout=15).decode("utf-8"))

            run = invoke("init", "安装测试", "--goal", "检查独立安装")
            self.assertEqual(Path(run["path"]), root / "文献调研" / run["topic"] / run["id"])
            self.assertEqual(invoke("resume")["id"], run["id"])
            self.assertEqual(invoke("check")["issues"], [])
            self.assertFalse((install / NAME / "文献调研").exists())


if __name__ == "__main__":
    unittest.main()
