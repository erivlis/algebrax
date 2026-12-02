# Zensical Markdown & Extension Patterns

This guide provides practical syntax examples for writing content with Zensical.

---

## 1. Callouts & Admonitions

### Use standard exclamation-bracket callout blocks:


```markdown
> [!NOTE]
> General background, helpful context, or reference info.

> [!TIP]
> Best practices, optimization suggestions, or shortcuts.

> [!IMPORTANT]
> Key constraints, essential requirements, or mandatory steps.

> [!WARNING]
> Deprecations, compatibility warnings, or common pitfalls.

> [!CAUTION]
> Critical warnings regarding data loss, security boundaries, or state mutation.
```

Admonitions:

```markdown
!!! note "Note Title"

    Detailed explanation goes here.
```

Collapsible admonitions:

```markdown
???+ note "Collapsible Note (Expanded by Default)"
    
    Detailed explanation goes here.

??? note "Collapsible Note (Collapsed by Default)"
    
    Hidden until expanded.
```

---

## 2. Mermaid Diagrams (`pymdownx.superfences`)

Render interactive diagrams directly in markdown:

````markdown
```mermaid
flowchart LR
    A[Client / AI Agent] -->|MCP Tool Request| B(Tur MCP Server)
    B -->|Atomic Commit| C[(L1 Event Ledger)]
    C -->|Introspect| D{{L2 Cognitive Map}}
```
````

---

## 3. MathJax & LaTeX (`pymdownx.arithmatex`)

Inline equations use `$ ... $`:

```markdown
The constraint dimensionality $C_p = \log_2 (\Omega)$ measures cognitive load.
```

Block equations use `$$ ... $$`:

```markdown
$$
\mathcal{L}_{memory} = \sum_{i=1}^{N} w_i \cdot e^{-\lambda (t - t_i)}
$$
```

---

## 4. Code Blocks, Annotations & Tabs

### Tabbed Code Snippets

````markdown
=== "Python"
```python
import tur
state = tur.wake()
```

=== "Bash"
```bash
tur wake
```
````

### Code Line Annotations

````markdown
```python
def introspect():
    manager = MemoryManager() # (1)!
    return manager.compact()
```

1. Initializes the content-addressable Merkle manager.
````

---

## 5. Footnotes, Abbreviations & Tasklists

```markdown
- [x] Implemented EP-0126
- [ ] Implement EP-0125

Text with a footnote reference[^1].

[^1]: Footnote content explaining the detail.
```
