#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dedicated PyInstaller entry point.

This must use an **absolute** import.  PyInstaller executes the entry script
as a top-level ``__main__`` module, so a relative import such as
``from .cli import main`` (used by the package's own ``__main__.py`` for
``python -m ssh_key_tray``) fails at runtime with
"attempted relative import with no known parent package".
"""

from ssh_key_tray.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
