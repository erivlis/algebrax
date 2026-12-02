---
name: enhancement-proposals
description: Define, author, review, validate, and manage Enhancement Proposals (EPs) within the project repository, following Python Enhancement Proposal (PEP) standards. Use this skill whenever creating a new EP, updating the status of an existing EP, validating EP structure and completeness, registering EPs in site navigation (zensical.toml), or discussing proposal lifecycles and architectural decisions.
---

# Enhancement Proposals (EPs) Skill

This skill guides AI agents in authoring, reviewing, validating, and managing Enhancement Proposals (EPs) in the
project, modeled after the Python Enhancement Proposal (PEP) standard ([PEP 1](https://peps.python.org/pep-0001/)).

---

## 🛠️ Workflows & Capabilities

### 1. Authoring a New EP

When tasked with creating a new Enhancement Proposal:

1. **Assign Next EP Number**:
    - List files in `docs/proposals/`.
    - Identify the highest 4-digit EP number (e.g., `EP-0121-...` -> next is `0122`).
    - Format filename as `docs/proposals/EP-XXXX-<kebab-slug>.md`.

2. **Populate PEP-Style Template**:
    - Read `.agents/skills/enhancement-proposals/templates/ep-template.md`.
    - Fill in frontmatter, metadata header table (Author, Sponsor, Delegate, Type, Status), and mandatory sections:
        - `Abstract`, `Motivation`, `Rationale` (with Council alignment), `Specification`, `Backwards Compatibility`,
          `How to Teach This / Documentation Plan`, `Reference Implementation`, `Rejected Ideas`, `Open Questions`, and
          `Change Log`.

3. **Record Rejected Ideas & Alternatives**:
    - Crucial PEP standard requirement: Explicitly document alternate designs, syntaxes, or approaches considered and
      why they were rejected.

4. **Register Navigation**:
    - Add `"proposals/EP-XXXX-<kebab-slug>.md"` to the `proposals` array in `zensical.toml`.

---

### 2. Validating an EP

When auditing or reviewing an EP:

1. **Automated Validation Script**:
   Run the bundled Python validator against specific EP files or all proposals:
   ```bash
   uv run python .agents/skills/enhancement-proposals/scripts/validate_ep.py docs/proposals/EP-XXXX-<slug>.md
   # Or validate all EPs:
   uv run python .agents/skills/enhancement-proposals/scripts/validate_ep.py --all
   ```

2. Read `.agents/skills/enhancement-proposals/references/ep-lifecycle-and-validation.md`.
3. Perform the full **Completeness Checklist**:
    - YAML frontmatter completeness (`title`, `description`, `icon`, `status`).
    - Header metadata table consistency (Author, Sponsor, Delegate, Status, Type, Created, Updated).
    - Verification of core sections (`Abstract`, `Motivation`, `Rationale`, `Specification`, `Backwards Compatibility`,
      `How to Teach This`, `Reference Implementation`, `Rejected Ideas`, `Open Questions`, `Change Log`).
4. Return a clear pass/fail audit report listing any missing metadata or incomplete sections.

---

### 3. EP Lifecycle & Status Transitioning

When changing an EP's status (e.g., `draft` -> `review` -> `accepted`):

1. Validate the proposed transition against the PEP state machine in `references/ep-lifecycle-and-validation.md`.
2. Update YAML frontmatter (`status: accepted`) and header table (`| **Status** | Accepted |`).
3. Update `Updated` field to current date (`YYYY-MM-DD`).
4. If status is `rejected` or `superseded`, ensure `Rejected Ideas` or `Superseded-By` field is populated.
5. Log entry in `## Change Log`.

### 4. Indexing & Governance Reporting

When requested to list or review EP governance:

1. Scan `docs/proposals/` and compile status matrix (Draft, Review, Accepted, Implemented, Final, Superseded).
2. Report EPs with missing sponsors, open questions, or pending Council reviews.

---

### 5. Non-Leakage & Abstraction Boundary Rules

1. **No EP Leaks in Application Code**: Code in `src/` must describe its functionality using standard domain and computer science terminology. Code comments, docstrings, variable names, and error messages must never rely on EP numbers (e.g. `per EP-0114` or `class EP0114Handler`) as primary names or rationale.
2. **No EP Leaks in Root Documentation**: Root documentation files (`MANIFESTO.md`, `AGENTS.md`, `STYLEGUIDE.md`, `README.md`) must remain self-contained, high-level, and abstract. They must describe architectural principles without citing specific EP numbers or linking to internal implementation files.
3. **EP Encapsulation**: Proposals and technical design rationale belong exclusively inside `docs/proposals/` and site navigation (`zensical.toml`).


