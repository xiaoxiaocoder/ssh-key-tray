#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run the tray app directly from a source checkout (no install required).

For an installed environment prefer ``ssh-key-tray`` or ``python -m
ssh_key_tray``.  This launcher exists so a fresh clone can be tried with a
single command::

    python run.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from ssh_key_tray.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
