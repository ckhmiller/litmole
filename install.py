"""Install or check cite-it in one research project. API probes are opt-in."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from link_skill import NAME, REQUIRED_FILES, SOURCE, VERSION, project_destination


def read_skill(root, relative):
    path = root / relative
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"Missing or redirected skill file: {relative}")
    return path.read_bytes()


def payload():
    """Use the same manifest for a checkout and a self-contained Python zipapp."""
    archive = getattr(__loader__, "archive", None)
    if archive:
        with ZipFile(archive) as package:
            return {p: package.read(f".agents/skills/{NAME}/{p}") for p in REQUIRED_FILES}
    return {p: read_skill(SOURCE, p) for p in REQUIRED_FILES}


def verify(dest, files):
    if dest.resolve() != dest or not dest.is_dir():
        raise FileExistsError(f"Expected an independent directory. Left unchanged: {dest}")
    for relative, data in files.items():
        if read_skill(dest, relative) != data:
            raise FileExistsError(f"Existing installation differs at {relative}. Left unchanged: {dest}")


def install(dest, files, check):
    if os.path.lexists(dest):
        verify(dest, files)
        return "verified"
    if check:
        raise FileNotFoundError(f"Not installed: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    # A failed copy must not leave a partially installed skill for Codex to discover.
    with TemporaryDirectory(dir=dest.parent) as temp:
        staged = Path(temp) / NAME
        for relative, data in files.items():
            path = staged / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        verify(staged, files)
        if os.path.lexists(dest):
            raise FileExistsError(f"Destination appeared during installation: {dest}")
        staged.rename(dest)
    verify(dest, files)
    return "installed"


def diagnostics(dest, online):
    # Never import from the target project or its PYTHONPATH when accessing credentials.
    command = [sys.executable, "-B", "-P", str(dest / "scripts" / "lit.py"), "doctor"]
    if online:
        command.append("--online")
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    result = subprocess.run(command, env=env, capture_output=True, stdin=subprocess.DEVNULL,
                            timeout=75, check=True)
    return json.loads(result.stdout)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"cite-it {VERSION}")
    parser.add_argument("--project", default=".", help="existing project directory (default: current)")
    parser.add_argument("--check", action="store_true", help="verify without installing or overwriting")
    parser.add_argument("--online", action="store_true", help="test a fixed query on each API")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.exit(1, "cite-it requires Python 3.11 or newer.\n")
    try:
        dest = project_destination(args.project)
        status = install(dest, payload(), args.check)
    except (BadZipFile, KeyError, OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"cite-it: {exc}\n")
    try:
        report = diagnostics(dest, args.online)
    except (OSError, subprocess.SubprocessError, ValueError):
        parser.exit(2, "Skill files verified. API diagnostics failed. Run lit.py doctor separately.\n")
    print(json.dumps({"version": VERSION, "skill": NAME, "location": str(dest),
                      "installation": status, **report}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
