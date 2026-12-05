# EXP-0017: Core Contraction & Recipe Demotion — Aligning `src/algebrax/` with the Foundational Algebraic Engine

| Field           | Value                                                                                                                                                                                                                                                                   |
|:----------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **EXP**         | 0017                                                                                                                                                                                                                                                                    |
| **Title**       | Core Contraction & Recipe Demotion — Aligning `src/algebrax/` with the Foundational Algebraic Engine                                                                                                                                                                    |
| **Author**      | Eran Rivlis & The Grand Council (The Steward & Russell)                                                                                                                                                                                                                 |
| **Status**      | Draft                                                                                                                                                                                                                                                                   |
| **Type**        | Architectural & Research Exploration                                                                                                                                                                                                                                    |
| **Created**     | 2026-12-03                                                                                                                                                                                                                                                              |
| **Updated**     | 2026-12-03                                                                                                                                                                                                                                                              |
| **Related EPs** | EP-0099, EP-0130, EP-0131, EP-0141, EP-0193, EP-0196, EP-0254, EP-0255                                                                                                                                                                                                  |

> This is the original pro-contraction plan, preserved from the committed EXP-0017 draft with its original structure and recommendations. It is presented as one alternative, not as the decision of EXP-0017.

---

## 1. Abstract & Context

### 1.1 The Core Question

Has `algebrax` expanded beyond its core identity as a zero-dependency, pure-Python, sparse exact algebra engine? Which modules in `src/algebrax/` are foundational algebraic structures versus applied domains (statistics, signal processing, automata, machine learning) that belong in `recipes/`?

This exploration follows Epoch II's "Great Continental Drift" retrospective (docs/essays/epoch_2_the_great_continental_drift.md), which warned of "semiring imperialism" — squeezing every new structure through a semiring-shaped doorway — and EXP-0014's audit, which surfaced protocol-only shells (`_magma.py`, `_monoid.py`, `_module.py`) with zero concrete classes.

### 1.2 Empirical Ground Truth

A methodical audit of `src/algebrax/` (~135 source files, ~57.5k LOC) across 20 top-level modules/packages found:

- **Core engine modules**: `matrix/`, `tensor/`, `semiring/`, `algebra/`, `trie.py`, `converters.py`, `category/`, `group/`, `lie/`, `rep/`, `variety/`, `topology/homology.py`, `cohomology.py`, `dec.py`, `sheaf.py`, `verification/` — these pass the three-part test (foundational, algebraic identity, not applied).
- **Applied/standalone modules**: `automata.py`, `probability.py`, `galois.py`, `metrics.py`, `analysis/rkhs.py`, `analysis/spectral.py`, parts of `transforms.py` — these are statistics, signal processing, formal languages, or machine learning utilities that do not belong in the core algebraic engine.
- **Thin protocol shells**: `_magma.py`, `_monoid.py`, `_module.py` — protocols without concrete implementations, representing architecture without cargo.

---

## 2. Exploration & Options Analysis

### 2.1 The Three-Part Containment Test

A module stays in `src/algebrax/` only if it passes all three:

| Criterion | Question |
|-----------|----------|
| **Foundational** | Is it needed by multiple other core modules? |
| **Algebraic Identity** | Does it fit the zero-dependency sparse exact algebra engine (sparse dicts, semiring-generalized linear algebra, exact fields)? |
| **Not Applied** | Is it statistics, signal processing, automata, or machine learning? |

### 2.2 Module-by-Module Assessment

#### KEEP in `src/algebrax/` (Core)

| Module | Rationale |
|--------|-----------|
| `matrix/` | Sparse matrix engine — the computational heart. |
| `tensor/` | `AlgebraicTrie`, `einsum`, multipartite tensor semiring — core sparse representation. |
| `semiring/` | Semiring family — the generalized arithmetic engine. |
| `algebra/` | `Field`, `Ring`, protocols — foundational algebraic structures. |
| `trie.py`, `converters.py`, `typing.py` | Core infrastructure. |
| `category/` | Categorical foundations (EP-0200–0208). |
| `group/`, `lie/`, `rep/` | Core algebraic domains (EPs Final). |
| `variety/` | Algebraic varieties, Gröbner bases (EP-0220–0222). |
| `topology/homology.py`, `cohomology.py`, `dec.py`, `sheaf.py`, `persistence.py`, `coalgebra.py` | Core topology/homology domains (EPs Final). |
| `verification/` | Law verification engine (EP-0131). |
| `registry.py` | Structure registry (EP-0255). |
| `analysis/calculus.py` | Gradient, divergence, Laplacian — needed by homology/DEC. |
| `analysis/contraction.py` | Banach fixed-point — supports exact solver certificates. |
| `lattice/` | Phase 12 order theory — foundational to quantales/algebraic logic. |

#### CONTENDERS FOR DEMOTION TO `recipes/` (Tier 1 — Clear)

| Module | LOC | What it is | Why demote |
|--------|-----|------------|------------|
| `automata.py` | 254 | DFA/NFA simulation (`dfa_step`, `nfa_step`, `simulate_dfa`, etc.) | Formal languages/automata theory — not sparse algebra. Standalone utility. |
| `probability.py` | 394 | Classical discrete probability (entropy, KL divergence, Markov chains, Bayesian updates, pagerank) | Statistics/probability, not algebra. Duplicates `pagerank` in `analysis/calculus.py`. |
| `galois.py` | 49 | Thin wrapper: `gf_matrix_mul` = `GaloisField` + `matrix.dot` | 49 LOC wrapper with no unique logic. Could be a recipe or merged into `semiring/`. |
| `metrics.py` | ~200 | `box_counting_dimension`, `sparsity`, `density`, `deepness`, `wideness`, `uniformness` | Meta-analysis of nested mappings. Utility, not algebraic structure. |
| `analysis/rkhs.py` | — | Reproducing Kernel Hilbert Spaces, kernel ridge regression (`rbf_kernel`, `polynomial_kernel`, etc.) | Machine learning / functional analysis. Applied, not core algebra. |
| `analysis/spectral.py` | — | Ramanujan expander graphs, graph Hecke operators | Applied spectral graph theory. Niche compared to core Laplacian/homology. |

#### CONTENDERS FOR DEMOTION TO `recipes/` (Tier 2 — Split or Borderline)

| Module | Recommendation |
|--------|---------------|
| `transforms.py` | **Split.** `convolve`, `z_transform`, `gelfand_transform` are algebraic → keep in core. `dft`, `idft`, `hilbert`, `walsh_hadamard`, `legendre_fenchel`, `lorentz_boost` are signal processing → move to recipe. |
| `analysis/normed.py` | **Borderline.** p-norms, Gram-Schmidt, norms are useful utilities but not core algebraic structures. Could stay as thin utility or move to recipe. |
| `topology/k_theory.py` | **Borderline.** Topological $K^0$, Chern classes, vector bundles (EP-0207). Genuine domain but somewhat niche/applied compared to homology. Keep only if it supports sheaf/cohomology; otherwise recipe. |
| `topology/bundle.py` | **Keep if it supports core** (discrete connections for sheaf/k_theory). Otherwise recipe. |

#### Thin Protocol Shells (Need work, not recipes)

| File | Issue | Recommendation |
|------|-------|---------------|
| `algebra/_magma.py` | 8 protocols, 0 concrete classes | Implement concrete classes or demote to recipes/playground. |
| `algebra/_monoid.py` | 6 protocols, 0 concrete classes | Implement concrete classes or demote. |
| `algebra/_module.py` | 5 protocols, 0 concrete classes (`Module == VectorSpace` isomer) | Implement concrete classes or demote. |

### 2.3 EPs That Should NOT Become Core Continent Modules

| EP | Title | Status | Recommendation |
|----|-------|--------|---------------|
| EP-0151 | Algebraic PageRank & Semiring Random Walks | Final | Already in `probability.py` and `analysis/calculus.py` — consolidate into recipe. |
| EP-0152 | Spectral Graph Theory & Laplacians | Final | Partially in `analysis/` — graph algorithms are applied; keep minimal in core. |
| EP-0230 | Non-Abelian Group FT & Peter–Weyl | Draft | Harmonic analysis — recipe territory. |
| EP-0231 | Algebraic Signal Processing, NTT & Möbius | Draft | Signal processing — recipe. |
| EP-0232 | Graph, Hodge & Sheaf Wavelets | Draft | Wavelets are applied — recipe. |
| EP-0240–0243 | Differential Rings, Ore Algebras, etc. | Draft | Differential/symbolic algebra — recipe unless foundational. |
| EP-0263 | Matroids & Tutte Polynomials | Draft | Combinatorial — could be core lattice extension, but borderline. |
| EP-0264 | Quantales & Scott Domains | Draft | Niche — recipe or careful core addition. |

### 2.4 Options Considered

| Option | Scope | Pros | Cons | Verdict |
|--------|-------|------|------|---------|
| **A: Status Quo** | No changes; keep all modules in core | Zero disruption; no migration cost | Core continues to bloat; applied domains dilute algebraic identity; thin shells remain as protocol-only | **Rejected** |
| **B: Full Contraction** | Demote all Tier 1 + Tier 2 to recipes; split `transforms.py` | Clean core; strong algebraic identity; eliminates thin shells | Migration cost; import breakage; some borderline modules may be needed by users | **Selected (phased)** |
| **C: Minimal Contraction** | Demote only Tier 1 (clear cases); leave Tier 2 and thin shells | Lower migration cost; less breakage | Leaves applied domains and thin shells in core; incomplete cleanup | **Deferred** |

### 2.5 Alternative Proposals

The following alternatives avoid or reduce module demotion by reorganizing within the core:

| Alternative | Description | Rationale |
|:------------|-------------|-----------|
| **D: Move `GaloisField` into `galois.py`** | Relocate `class GaloisField` from `algebra/_field.py` → `galois.py`, making `galois.py` the canonical home for finite-field arithmetic. Update imports in `registry.py`, `semiring/__init__.py`, `verification/_registry_bridge.py`, `algebra/__init__.py`. | `galois` is documented as a core domain ("Finite field matrix arithmetic GF(p^m)"). `galois.py` (49 LOC) is currently a thin wrapper; moving the implementation there makes it self-contained and authoritative. Avoids demoting a module that users expect at `algebrax.galois`. |
| **E: Consolidate overlapping probability/analysis** | Merge `pagerank`, `markov_steady_state`, and related functions from `probability.py` into `analysis/calculus.py` (where they already partially exist). Demote `probability.py` as a recipe-only utility for entropy/KL/Bayes. | Eliminates duplicate `pagerank` implementations. Keeps graph calculus in `analysis/` (core) and information theory in `recipes/`. |
| **F: Promote thin protocol shells to concrete implementations** | For `_magma.py`, `_monoid.py`, `_module.py`: add minimal concrete classes (e.g., `FreeMonoid`, `VectorSpaceOverField`) directly in those files, then demote only if genuinely unused. | Turns "architecture without cargo" into usable foundations without expanding the core footprint. |
| **G: Extract algebraic transforms from `transforms.py`** | Move `convolve`, `z_transform`, `gelfand_transform` into a new core module `algebrax/algebra/transform.py` (or `algebrax/semiring/transform.py`). Demote the signal-processing remainder (`dft`, `hilbert`, etc.) to recipes. | Keeps genuinely algebraic transforms in core; cleanly separates signal processing. |

---

## 3. Architectural Synthesis & Constraint Alignment

### 3.1 Alignment with `PRINCIPLES.md` (The Council Framework)

| Pillar | Assessment |
|--------|-----------|
| **Symmetry (Noether)** | Core modules are balanced around sparse mappings and semiring ops. Applied modules (automata, probability, RKHS) break this symmetry — they are domain-specific utilities, not algebraic structures. |
| **Falsifiability (Popper)** | Core modules have law witnesses and verification oracles. Applied modules lack algebraic laws — they are heuristic or statistical, not axiomatically verifiable. |
| **Efficiency (Shannon)** | Core modules are minimal representations of algebraic solutions. `galois.py` (49 LOC wrapper) and `metrics.py` (~200 LOC meta-analysis) are not minimal — they are convenience wrappers. |
| **Safety (The Golem)** | Core modules are immutable-by-default with explicit contracts. Applied modules (probability, signal processing) introduce floating-point approximations and stateful simulation. |
| **Clarity (Feynman)** | Core modules pass the Freshman Test (sparse matrices, semirings, tensor networks). Applied modules (RKHS, wavelets, automata) require domain-specific jargon to explain. |
| **Consistency (Russell)** | Core modules have distinct, non-overlapping definitions. `probability.py` overlaps with `analysis/calculus.py` (pagerank). `galois.py` overlaps with `semiring/`. |
| **Harmony (The Steward)** | Pragmatism: move forward with least friction. Phased demotion preserves backward compatibility via re-exports. |
| **Curiosity (The Explorer)** | Novelty is preserved — applied domains live in `recipes/` where they can be explored without polluting the core engine. |

### 3.2 The Dennis Point Applied

Before demoting any module, ask: *"Is this a fundamental algebraic structure that every user needs, or is this a specialized application that belongs in `recipes/`?"*

- **`automata.py`**: Specialized application (formal languages). → Recipe.
- **`probability.py`**: Specialized application (statistics). → Recipe.
- **`galois.py`**: Thin wrapper, no unique logic. → Recipe or merge into `semiring/`.
- **`metrics.py`**: Utility meta-analysis, not algebraic structure. → Recipe.
- **`rkhs.py`**: Machine learning. → Recipe.
- **`spectral.py`**: Applied spectral graph theory. → Recipe.

### 3.3 Backward Compatibility Strategy

Demoted modules should remain importable via `algebrax` top-level re-exports (deprecated) or via `algebrax.recipes` namespace, following EP-0130 (API Consistency) and EP-0255 (Unified Structure Registry).

---

## 4. The Verdict / Actionable Design

### Phase 1: Immediate Demotions (Tier 1 — Clear Cases)

Move the following from `src/algebrax/` to `recipes/`:

1. `src/algebrax/automata.py` → `recipes/automata/`
2. `src/algebrax/probability.py` → `recipes/probability/`
3. `src/algebrax/galois.py` → `recipes/galois/` (or merge into `semiring/`)
4. `src/algebrax/metrics.py` → `recipes/metrics/`
5. `src/algebrax/analysis/rkhs.py` → `recipes/rkhs/`
6. `src/algebrax/analysis/spectral.py` → `recipes/spectral/`

### Phase 2: Split `transforms.py`

- Keep algebraic: `convolve`, `deconvolve`, `z_transform`, `iz_transform`, `gelfand_transform`
- Move to recipe: `dft`, `idft`, `hilbert`, `iwalsh_hadamard`, `walsh_hadamard`, `legendre_fenchel`, `lorentz_boost`

### Phase 3: Borderline Decisions

| Module | Decision Gate | Outcome |
|--------|--------------|---------|
| `analysis/normed.py` | Is p-norm/Gram-Schmidt needed by any core module? | Keep if yes; recipe if no. |
| `topology/k_theory.py` | Does k_theory support sheaf/cohomology/coalgebra? | Keep if yes; recipe if standalone. |
| `topology/bundle.py` | Does bundle support discrete connections for core? | Keep if yes; recipe if standalone. |

### Phase 4: Thin Protocol Shells

| File | Action |
|------|--------|
| `algebra/_magma.py` | Implement concrete semigroup/monoid classes OR demote to `recipes/semigroups/`. |
| `algebra/_monoid.py` | Implement concrete classes OR demote to `recipes/monoids/`. |
| `algebra/_module.py` | Implement concrete module/vector space classes OR demote to `recipes/modules/`. |

### Phase 5: EP Freeze

Complete Phase 8.5 (`EP-0254`, `EP-0255`), Phase 9 (`EP-0222`), Phase 12 Wave 1 (`EP-0260`), and Phase 10 (`EP-0230`–`EP-0232`) before allocating any new `EP-0270+` continent numbers.

### Backward Compatibility

- Add deprecated re-exports in `algebrax/__init__.py` for demoted modules.
- Update `zensical.toml` navigation to reflect recipe locations.
- Add migration guide in `docs/guide/`.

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

- [EXP-0002: Off the Map — Quantum Groups, Free Probability, Topos Logics, and Tropical Cryptosystems](../EXP-0002-off-the-map-frontiers/README.md) — Applied frontiers that belong in recipes.
- [EXP-0007: Canonical Surface Consolidation & Zero-Alias Purge](../EXP-0007-canonical-surface-and-alias-consolidation/README.md) — Prior consolidation effort.
- [EXP-0014: Uncharted Continents & Protocol Shells](../EXP-0014-uncharted-continents-and-protocol-shells/README.md) — Surface audit that identified thin shells.

### Bundled Artifacts

This exploration is based on a methodical audit of:
- `src/algebrax/` (~135 source files, ~57.5k LOC)
- `docs/proposals/` (~80+ EPs across 12 phases)
- `docs/essays/epoch_2_the_great_continental_drift.md` — Epoch II retrospective on semiring imperialism
- `recipes/` (~50 existing recipe files)

No new code artifacts are bundled; this is a planning document for future refactoring work.