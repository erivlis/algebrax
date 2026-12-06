---
name: essay-writer
description: Author, format, and register architectural or philosophical essays and paired 5-7-5 haikus in a project's documentation compendium. Use when writing new essays reflecting on architectural milestones, design breakthroughs, historical epochs, or high-level syntheses.
---

# Essay Writer Skill

This skill standardizes the authoring, formatting, and registration of reflective architectural or philosophical essays
and paired 5-7-5 haikus in a repository's documentation compendium (typically `docs/essays/`).

## Dual-Artifact Convention

Every essay is published as a paired artifact inside the project's essays directory (`<essays_dir>`, defaulting to
`docs/essays/`):

1. **The Essay File (`<slug>.md`)**: A reflective Markdown document exploring an architectural milestone, historical
   epoch, design trade-off, or conceptual synthesis.
2. **The Haiku File (`<slug>.haiku.md`)**: A pure 3-line, 5-7-5 syllable poem distilling the essay's central insight.

---

## Discovery First

Before authoring a new essay, inspect the target repository so the new piece integrates seamlessly:

1. Check `<essays_dir>/index.md` and one or two existing essays to match local naming conventions (`snake_case` or
   `kebab-case`), metadata format, author attribution, and card layout.
2. Check the repository's principles or style guides (e.g., `PRINCIPLES.md`, `PERSONA.md`, `STYLEGUIDE.md`) if present,
   to align voice and formatting.
3. Check the documentation site configuration (e.g., `zensical.toml` or `mkdocs.yml`) to see whether essays require
   explicit navigation registration and which subsections exist.

---

## Authoring Workflow

### Step 1: Create the Main Essay (`<essays_dir>/<slug>.md`)

Follow this structural template (adapting metadata fields to match existing essays in the repository):

```markdown
---
title: "Essay Title: Subtitle Capturing the Core Insight"
description: "A 1-2 sentence hook summarizing the architectural or philosophical inquiry."
icon: lucide/<icon-name>
---

# Essay Title: Subtitle Capturing the Core Insight

**Date:** YYYY-MM-DD  
**Author:** <Project Maintainer / Author Attribution>  
**Context:** The milestone, release epoch, proposal, or design inflection point motivating this essay.

---

## 1. The Inflection Point

Opening narrative framing the tension, constraint, or discovery that prompted a shift in thinking.

## 2. The Structural Mechanics

Concrete technical explanation grounded in the repository's actual design, trade-offs, and invariants.
Use diagrams where they clarify structure:

```mermaid
flowchart TD
    A["Initial Model"] --> B["Structural Tension"] --> C["Architectural Synthesis"]
```

## 3. Synthesis & Lasting Lessons

Distill what endures beyond the specific milestone—what principles were validated, revised, or revealed.
```

### Step 2: Create the Paired Haiku (`<essays_dir>/<slug>.haiku.md`)

Write a 3-line poem strictly adhering to the **5-7-5 syllable structure** (plain text without syllable annotations in
the final file):

```markdown
Five syllables here,
Seven syllables in this line,
Five to close the thought.
```

*Syllable Validation Rule*: Verify the phonetic syllable count of every line (`5` / `7` / `5`) before saving.

### Step 3: Register in the Essays Index (`<essays_dir>/index.md`)

Append a card entry matching the repository's existing index format. For Zensical / Material for MkDocs grid cards:

```markdown
-   :lucide-<icon-name>:{ .middle } **[Essay Title](<slug>.md)**

    ---

    !!! abstract "`YYYY-MM-DD` · <Short Context Tag>"

        Short 2-3 sentence summary of the essay's core inquiry and synthesis.

        [:octicons-arrow-right-24: Read Essay](<slug>.md)

    !!! quote "Haiku"

        _*First line of haiku,*_

        _*Second line of haiku,*_

        _*Third line of haiku.*_
```

### Step 4: Register in Site Navigation & Verify Build

- If the repository declares explicit navigation (e.g., `nav` in `zensical.toml` or `mkdocs.yml`), add
  `"essays/<slug>.md"` under the appropriate Essays subsection.
- If a documentation build command is configured (e.g., `zensical build` or `mkdocs build --strict`), run it to confirm
  the new essay and index render with zero errors.

---

## Tone & Quality Guidelines

- **Evidence-Grounded**: Anchor dates, versions, metrics, and architectural claims in verifiable repository history
  (git log, proposals, code) rather than vague recollection.
- **Voice**: Intellectually rigorous, lucid, concise, and free of hype or empty buzzwords; inherit the repository's
  documented author voice if one is established.
- **Clarity Over Ornateness**: Metaphor should illuminate real structural mechanics, never obscure them.
