# Contributing

Thanks for helping improve SSH Key Tray.

## Forks

If you fork this project, update the repository URLs (`xiaoxiaocoder` in
`README.md`, `README.zh-CN.md`, `pyproject.toml` `[project.urls]`,
`CHANGELOG.md` compare links and `scripts/bump_version.py`) to point at your
fork before publishing.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
python -m pytest
```

## Code style

- Target Python 3.10+; avoid syntax that requires a newer interpreter.
- Keep GUI-independent logic in `core.py` / `platform_utils.py` so it stays
  unit-testable on headless CI runners.
- `pystray` imports in `app.py` are intentionally lazy — please keep them that
  way so importing the module does not require a desktop session.
- Add or update tests for any behavior change.

## Commit and release flow

1. Create a feature branch and open a pull request. CI runs pytest on
   Windows, macOS and Linux.
2. After merging, bump the version from a clean `main` checkout:

   ```bash
   python scripts/bump_version.py patch   # or minor / major / X.Y.Z
   ```

3. Commit the version/CHANGELOG change, tag it as `vX.Y.Z` and push:

   ```bash
   git commit -am "chore: release vX.Y.Z"
   git tag vX.Y.Z
   git push origin main --tags
   ```

4. The `build.yml` workflow builds all three platforms and attaches the
   archives to the GitHub Release for that tag.

## Reporting bugs

Please include your OS and architecture (`python -c "import platform;
print(platform.platform(), platform.machine())"`), the version
(`ssh-key-tray --version`), and steps to reproduce.
