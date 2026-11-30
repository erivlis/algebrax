# EXP-0015: Visual Cartography of Mathematical Continents — Oracle Δ Code, Academic Precedents, `EP-0120` Synergy & `Graphinate`

| Field           | Value                                                                                                                                                                     |
|:----------------|:--------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **EXP**         | 0015                                                                                                                                                                      |
| **Title**       | Visual Cartography of Mathematical Continents — Oracle Δ Code, Academic Precedents, `EP-0120` Synergy & `Graphinate`                                                      |
| **Author**      | Eran Rivlis & Antigravity                                                                                                                                                 |
| **Status**      | **Active** *(Pure Exploration — Living Cartographic Study)*                                                                                                               |
| **Type**        | Architectural, Cartographic & Research Exploration                                                                                                                        |
| **Created**     | 2026-11-29                                                                                                                                                                |
| **Updated**     | 2026-11-30                                                                                                                                                                |
| **Related EPs** | [EP-0120](../../../docs/proposals/EP-0120-algebraic-web-explorer.md), [EP-0255](../../../docs/proposals/EP-0255-unified-algebraic-structure-registry-and-cli.md), [EP-0001](../../../docs/proposals/EP-0001-roadmap.md) |
| **Companion Essay** | [*The Executable Atlas*](../../../docs/essays/the_executable_atlas.md) ([haiku](../../../docs/essays/the_executable_atlas.haiku.md)) |

---

## 1. Abstract & Context

As documented in [`EXP-0014`](../EXP-0014-uncharted-continents-and-protocol-shells/README.md), `algebrax` has grown from a sparse semiring matrix kernel into a multi-continent mathematical library spanning **103 domain source files (27,253 non-empty LOC)** plus 10 infrastructure files (`__init__.py`, `__main__.py`, `display.py`, `verification/`). Its surface now stretches across sparse linear algebra, rings/fields/polynomials, semirings & automata, finite groups, Lie & Clifford algebras, representations & quantum groups, algebraic varieties, simplicial topology/DEC/sheaves, enriched categories, harmonic analysis, probability, and upcoming Phase 11–12 continents (differential/Ore algebras, posets/lattices/matroids/quantales).

A linear table of contents or flat module list can no longer convey *how* these mathematical domains inter-relate—which structures enrich which containers, where fundamental dualities live (Nullstellensatz, Peter–Weyl, Alexander–Whitney, Birkhoff, Whitney–Rota), or how computational pipelines cross domain borders.

This exploration anchors AlgebraX's **North Star (`2 + 3 → 1`)** articulated in [*The Executable Atlas*](../../../docs/essays/the_executable_atlas.md): **Living Mathematical Cartography & Pedagogy** (`2`) intertwined with a **Falsifiable, Executable Research Workbench** (`3`), where **Rapid Prototyping & Targeted Production** (`1`) emerge downstream as natural consequences with honest pure-Python performance boundaries and optional NumPy/SciPy/Graphinate Escape Hatches.

Staying intentionally in **pure exploration mode** (no new EPs drafted, no `src/algebrax/` code modified), we investigate four coupled architectural questions:

1. **Academic & Educational Precedents**: What visual metaphors and formal cartographic frameworks already exist in mathematical science mapping and formalized mathematics?
2. **The Epistemic Trap ("What if the code is wrong?")**: Generating diagrams purely from code imports or introspection suffers from confirmation bias—missing mathematical bridges look invisible, and accidental architectural leaks look intentional. How do we establish a normative, directed mathematical **Oracle** that falsifies and guides the codebase?
3. **Impact of and upon `EP-0120` (*The Algebraic Web Explorer*) & `EP-0255` (*Structure Registry*)**: How should visual continent cartography—and pure-Python WebAssembly (`Pyodide`) execution—reshape `EP-0120`'s browser studio, and what constraints does `EP-0120` impose back on cartographic tooling?
4. **Visualization Tooling & `github.com/erivlis/Graphinate`**: Where do static vector/Mermaid diagrams, constraint diagrammers (Penrose, D2), interactive 2D graph canvases (Cytoscape.js, D3), self-contained HTML5/SVG Overworld prototypes, and the author's own **`Graphinate`** library (`LGPL-3.0`, NetworkX + D3 + Mermaid + GraphQL + offline 3D WebGL viewer) fit within AlgebraX's strict MIT / minimal-dependency core?

---

## 2. Exploration & Options Analysis

### 2.1 Academic & Educational Literature Survey

Mapping the topology of mathematics is an active interdisciplinary field spanning scientometrics, visual analytics, mathematics education, and formal theorem proving. Nine landmark systems directly inform AlgebraX's cartography:

| System / Author | Corpus & Anchoring | Visual Metaphor | Key Lesson for AlgebraX |
|:---|:---|:---|:---|
| **OpenMathMap / OpenMathMap 2** (Dörrie, Kohlhase, Linsen — KWARC / FIZ Karlsruhe) | ~3.3M zbMATH articles over **MSC2010/2020** (63 top-level, 529 3-digit, 6,022 5-digit classes) | Multi-scale **Voronoi landmass atlas** (Leaflet / OpenStreetMap zoom tiers) | Anchor continents in **MSC2020** codes so domain borders reflect mathematical consensus rather than accidental Python folder layout. |
| **Mathematical Atlas** (Dave Rusin, 1998–2001) | MSC co-classification networks | Proportional disciplinary bubbles with cross-subject proximity | Proportional node area (LOC / concrete structures) immediately conveys maturity vs. nascent shells. |
| **Panorama of Mathematics — *Map of Maths*** (Andreas Loos, DMV 2015) | zbMATH MSC + arXiv cross-listing networks | Networked cluster topography | Cross-listing edges reveal *interdisciplinary bridges* as first-class landmarks, not visual clutter. |
| **UCSD Map of Science / *Places & Spaces* / *Atlas of Macroscopes*** (Katy Börner, Indiana Univ. CNS; with Stephen Kobourov / Dagstuhl 21152 GRAM) | Multi-disciplinary citation & topic graphs | Mercator-style sphere of disciplinary continents + multi-level **geographic map metaphors** | Geographic metaphors leverage human spatial memory far better than raw hairball graphs—*if* coordinates are semantically stable across releases. |
| **Quanta Magazine — *The Map of Mathematics*** (Kim Albrecht & Jonas Parnow) | Editorial curated math taxonomy | Four interactive territories (*Numbers*, *Shapes*, *Change*, *Passages*) | Storytelling requires *multiple curated lenses* (e.g., dualities, engines) rather than dumping every node at once. |
| **DIMM** (*Digital Interactive Mathematical Maps*, Univ. of Passau) | Historical & conceptual math dependencies | **3D graph** (chronology × conceptual dependency) | 3D layouts excel at interactive exploration and layered dependency inspection, but lose readability in static print/docs. |
| **Domain of Science** (Dominic Walliman) | Educational curriculum synthesis | Hand-crafted regional poster infographic | A single memorable "hero map" lowers onboarding friction (*Feynman's Freshman Test*). |
| **Lean Blueprint** (`PatrickMassot/leanblueprint` + decoupled `plastexdepgraph`), **LeanArchitect**, **KnowTeX** | Formalized theorem & definition dependency graphs | Color-coded node rings tracking **stated / ready / formalized / in-Mathlib** status | **Direct inspiration for AlgebraX**: overlay *implementation & verification status* (Live / Partial / Protocol Shell / Planned) directly onto a normative mathematical dependency graph. |
| **MathlibExplorer** (`Crispher/MathlibExplorer`) & **TheoremGraph** | Lean 4 Mathlib DAG; 11.7M arXiv statements linked to 388k Lean declarations | Left-to-right **prerequisite DAG** + literature-to-code cross-linking | Separating *conceptual prerequisite flow* from *actual import structure* turns visualization into an engineering compass. |

---

### 2.2 The Epistemic Architecture: Dual-Source **Oracle Δ Code**

> *"If diagrams are derived solely from code, what happens when the code is wrong?"* — The Architect

A diagram generated exclusively from `ast` imports or runtime reflection suffers from **epistemic circularity**:

- **Invisible Omissions**: If `variety/k_theory.py` and `topology/k_theory.py` fail to connect, a code-only graph simply omits the edge—making a major missing mathematical bridge look normal.
- **Legitimized Leaks**: If `semiring/_registry.py` reaches across continents to import `clifford.py`, a code-only diagram draws an authoritative arrow between Semirings and Symmetry—canonizing an architectural bug as a feature.

Applying **Popper's Falsifiability** and **Lean Blueprint's** dual-layer status model, we split visual truth into two orthogonal graphs:

```text
  Normative Mathematical Oracle                    Empirical Codebase Reality
  (sources/math_oracle_ontology.json)              (AST imports + EP-0255 algebrax.registry)
  • MSC2020 continent taxonomy                     • Live file/LOC/protocol/class counts
  • Bourbaki / Mathlib / nLab bridges              • Actual runtime & TYPE_CHECKING imports
  • Fundamental Noether dualities                  • Verified Law* witness execution status
                     │                                              │
                     └────────────────────┬─────────────────────────┘
                                          ▼
                         Directed Oracle Δ Code Differential Engine
                                (sources/atlas_generator.py)
                                             │
       ┌───────────────────┬─────────────────┴───────────┬──────────────────────────┐
       ▼                   ▼                             ▼                          ▼
[1] VERIFIED        [2] MISSING ORACLE         [3A] LAYERING INVERSION    [3B] CROSS-CONTINENT LEAK
In Oracle ∩ Code    In Oracle \ Code           Reverse of asymmetric      In Code \ Oracle
(Solid Cyan)        (Dashed Amber Radar)       Oracle bridge (Orange ↺N)  (Dotted Crimson !N)
```

---

### 2.3 Empirical Live Audit (`oracle_vs_code_diff.json` — Schema v1.1 Directed & Triaged)

To ground this exploration empirically (**Francis Bacon**), we authored a normative 12-continent, 36-bridge directed Oracle ([`math_oracle_ontology.json`](./sources/math_oracle_ontology.json), **v1.1**) and ran our zero-dependency AST auditor ([`atlas_generator.py`](./sources/atlas_generator.py)) against live `src/algebrax/**/*.py`.

Upgrading from undirected v1.0 (27 bridges: 18 verified, 9 missing, 12 mixed anomalies) to **directed v1.1** promoted the 9 legitimate foundational Class-B edges (`rep → core`, `semiring → algebra_base`, `topology → semiring`, `category → algebra_base`, `harmonic → algebra_base`, `harmonic → semiring`, `symmetry → semiring`, `probability → core`, `order → core`) and attached explicit `symmetric: true/false` directionality to every bridge. This eliminated all 9 false positives while isolating **exact layering inversions** (`↺N`) from **unmapped cross-continent leaks** (`!N`).

#### Live Continent Census (103 Domain Files · 27,253 Non-Empty LOC)

*(Plus 10 cross-cutting infrastructure files intentionally outside domain continents: `__init__.py`, `__main__.py`, `display.py`, and 7 files under `verification/`.)*

| Continent | MSC2020 | Empirical State | Files | LOC | Protocols | `Law*` Mixins | Concrete Classes | Public Functions |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|
| **Rings, Fields & Polynomials** (`algebra_base`) | `12E · 13A · 16Y` | `implemented` | 26 | 4,966 | 90 | 10 | 33 | 17 |
| **Core Storage & Sparse Linear** (`core`) | `15A · 65F` | `implemented` | 13 | 4,180 | 0 | 0 | 3 | 85 |
| **Representations, Quivers & Quantum** (`rep`) | `20C · 16G20 · 17B37` | `implemented` | 9 | 4,013 | 2 | 0 | 8 | 68 |
| **Topology, DEC, Sheaves & K-Theory** (`topology`) | `55N · 58A · 19L` | `implemented` | 11 | 3,332 | 2 | 0 | 14 | 35 |
| **Groups, Lie & Clifford** (`symmetry`) | `20B · 17B · 15A66` | `implemented` | 11 | 3,196 | 0 | 0 | 10 | 40 |
| **Algebraic & Tropical Varieties** (`variety`) | `14A · 14T` | `implemented` | 7 | 2,437 | 6 | 0 | 3 | 14 |
| **Harmonic Analysis & Spectral** (`harmonic`) | `42A · 43A · 05C50` | `partial` | 7 | 2,020 | 0 | 0 | 3 | 39 |
| **Semirings, Kleene & Automata** (`semiring`) | `16Y60 · 68Q45` | `partial` | 9 | 1,503 | 0 | 0 | 25 | 6 |
| **Categories, Enriched & Topos** (`category`) | `18A · 18B25 · 18D` | `partial` | 8 | 925 | 15 | 1 | 10 | 2 |
| **Order, Lattices & Matroids** (`order`) | `06A · 06D · 05B35` | `protocol_shell` | 1 | 369 | 0 | 0 | 0 | 13 |
| **Probability, Moments & Free Prob** (`probability`) | `60B · 46L54` | `partial` | 1 | 312 | 0 | 0 | 0 | 14 |
| **Differential Rings & Ore Algebras** (`differential`) | `12H05 · 16S32` | `unimplemented` | 0 | 0 | 0 | 0 | 0 | 0 |
| **Total Mapped Domain Surface** | — | **6 Live · 4 Partial · 1 Shell · 1 Planned** | **103** | **27,253** | **115** | **11** | **111** | **333** |

#### Directed Differential Bridge Audit (36 Directed Oracle Bridges · 33 Directed Live Import Edges)

- **27 / 36 Verified Oracle Bridges** (aligned with normative directionality; zero false-positive noise after v1.1 triage).
- **9 / 36 Missing Oracle Bridges (Roadmap Radar)**:
  1. `variety → topology` (*`K0/K1/K2M` algebraic K-theory bridge* — `variety/k_theory.py` and `topology/k_theory.py` currently exist as disconnected islands!)
  2. `harmonic → rep` (*Non-Abelian Group FT — Phase 10 `EP-0230`*)
  3. `harmonic → order` (*Rota Poset Zeta/Möbius Transform — `EP-0231`/`EP-0260`*)
  4. `order → symmetry` (*Subgroup lattice `Sub(G)` — Phase 12 `EP-0260`*)
  5. `order → semiring` (*Łukasiewicz MV & Quantales — Phase 12 `EP-0262`/`EP-0264`*)
  6. `order → category` (*Galois adjunctions & Alexandroff Topos — Phase 12 `EP-0261`/`EP-0262`*)
  7. `probability → semiring` (*Binomial moment semirings — `EP-0149`*)
  8. `differential → algebra_base` (*Weyl & Ore skew-polynomial rings — Phase 11 `EP-0240`/`EP-0241`*)
  9. `differential → variety` (*Characteristic varieties & Kähler $\Omega^1$ — Phase 11 `EP-0240`*)
- **5 Class-A Layering Inversions (`↺N` — Reverse of Asymmetric Oracle Bridges)**:
  1. `algebra_base → semiring` (**4 runtime refs**: `algebra/_non_assoc.py`, `algebra/_path_algebra.py`, `algebra/_semiring.py`) — Layer-2 protocol definitions reaching down into Layer-3 concrete `semiring` providers (normative: `semiring → algebra_base`).
  2. `core → algebra_base` (**3 runtime refs**: `matrix/closure.py`, `matrix/decompose.py`, `matrix/eliminate.py`) — sparse linear kernels importing concrete algebra types (normative: `algebra_base → core`).
  3. `core → semiring` (**3 runtime refs**: `matrix/core.py`, `tensor/core.py`, `trie.py`) — container kernels importing concrete semiring modules directly (normative: `semiring → core`).
  4. `semiring → symmetry` (**3 runtime refs**: `semiring/__init__.py`, `semiring/_registry.py`, `semiring/algebraic.py`) — **independently rediscovered** the exact cross-continent registry leak targeted by `EP-0255` (normative: `symmetry → semiring`).
  5. `symmetry → rep` (**2 refs** — 1 runtime, 1 `TYPE_CHECKING`: `lie/__init__.py`) — reverse coupling against Peter–Weyl / Schur character duality (normative: `rep → symmetry`).
- **1 Class-A Cross-Continent Leak (`!N` — Unmapped Code-Only Coupling)**:
  1. `probability → harmonic` (**1 runtime ref**: `probability.py`) — unmapped direct import across continents.

> **Key Takeaway**: Neither the Oracle nor the Codebase is infallible on day one. The directed **Oracle Δ Code v1.1** diff turns every discrepancy into a surgical architectural signal: **0 Class-B noise**, **9 explicit roadmap frontiers**, **5 exact layering inversions**, and **1 unmapped cross-continent leak**.

---

### 2.4 Visual Paradigms & Interactive Overworld Prototype

No single diagram answers every question. Our exploration prototyped **four complementary programmatic lenses** generated deterministically from `math_oracle_ontology.json` + live AST scans (under [`sources/diagrams/`](./sources/diagrams/)), unified inside a **zero-CDN interactive HTML5/SVG Overworld Atlas prototype** ([`sources/overworld_atlas_prototype.html`](./sources/overworld_atlas_prototype.html)), alongside **two generative AI editorial concept mockups** (under [`mockups/`](./mockups/)):

| Lens | Prototype Artifact | Primary Question Answered | Strengths | Limitations |
|:---|:---|:---|:---|:---|
| **1. Cartographic Continent Atlas** | [`continent_atlas.svg`](./sources/diagrams/continent_atlas.svg) | *"What is the geography of AlgebraX, where are we mature, and where are the gaps?"* | High spatial memorability; encodes MSC2020, LOC/class size, Lean-Blueprint status rings, and 4 directed bridge classes simultaneously. | Edge crossings grow dense above ~35 bridges without interactive filtering. |
| **2. Harry Beck Octilinear Transit Map** | [`subway_transit_map.svg`](./sources/diagrams/subway_transit_map.svg) | *"Which computational engines traverse which continents, and where are the Grand Central interchanges?"* | Clarifies 5 orthogonal engine lines (*RREF*, *Semiring Closure*, *Rota/Order*, *Symmetry/Hopf*, *Categorical/Sheaf*) and highlights multi-line hubs (`algebra_base`, `order`, `category`, `variety`, `topology`). | Abstracts away directional import asymmetries and exact coupling weights. |
| **3. Zero-Crossing 12×12 Differential Matrix** | [`oracle_vs_code_matrix.svg`](./sources/diagrams/oracle_vs_code_matrix.svg) | *"Exactly which continent imports which, and where do Oracle and Code disagree?"* | **Zero edge crossings**; preserves directed asymmetry (`row imports col`), exact import counts, diagonal file counts, orange `↺N` layering inversions, and crimson `!N` cross-continent leaks. | Analytical/engineering view—less intuitive for first-time learners than the Atlas. |
| **4. Noether Duality Compass (Mermaid)** | [`noether_duality_compass.mmd`](./sources/diagrams/noether_duality_compass.mmd) | *"What are the fundamental algebra ↔ geometry/spectral dualities?"* | Renders natively in Zensical docs with zero build plugins; pairs 4 live dualities (`<-->`) against 4 roadmap dualities (`<-.->`). | Limited typographic control; Mermaid auto-layout struggles with >20 dense nodes. |
| **5. Interactive Overworld Atlas (HTML5/SVG)** | [`overworld_atlas_prototype.html`](./sources/overworld_atlas_prototype.html) | *"How does `EP-0120` unify all 4 lenses with click-to-inspect Continent Drawers and Micro-Lab entry points offline?"* | **100% self-contained, zero-CDN single HTML file** built by [`overworld_html_builder.py`](./sources/overworld_html_builder.py); provides 5 interactive views (Atlas, Transit, 12×12 Matrix, Dualities, Audit Table), search filter, Dark/Light toggle, and click-to-inspect Continent Drawer with `EP-0120` Micro-Lab cards. | Prototype uses build-time JSON snapshot; live in-browser Python execution awaits Pyodide/`EP-0120` Standards Track. |

#### The Dennis Point on Generative Raster Concept Art vs. Data-Driven Diagrams

We intentionally generated two editorial 16:9 concept mockups—[`continent_atlas_concept_mockup.jpg`](./mockups/continent_atlas_concept_mockup.jpg) and [`transit_map_concept_mockup.jpg`](./mockups/transit_map_concept_mockup.jpg)—to evaluate AI-generated visual infographics. Both deliver rich color palettes and editorial atmosphere, **and both empirically prove why raster/AI illustrations must never serve as documentation diagrams**:

- Small mathematical typography hallucinates or garbles, and geographical silhouettes drift toward Earth-like coastlines and generic city labels rather than AlgebraX's actual ontology.
- A raster image cannot be diffed in Git, cannot hyperlink to `src/algebrax/`, and instantly rots the moment a module or EP ships.

**Rule of Thumb**: Use concept art strictly as a *palette and aesthetic moodboard*; generate every real diagram programmatically (SVG / Mermaid / Canvas / WebGL) from structured JSON truth.

---

### 2.5 Advanced Visualization Tooling & Deep Dive on `erivlis/Graphinate`

We evaluated seven concrete visualization technologies against AlgebraX's constraints (MIT license, Python ≥ 3.11, single runtime dependency `mappingtools>=0.10.0`, Zensical docs, offline-first):

| Tool / Library | License & Stack | Best Fit | Trade-Offs / Constraints |
|:---|:---|:---|:---|
| **Zero-Dep Python SVG + JSON** (`atlas_generator.py`) | MIT / Python stdlib | Deterministic CI-generated static atlases, transit maps, and 12×12 coupling matrices embedded directly in Zensical docs. | Zero external binaries or Node toolchains; hand-coded layout coordinates require deliberate curation. |
| **Mermaid** (Zensical native) | MIT / Browser JS | Small-to-medium dualities (`noether_duality_compass.mmd`), protocol ladders, sequence flows. | Already native in `zensical.toml`; degrades into tangled layouts on dense 12+ continent cross-bridge graphs. |
| **D2** (Terrastruct) | MPL-2.0 / Go CLI | Publication-grade static architectural diagrams with nested containers, LaTeX math, adaptive dark mode, and pluggable `dagre`/`ELK`/`TALA` layouts. | Requires external Go binary (`d2`) in CI/dev environment; static output only. |
| **Penrose** (CMU, SIGGRAPH 2020) | MIT / TypeScript (`.domain`/`.substance`/`.style`) | **Mathematical concept illustrations** (commuting diagrams, fiber bundles, Galois connections, Hasse lattices) via numerical constraint optimization. | Extraordinary for *within-continent* mathematical theorems (e.g. `docs/concepts.md`), not designed for dynamic codebase-diff software graphs. |
| **Cytoscape.js** | MIT / HTML5 2D Canvas | Interactive 2D **compound-node ontology explorer** (zoom into a continent to expand its classes/protocols) for 100–2,000 nodes. | Best-in-class 2D interactive compound graph engine, though bundling a JS library inside `EP-0120` trades off against pure-vanilla ES2024 purity. |
| **D3.js / Observable Plot** | ISC / JS | Bespoke interactive 2D infographics (chord diagrams, Voronoi atlases, custom force/semantic hybrids). | High visual ceiling, higher bespoke JS maintenance cost. |
| **`github.com/erivlis/Graphinate`** | **LGPL-3.0** / Python ≥ 3.11 + NetworkX (+ optional Strawberry GraphQL & NumPy) | **Dynamic multi-target graph pipeline & live 3D WebGL interactive topology explorer.** | Shares AlgebraX's exact author & Council/Zensical DNA; see dedicated deep dive below. |

#### Deep Dive: `github.com/erivlis/Graphinate` as a First-Class Visualization Escape Hatch

Inspecting [`github.com/erivlis/Graphinate`](https://github.com/erivlis/Graphinate) reveals an unusually tight structural isomorphism with AlgebraX's **Oracle Δ Code** model:

1. **Algebraic Graph Model Composition (`+` / `GraphModel.merge()`)**:
   In Graphinate (`graphinate.modeling`), graph layers are declared as generator functions decorated with `@model.node(...)` and `@model.edge(...)` and composed algebraically via `unified_model = oracle_model + code_delta_model`. This maps 1-to-1 onto overlaying normative Oracle bridges with empirical codebase deltas (see our illustrative adapter [`sources/graphinate_adapter_sketch.py`](./sources/graphinate_adapter_sketch.py)).
2. **One Model, Four Output Builders (`graphinate.builders`)**:
   - `NetworkxBuilder` → quantitative graph analytics (betweenness centrality of continents, strongly connected import cycles, minimum feedback arc sets to break circular dependencies).
   - `D3Builder` → standardized node/link JSON directly consumable by `EP-0120`'s browser studio.
   - `MermaidBuilder` → auto-generated Zensical-ready Mermaid diagrams.
   - `GraphQLBuilder` + `graphinate.server` → instant Strawberry GraphQL introspection API paired with a **100% offline 3D WebGL force-directed graph viewer requiring zero external CDNs**.

#### Two Dennis Points on `Graphinate`

1. **License & Footprint Boundary (MIT vs. LGPL-3.0)**:
   `algebrax` is **MIT-licensed** with a strict single-dependency runtime (`mappingtools>=0.10.0`). `graphinate` is **LGPL-3.0** and pulls in `networkx` (plus `strawberry-graphql`/`uvicorn` for `[server]`). Therefore, `graphinate` MUST **never** enter `[project.dependencies]`. It belongs cleanly behind an **Escape Hatch**—either an optional dev/viz dependency group (`[dependency-groups] viz = ["graphinate[server]"]`) or a standalone `recipes/` script that reads `oracle_vs_code_diff.json` and `algebrax catalog --format json` out-of-process. Under LGPL-3.0, using an unmodified library as an optional external visualization tool preserves AlgebraX's pure MIT core cleanly.
2. **3D Force-Directed Exploration vs. Deterministic Semantic 2D Cartography**:
   Force-directed 3D WebGL graphs (Graphinate, DIMM) are phenomenal for *dynamic exploration*—rotating clusters, spotting unexpected import bridges, and querying node neighborhoods via GraphQL. However, force layouts have no stable cardinal semantics ("Where is Order Theory? It moved!"). Educational infographics and docs still require **deterministic semantic 2D projections** (the Continent Atlas, Harry Beck Transit Map, Zero-Crossing Matrix, and Left-to-Right Prerequisite DAG). **Verdict**: Graphinate and deterministic 2D SVG/Canvas are *complementary lenses*, not competitors.

---

## 3. Architectural Synthesis & Constraint Alignment

### 3.1 Alignment with AlgebraX Core Principles

- **Shannon (Minimal Representation)**: One canonical data contract—`math_oracle_ontology.json` + live AST / `EP-0255` registry → `oracle_vs_code_diff.json`—feeds *every* renderer (SVG, Mermaid, `EP-0120` Web Studio, and Graphinate). No hand-maintained duplicate diagrams.
- **Popper & Bacon (Falsifiability & Empiricism)**: Every rendered bridge is backed by file-level provenance (`forward_files`, `reverse_files`) and reproducible CLI runs. CI can optionally assert zero *new* unacknowledged Class-A code-only couplings.
- **Noether (Symmetry)**: Separating *what mathematically ought to connect* (Oracle) from *what currently imports what* (Code) makes bidirectional dualities and asymmetric layering violations immediately visible.
- **Dennis (Zero Core Bloat)**: Zero new runtime dependencies added to `pyproject.toml`; every prototype in this exploration runs on stock Python 3.11+ stdlib.

### 3.2 Bidirectional Impact: `EP-0120` (*Algebraic Web Explorer*) & `EP-0255` (*Structure Registry*)

[`EP-0120`](../../../docs/proposals/EP-0120-algebraic-web-explorer.md) (`Draft`, created `2026-08-02`) was originally authored during AlgebraX's Phase 2 era as a flat 5-tab browser laboratory (`Semirings`, `Homology`, `Clifford`, `Galois`, `Kleisli`) built with zero-framework HTML5/CSS/ES2024 Canvas. Meanwhile, [`EP-0255`](../../../docs/proposals/EP-0255-unified-algebraic-structure-registry-and-cli.md) (`Accepted`, `2026-11-28`) introduces `algebrax.registry` and `python -m algebrax catalog --format json` specifically to feed `EP-0120`'s build-time manifest.

#### Impact *upon* `EP-0120` (Overworld Atlas → Micro-Laboratory Architecture)

Instead of greeting users with five unrelated tabs that omit Phases 6–12 (Lie, Representations, Varieties, Harmonic Analysis, Differential/Ore, Lattices/Matroids), visual cartography transforms `EP-0120` into a **two-level Zoomable Macroscope** (inspired by Katy Börner's *Atlas of Macroscopes* & OpenMathMap):

1. **Level 0 — The Overworld Atlas (New Default Landing View)**:
   Consumes two static build-time JSON manifests generated by Python:
   - `oracle_vs_code_diff.json` (continent geometry, MSC2020 metadata, Oracle Δ Code bridges, transit lines, dualities).
   - `catalog.json` from `EP-0255` (`python -m algebrax catalog --format json` — live structures, reified protocols, `Law*` witnesses, AMDS signatures).
   Users toggle seamlessly between **Continent Atlas**, **Transit Map**, **12×12 Matrix**, and **Duality Compass** lenses right in the browser, hover any bridge to see its theorem & implementing files, and inspect Lean-Blueprint status badges (`LIVE`, `PARTIAL`, `SHELL`, `PLANNED`).
2. **Level 1 — Interactive Micro-Laboratories (Continent Drill-Down)**:
   Clicking a continent zooms into its dedicated interactive sandbox—preserving all five original `EP-0120` laboratories (`Semiring` → Matrix Powers, `Topology` → Simplicial Homology & Betti Barcodes, `Symmetry` → Clifford 3D Rotors, `Algebra Base` → $\text{GF}(2^8)$ MixColumns, `Category` → Kleisli String Diagrams) while creating natural, discoverable "slots" for future Phase 9–12 sandboxes (Tropical Curves, Hasse Poset/Galois Concept Lattices, Spectral Wavelets) without cluttering a top tab bar.
3. **Pure-Python WebAssembly (`Pyodide`) Execution Option (*Zero-Engine-Duplication Escape Hatch*)**:
   Because `algebrax` is **100% pure Python** with only `mappingtools` as a runtime dependency, `EP-0120` does not have to maintain parallel hand-ported JavaScript re-implementations of Gröbner bases, Clifford rotors, cohomology, or Hopf antipodes across all 12 continents. Instead, `EP-0120` can adopt a **two-speed browser architecture**:
   - *Instant Zero-Boot Tier (Vanilla ES2024 SVG/Canvas)*: The Overworld Atlas ([`overworld_atlas_prototype.html`](./sources/overworld_atlas_prototype.html)) and lightweight visualizers render immediately from static build-time JSON (`oracle_vs_code_diff.json` + `EP-0255` `catalog.json`) with zero network calls.
   - *Live Falsifiable Sandbox Tier (Optional Pyodide / WASM Worker)*: Clicking **"Run Live in Python"** inside any Continent Micro-Laboratory can execute the **actual `algebrax` wheel directly in the browser**—eliminating Python-vs-JS numerical drift by construction and unifying our North Star (`2 + 3 → 1`) inside the browser itself.

#### Impact *from* `EP-0120` (Constraints Fed Back into Cartography)

`EP-0120`'s core Council invariants impose three healthy constraints back onto our cartographic pipeline:

1. **100% Offline / Zero-CDN Operation**: Rules out external tile servers (Leaflet/OSM cloud tiles) and external CDN graph libraries—favoring build-time self-contained SVG/JSON + vanilla ES2024 Canvas (already proven by [`overworld_atlas_prototype.html`](./sources/overworld_atlas_prototype.html) and aligned with Graphinate's zero-CDN offline 3D WebGL philosophy). Any optional Pyodide runtime must remain opt-in or locally vendored so static exploration works completely offline.
2. **Pure Static Build Artifacts**: Because `site/explorer/` is deployed alongside Zensical static docs (e.g., GitHub Pages), the primary cartographic explorer MUST work from precomputed static JSON without requiring a live Python/GraphQL server—while Graphinate's live GraphQL + 3D WebGL server acts as the *local developer power-tool*.
3. **Numerical & Structural Ground Truth**: The Overworld Atlas must never hardcode continent structure counts or bridges in JS; it must read them strictly from build-time JSON emitted by `algebrax` (and, where live computation runs via Pyodide, execute `algebrax` directly rather than approximating it).

---

### 3.3 Python Package Landscape: Candidate Oracles, Not a Coverage Map

The curated [Awesome Python Math Packages](./sources/web/github_vascosch92_awesome_python_math_packages.md) directory is a source of possible independent implementations, not a normative map of mathematical coverage. The shortlist below maps the most relevant candidates to the existing 12-continent Oracle and the Terra frontiers in [`EXP-0014`](../EXP-0014-uncharted-continents-and-protocol-shells/README.md). These are candidates for operation-level evaluation, not yet adopted or validated oracles.

| Candidate | Relevant Oracle continent(s) | Related Terra(s) | Differential-oracle fit and boundary |
|:---|:---|:---|:---|
| [`python-graphblas`](https://github.com/python-graphblas/python-graphblas) | Core Storage & Sparse Linear; Semirings, Kleene & Automata | I (weighted automata); VIII (relation algebra) | **First candidate to evaluate.** Compare sparse matrix operations over matching semirings, including graph/relation composition where semantics align. It cannot certify laws or stand in for all of Terra VIII. |
| [`galois`](https://github.com/mhostetter/galois) | Rings, Fields & Polynomials | III (coding theory, finite fields) | Candidate for finite-field arithmetic and related matrix operations; verify domain, representation, and supported operation overlap first. |
| [`python-flint`](https://github.com/flintlib/python-flint) | Rings, Fields & Polynomials | II (exact PID algebra; limited overlap to check); III (number theory) | Candidate for selected exact integer and polynomial computations, not a general homological-algebra oracle. |
| [`mpmath`](https://github.com/mpmath/mpmath) | No direct continent mapping; adjacent to numerical work in Harmonic Analysis & Spectral | None directly | Useful only for selected arbitrary-precision numerical cross-checks; it does not model AlgebraX's structural abstractions. |
| [`symmetria`](https://github.com/VascoSch92/symmetria) | Groups, Lie & Clifford; Representations, Quivers & Quantum | V (symmetric groups and combinatorics) | Candidate for symmetric-group and permutation computations where the APIs and conventions overlap. |
| [`icepool`](https://github.com/HighDiceRoller/icepool) | Probability, Moments & Free Probability | VI (free probability; limited overlap) | Candidate for exact discrete/dice probability checks, not for non-commutative free-probability operations. |

This catalog supplies no clear direct candidate for Terra IV (higher categories, topos, and operads) or Terra VII (universal algebra and equational rewriting). That is a gap in this shortlist, not evidence that no independent implementations exist. Keep all candidates optional; the highest-value next step is a small, isolated `python-graphblas` compatibility experiment before integrating it into differential tests.

## 4. The Verdict / Actionable Design (Pure Exploration Posture)

Because we are intentionally staying in **pure exploration mode**, this compendium recommends **no premature EPs yet**. Instead, it establishes a concrete, falsifiable **Three-Tier Visual Cartography Escape Hatch** for future discussion:

| Tier | Runtime / Footprint | Primary Artifact & Audience | Trigger / Mechanism |
|:---|:---|:---|:---|
| **Tier 0: Static Docs & CI Audit** *(Zero external deps)* | Python 3.11+ stdlib (`ast` + `json`) | Deterministic SVGs (`continent_atlas.svg`, `subway_transit_map.svg`, `oracle_vs_code_matrix.svg`) + Mermaid (`noether_duality_compass.mmd`) embedded in Zensical docs (`docs/concepts.md`, `docs/guide/`). | Build-time script reading `math_oracle_ontology.json` (v1.1) + live `src/algebrax/` (+ `EP-0255` once implemented). |
| **Tier 1: Static Browser Overworld** *(Zero-CDN Web Studio + Optional Pyodide)* | Vanilla HTML5 / ES2024 Canvas / SVG (`EP-0120` evolution; prototyped in `overworld_atlas_prototype.html`) | Interactive **Overworld Atlas → Micro-Lab** landing view in `site/explorer/index.html`, with 5-lens switcher, Continent Inspector Drawer, and click-to-lab drill-down (with optional Pyodide WASM execution for Phase 6–12 continents). | Consumes precomputed `oracle_vs_code_diff.json` + `EP-0255` `catalog --format json` (or Graphinate `D3Builder` JSON). |
| **Tier 2: Live 3D Topology & GraphQL Workbench** *(Optional Escape Hatch)* | Optional `erivlis/graphinate[server]` (`LGPL-3.0`, external viz env / `recipes/`) | Interactive **3D WebGL force-directed explorer**, live Strawberry GraphQL queries over `oracle_model + code_delta_model`, and NetworkX structural cycle/centrality audits. | Opt-in local dev/architect command (`recipes/atlas_graphinate.py --serve`), completely decoupled from `algebrax`'s MIT runtime. |

### Open Questions for the Architect Before Promoting Any EP

1. **Oracle Curation & Granularity**: Should the normative Oracle stay at the *continent* level (~12–15 nodes, MSC2020-anchored), or extend to a second zoom level of *protocol families & key theorems* (similar to Lean Blueprint's theorem-level DAG)?
2. ~~**Triaging Our First 12 Code-Only Anomalies**~~ *(Resolved in v1.1)*: Promoted all 9 foundational Class-B bridges with explicit `symmetric: false` layering rules, isolating **5 exact Class-A layering inversions** (`algebra_base → semiring`, `core → algebra_base`, `core → semiring`, `semiring → symmetry`, `symmetry → rep`) and **1 unmapped cross-continent leak** (`probability → harmonic`).
3. **EP-0120 Strategy & Pyodide Boundary**: When ready to enter Standards Track, should we **amend `EP-0120`** directly to adopt the Overworld Atlas → Micro-Lab architecture (and specify where zero-boot ES2024 Canvas stops and optional Pyodide/WASM execution begins), or pair it with a dedicated **Cartography & Oracle Audit EP** (build-time `docs` pipeline + CI drift check)?
4. **Within-Continent Math Diagrams (Penrose vs. D2 vs. Mermaid)**: Beyond the macro continent atlas, is there appetite to explore **Penrose** (`.domain`/`.substance`/`.style`) or **D2** for illustrating deep single-continent mathematics (commuting diagrams, cellular sheaves, Galois connections) inside `docs/concepts.md`?

---

## 5. Related Enhancement Proposals & Bundled Artifacts

### Related EPs, Essays & Explorations

- [*The Executable Atlas*](../../../docs/essays/the_executable_atlas.md) ([haiku](../../../docs/essays/the_executable_atlas.haiku.md)) — Inaugural architectural essay articulating AlgebraX's `2 + 3 → 1` North Star.
- [`EP-0120`](../../../docs/proposals/EP-0120-algebraic-web-explorer.md) — *The Algebraic Web Explorer & Interactive Visual Studio* (`Draft`, primary downstream consumer & constraint partner).
- [`EP-0255`](../../../docs/proposals/EP-0255-unified-algebraic-structure-registry-and-cli.md) — *Unified Algebraic Structure Registry, Structure Cards & CLI Overhaul* (`Accepted`, supplies the reified `catalog --format json` manifest).
- [`EXP-0014`](../EXP-0014-uncharted-continents-and-protocol-shells/README.md) — *Uncharted Continents & Protocol Shells* (`Active`, companion living atlas of missing domains Terra I–VIII).
- [`EXP-0012`](../EXP-0012-subtraction-free-idempotent-corners/README.md) & [`EXP-0013`](../EXP-0013-lattice-and-order-continent/README.md) — Frontier & Phase 12 explorations reflected in the Oracle's roadmap bridges.

### Bundled Provenance & Prototype Artifacts

| Artifact | Purpose |
|:---|:---|
| [`sources/math_oracle_ontology.json`](./sources/math_oracle_ontology.json) | Code-independent **v1.1** directed normative mathematical Oracle (12 MSC2020 continents with `ep0120_lab` metadata, 36 directed `symmetric: true/false` bridges, 5 transit lines, 8 Noether duality pairs). |
| [`sources/atlas_generator.py`](./sources/atlas_generator.py) | Zero-dependency Python 3.11+ Directed Oracle Δ Code AST auditor & deterministic SVG/Mermaid/HTML generator (`ruff` clean). |
| [`sources/overworld_html_builder.py`](./sources/overworld_html_builder.py) | Zero-dependency Python stdlib builder emitting the self-contained interactive Overworld Atlas HTML prototype (`ruff` clean). |
| [`sources/overworld_atlas_prototype.html`](./sources/overworld_atlas_prototype.html) | **Interactive Tier-1 Prototype**: Zero-CDN, offline-first HTML5/SVG Overworld Atlas combining 5 lenses (Atlas, Transit, 12×12 Matrix, Dualities, Audit Table), search filter, Dark/Light toggle, and Continent Inspector Drawer with `EP-0120` Micro-Lab cards. |
| [`sources/oracle_vs_code_diff.json`](./sources/oracle_vs_code_diff.json) | Live empirical Directed Oracle Δ Code **v1.1** snapshot (103 domain files, 27,253 LOC, 27/36 verified bridges, 9 missing roadmap bridges, 5 Class-A layering inversions, 1 Class-A cross-continent leak). |
| [`sources/diagrams/continent_atlas.svg`](./sources/diagrams/continent_atlas.svg) | **Paradigm 1**: Dark cartographic continent atlas with MSC2020 tags, Lean-Blueprint status rings, `<g data-continent-id>` interactive hooks, and directed v1.1 bridge overlay. |
| [`sources/diagrams/subway_transit_map.svg`](./sources/diagrams/subway_transit_map.svg) | **Paradigm 2**: Harry Beck octilinear schematic transit map of the 5 orthogonal computational engine lines & Grand Central hubs. |
| [`sources/diagrams/oracle_vs_code_matrix.svg`](./sources/diagrams/oracle_vs_code_matrix.svg) | **Paradigm 3**: Zero-crossing 12×12 directed Continent × Continent differential coupling matrix distinguishing orange `↺N` layering inversions from crimson `!N` cross-continent leaks. |
| [`sources/diagrams/noether_duality_compass.mmd`](./sources/diagrams/noether_duality_compass.mmd) | **Paradigm 4**: Zensical-ready Mermaid diagram pairing AlgebraX's 8 live & planned Noether dualities. |
| [`sources/graphinate_adapter_sketch.py`](./sources/graphinate_adapter_sketch.py) | Illustrative optional Escape-Hatch blueprint composing `oracle_model + code_delta_model` via `erivlis/graphinate` (`NetworkxBuilder`, `D3Builder`, `MermaidBuilder`, `GraphQLBuilder` offline 3D WebGL server; `ruff` clean). |
| [`sources/external_references.md`](./sources/external_references.md) | Master annotated bibliography & canonical URL/DOI/arXiv index mapping every external reference to its verbatim local archive. |
| [`sources/web/github_vascosch92_awesome_python_math_packages.md`](./sources/web/github_vascosch92_awesome_python_math_packages.md) | Verbatim CC0 snapshot of the upstream README, captured 2026-11-30 from commit `5d2d34c440bb96f491e3e9af0c59986056da5400` (README blob `aeafd5ad00c1587a8a6d77fb061495e43d67939b`); source for the package-landscape note and candidate shortlist. |
| [`sources/papers/`](./sources/papers/) | 8 verbatim archived academic paper pages & abstracts (OpenMathMap CICM 2013, UCSD Map of Science PLOS ONE 2012, Dagstuhl 21152, Penrose SIGGRAPH 2020, LeanArchitect, KnowTeX, TheoremSearch, TheoremGraph). |
| [`sources/web/`](./sources/web/) | 15 verbatim archived repository, taxonomy & web portal snapshots, including this Python math-package directory. |
| [`sources/research_notes/`](./sources/research_notes/) | 3 verbatim web-search research digests preserving complete discovery provenance (academic maps/blueprints, MSC/Börner bibliometrics, Penrose/D2/Cytoscape comparison). |
| [`mockups/continent_atlas_concept_mockup.jpg`](./mockups/continent_atlas_concept_mockup.jpg) | Generative AI aesthetic moodboard (Cartographic Atlas) — bundled as empirical evidence for Section 2.4's raster-vs-programmatic Dennis Point. |
| [`mockups/transit_map_concept_mockup.jpg`](./mockups/transit_map_concept_mockup.jpg) | Generative AI aesthetic moodboard (Subway Transit Map) — bundled as empirical evidence for Section 2.4's raster-vs-programmatic Dennis Point. |
