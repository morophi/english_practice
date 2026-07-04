#!/usr/bin/env python3
import os
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
PACKAGE_NAME = "EnglishBlankPractice-windows.zip"

INCLUDE_FILES = [
    "실행전 읽어보세요.md",
    "server.py",
    ".env.example",
    "README.md",
    "README_WINDOWS.md",
    "사용설명서_WINDOWS.md",
    "install_windows.bat",
    "setup_env.ps1",
    "run_windows.bat",
]

INCLUDE_DIRS = [
    "static",
]


def add_file(package, path):
    package.write(path, path.relative_to(ROOT))


def main():
    DIST.mkdir(exist_ok=True)
    package_path = DIST / PACKAGE_NAME
    if package_path.exists():
        package_path.unlink()

    with zipfile.ZipFile(package_path, "w", zipfile.ZIP_DEFLATED) as package:
        for name in INCLUDE_FILES:
            path = ROOT / name
            if path.exists():
                add_file(package, path)

        for dirname in INCLUDE_DIRS:
            base = ROOT / dirname
            for folder, _, files in os.walk(base):
                for filename in files:
                    path = Path(folder) / filename
                    add_file(package, path)

    print(package_path)


if __name__ == "__main__":
    main()
