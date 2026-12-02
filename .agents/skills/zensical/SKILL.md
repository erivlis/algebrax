---
name: zensical
description: Author, configure, build, validate, and maintain static documentation sites using Zensical (the high-performance Rust-powered successor to Material for MkDocs). Use whenever configuring zensical.toml, structuring docs/ navigation, adding theme palettes/customizations, configuring PyMdown extensions (Mermaid, MathJax, callouts/admonitions, tabbed content), troubleshooting zensical build or zensical serve errors, or migrating from MkDocs/mkdocs.yml to Zensical.
---

# Zensical Documentation Skill

This skill provides comprehensive instructions for designing, configuring, building, and maintaining static
documentation sites using **Zensical** — the high-performance, Rust-core documentation generator created by the
developers of *Material for MkDocs*.

---

## 🚀 Quick Reference & CLI Commands

Zensical projects are configured via `zensical.toml` (replacing legacy `mkdocs.yml`) with content residing in `docs/`.

| Action              | Command                            | Description                                                              |
|:--------------------|:-----------------------------------|:-------------------------------------------------------------------------|
| **Build Site**      | `zensical build`                   | Compiles markdown into static HTML in `site/`.                           |
| **Clean Build**     | `zensical build --clean`           | Purges existing `site/` artifacts before building.                       |
| **Live Dev Server** | `zensical serve`                   | Launches local live-reloading server (default: `http://127.0.0.1:8000`). |
| **Custom Port**     | `zensical serve -a 127.0.0.1:8080` | Binds live server to custom address/port.                                |
| **Strict Mode**     | `zensical build --strict`          | Treats warnings (e.g. broken internal links) as errors.                  |

---

## 🛠️ Core Workflows

### 1. Initializing & Structuring a Documentation Site

Standard repository layout:

```text
my-project/
├── zensical.toml          # Central configuration
├── docs/                  # Documentation source files
│   ├── index.md           # Homepage
│   ├── usage.md           # Getting started / guides
│   ├── concepts/          # Architectural & conceptual deep dives
│   ├── assets/            # Static images, logos, diagrams
│   └── javascripts/       # Custom scripts (MathJax, analytics)
└── site/                  # Generated static HTML (gitignored)
```

---

### 2. Configuring `zensical.toml`

The top-level configuration must define `site_name` and standard metadata:

```toml
# ============================================================================
# Zensical Project Configuration
# ============================================================================

site_name = "My Project Documentation"
site_description = "Comprehensive documentation for My Project."
site_author = "Project Team"

[project]
site_name = "My Project Documentation"
name = "My Project"
description = "Comprehensive documentation for My Project."
extra_javascript = [
    "javascripts/mathjax.js",
    "https://unpkg.com/mathjax@3/es5/tex-mml-chtml.js"
]

copyright = """
Copyright &copy; 2026 Project Maintainers
"""

# Explicit Navigation Hierarchy
nav = [
    { "Home" = "index.md" },
    { "Concepts" = [
        "concepts/overview.md",
        "concepts/architecture.md"
    ] },
    { "Guides" = "usage.md" }
]
```

> [!IMPORTANT]
> **Required `site_name` Attribute**: Both root-level `site_name` and `[project.site_name]` should be provided to ensure
compatibility across Zensical schema parsers.

---

### 3. Theme, Palettes & Navigation Features

Configure theme features, light/dark mode toggles, and navigation controls:

```toml
[project.theme]
language = "en"
logo = "assets/images/logo.png"
favicon = "assets/images/favicon.png"

features = [
    "content.code.annotate",
    "content.code.copy",
    "content.tabs.link",
    "content.tooltips",
    "navigation.footer",
    "navigation.indexes",
    "navigation.instant",
    "navigation.instant.prefetch",
    "navigation.path",
    "navigation.sections",
    "navigation.top",
    "navigation.tracking",
    "search.highlight",
]

[[project.theme.palette]]
scheme = "default"
toggle.icon = "lucide/sun"
toggle.name = "Switch to dark mode"

[[project.theme.palette]]
scheme = "slate"
toggle.icon = "lucide/moon"
toggle.name = "Switch to light mode"
```

---

### 4. Advanced Markdown Extensions & Plugins

Enable rich formatting for admonitions, Mermaid diagrams, LaTeX math, and Python API docstrings:

```toml
# Standard Extensions
[project.markdown_extensions.abbr]
[project.markdown_extensions.admonition]
[project.markdown_extensions.attr_list]
[project.markdown_extensions.def_list]
[project.markdown_extensions.footnotes]
[project.markdown_extensions.md_in_html]
[project.markdown_extensions.tables]
[project.markdown_extensions.toc]
permalink = true

# MathJax / Arithmatex
[project.markdown_extensions.pymdownx.arithmatex]
generic = true

# Code Syntax Highlighting & SuperFences (Mermaid)
[project.markdown_extensions.pymdownx.highlight]
anchor_linenums = true
linenums = true
linenums_style = "pymdownx-inline"

[project.markdown_extensions.pymdownx.inlinehilite]
[project.markdown_extensions.pymdownx.keys]
[project.markdown_extensions.pymdownx.smartsymbols]
[project.markdown_extensions.pymdownx.snippets]
[project.markdown_extensions.pymdownx.superfences]
custom_fences = [
    { name = "mermaid", class = "mermaid", format = "pymdownx.superfences.fence_code_format" }
]

# Tabs & Tasklists
[project.markdown_extensions.pymdownx.tabbed]
alternate_style = true
[project.markdown_extensions.pymdownx.tasklist]
custom_checkbox = true

# Emoji & Lightbox
[project.markdown_extensions.pymdownx.emoji]
emoji_index = "zensical.extensions.emoji.twemoji"
emoji_generator = "zensical.extensions.emoji.to_svg"

[project.markdown_extensions.zensical.extensions.glightbox]

# Python API Documentation (mkdocstrings)
[project.plugins.mkdocstrings.handlers.python]
inventories = ["https://docs.python.org/3/objects.inv"]
paths = ["src"]

[project.plugins.mkdocstrings.handlers.python.options]
docstring_style = "google"
inherited_members = true
show_source = false
```

---

## 📚 Bundled References

For deeper technical patterns, consult the bundled reference documents:

- **[Configuration Schema Reference](references/configuration-schema.md)**: Exhaustive reference for all `zensical.toml`
  tables, keys, and environment variables.
- **[Markdown & Extension Patterns](references/markdown-and-extensions.md)**: Formatting examples for callouts, Mermaid
  diagrams, LaTeX formulas, code tabs, and annotations.
- **[Troubleshooting & Migration Guide](references/troubleshooting-and-migration.md)**: Solutions for common build
  issues, missing `site_name`, broken links, Python 3.14 wheel quirks, and migrating from `mkdocs.yml`.

---

## ⚠️ Common Troubleshooting Invariants

1. **Missing `site_name` Error**:
   If `zensical build` fails with `Error: Missing required setting: site_name`, ensure `site_name = "..."` is set at the
   file root in `zensical.toml`.
2. **Broken Internal Links**:
   Use relative paths (`../concepts/my-file.md` or `my-file.md`) instead of absolute filesystem URIs (`file:///...`).
3. **Locked Executable on Windows**:
   If `uv run zensical build` fails because an active MCP server or background process holds a lock on a virtualenv
   binary, invoke the binary directly:
   ```bash
   .\.venv\Scripts\zensical.exe build --clean
   ```
