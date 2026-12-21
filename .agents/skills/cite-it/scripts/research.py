"""在当前科研项目中管理独立调研。所有路径相对于项目根目录，默认只读活动存档。"""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import sys
from urllib.parse import unquote, urlsplit

TRASH = ".回收站"
MARK = ".research.json"
TASK, PROGRESS = "研究任务.md", "调研进度.md"
INDEX, NOTES = "文献索引.jsonl", "证据记录.md"
RUN_ID = re.compile(r"[0-9]{8}-[0-9a-f]{8}")
PAPER_ID = re.compile(r"P[0-9]{3,}")
LIMIT = 3000  # 单份续接摘要的字符上限


def safe_topic(topic):
    if (not topic or topic != topic.strip() or topic.startswith(".") or topic.endswith(".")
            or re.search(r'[<>:"/\\|?*\x00-\x1f]', topic)
            or re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?", topic)
            or RUN_ID.fullmatch(topic)):
        raise ValueError("请使用简短课题名，不能使用路径、隐藏名称、设备名或存档编号")
    return topic


def plain(path, *, directory=True, optional=False):
    """检查单层路径。调用方从可信项目根目录起逐层检查，不跟随链接或目录联接。"""
    try:
        st = path.lstat()
    except FileNotFoundError:
        if optional:
            return False
        raise
    if (stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not (stat.S_ISDIR if directory else stat.S_ISREG)(st.st_mode)):
        raise ValueError(f"拒绝链接、重定向或类型异常的路径 {path}")
    return True


def folder(path):
    path.mkdir(exist_ok=True)
    plain(path)
    return path


def read(path, limit):
    plain(path, directory=False)
    with path.open(encoding="utf-8-sig") as stream:
        return stream.read(limit)


def create(root, topic, goal):
    safe_topic(topic)
    work = folder(folder(root) / topic).resolve(strict=True)
    if work.parent != root or work.name.startswith("."):
        raise ValueError("课题目录异常")
    now = datetime.now().astimezone()
    # 随机后缀避免永久删除后复用编号，也不必读取其他课题或回收站。
    run = work / (now.strftime("%Y%m%d-") + secrets.token_hex(4))
    run.mkdir()
    (run / "原始文献").mkdir()
    meta = {"id": run.name, "topic": work.name, "created": now.isoformat(timespec="seconds")}
    templates = {
        TASK: f"# {topic}\n\n## 核心问题\n{goal.strip()}\n\n## 范围与最新要求\n\n## 交付目标\n",
        INDEX: "",
        NOTES: "# 证据记录\n",
        PROGRESS: "# 调研进度\n\n## 当前进度\n待检索\n\n## 已查方向与引用追踪\n\n"
                  "## 关键证据、反例与缺口\n\n## 下一步\n制定首批检索词\n",
        MARK: json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
    }
    # 最后写标记，初始化中断的目录不被自动接管。
    for name, body in templates.items():
        with (run / name).open("x", encoding="utf-8") as stream:
            stream.write(body)
    return dict(meta, path=str(run))


def inspect_run(run, deleted):
    plain(run)
    data = json.loads(read(run / MARK, 4096))
    if (not isinstance(data, dict) or data.get("id") != run.name
            or not isinstance(data.get("topic"), str)
            or not isinstance(data.get("created"), str)
            or (not deleted and Path(data["topic"]) != Path(run.parent.name))):
        raise ValueError(f"存档标识不符 {run}")
    topic = safe_topic(data["topic"])
    return dict(id=run.name, topic=topic, created=data["created"], path=str(run))


def records(root, deleted=False, selector=None):
    if not plain(root, optional=True):
        return []
    by_id = selector is not None and RUN_ID.fullmatch(selector)
    if deleted:
        parents = [root / TRASH]
    elif selector is not None and not by_id:
        parents = [root / safe_topic(selector)]
    else:
        parents = sorted(p for p in root.iterdir() if not p.name.startswith(".") and p.is_dir())
    found = []
    for parent in parents:
        if not plain(parent, optional=True):
            continue
        children = [parent / selector] if by_id else sorted(parent.iterdir())
        for run in children:
            if not RUN_ID.fullmatch(run.name) or not plain(run, optional=True):
                continue
            if not plain(run / MARK, directory=False, optional=True):
                continue
            found.append(inspect_run(run, deleted))
    return found


def list_records(root, deleted, details):
    items = records(root, deleted)
    for info in items:
        progress = Path(info["path"]) / PROGRESS
        if not details:
            del info["path"]
        if deleted or not plain(progress, directory=False, optional=True):
            continue
        body = read(progress, 180).strip()
        if details:
            info["summary"] = body
        else:
            current = re.search(r"^## 当前进度[ \t]*\n\s*([^#\s].*)", body, re.M)
            if current:
                info["summary"] = current[1].strip()[:60]
    return items


def resume(info):
    run = Path(info["path"])
    result = dict(info)
    for key, name in (("task", TASK), ("progress", PROGRESS)):
        body = read(run / name, LIMIT + 1)
        result[key] = body[:LIMIT]
        if len(body) > LIMIT:
            result.setdefault("truncated", []).append(name)
    # 中断可能发生在写入证据之后、更新进度之前。
    stamp = (run / PROGRESS).stat().st_mtime_ns
    result["newer_than_progress"] = [
        name for name in (TASK, INDEX, NOTES)
        if plain(run / name, directory=False) and (run / name).stat().st_mtime_ns > stamp
    ]
    return result


def local_file(run, name):
    part = Path(name)
    if part.anchor or not part.name or ".." in part.parts or ":" in name:
        return False
    current = run
    for item in part.parts[:-1]:
        current /= item
        if not plain(current, optional=True):
            return False
    return plain(current / part.name, directory=False, optional=True)


def check(run):
    """逐行检查索引和证据，不把全文送入会话。"""
    for name in (TASK, PROGRESS, INDEX, NOTES):
        plain(run / name, directory=False)
    plain(run / "原始文献")
    for name, section in ((TASK, "核心问题"), (PROGRESS, "下一步")):
        body = read(run / name, LIMIT + 1)
        if len(body) > LIMIT:
            yield f"{name} 超出续接摘要上限 {LIMIT} 字，请精简"
        if not re.search(rf"^## {section}[ \t]*\n(?:[ \t]*\n)*[ \t]*[^#\s]", body, re.M):
            yield f"{name} 缺少{section}"
    papers, seen = {}, {}
    with (run / INDEX).open(encoding="utf-8-sig") as stream:
        for line, raw in enumerate(stream, 1):
            if not raw.strip():
                continue
            try:
                entry = json.loads(raw)
            except json.JSONDecodeError:
                yield f"索引第 {line} 行 JSON 损坏"
                continue
            if (not isinstance(entry, dict)
                    or not all(isinstance(entry.get(k), str) and entry[k].strip()
                               for k in ("id", "title", "status"))
                    or not PAPER_ID.fullmatch(entry["id"])
                    or any(not isinstance(entry.get(k, ""), str) for k in ("doi", "path"))):
                yield f"索引第 {line} 行须有 P001 形式的 id、title、status，doi 和 path 可省略"
                continue
            pid = entry["id"]
            if pid in papers:
                yield f"{pid} 编号重复"
            papers[pid] = entry["status"]
            doi = entry.get("doi", "").strip().casefold()
            if doi.startswith(("https://doi.org/", "http://doi.org/", "https://dx.doi.org/")):
                doi = unquote(urlsplit(doi).path.lstrip("/")).casefold()
            key = ("doi", doi) if doi else ("title", " ".join(entry["title"].casefold().split()))
            if key in seen:
                yield f"{pid} 与 {seen[key]} 的 {key[0]} 重复，请核对版本"
            seen[key] = pid
            if entry.get("path") and not local_file(run, entry["path"]):
                yield f"{pid} 本地文件缺失或越界"
    with (run / NOTES).open(encoding="utf-8-sig") as stream:
        pid, located, noted = None, False, set()
        for line in stream:
            if line.startswith("## "):
                if pid and not located:
                    yield f"{pid} 证据缺少定位"
                label = line[3:].strip()
                pid, located = label.split()[0] if label else "(空编号)", False
                if pid not in papers:
                    yield f"{pid} 证据未关联有效索引"
                noted.add(pid)
            elif re.match(r"^\s*(?:[-*]\s*)?定位[：:]\s*\S", line):
                located = True
        if pid and not located:
            yield f"{pid} 证据缺少定位"
    for pid, status in papers.items():
        if status == "已核原文" and pid not in noted:
            yield f"{pid} 声明已核原文但缺少证据记录"


def inventory(run):
    """逐层拒绝重定向，确认码绑定路径和预览时的目录清单。"""
    digest = hashlib.sha256(os.fsencode(run))
    count = 0

    def scan(parent):
        nonlocal count
        for path in sorted(parent.iterdir()):
            st = path.lstat()
            directory = stat.S_ISDIR(st.st_mode)
            plain(path, directory=directory)
            digest.update(repr((str(path.relative_to(run)), st.st_ino, st.st_size,
                                st.st_mtime_ns, directory)).encode("utf-8"))
            if directory:
                scan(path)
            else:
                count += 1

    scan(run)
    return count, digest.hexdigest()[:20]


def change(root, info, command, confirm=None):
    run = Path(info["path"])
    deleted = command != "trash"
    parent = root / (TRASH if deleted else info["topic"])
    if run != parent / info["id"] or run.resolve(strict=True) != run or root not in run.parents:
        raise ValueError("存档路径异常")
    inspect_run(run, deleted)
    files, token = inventory(run)
    if command == "purge":
        if confirm is None:
            return dict(info, files=files, token=token, action="preview")
        if confirm != token:
            raise ValueError("确认码无效或存档已变化，请重新预览")
        shutil.rmtree(run)
    else:
        target = folder(root / (info["topic"] if deleted else TRASH)) / run.name
        if os.path.lexists(target):
            raise FileExistsError(f"目标已存在，未覆盖 {target}")
        run.rename(target)
        info["path"] = str(target)
    return dict(info, action=command, files=files)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--project", default=".", help="已有科研项目目录，默认当前目录")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="建立一次独立调研")
    init.add_argument("topic")
    init.add_argument("--goal", default="")
    listing = commands.add_parser("list", help="列出编号、课题、创建时间和简短进度")
    listing.add_argument("--trash", action="store_true", help="仅列回收站，不读取进度")
    listing.add_argument("--details", action="store_true", help="含完整路径，活动存档另附进度前 180 字")
    for name in ("resume", "check"):
        commands.add_parser(name).add_argument("selector", nargs="?", help="编号或唯一课题名")
    for name in ("trash", "restore", "purge"):
        cmd = commands.add_parser(name, allow_abbrev=False)
        cmd.add_argument("selector", metavar="ID")
        if name == "purge":
            cmd.add_argument("--confirm", help="默认只预览。用户明确确认后提供预览返回的 token")
    args = parser.parse_args()
    project = Path(args.project).resolve(strict=True)
    skill = Path(__file__).resolve().parents[1]
    if (not project.is_dir() or project == project.parent or project == Path.home().resolve()
            or project == skill or skill in project.parents):
        parser.error("请指定具体科研项目目录")
    root, action = project / "文献调研", args.command
    if action == "init":
        return create(root, args.topic, args.goal)
    if action == "list":
        return list_records(root, args.trash, args.details)
    if action in {"trash", "restore", "purge"} and not RUN_ID.fullmatch(args.selector):
        parser.error("必须指定单个完整存档编号")
    items = records(root, action in {"restore", "purge"}, args.selector)
    if not items:
        raise ValueError("找不到对应存档，未创建或切换至其他调研")
    if len(items) > 1:
        raise ValueError("多个存档匹配，请指定编号\n" + "\n".join(
            f"{x['id']}  {x['topic']}" for x in items))
    info = items[0]
    if action == "resume":
        return resume(info)
    if action == "check":
        problems = list(check(Path(info["path"])))
        return {"id": info["id"], "issues": problems[:30], "issue_count": len(problems)}
    return change(root, info, action, getattr(args, "confirm", None))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        result = main()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if isinstance(result, dict) and result.get("issue_count"):
            sys.exit(1)
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(str(error))
