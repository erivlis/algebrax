# Zensical Configuration Schema Reference

This reference documents the configuration options available in `zensical.toml`.

---

## 1. Top-Level Metadata

```toml
site_name = "Project Title"
site_description = "A short summary of the documentation site."
site_author = "Author Name"
site_url = "https://example.com" # Optional, used for canonical URLs and sitemaps
```

---

## 2. `[project]` Table

The primary container for site definitions.

| Key                | Type                    | Description                                          |
|:-------------------|:------------------------|:-----------------------------------------------------|
| `name`             | string                  | Internal or display project name.                    |
| `site_name`        | string                  | Site title displayed in header and browser tab.      |
| `description`      | string                  | Meta description for SEO.                            |
| `docs_dir`         | string                  | Source markdown directory (default: `"docs"`).       |
| `site_dir`         | string                  | Output directory for built HTML (default: `"site"`). |
| `extra_javascript` | array of strings        | Paths or CDN URLs to external JavaScript files.      |
| `extra_css`        | array of strings        | Paths or CDN URLs to custom CSS stylesheets.         |
| `copyright`        | string                  | Footer copyright notice (supports HTML entities).    |
| `nav`              | array of tables/strings | Explicit page navigation hierarchy.                  |

---

## 3. Navigation (`nav`) Structure

### Single Page

```toml
nav = [
    { "Home" = "index.md" },
    { "About" = "about.md" }
]
```

### Nested Sections & Dropdowns

```toml
nav = [
    { "Home" = "index.md" },
    { "Architecture" = [
        "concepts/overview.md",
        "concepts/internals.md",
        { "Subsystem" = [
            "concepts/subsystem/engine.md",
            "concepts/subsystem/memory.md"
        ] }
    ] }
]
```

---

## 4. Theme & Appearance (`[project.theme]`)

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
```

### Color Palettes & Dark Mode

```toml
[[project.theme.palette]]
scheme = "default"
primary = "indigo"
accent = "indigo"
toggle.icon = "lucide/sun"
toggle.name = "Switch to dark mode"

[[project.theme.palette]]
scheme = "slate"
primary = "indigo"
accent = "indigo"
toggle.icon = "lucide/moon"
toggle.name = "Switch to light mode"
```

---

## 5. Markdown Extensions (`[project.markdown_extensions]`)

Zensical supports standard Python-Markdown and PyMdown Extensions:

```toml
# PyMdown Extensions
[project.markdown_extensions.pymdownx.arithmatex]
generic = true

[project.markdown_extensions.pymdownx.highlight]
anchor_linenums = true
linenums = true
linenums_style = "pymdownx-inline"

[project.markdown_extensions.pymdownx.superfences]
custom_fences = [
    { name = "mermaid", class = "mermaid", format = "pymdownx.superfences.fence_code_format" }
]

[project.markdown_extensions.pymdownx.tabbed]
alternate_style = true

[project.markdown_extensions.pymdownx.tasklist]
custom_checkbox = true

[project.markdown_extensions.pymdownx.emoji]
emoji_index = "zensical.extensions.emoji.twemoji"
emoji_generator = "zensical.extensions.emoji.to_svg"
```

---

## 6. Plugins (`[project.plugins]`)

### API Docstrings (`mkdocstrings`)

```toml
[project.plugins.mkdocstrings.handlers.python]
inventories = ["https://docs.python.org/3/objects.inv"]
paths = ["src"]

[project.plugins.mkdocstrings.handlers.python.options]
docstring_style = "google"
inherited_members = true
show_source = false
```
