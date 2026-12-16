"""Allow ``python -m ssh_key_tray``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
