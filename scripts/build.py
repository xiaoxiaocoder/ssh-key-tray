#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a distributable archive for the current platform.

The script is the single place where packaging decisions live:

* version comes from ``ssh_key_tray.__version__`` (one source of truth);
* the artifact tag comes from ``ssh_key_tray.platform_utils.get_platform_tag``;
* PyInstaller produces a one-file binary (a ``.app`` bundle on macOS);
* the binary is archived together with the docs and the license.

Result (written to ``dist/``)::

    ssh-key-tray-v<version>-<os>-<arch>.zip   (Windows, macOS)
    ssh-key-tray-v<version>-<os>-<arch>.tar.gz (Linux)

Usage::

    python scripts/build.py
    python scripts/build.py --debug   # keep console window for diagnosis
"""

from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from ssh_key_tray import __version__  # noqa: E402
from ssh_key_tray.platform_utils import get_platform_tag  # noqa: E402

DIST = ROOT / "dist"
BUILD_CACHE = ROOT / ".build" / "flet_client"
DOC_FILES = ("README.md", "README.zh-CN.md", "CHANGELOG.md", "LICENSE")


def _configure_output_encoding() -> None:
    """Keep Chinese messages readable in Git Bash / MSYS terminals.

    Windows Python defaults to the ANSI code page (cp936 on Chinese systems),
    but mintty expects UTF-8, so status lines turn into mojibake.  Native cmd
    and PowerShell keep the default because they render the ANSI code page
    correctly.
    """
    if os.name != "nt" or not os.environ.get("MSYSTEM"):
        return
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:
            pass


def _check_dependencies() -> None:
    """Fail early with an actionable message instead of a raw traceback.

    PyInstaller must be importable by the *same* interpreter running this
    script.  Different Python installs on one machine often have separate
    site-packages, which is a common source of build failures.
    """
    try:
        import PyInstaller  # noqa: F401
        import flet  # noqa: F401
        import flet_desktop  # noqa: F401
    except ImportError as exc:
        print(
            f"错误：当前 Python 解释器缺少打包依赖（{exc.name}）。\n"
            f"  解释器: {sys.executable}\n"
            "请先安装项目开发依赖，例如：\n"
            f'  "{sys.executable}" -m pip install -e ".[dev]"\n'
            "安装后重新运行本脚本。",
            file=sys.stderr,
        )
        raise SystemExit(1) from None


def _flet_client_archive() -> Path:
    """Download (once) the platform Flet desktop client for offline use.

    ``flet_desktop`` looks for this archive inside its package at runtime and
    extracts it to ``~/.flet/client`` on first launch.  Bundling it means the
    shipped exe never needs network access to show a dialog.
    """
    import flet_desktop

    artifact = flet_desktop.get_artifact_filename()
    target = BUILD_CACHE / artifact
    if target.is_file() and target.stat().st_size > 0:
        print(f"Flet client cached: {target}")
        return target

    version = flet_desktop.version.version
    default_url = f"https://github.com/flet-dev/flet/releases/download/v{version}/{artifact}"
    # FLET_CLIENT_URL is also understood by flet_desktop itself; useful when
    # GitHub assets are slow or a corporate mirror is required.
    url = os.environ.get("FLET_CLIENT_URL") or default_url
    print(f"Downloading Flet desktop client ({artifact}) ...", flush=True)
    BUILD_CACHE.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(target.suffix + ".part")
    try:
        with urllib.request.urlopen(url, timeout=300) as response, temp.open("wb") as out:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        temp.replace(target)
    except Exception as exc:
        temp.unlink(missing_ok=True)
        print(f"错误：无法下载 Flet 桌面客户端：{exc}", file=sys.stderr)
        raise SystemExit(1) from None
    return target


def _flet_client_fingerprint(archive: Path) -> Path:
    """Precompute the sidecar Flet uses to name its extracted-client cache.

    Without it, ``flet_desktop`` hashes the ~43 MB archive on every cold start
    of the one-file binary.
    """
    digest = hashlib.sha256()
    with archive.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    sidecar = archive.with_name(archive.name + ".sha256")
    sidecar.write_text(f"{digest.hexdigest()} {archive.stat().st_size}\n", encoding="ascii")
    return sidecar


def _check_output_unlocked(basename: str) -> None:
    """Warn clearly if a previous build's binary is still running/locked.

    On Windows a running tray app holds its ``.exe`` open, which makes
    PyInstaller fail with ``WinError 5 拒绝访问`` when it tries to overwrite
    the file.  Detecting this up front turns a confusing traceback into an
    actionable message.
    """
    if sys.platform != "win32":
        return
    output = DIST / f"{basename}.exe"
    if not output.exists():
        return
    try:
        with output.open("r+b"):
            pass
    except OSError:
        print(
            "错误：无法覆盖已存在的输出文件，可能被正在运行的程序占用：\n"
            f"  {output}\n"
            "请先退出正在运行的 SSH Key Tray（在系统托盘图标上点“退出”），\n"
            "或在任务管理器中结束 ssh-key-tray 相关进程，然后重新构建。",
            file=sys.stderr,
        )
        raise SystemExit(1) from None


def _run(command: list[str]) -> None:
    print("+", " ".join(str(part) for part in command), flush=True)
    try:
        subprocess.run([str(part) for part in command], cwd=ROOT, check=True)
    except subprocess.CalledProcessError as exc:
        print(
            f"\n错误：打包命令失败，退出码 {exc.returncode}。\n"
            "若提示“拒绝访问 / Permission denied”，请确认没有正在运行的 "
            "ssh-key-tray 进程占用 dist 目录中的 exe，退出后重试。",
            file=sys.stderr,
        )
        raise SystemExit(exc.returncode) from None


def _hidden_imports() -> list[str]:
    imports = [
        "pystray", "pyperclip", "PIL", "PIL.Image", "PIL.ImageDraw",
        # dialogs.py imports these lazily; make sure PyInstaller includes them.
        "flet", "flet_desktop",
    ]
    if sys.platform == "win32":
        imports.append("pystray._win32")
    elif sys.platform == "darwin":
        imports.append("pystray._darwin")
    else:
        imports.extend(["pystray._appindicator", "pystray._gtk"])
    return imports


def build_binary(basename: str, debug: bool, flet_archive: Path, fingerprint: Path) -> None:
    """Invoke PyInstaller to create the platform binary / bundle."""
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--name",
        basename,
        # Make ``src`` importable during analysis so the absolute import in
        # scripts/entrypoint.py resolves to the real package.
        "--paths",
        str(SRC),
    ]
    if not debug:
        # macOS turns this into a double-clickable .app bundle.
        command.append("--windowed")
    for module in _hidden_imports():
        command += ["--hidden-import", module]
    # Flet is a dataclass-heavy package with runtime data files; collect it all.
    command += ["--collect-all", "flet", "--collect-all", "flet_desktop"]
    # flet_desktop finds this archive next to its package and unpacks it once.
    command += ["--add-data", f"{flet_archive}{os.pathsep}flet_desktop/app"]
    command += ["--add-data", f"{fingerprint}{os.pathsep}flet_desktop/app"]
    command.append(str(ROOT / "scripts" / "entrypoint.py"))
    _run(command)


def package(basename: str) -> Path:
    """Archive the built binary with documentation; return the archive path."""
    system = get_platform_tag().split("-")[0]
    DIST.mkdir(exist_ok=True)
    docs = [ROOT / name for name in DOC_FILES if (ROOT / name).is_file()]

    if system == "windows":
        binary = DIST / f"{basename}.exe"
        archive = DIST / f"{basename}.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
            bundle.write(binary, arcname=binary.name)
            for doc in docs:
                bundle.write(doc, arcname=doc.name)
        return archive

    if system == "macos":
        app = DIST / f"{basename}.app"
        archive = DIST / f"{basename}.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
            for path in sorted(app.rglob("*")):
                if path.is_file():
                    bundle.write(path, arcname=str(path.relative_to(DIST)))
            for doc in docs:
                bundle.write(doc, arcname=doc.name)
        return archive

    binary = DIST / basename
    archive = DIST / f"{basename}.tar.gz"
    with tarfile.open(archive, "w:gz") as bundle:
        bundle.add(binary, arcname=binary.name)
        for doc in docs:
            bundle.add(doc, arcname=doc.name)
    return archive


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--debug",
        action="store_true",
        help="keep the console window attached (useful for diagnosing a build)",
    )
    args = parser.parse_args()

    _configure_output_encoding()
    _check_dependencies()

    tag = get_platform_tag()
    basename = f"ssh-key-tray-v{__version__}-{tag}"
    print(f"Building {basename} ...")
    _check_output_unlocked(basename)
    flet_archive = _flet_client_archive()
    fingerprint = _flet_client_fingerprint(flet_archive)
    build_binary(basename, args.debug, flet_archive, fingerprint)
    archive = package(basename)
    print(f"Artifact: {archive}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
