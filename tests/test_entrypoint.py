"""Regression test for the PyInstaller entry point.

PyInstaller runs the entry script as a top-level ``__main__`` module, so it
must use an absolute import.  The package's own ``__main__.py`` uses a
relative import (correct for ``python -m ssh_key_tray``) but is NOT a valid
PyInstaller entry point.  This test guards against swapping them back.
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTRYPOINT = ROOT / "scripts" / "entrypoint.py"
PACKAGE_MAIN = ROOT / "src" / "ssh_key_tray" / "__main__.py"


def _imports_from(path: Path, module: str) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == module:
            names.extend(alias.name for alias in node.names)
    return names


def test_entrypoint_uses_absolute_import():
    assert "main" in _imports_from(ENTRYPOINT, "ssh_key_tray.cli")
    # A relative import would produce ImportFrom(module='cli', level=1).
    tree = ast.parse(ENTRYPOINT.read_text(encoding="utf-8"))
    assert not any(
        isinstance(node, ast.ImportFrom) and node.level > 0 for node in ast.walk(tree)
    ), "entrypoint must not contain relative imports"


def test_package_main_still_supports_dash_m():
    assert "main" in _imports_from(PACKAGE_MAIN, "ssh_key_tray.cli") or any(
        isinstance(node, ast.ImportFrom) and node.level > 0 and node.module == "cli"
        for node in ast.walk(ast.parse(PACKAGE_MAIN.read_text(encoding="utf-8")))
    )
