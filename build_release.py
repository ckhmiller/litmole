"""Build or verify the cite-it release from an explicit list of public files."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

from link_skill import NAME, REQUIRED_FILES, SOURCE, VERSION


ROOT = Path(__file__).resolve().parent
PREFIX = f"cite-it-{VERSION}"
INSTALLER_FILES = ("install.py", "link_skill.py")
REPOSITORY_FILES = (
    ".gitattributes",
    ".gitignore",
    ".github/workflows/ci.yml",
    "AGENTS.md",
    "README.md",
    "README.en.md",
    "INSTALL.md",
    "RELEASE.md",
    "build_release.py",
    "tests/test_continuity.py",
    "tests/test_distribution.py",
    "tests/test_install.py",
    "tests/test_link_skill.py",
    "tests/test_lit.py",
    "tests/test_research.py",
)


def read_public(path):
    if not path.is_file() or path.resolve() != path:
        raise ValueError(f"Missing or redirected release file: {path}")
    return path.read_bytes()


def archive(files):
    # Store uncompressed so the exact bytes do not depend on the zlib version.
    buffer = BytesIO()
    with ZipFile(buffer, "w") as package:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            package.writestr(info, data)
    return buffer.getvalue()


def artifacts():
    skill = {f"{NAME}/{item}": read_public(SOURCE / item) for item in REQUIRED_FILES}
    shared = {f".agents/skills/{name}": data for name, data in skill.items()}
    shared.update({name: read_public(ROOT / name) for name in INSTALLER_FILES})
    shared["LICENSE"] = read_public(ROOT / "LICENSE")
    if shared["LICENSE"] != skill[f"{NAME}/LICENSE"]:
        raise ValueError("The packaged skill and the repository must use the same license")
    installer = {**shared, "__main__.py": b"from install import main\nraise SystemExit(main())\n"}
    source = shared | {name: read_public(ROOT / name) for name in REPOSITORY_FILES}
    packages = {
        f"{NAME}.zip": archive(skill),
        f"{PREFIX}.pyz": archive(installer),
        f"{PREFIX}-source.zip": archive({f"{PREFIX}/{name}": data for name, data in source.items()}),
    }
    packages["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(packages.items())
    ).encode("ascii")
    return packages


def build(output: Path) -> tuple[Path, ...]:
    packages = artifacts()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as directory:
        staging = Path(directory)
        for name, data in packages.items():
            (staging / name).write_bytes(data)
        for name in packages:
            (staging / name).replace(output / name)
    return tuple(output / name for name in packages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "output", help="release directory")
    parser.add_argument("--check", action="store_true", help="compare all release files without writing")
    args = parser.parse_args()
    try:
        if args.check:
            for name, expected in artifacts().items():
                path = args.output / name
                if not path.is_file() or path.read_bytes() != expected:
                    parser.exit(1, f"Missing or outdated: {path}\n")
            print(f"Verified {PREFIX}")
        else:
            for path in build(args.output):
                print(path)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Release failed: {error}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
