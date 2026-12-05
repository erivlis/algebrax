# Plan B: Preserve the Mathematical Atlas — A Pro-Atlas Scope Plan

| Field           | Value                                                                 |
|:----------------|:----------------------------------------------------------------------|
| **EXP**         | 0017                                                                  |
| **Title**       | Preserve the Mathematical Atlas — A Pro-Atlas Scope Plan              |
| **Author**      | Eran Rivlis & The Grand Council (The Steward & Russell)                |
| **Status**      | Draft                                                                 |
| **Type**        | Architectural & Research Exploration                                  |
| **Created**     | 2026-12-05                                                            |
| **Updated**     | 2026-12-05                                                            |
| **Related EPs** | EP-0099, EP-0130, EP-0131, EP-0141, EP-0193, EP-0196, EP-0254, EP-0255 |

> This is the pro-atlas alternative to the original pro-contraction plan. It argues for retaining broad mathematical scope while improving evidence, maturity labels, and navigation; it does not approve any module migration or promise that every current API is production-ready.

---

## 1. Abstract & Context

### 1.1 The Core Question

Should AlgebraX define its package boundary around a compact shared engine, or should the package also expose a broad set of mathematical domains as parts of an executable atlas? This plan takes the latter position: AlgebraX's identity includes the mathematical territories and bridges it makes inspectable, not only the sparse representations and algebraic operations that several modules share.

This does not require every domain to depend on a single algebraic abstraction. Epoch II's warning against “semiring imperialism” argues for respecting the distinctions among mathematical structures. The shared sparse engine can remain small while the project and its package make a wider atlas available.

### 1.2 The Architectural Premise

Three boundaries should be kept separate:

- **Shared kernel:** representations, protocols, and operations reused across multiple domains.
- **Package scope:** domains and APIs that users can install and import from AlgebraX.
- **Project scope:** the complete atlas, including package modules, recipes, experiments, and research material.

A module can belong to the mathematical atlas without being foundational to the kernel. Conversely, package inclusion does not by itself establish maturity, quality, or a promise of stable production support. These should be independent decisions rather than compressed into a single “core versus recipes” classification.

---

## 2. Exploration & Options Analysis

### 2.1 The Case for a Broad Mathematical Atlas

AlgebraX's distinctive purpose is to make mathematical domains and their relationships executable and falsifiable in one environment. A broad atlas can:

- make cross-domain relationships directly inspectable, rather than asking users to reconstruct them across unrelated libraries;
- preserve the continuity between foundational structures, specialized mathematics, and applied questions;
- support a research workbench where a self-contained domain can be explored even when it is not a dependency of several other modules;
- give users discoverable, consistent interfaces and a single installation for related mathematical work.

The sparse-mapping and generalized-operation machinery is a powerful unifying instrument, but it need not be the test for whether a mathematical subject belongs. “Applied,” “standalone,” “small,” or “not imported elsewhere” does not establish that a domain has no atlas value.

### 2.2 The Case for Boundaries and Selective Change

Breadth creates real costs. An expansive public surface can make the main workflows harder to find, increase documentation and compatibility obligations, and obscure differences in testing, numerical expectations, or support. Duplicate helpers and thin abstractions can also confuse users. A pro-atlas plan must address those costs directly rather than treating every current module as equally mature or untouchable.

The remedy is to classify the dimensions independently and act on specific evidence:

| Dimension | What it describes | Appropriate response |
|:---|:---|:---|
| **Architectural layer** | Shared kernel, mathematical domain, or cross-domain bridge. | Keep the kernel focused; do not make kernel centrality the only package-membership test. |
| **Evidence and maturity** | Test depth, oracle coverage, API stability, performance expectations, and known limitations. | Label support honestly and close verification gaps. |
| **Presentation** | Reference API, guided recipe, or both. | Use recipes to teach and compose the public API; do not infer that recipe placement makes a domain less mathematical. |
| **Maintenance and dependencies** | Actual upkeep, compatibility, optional dependency, and ownership costs. | Consolidate true duplication, isolate optional requirements, and consider extraction only where it reduces demonstrated costs. |

### 2.3 Candidate Areas: Preserve the Domain, Review the Implementation

The following are not automatic endorsements of every implementation. They show why package decisions should be made at the capability or API level, not from domain labels alone.

| Candidate | Atlas value to preserve | Questions for implementation and support |
|:---|:---|:---|
| `automata.py` | Automata connect formal languages, semirings, Kleene algebra, and weighted paths. | Which APIs are reusable, tested, and distinct from recipe-only demonstrations? |
| `probability.py` | Probability connects Markov chains, random walks, entropy, and information theory. | Compare reported overlaps such as `pagerank` function-by-function and consolidate only genuinely duplicate semantics. |
| `galois.py` | Finite-field arithmetic is useful for exact computation and algebraic structure. | Decide whether the wrapper adds a distinct contract or should be consolidated with canonical field APIs. |
| `metrics.py` | Mapping metrics can help users inspect sparse and nested structures. | Establish demand, definitions, reuse, and whether the surface belongs in a diagnostics subpackage. |
| `analysis/rkhs.py`, `analysis/spectral.py`, `transforms.py` | These expose bridges among functional analysis, kernels, graph structure, transforms, and computation. | Clarify numerical expectations, dependencies, capability boundaries, and which transforms are algebraic versus signal-processing APIs. |
| `_magma.py`, `_monoid.py`, `_module.py` | Structural protocols can make an atlas more coherent and enable interoperability. | Verify intended semantics and consumers; implement useful examples or simplify abstractions when unsupported. |

The correct response to an incomplete or duplicated implementation may be implementation, consolidation, an experimental label, or a narrower API. It does not automatically require moving the entire mathematical domain out of the package.

### 2.4 Options Considered

| Option | Scope | Pros | Cons | Assessment |
|:---|:---|:---|:---|:---|
| **A: Full Contraction** | Demote broad applied or standalone areas to recipes and center the package on a sparse exact algebra engine. | A narrower surface may simplify onboarding, verification, and release support. | Risks treating kernel dependencies as a measure of mathematical value, fragmenting the atlas, and breaking imports without proving that recipes are equivalent replacements. | Not the default; requires domain-by-domain evidence and compatibility proposals. |
| **B: Freeze the Current Surface** | Keep all current modules and APIs as they are. | Avoids immediate compatibility breaks and preserves discoverability. | Leaves maturity, overlap, navigation, and support obligations unclear. | Insufficient as a long-term policy; breadth needs explicit support boundaries. |
| **C: Layered Atlas with Explicit Maturity** | Preserve broad mathematical package scope while separating kernel, package, and project boundaries and reviewing specific APIs individually. | Keeps the atlas coherent and supports selective consolidation, labeling, or extraction without a mass demotion rule. | Requires an explicit taxonomy, reproducible evidence, and ongoing curation. | Preferred direction for investigation; no migration follows automatically. |

### 2.5 How Recipes Fit

Recipes are first-class teaching and composition artifacts. They can demonstrate a domain, explain a specialized workflow, or combine stable APIs. A recipe can coexist with its reusable package implementation; it should not serve as a silent replacement for a public import contract. If a module is proposed for extraction, the case should show that the recipe or optional package meets users' needs and document migration and compatibility costs.

---

## 3. Architectural Synthesis & Constraint Alignment

### 3.1 Alignment with `PRINCIPLES.md` (The Council Framework)

| Pillar | Pro-atlas interpretation |
|:---|:---|
| **Symmetry (Noether)** | Coherence can come from shared representations and explicit bridges without requiring every domain to be a dependency of the matrix kernel. |
| **Falsifiability (Popper)** | A verification gap is a reason to add evidence or state limitations, not proof that the subject does not belong. |
| **Efficiency (Shannon)** | Measure actual maintenance and dependency costs against user and research value; line counts and import counts alone do not decide. |
| **Safety (The Golem)** | State numerical approximations, failure modes, and maturity in the API contract; separate those risks from package membership. |
| **Clarity (Feynman)** | Make the atlas navigable through hierarchy, recipes, and maturity labels rather than removing domains by default. |
| **Consistency (Russell)** | Consolidate true function-level duplication while preserving APIs with distinct semantics. |
| **Harmony (The Steward)** | Prefer reversible, evidence-based changes that retain useful work and avoid unnecessary compatibility breaks. |
| **Curiosity (The Explorer)** | Preserve the ability to investigate new mathematical bridges without requiring every exploration to become kernel infrastructure. |

### 3.2 The Dennis Point Applied

The relevant question is not only whether a domain is a structure “every user needs.” It is also whether AlgebraX intends to be an executable atlas in which users can discover, inspect, and test specialized mathematical territories. If that is the project's identity, standalone domains may be deliberate atlas destinations. This does not exempt their implementation from support, evidence, and maintenance review.

### 3.3 Backward Compatibility Strategy

Preserve current import paths unless a specific API review justifies a change. For proposed consolidations or extractions, document actual import use, semantic ownership, dependency consequences, a deprecation schedule, migration examples, and an equivalent supported path. EP-0130 and EP-0255 inform the public-surface and registry aspects; they do not themselves authorize mass movement.

---

## 4. The Verdict / Actionable Design

The proposed direction is a **layered atlas with explicit maturity and support expectations**. Maintain a small, well-defined shared kernel and a broad package where mathematical domains provide meaningful reusable interfaces. Do not demote a domain solely because it is applied, standalone, or not used by other modules. Do not promise that every current API is stable merely because it remains importable.

### Phase 1: Establish a Reproducible Baseline

1. Publish the source inventory script, dated snapshot, scope, and counting method; reconcile counts with the independent surface census in [`EXP-0015`](../EXP-0015-visual-cartography-of-mathematical-continents/README.md).
2. For each candidate, record public exports, import and dependency direction, tests and oracle checks, documentation, release history, known limitations, maintenance burden, and evidence of user demand or use.
3. Distinguish measurements from judgments: lines of code, import counts, and passing tests are evidence, not standalone measures of mathematical value or maintenance cost.

### Phase 2: Define the Support Contract

Define the separate labels for architectural layer, evidence/maturity, and presentation. State what “supported,” “experimental,” and “exploratory” mean for API stability, verification, performance expectations, and maintenance. Clarify intended users and the roles of the shared kernel, package modules, optional dependencies, and recipes.

### Phase 3: Improve and Review Candidate Areas Individually

- Compare reported overlaps such as `pagerank` at the function and semantic level; consolidate actual duplication without collapsing the whole probability domain.
- Evaluate the `galois.py` wrapper separately from finite-field types and operations; retain a canonical, discoverable API for finite fields.
- For protocol shells, verify intended semantics and consumers; implement, redesign, or remove only the abstraction that lacks a defensible contract.
- For `transforms.py`, `analysis/normed.py`, `topology/k_theory.py`, and `topology/bundle.py`, map mathematical contracts, users, dependencies, and support costs before proposing a split.
- Consider focused documentation, navigation, testing, dependency isolation, and maturity labels before extraction. Where extraction is proposed, compare a recipe, optional package, and continued package support, including user and compatibility impact.

### Phase 4: Make and Review Any Package Decision

Record the evidence and reasons for each disposition, including unresolved trade-offs. Any change to public imports should be proposed separately with alternatives, compatibility analysis, staged migration, and a replacement preserving the relevant user value. A broad atlas is a project identity, not a prohibition on targeted changes.

---

## 5. Related Enhancement Proposals & Artifacts

### Existing EPs Referenced

- [EP-0099: Master Expansion Roadmap](../../../docs/proposals/EP-0099-expansion-roadmap.md) — Overall architectural roadmap.
- [EP-0130: API Consistency & Public Export Audit](../../../docs/proposals/EP-0130-api-consistency-audit.md) — Public re-export standards.
- [EP-0131: Algebraic Law Verification Engine](../../../docs/proposals/EP-0131-algebraic-law-verification.md) — Law verification for core modules.
- [EP-0141: Structural Taxonomy Cleanup](../../../docs/proposals/EP-0141-taxonomy-cleanup.md) — Taxonomy of algebraic structures.
- [EP-0193: Documentation Architecture Realignment](../../../docs/proposals/EP-0193-documentation-architecture-realignment.md) — Docs realignment with hierarchy.
- [EP-0196: Peripheral Ecosystem Realignment](../../../docs/proposals/EP-0196-peripheral-ecosystem-realignment.md) — Recipes, benchmarks, GUI lab alignment.
- [EP-0254: Ergonomics, State Safety & Codebase Hygiene](../../../docs/proposals/EP-0254-ergonomics-state-safety-ecosystem-bridges-and-hygiene.md) — Codebase hygiene.
- [EP-0255: Unified Algebraic Structure Registry & CLI](../../../docs/proposals/EP-0255-unified-algebraic-structure-registry-and-cli.md) — Structure registry and CLI.

### Related Explorations

- [EXP-0002: Off the Map — Quantum Groups, Free Probability, Topos Logics, and Tropical Cryptosystems](../EXP-0002-off-the-map-frontiers/README.md) — Mathematical frontiers and domain placement.
- [EXP-0014: Uncharted Continents & Protocol Shells](../EXP-0014-uncharted-continents-and-protocol-shells/README.md) — Surface audit and future mathematical territories.
- [EXP-0015: Visual Cartography of Mathematical Continents](../EXP-0015-visual-cartography-of-mathematical-continents/README.md) — Atlas visualization and empirical grounding.

### Evidence and Provenance

The pro-atlas position draws on the project's stated identity in [*The Executable Atlas*](../../../docs/essays/the_executable_atlas.md), Epoch II's retrospective on semiring imperialism, and the reported module inventory in the original pro-contraction draft. The inventory figures (~135 source files, ~57.5k LOC) are retained as reported claims until their audit artifacts can be reproduced.

No code artifacts are bundled, and this plan authorizes no refactoring or public API migration.