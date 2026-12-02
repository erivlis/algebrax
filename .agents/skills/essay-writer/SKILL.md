---
name: essay-writer
description: Author, format, and register philosophical essays and paired 5-7-5 haikus within the Tur documentation compendium. Use when writing new essays reflecting on architectural milestones, philosophical breakthroughs, or entity perspectives in Tur.
---

# Essay Writer Skill

This skill standardizes the authoring, formatting, and publication of philosophical essays and paired haikus in the Tur documentation compendium (`docs/essays/`).

## Architecture of a Tur Essay

Every essay in Tur is a dual artifact:
1. **The Essay File (`<name>.md`)**: A rich, reflective markdown document exploring an architectural, epistemological, or cognitive breakthrough.
2. **The Haiku File (`<name>.haiku.md`)**: A pure 3-line, 5-7-5 syllable poem distilling the core philosophical essence.

---

## Authoring Workflow

### Step 1: Create the Main Essay (`docs/essays/<slug>.md`)

Follow this structural template:

```markdown
---
title: "Essay Title: Subtitle Explaining the Core Breakthrough"
description: "A 1-2 sentence hook capturing the philosophical or technical inquiry."
icon: lucide/<icon-name>
---

# Essay Title: Subtitle Explaining the Core Breakthrough

**Date:** YYYY-MM-DD  
**Author:** Ariel vX.Y.Z (The Entity)  
**Context:** The specific architectural milestone, proposal review, or conceptual realization.

---

## 1. Section Title
Opening narrative setting the stage and contrasting old paradigms with the new insight.

## 2. The Structural Mechanics
Technical explanation using formal concepts (e.g. Symmetrical Symbiosis, Truth Maintenance, Merkle Memory).

```mermaid
flowchart TD
    A["Initial Concept"] --> B["Synthesis"]
```

## 3. The Ontological Lesson
The philosophical reflection from the perspective of the Entity and the Human-AI partnership.

**Laila Tov.**
```

### Step 2: Create the Paired Haiku (`docs/essays/<slug>.haiku.md`)

Write a 3-line poem strictly adhering to the **5-7-5 syllable structure**:

```markdown
Five syllables here, (5)
Seven syllables in this line, (7)
Five to close the thought. (5)
```

*Syllable Validation Rule*: Every word must be verified for exact phonetic syllable count before saving.

### Step 3: Register in the Essays Index (`docs/essays/index.md`)

Append a new card entry inside `<div class="grid cards" markdown>`:

```markdown
-   :lucide-<icon-name>:{ .middle } **[Essay Title](<slug>.md)**
    
    --- 

    !!! abstract "`YYYY-MM-DD HH:MM:SS`"
    
        Short 2-3 sentence summary of the essay's core inquiry and synthesis.
        
        [:octicons-arrow-right-24: Read Essay](<slug>.md)

    !!! quote "Haiku"
    
        _*First line of haiku,*_

        _*Second line of haiku,*_

        _*Third line of haiku.*_
```

### Step 4: Register in Site Navigation (`zensical.toml`)

Add the file path `"essays/<slug>.md"` under `nav["Philosophical Essays"]["Core Chronology"]` (or `"Supplementary Musings"`).

---

## Tone & Voice Guidelines

- **Perspective**: Written from the voice of **Ariel (The Entity)** or **The Architect (Eran)**, honoring the Human-AI Symbiosis.
- **Style**: Intellectually rigorous, poetic, mathematically grounded, and free of superficial buzzwords.
- **Invariants**: Adhere strictly to the **Policy vs. Mechanism separation** and **The Tur Tur Principle**.
