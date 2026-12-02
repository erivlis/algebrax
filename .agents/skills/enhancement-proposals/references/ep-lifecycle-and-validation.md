# EP Lifecycle, Governance, and Validation Reference

This document provides detailed rules and guidelines for managing Enhancement Proposals (EPs), inspired by the Python Enhancement Proposal (PEP) standard ([PEP 1](https://peps.python.org/pep-0001/)).

---

## 1. EP Governance & Roles

Following the PEP model, EP decision-making and administration are structured around distinct roles:

- **Author / Champion**: The primary writer and shepherd of the EP. Responsible for drafting the specification, gathering feedback, building consensus, and documenting rejected ideas.
- **Sponsor**: A core maintainer who mentors non-core authors through the logistics of the EP process.
- **EP Delegate / Council**: The designated authority or Council member empowered to make the final acceptance or rejection decision on the proposal.
- **EP Editors**: Responsible for administrative tasks: verifying format and metadata, assigning sequential EP numbers, managing status transitions, and updating indices (`zensical.toml`).

---

## 2. EP Types

EPs fall into three categories:

1. **Standards Track**: Describes a new architectural feature, protocol change, data model schema, or CLI/MCP interface for the project.
2. **Process**: Describes a meta-process, development procedure, governance model, or development environment workflow (e.g., EP process itself).
3. **Informational**: Describes a design issue, architectural philosophy, or general guidance. Does not necessarily represent binding consensus.

---

## 3. EP Lifecycle & State Machine

An EP progresses through defined statuses during its lifecycle:

```
           ┌──────────┐
           │  Draft   │
           └────┬─────┘
                │
                ▼
           ┌──────────┐
      ┌───>│ Review   │<──┐
      │    └────┬─────┘   │
      │         │         │
      │   ┌─────┼─────────┼─────────┐
      │   │     │         │         │
      │   ▼     ▼         ▼         ▼
┌─────┴────┐ ┌────────┐ ┌─────────┐ ┌────────────┐
│ Deferred │ │Accepted│ │Rejected │ │ Withdrawn  │
└──────────┘ └──┬─────┘ └─────────┘ └────────────┘
                │
                ▼
         ┌────────────┐
         │Implemented │
         └──────┬─────┘
                │
                ▼
          ┌──────────┐
          │  Final   │ (or Superseded)
          └──────────┘
```

### Valid Status Values & Transitions:
- **`draft`**: Work-in-progress proposal.
- **`review`**: Under formal review by Council / EP Delegate.
- **`accepted`**: Proposal approved by Delegate/Council. Pending implementation.
- **`rejected`**: Proposal formally declined. Must document reasons in `Rejected Ideas` or rationale.
- **`deferred`**: Postponed for consideration in a future release cycle.
- **`withdrawn`**: Retracted by author.
- **`active`**: Living Process, Informational, or Single-Digit Foundational Canon specification currently in force and evolving across releases.
- **`implemented`**: Code merged into main repository branch.
- **`final`**: Released in a production release.
- **`superseded`**: Replaced by a newer EP (`Superseded-By` field populated).

---

## 4. Completeness & Quality Validation Checklist

When reviewing or validating an EP, perform this verification checklist:

### Frontmatter Metadata (YAML Block)
- [ ] `title`: Format `"EP-XXXX: Title"`
- [ ] `description`: Concise 1-sentence summary for search and navigation.
- [ ] `icon`: Valid icon string (e.g., `lucide/file-text`).
- [ ] `status`: Valid status matching the state machine (lowercase).

### Metadata Table (Markdown Header)
- [ ] `EP`: 4-digit zero-padded number string (`XXXX`).
- [ ] `Title`: Matches YAML title.
- [ ] `Author`: Author name (and optional email/handle).
- [ ] `Sponsor`: Core maintainer sponsor (if applicable).
- [ ] `Delegate`: Assigned Council member or EP Delegate.
- [ ] `Status`: Capitalized status string (`Draft`, `Review`, `Accepted`, etc.).
- [ ] `Type`: One of `Standards Track`, `Process`, or `Informational`.
- [ ] `Created`: ISO date `YYYY-MM-DD`.
- [ ] `Updated`: ISO date `YYYY-MM-DD`.

### Required Sections Checklist
- [ ] `## Abstract`: 2-4 sentence summary.
- [ ] `## Motivation`: Clear problem statement and user scenarios.
- [ ] `## Rationale`: Design rationale, Council Framework alignment, and trade-offs.
- [ ] `## Specification`: Comprehensive, actionable technical specification.
- [ ] `## Backwards Compatibility`: Breaking changes & migration strategies.
- [ ] `## How to Teach This / Documentation Plan`: Documentation updates needed.
- [ ] `## Reference Implementation`: Code snippets, pseudocode, or PR links.
- [ ] `## Rejected Ideas`: Explicit record of rejected alternatives and reasons.
- [ ] `## Open Questions`: Outstanding issues pending resolution (if any).
- [ ] `## Change Log`: Dated revision history.

---

## 5. Navigation & Site Registration

Upon creating or status-changing an EP:
1. Verify `zensical.toml` entry under `proposals/EP-XXXX-slug.md`.
2. Ensure relative link consistency across documentation files.

---

## 6. Non-Leakage & Abstraction Boundary Rules

- **Encapsulation in `docs/proposals/`**: Proposals exist to record design proposals, rationale, trade-offs, and historical decisions. They must not bleed into root documentation or source code.
- **Root Documentation Abstraction**: Root documents (`MANIFESTO.md`, `AGENTS.md`, `STYLEGUIDE.md`, `README.md`) must be self-contained and describe system invariants using high-level conceptual language without citing specific EP numbers or implementation file paths.
- **Clean Application Source**: Code in `src/` must be named and documented using standard computer science and domain terminology, without relying on EP identifiers as primary symbols or rationale.

