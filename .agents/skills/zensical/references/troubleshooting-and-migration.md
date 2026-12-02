# Zensical Troubleshooting & Migration Guide

This reference covers solutions to common build issues, environment quirks, and migration steps from MkDocs.

---

## 1. Common Build Errors & Solutions

### Missing required setting: site_name

* **Cause**: Zensical expects `site_name` at the top level or under `[project]`.
* **Fix**: Ensure `site_name` is explicitly declared in `zensical.toml`:
  ```toml
  site_name = "My Project Documentation"

  [project]
  site_name = "My Project Documentation"
  name = "My Project"
  ```

---

### Broken Internal Links (Warning: page does not exist)

* **Cause**: Absolute filesystem paths (`file:///...`) or incorrect relative links.
* **Fix**: Use relative Markdown links:
  ```markdown
  <!-- Good -->
  [Concepts](../concepts/overview.md)
  
  <!-- Bad -->
  [Concepts](file:///C:/dev/project/docs/concepts/overview.md)
  ```

---

### ModuleNotFoundError on Python 3.14 / Windows (`tomli` mypyc wheel)

* **Cause**: Pre-compiled binary wheels of dependencies like `tomli` built with mypyc can fail on Python 3.14 on
  Windows.
* **Fix**: Reinstall the affected package from source:
  ```bash
  uv pip install --no-binary tomli tomli --force-reinstall
  ```

---

### Executable File Lock on Windows during `uv run zensical build`

* **Cause**: `uv run zensical build` attempts to synchronize virtualenv executables while a background process (such as
  an active MCP server) holds a lock on a binary in `.venv/Scripts/`.
* **Fix**: Run the build directly through the virtualenv executable without re-syncing:
  ```bash
  .\.venv\Scripts\zensical.exe build --clean
  ```

---

## 2. Migrating from MkDocs (`mkdocs.yml` to `zensical.toml`)

| `mkdocs.yml` (YAML)                                         | `zensical.toml` (TOML)                                                |
|:------------------------------------------------------------|:----------------------------------------------------------------------|
| `site_name: "My Site"`                                      | `site_name = "My Site"` <br> `[project]` <br> `site_name = "My Site"` |
| `site_description: "..."`                                   | `site_description = "..."`                                            |
| `theme:` <br> `  name: material` <br> `  palette:` ...      | `[project.theme]` <br> `[[project.theme.palette]]`                    |
| `markdown_extensions:` <br> `  - pymdownx.superfences:` ... | `[project.markdown_extensions.pymdownx.superfences]`                  |
| `plugins:` <br> `  - mkdocstrings:` ...                     | `[project.plugins.mkdocstrings]`                                      |
| `nav:` <br> `  - Home: index.md`                            | `nav = [` <br> `  { "Home" = "index.md" }` <br> `]`                   |

---

## 3. GitHub Actions CI/CD Configuration

Example GitHub Pages deployment workflow (`.github/workflows/deploy-docs.yml`):

```yaml
name: Deploy Documentation

on:
  push:
    branches: [ main ]

permissions:
  contents: write

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Install uv
        uses: astral-sh/setup-uv@v3
        with:
          enable-cache: true

      - name: Set up Python
        run: uv python install 3.12

      - name: Install Dependencies
        run: uv pip install zensical ghp-import

      - name: Build Documentation
        run: uv run zensical build --clean

      - name: Deploy to GitHub Pages
        run: uv run ghp-import -n -p -f site
```
