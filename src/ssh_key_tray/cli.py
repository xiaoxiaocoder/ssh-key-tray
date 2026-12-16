"""Command-line entry point (``ssh-key-tray`` / ``python -m ssh_key_tray``)."""

from __future__ import annotations

import argparse
from typing import List, Optional

from . import __version__
from .app import run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ssh-key-tray",
        description="在系统托盘中列出 ~/.ssh 下的公钥，点击即可复制到剪贴板。",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--ssh-dir",
        metavar="DIR",
        help="指定要扫描的 SSH 目录（默认 ~/.ssh），主要用于测试或自定义位置。",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        run(ssh_dir=args.ssh_dir)
    except KeyboardInterrupt:
        pass
    return 0
