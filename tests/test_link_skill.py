"""共享链接只在临时项目中测试。"""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import link_skill


class LinkSkillTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.repo = self.root / "技能项目"
        self.project = self.root / "科研项目 A"
        self.project.mkdir()
        subdir = Path(".agents", "skills", link_skill.NAME)
        self.source = self.repo / subdir
        self.dest = self.project / subdir
        for relative in link_skill.REQUIRED_FILES:
            file = self.source / relative
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("fixture", encoding="utf-8")
        source = patch.object(link_skill, "SOURCE", self.source)
        source.start()
        self.addCleanup(source.stop)

    def test_source_project_and_shared_link_are_idempotent(self):
        with redirect_stdout(StringIO()):
            link_skill.configure(str(self.repo), check=True)
            link_skill.configure(str(self.project), check=False)
            link_skill.configure(str(self.project), check=False)
            link_skill.configure(str(self.project), check=True)
        self.assertTrue(self.dest.samefile(self.source))

    def test_check_does_not_install(self):
        with self.assertRaisesRegex(ValueError, "尚未配置"):
            link_skill.configure(str(self.project), check=True)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_no_recursion_in_source_or_subdirectory(self):
        for path in [self.source, self.source / "scripts"]:
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "循环链接"):
                link_skill.configure(str(path), check=False)
            self.assertFalse((path / ".agents").exists())

    def test_redirected_parent_is_rejected(self):
        link_skill.create_link(self.project / ".agents")
        with self.assertRaisesRegex(ValueError, "重定向"):
            link_skill.configure(str(self.project), check=False)
        self.assertFalse((self.source / "skills").exists())

    def test_independent_install_is_left_intact(self):
        self.dest.mkdir(parents=True)
        marker = self.dest / "SKILL.md"
        marker.write_text("独立版本", encoding="utf-8")
        for check in [False, True]:
            with self.subTest(check=check), self.assertRaisesRegex(FileExistsError, "独立安装"):
                link_skill.configure(str(self.project), check)
        self.assertEqual(marker.read_text(encoding="utf-8"), "独立版本")

    def test_preexisting_file_is_not_replaced(self):
        self.dest.parent.mkdir(parents=True)
        self.dest.write_bytes(b"data")
        with self.assertRaises(FileExistsError):
            link_skill.configure(str(self.project), check=False)
        self.assertEqual(self.dest.read_bytes(), b"data")

    def test_incomplete_skill_does_not_install(self):
        with patch.object(sys, "argv", ["link_skill.py", str(self.project)]):
            for relative in link_skill.REQUIRED_FILES:
                item = self.source / relative
                item.unlink()
                error = StringIO()
                with self.subTest(missing=relative), redirect_stderr(error), self.assertRaises(SystemExit):
                    link_skill.main()
                self.assertIn(str(item), error.getvalue())
                item.write_text("fixture", encoding="utf-8")
        self.assertEqual(list(self.project.iterdir()), [])
