"""Exercise the archive CLI in isolated projects, without user data or network."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


DEFAULT_SKILL = Path(__file__).resolve().parents[1] / ".agents/skills/cite-it"
SCRIPT = Path(os.getenv("LITERATURE_SKILL_DIR", DEFAULT_SKILL)).resolve() / "scripts/research.py"


class ArchiveCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name).resolve() / "科研 项目"
        self.project.mkdir()
        self.root = self.project / "文献调研"

    def cli(self, *args, error=False):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args], cwd=self.project,
            capture_output=True, text=True, encoding="utf-8", timeout=15,
        )
        self.assertEqual(result.returncode != 0, error, (args, result.stderr, result.stdout))
        self.assertNotIn("Traceback", result.stderr)
        if not error or result.stdout:
            return json.loads(result.stdout)
        return result.stderr

    def init(self, topic="界面热阻", goal="只纳入直接实测"):
        info = self.cli("init", topic, "--goal", goal)
        folder = self.root / topic / info["id"]
        self.assertEqual(Path(info["path"]), folder)
        return info["id"], folder

    def test_independent_runs_and_ambiguous_resume(self):
        self.assertEqual(self.cli("list"), [])
        self.cli("resume", error=True)
        self.assertFalse(self.root.exists())
        first, _ = self.init()
        self.assertEqual(self.cli("resume", "界面热阻")["id"], first)
        second, _ = self.init(goal="只纳入反演数据")
        self.assertNotEqual(first, second)
        self.assertEqual({x["id"] for x in self.cli("list")}, {first, second})
        for selector in ((), ("界面热阻",)):
            message = self.cli("resume", *selector, error=True)
            self.assertIn(first, message)
            self.assertIn(second, message)
        self.assertIn("直接实测", self.cli("resume", first)["task"])
        self.assertIn("反演数据", self.cli("resume", second)["task"])

    def test_compact_list_and_optional_details(self):
        run, folder = self.init()
        progress = "# 调研进度\n\n## 当前进度\n\n第二轮追踪 " + "待核" * 100
        (folder / "调研进度.md").write_text(progress, encoding="utf-8")
        item, = self.cli("list")
        self.assertEqual(set(item), {"id", "topic", "created", "summary"})
        self.assertEqual((item["id"], item["topic"]), (run, folder.parent.name))
        self.assertTrue(item["summary"].startswith("第二轮追踪"))
        self.assertLessEqual(len(item["summary"]), 60)
        self.assertEqual(self.cli("list", "--details"),
                         [dict(item, path=str(folder), summary=progress[:180])])

        self.cli("trash", run)
        deleted = self.root / ".回收站" / run
        metadata = {k: item[k] for k in ("id", "topic", "created")}
        self.assertEqual(self.cli("list", "--trash"), [metadata])
        self.assertEqual(self.cli("list", "--trash", "--details"),
                         [dict(metadata, path=str(deleted))])

    def test_ambiguous_selection_does_not_read_progress(self):
        first, folder = self.init()
        second, _ = self.init()
        # Invalid UTF-8 in a candidate must not block selection by metadata.
        (folder / "调研进度.md").write_bytes(b"\xff")
        for command in ("resume", "check"):
            with self.subTest(command=command):
                message = self.cli(command, error=True)
                self.assertIn(first, message)
                self.assertIn(second, message)

    def test_resume_flags_interruption_without_loading_all_evidence(self):
        run, folder = self.init()
        self.assertEqual(self.cli("resume")["newer_than_progress"], [])
        progress = folder / "调研进度.md"
        progress.write_text("## 下一步\n第二轮只缺正向追踪", encoding="utf-8")
        os.utime(progress, (1600000000, 1600000000))
        notes = folder / "证据记录.md"
        notes.write_text("## P001\n定位：表 2\n" + "只在证据中出现的内容\n" * 500, encoding="utf-8")
        result = self.cli("resume")
        self.assertEqual(result["id"], run)
        self.assertIn("正向追踪", result["progress"])
        self.assertIn(notes.name, result["newer_than_progress"])
        self.assertNotIn("只在证据中出现", str(result))

    def test_trash_restore_collision_and_no_resurrection(self):
        run, folder = self.init()
        other, _ = self.init()
        paper = folder / "原始文献" / "a.pdf"
        paper.write_bytes(b"local copy")
        self.cli("trash", run)
        deleted = self.root / ".回收站" / run
        self.assertTrue(deleted.is_dir())
        self.assertEqual([r["id"] for r in self.cli("list")], [other])
        self.assertEqual([r["id"] for r in self.cli("list", "--trash")], [run])
        self.cli("resume", run, error=True)
        self.assertFalse(folder.exists())
        folder.mkdir()
        self.cli("restore", run, error=True)
        self.assertTrue(deleted.is_dir())
        folder.rmdir()
        self.cli("restore", run)
        self.assertEqual(paper.read_bytes(), b"local copy")
        self.assertEqual(self.cli("list", "--trash"), [])

    def test_purge_requires_current_preview_and_only_deletes_one_run(self):
        run, _ = self.init()
        other, _ = self.init()
        outside = self.project / "外部原文.pdf"
        outside.write_bytes(b"external")
        self.cli("purge", run, error=True)
        self.cli("trash", run)
        self.cli("trash", other)
        preview = self.cli("purge", run)
        deleted = self.root / ".回收站" / run
        self.assertEqual(Path(preview["path"]), deleted)
        self.assertEqual(preview["files"], sum(p.is_file() for p in deleted.rglob("*")))
        self.cli("purge", other, "--confirm", preview["token"], error=True)
        (deleted / "后来新增.txt").write_bytes(b"new")
        self.cli("purge", run, "--confirm", preview["token"], error=True)
        self.cli("purge", run, "--confirm", self.cli("purge", run)["token"])
        self.assertFalse(deleted.exists())
        self.assertEqual([r["id"] for r in self.cli("list", "--trash")], [other])
        self.assertEqual(outside.read_bytes(), b"external")

    def test_rejects_unsafe_paths_and_non_id_removal(self):
        run, folder = self.init()
        for topic in ("..", ".回收站", "../越界", str(self.project), run):
            self.cli("init", topic, error=True)
        for name in ("界面热阻", "..", str(folder)):
            self.cli("trash", name, error=True)
        self.assertTrue(folder.is_dir())

    def test_resume_bounded_and_missing_goal(self):
        run, folder = self.init(goal="")
        self.assertIn("核心问题", str(self.cli("check", run, error=True)))
        (folder / "研究任务.md").write_text("## 核心问题\n" + "材料" * 3500, encoding="utf-8")
        state = self.cli("resume", run)
        self.assertEqual(state["truncated"], ["研究任务.md"])
        self.assertEqual(len(state["task"]), 3000)
        self.assertIn("精简", str(self.cli("check", run, error=True)))

    def test_rejects_redirected_recycle_bin(self):
        run, folder = self.init()
        external = self.project / "独立文件夹"
        external.mkdir()
        link = self.root / ".回收站"
        if os.name == "nt":
            from _winapi import CreateJunction
            CreateJunction(str(external), str(link))
        else:
            link.symlink_to(external, target_is_directory=True)
        self.cli("trash", run, error=True)
        self.assertTrue(folder.exists())
        self.assertEqual(list(external.iterdir()), [])

    def test_restore_revalidates_destination_from_archive_metadata(self):
        run, _ = self.init()
        self.cli("trash", run)
        marker = self.root / ".回收站" / run / ".research.json"
        data = json.loads(marker.read_text(encoding="utf-8"))
        data["topic"] = "../越界"
        marker.write_text(json.dumps(data), encoding="utf-8")
        self.cli("restore", run, error=True)
        self.assertTrue(marker.exists())
        self.assertFalse((self.project / "越界").exists())

    def test_rejects_nested_symlink_or_junction(self):
        run, folder = self.init()
        external = self.project / "共享原文"
        external.mkdir()
        link = folder / "原始文献" / "跳转"
        if os.name == "nt":
            from _winapi import CreateJunction
            CreateJunction(str(external), str(link))
        else:
            link.symlink_to(external, target_is_directory=True)
        self.cli("trash", run, error=True)
        self.assertTrue(link.samefile(external))

    def test_check_reports_multiple_index_and_evidence_problems(self):
        run, folder = self.init()
        index, notes = folder / "文献索引.jsonl", folder / "证据记录.md"
        entry = dict(id="P001", title="Test", doi="10.1234/ABC", status="已核原文")
        index.write_text(json.dumps(entry) + "\n", encoding="utf-8")
        notes.write_text("## P001\n定位：第3页\n", encoding="utf-8")
        self.assertEqual(self.cli("check", run)["issues"], [])
        duplicate = dict(entry, id="P002", doi="https://doi.org/10.1234/abc", path="缺失.pdf")
        with index.open("a", encoding="utf-8") as stream:
            stream.write("{broken\n" + json.dumps(duplicate) + "\n")
        notes.write_text("## P001\n缺少原页\n## P003\n定位：表1\n", encoding="utf-8")
        issues = "\n".join(self.cli("check", run, error=True)["issues"])
        for text in ("JSON", "doi 重复", "本地文件", "缺少定位", "P003", "缺少证据记录"):
            self.assertIn(text, issues)


if __name__ == "__main__":
    unittest.main()
