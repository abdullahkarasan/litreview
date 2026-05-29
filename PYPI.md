# Publish to PyPI

Package name on PyPI: **`litreview-search`** (the name `litreview` is taken by an unrelated 2013 package).

Users install with:

```bash
pip install litreview-search
pip install "litreview-search[excel]"   # optional Excel export
```

CLI after install: `litreview "your topic"`

---

## One-time setup

```bash
pip install build twine
python3 -m twine upload --help   # verify twine works
```

Create a PyPI account at [pypi.org](https://pypi.org/account/register/) and an API token at [pypi.org/manage/account/token/](https://pypi.org/manage/account/token/).

---

## Build and upload

```bash
cd litreview_dist
python3 -m build
python3 -m twine upload dist/*
```

Use `__token__` as username and your API token as password when prompted.

---

## Verify install (clean environment)

```bash
python3 -m venv /tmp/litreview-test
source /tmp/litreview-test/bin/activate
pip install litreview-search
litreview "machine learning fairness"
pip install "litreview-search[excel]"
litreview "machine learning fairness" --excel
```

---

## GitHub + PyPI workflow

1. Push code to `https://github.com/abdullahkarasan/litreview`
2. Tag a release: `git tag v0.1.0 && git push origin v0.1.0`
3. Build and upload to PyPI (steps above)
4. Bump version in `pyproject.toml` for each new release
