"""为指定项目链接本仓库的 LitMole 技能。仅修改指定项目。"""

import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import sys
from uuid import uuid4


NAME = "litmole"
VERSION = "1.2.0"
SOURCE = Path(__file__).resolve().parent / ".agents" / "skills" / NAME
REQUIRED_FILES = (
    "SKILL.md",
    "LICENSE",
    "agents/openai.yaml",
    "scripts/lit.py",
    "scripts/research.py",
    "references/research-workflow.md",
    "references/fulltext-access.md",
)


@contextmanager
def staging_directory(parent):
    # Windows preserves ACLs on rename. Inherit the destination directory's ACL
    # instead of moving files out of an owner-only TemporaryDirectory.
    root = parent.resolve(strict=True)
    staging = root / f".{NAME}-{uuid4().hex}"
    staging.mkdir()
    try:
        yield staging
    finally:
        if staging.resolve() == staging and staging.parent == root:
            shutil.rmtree(staging)


def create_link(dest):
    try:
        dest.symlink_to(SOURCE, target_is_directory=True)
    except OSError as exc:
        # Windows 普通用户常无创建符号链接的权限。仅在这种情况下使用目录联接。
        if getattr(exc, "winerror", None) != 1314:
            raise
        try:
            from _winapi import CreateJunction
        except ImportError:
            raise OSError("当前 Python 无法创建目录联接，请使用 Windows 版 CPython 3.12") from exc
        CreateJunction(str(SOURCE), str(dest))


def project_destination(path):
    """Resolve a project-scoped skill path without creating any directories."""
    if not path.strip():
        raise ValueError("项目路径不能为空")
    project = Path(path).expanduser().resolve(strict=True)
    if not project.is_dir():
        raise ValueError("请指定已有的项目目录")
    if project == project.parent or project == Path.home().resolve():
        raise ValueError("请选择具体项目，不能使用磁盘根目录或用户主目录")
    if project == SOURCE or SOURCE in project.parents or any(
        p.name == NAME and p.parent.name == "skills" and p.parent.parent.name == ".agents"
        for p in (project, *project.parents)
    ):
        raise ValueError("项目位于技能源目录内，会形成循环链接，未修改")

    parent = project / ".agents" / "skills"
    for directory in (parent.parent, parent):
        if directory.resolve() != directory:
            raise ValueError(f"上级目录已重定向，未修改 {directory}")
    return parent / NAME


def configure(path, check):
    dest = project_destination(path)
    if os.path.lexists(dest):
        if dest.is_dir() and dest.samefile(SOURCE):
            print(f"已就绪  {dest}")
            return
        if dest.is_dir() and dest.resolve() == dest and (dest / "SKILL.md").is_file():
            raise FileExistsError(f"已存在独立安装的技能，未覆盖 {dest}。--check 仅验证本机共享链接")
        raise FileExistsError(f"存在同名文件、目录或其他链接，未覆盖 {dest}")
    if check:
        raise ValueError(f"尚未配置 {dest}")

    dest.parent.mkdir(parents=True, exist_ok=True)
    create_link(dest)
    if not dest.samefile(SOURCE):
        raise OSError(f"链接目标核验失败 {dest}")
    print(f"已创建  {dest} -> {SOURCE}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projects", nargs="+", metavar="项目目录", help="可指定多个项目，用 . 表示当前目录")
    parser.add_argument("--check", action="store_true", help="仅验证本机共享链接，不检查 ZIP 独立安装，不创建目录")
    args = parser.parse_args()
    for item in REQUIRED_FILES:
        if not (SOURCE / item).is_file():
            parser.error(f"缺少 {SOURCE / item}，请把本脚本放在文献调研项目根目录")
    failed = False
    for path in args.projects:
        try:
            configure(path, args.check)
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"{path}  {exc}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
