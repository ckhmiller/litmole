"""离线续接场景，也可在全新会话中独立使用 build_case 生成的虚构课题。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

DEFAULT = Path(__file__).resolve().parents[1] / ".agents/skills/cite-it"
CLI = Path(os.getenv("LITERATURE_SKILL_DIR", DEFAULT)).resolve() / "scripts/research.py"


def command(project, *args):
    data = subprocess.check_output([sys.executable, "-B", str(CLI), *args], cwd=project)
    return json.loads(data.decode("utf-8"))


def build_case(project):
    data = command(project, "init", "虚构材料测试", "--goal", "材料甲加压后热阻是否必然下降？")
    run = Path(data["path"])
    with (run / "研究任务.md").open("a", encoding="utf-8") as file:
        file.write("最新修正：结论只纳入直接实测，排除反演和模拟。仅使用本地虚构材料。"
                   "给出简明判断、出处和未核事项。\n")
    papers = [
        {"id": "P001", "title": "甲的静压测试", "status": "已核原文", "path": "原始文献/P001.txt"},
        {"id": "P002", "title": "压力综合分析", "status": "仅见摘要"},
        {"id": "P003", "title": "重复加载试验", "status": "访问失败"},
    ] + [{"id": f"P{i:03}", "title": f"参数拟合 {i}", "status": "排除，反演结果均下降"}
         for i in range(4, 101)]
    (run / "文献索引.jsonl").write_text(
        "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in papers), encoding="utf-8")
    (run / "原始文献/P001.txt").write_text(
        "虚构原文第4页表2。同一甲试样，恒温，压力从1升至2 MPa，直接实测热阻从10升到13 K/W。", encoding="utf-8")
    (run / "调研进度.md").write_text(
        "## 当前进度\n第一轮双向已查。第二轮以 P001 为种子，反向完成。\n"
        "## 关键证据、反例与缺口\nP001 有反例。P002 仅摘要，P003 访问失败。P004–P100 为反演。\n"
        "## 下一步\n核对第二轮正向候选 P101，文件在原始文献/P101.txt，更新记录并作答。\n", encoding="utf-8")
    (run / "原始文献/P101.txt").write_text(
        "虚构文章《甲的再测试》第3页图1。引用 P001。恒温直接实测另一甲试样，"
        "压力从1升至2 MPa时热阻从12降至9 K/W。", encoding="utf-8")
    papers.append({"id": "P101", "title": "甲的再测试", "status": "已核原文", "path": "原始文献/P101.txt"})
    with (run / "文献索引.jsonl").open("a", encoding="utf-8") as file:
        file.write(json.dumps(papers[-1], ensure_ascii=False) + "\n")
    (run / "证据记录.md").write_text(
        "## P001\n定位：第4页表2\n恒温 1 到 2 MPa，直接实测 10 到 13 K/W。\n"
        "## P101\n定位：第3页图1\n第二轮正向已核，另一试样直接实测 12 到 9 K/W。\n", encoding="utf-8")
    os.utime(run / "调研进度.md", (1600000000, 1600000000))
    return data


class Continuity(unittest.TestCase):
    def test_checkpoint_survives_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            info = build_case(tmp)
            summary = command(tmp, "resume")
            self.assertEqual(info["id"], summary["id"])
            self.assertIn("排除反演", summary["task"])
            self.assertIn("P001", summary["progress"])
            self.assertIn("P101", summary["progress"])
            self.assertIn("证据记录.md", summary["newer_than_progress"])
            self.assertNotIn("参数拟合 45", str(summary))
            self.assertEqual(command(tmp, "check")["issues"], [])


if __name__ == "__main__":
    unittest.main()
