"""SSH 公钥管理器 —— 系统托盘常驻程序.

A small system-tray application that lists the SSH public keys found in
``~/.ssh`` and copies the selected key to the clipboard.

The single source of truth for the project version lives here.  Both the
Python package metadata (``pyproject.toml``) and the build scripts read
this value, so bumping a release only requires editing one line.
"""

__version__ = "1.0.0"

__all__ = ["__version__"]
