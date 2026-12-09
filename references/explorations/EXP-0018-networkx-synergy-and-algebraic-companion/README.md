# EXP-0018: NetworkX Synergy & the `networkx-algebraic` Companion Library

| Field           | Value                                                                                      |
|:----------------|:-------------------------------------------------------------------------------------------|
| **EXP**         | 0018                                                                                       |
| **Title**       | NetworkX Synergy & the `networkx-algebraic` Companion Library                              |
| **Author**      | Eran Rivlis & The Grand Council (Noether, Shannon, Russell, The Steward & The Explorer)    |
| **Status**      | Active                                                                                     |
| **Type**        | Architectural & Research Exploration                                                       |
| **Created**     | 2026-12-09                                                                                 |
| **Updated**     | 2026-12-09                                                                                 |
| **Related EPs** | [EP-0182](../../../docs/proposals/EP-0182-comparative-verification-graphs-spectral-semirings.md), [EP-0268](../../../docs/proposals/EP-0268-graphblas-and-expanded-networkx-differential-oracles.md), [EP-0270](../../../docs/proposals/EP-0270-networkx-converters-and-structure-lifters.md) |

---

## 1. Abstract & Context

NetworkX was the original design inspiration for AlgebraX. Both libraries share a distinctive Pythonic premise: **sparse nested dictionaries keyed by arbitrary hashable Python objects** (`str`, `tuple`, `UUID`, domain identifiers) rather than forcing users into contiguous $0 \dots N-1$ integer index tables.

Yet the two libraries evolved into **architectural duals**:

| Dimension | NetworkX (`nx.Graph` / `nx.DiGraph`) | AlgebraX (`SparseMatrix[K, V]` & Algebraic Hierarchy) |
|:---|:---|:---|
| **Core Data Model** | `dict[u, dict[v, dict[attr, val]]]` — mutable combinatorial substrate with arbitrary metadata | `dict[u, dict[v, val]]` — immutable algebraic operator over a typed carrier $v \in S$ |
| **Primary Question** | *"What is connected to what, and how do I load, mutate, traverse, or draw it?"* | *"What algebraic laws, semiring closures, Hodge flows, curvatures, sheaves, or topological invariants govern this structure?"* |
| **Core Strengths** | 20+ years of graph I/O (GraphML, GEXF, DOT, JSON), generators, `VF2++` isomorphism, max-flow, matchings, clique enumeration, layouts & ecosystem reach | 33 polymorphic semirings, exact drift-free fields ($\mathbb{Q}, \mathbb{F}_p, \mathrm{GF}(p^m), \mathbb{Q}_p$), DEC & Helmholtz–Hodge decomposition, cellular sheaves, gauge bundles, graphic matroids & Tutte polynomials, finite posets, quivers |
| **Dependency Posture** | Pure Python + broad optional PyData ecosystem | Pure Python, single core dependency (`mappingtools`), zero C/heavy runtime dependencies |

Today, AlgebraX already bridges to **NumPy**, **SciPy**, and **SuiteSparse:GraphBLAS** via lazy converters in `algebrax.converters` (`EP-0268`), and already uses `networkx` as an independent differential verification oracle (`EP-0182`, `EP-0268`), yet lacks a public `from_networkx` / `to_networkx` bridge and lacks a formalized layer for repeatable graph-to-algebra workflows.

This exploration evaluates **how AlgebraX and NetworkX should interoperate**, and specifically investigates whether a separate companion Python package — tentatively **`networkx-algebraic`** — should formalize high-leverage, repeatable NetworkX-supercharging workflows ("the recipe on steroids") without compromising AlgebraX's zero-dependency core.

---

## 2. Exploration & Options Analysis

We evaluated four architectural topologies for combining NetworkX and AlgebraX:

### Option 1: Embed NetworkX-Supercharging APIs Directly Inside `algebrax` Core

* **Concept:** Add high-level `nx.Graph`-accepting functions across `algebrax.analysis`, `algebrax.topology`, `algebrax.lattice`, and `algebrax.matrix` behind lazy imports.
* **Pros:** Single package install for users who already have both installed; zero cross-repo coordination.
* **Cons:**
  * Pollutes AlgebraX's pure-Python, structure-agnostic API surface with NetworkX-specific concepts (`edge_attr`, `node_attr`, `G.copy()`, `nx.MultiDiGraph` edge keys, `inplace` flags).
  * Directly conflicts with `EXP-0017` clarity goals regardless of whether AlgebraX leans toward Pro-Contraction or Pro-Atlas: graph-library UX is an *application integration layer*, not an algebraic primitive.
  * Violates **Symmetry (Noether)** and **Consistency (Russell)**: why would `algebrax.topology` accept `nx.Graph` when it does not accept `igraph.Graph`, `rustworkx.PyGraph`, or `pandas.DataFrame`?

### Option 2: Ship AlgebraX as a NetworkX Backend Plugin (NXEP 200 / `networkx.backends`)

* **Concept:** Register AlgebraX via Python entry points (`networkx.backends` / `networkx.backend_info`) so users can invoke `nx.pagerank(G, backend="algebrax")` or `nx.shortest_path_length(G, backend="algebrax")`.
* **Pros:** Native discoverability within NetworkX 3.x's dispatching ecosystem (`nx-cugraph`, `graphblas-algorithms`, `nx-parallel`).
* **Cons (The Dennis Point):**
  * **Wrong abstraction target:** NXEP 200 exists primarily to accelerate *existing fixed-signature NetworkX functions* on large graphs using GPUs (`cuGraph`) or C (`SuiteSparse:GraphBLAS`). Pure-Python AlgebraX will not outperform C/GPU backends on standard `nx.pagerank` or `nx.betweenness_centrality`.
  * **Expressiveness bottleneck:** NetworkX's existing function signatures have no parameters for arbitrary `Semiring` instances, `ProvenanceSemiring` symbolic derivation polynomials, exact `StandardField(Fraction)` / `ModularField(p)` solvers, `SimplicialComplex` Hodge decomposition, `CellularSheaf` diffusion, or `Tutte` polynomials. A pure backend plugin hides 90% of what makes AlgebraX valuable!
  * **Maintenance drag:** Tracking NetworkX's evolving backend dispatch metadata, graph conversion cache lifecycle, and signature parity across dozens of standard functions imposes heavy boilerplate for minimal novel capability.

### Option 3: Pure Converters Only (No Companion Library)

* **Concept:** Add lazy `from_networkx` and `to_networkx` converters to `algebrax.converters` (`EP-0270`) and leave all multi-step workflows in standalone `recipes/`.
* **Pros:** Minimal maintenance footprint; keeps `algebrax` completely clean.
* **Cons:**
  * Forces every NetworkX user who wants Hodge flow decomposition, multi-semiring provenance queries, Forman–Ricci enrichment, or graphic matroid Tutte reliability to copy-paste 30–80 lines of boilerplate glue from recipes (clique lifting, attribute extraction, sign-orientation canonicalization, isolated-node tracking, writing results back onto a graph copy).
  * Recipes are pedagogical artifacts, not versioned, typed, unit-tested reusable libraries.

### Option 4: Two-Tier Architecture — Lazy Converters in `algebrax` (`EP-0270`) + Standalone Companion Library `networkx-algebraic` (Recommended)

* **Concept:** Separate **minimal boundary transport** from **ergonomic NetworkX-native workflows**:
  1. **Tier 1 (in `algebrax` via `EP-0270`):** Add minimal, lazy, zero-hard-dependency `from_networkx` and `to_networkx` converters to `algebrax.converters`, mirroring `to_numpy`/`from_numpy`, `to_scipy`/`from_scipy`, and `to_graphblas`/`from_graphblas`.
  2. **Tier 2 (separate package `networkx-algebraic`):** A focused, lightweight companion package (`dependencies = ["networkx>=3.2", "algebrax>=0.20"]`) that formalizes the "recipe on steroids" into composable, typed, tested, NetworkX-idiomatic functions.

### Comparative Evaluation Matrix

| Criterion | Option 1 (In-Core) | Option 2 (NXEP 200 Backend) | Option 3 (Converters Only) | Option 4 (Converters + `networkx-algebraic`) |
|:---|:---:|:---:|:---:|:---:|
| Preserves `algebrax` zero-heavy-dep core | 🟡 Soft-import sprawl | 🟢 Separate pkg | 🟢 Clean | 🟢 Clean |
| Exposes novel AlgebraX superpowers (semirings, Hodge, sheaves, Tutte, exact fields) | 🟢 High | 🔴 Blocked by `nx` signatures | 🟡 High friction | 🟢 First-class |
| Ergonomics for NetworkX practitioners | 🟡 Mixed | 🟢 Native for standard ops | 🔴 Boilerplate | 🟢 Idiomatic `nx` UX |
| Compatible with both `EXP-0017` plans | 🔴 Conflicts | 🟢 Compatible | 🟢 Compatible | 🟢 Compatible |
| Maintenance & release decoupling | 🔴 Coupled | 🔴 High dispatch churn | 🟢 Very low | 🟢 Independent semver |

---

## 3. Architectural Synthesis & Constraint Alignment

### 3.1 Alignment with AlgebraX's Core Invariants (`PRINCIPLES.md` & `EXP-0017`)

* **⚡ Efficiency (Shannon) & Dependency Hygiene:** `algebrax` keeps `[project].dependencies = ["mappingtools>=0.10.0"]`. `networkx` remains a test/dev soft dependency in `algebrax`, while `networkx-algebraic` explicitly owns the joint `networkx + algebrax` dependency contract.
* **🛡️ Safety (The Golem) & State Gravity:** NetworkX graphs are mutable containers (`G.add_edge`, in-place attribute writes); AlgebraX sparse mappings are immutable algebraic values. Every function in `networkx-algebraic` must obey an explicit **immutability-by-default** contract:
  * Query/analysis functions return pure Python dicts, typed dataclasses, or AlgebraX algebraic objects without mutating `G`.
  * Enrichment functions (e.g., `enrich_curvature(G, ...)`, `enrich_hodge_flows(G, ...)`) return a **new** graph copy by default (`copy=True`), making in-place mutation strictly opt-in (`copy=False`).
* **⚖️ Symmetry (Noether) & Domain Boundaries:**
  * **No `nx.Graph` subclassing:** Subclassing `nx.Graph` (e.g. `class AlgebraicGraph(nx.Graph)`) breaks NetworkX's factory/copy/subgraph idioms (`nx.relabel_nodes`, `G.subgraph`, `nx.compose`) and fuses mutable topology with algebraic parameters (which semiring? which field? which edge attribute?).
  * **Stateless Functional API (matching both NetworkX and AlgebraX):** NetworkX users already write `nx.pagerank(G)`, `nx.shortest_path_length(G)`, `nx.find_cliques(G)`. Following the exact same functional convention (`nxa.semiring_closure(G, ...)`, `nxa.hodge_decompose(G, ...)`, `nxa.forman_ricci(G, ...)`) produces zero conceptual friction and zero state gravity.
* **🔬 Falsifiability (Popper):** Every function in `networkx-algebraic` should carry differential and law-based tests (e.g., `semiring_closure(G, semiring='tropical')` matches `nx.floyd_warshall`, `hodge_decompose` satisfies orthogonal energy conservation $\|\omega\|^2 = \|\omega_{\text{exact}}\|^2 + \|\omega_{\text{coexact}}\|^2 + \|\gamma\|^2$, `tutte_polynomial(G)(1, 1)` matches `nx.number_of_spanning_trees(G)`).
* **🤝 Harmony with `EXP-0017` (Core Scope):** Regardless of whether AlgebraX ultimately chooses Plan A (Pro-Contraction) or Plan B (Pro-Atlas), moving NetworkX-specific workflow adapters into a companion package keeps AlgebraX's mathematical core clean and prevents ecosystem-integration creep.

### 3.2 Candidate Scope & Module Blueprint for `networkx-algebraic`

A focused companion package ("the showcase recipe on steroids") naturally organizes into **six cohesive, non-overlapping pillars**:

| Module | Formalized Repeatable Patterns | Underlying AlgebraX Engine |
|:---|:---|:---|
| `semiring` | `semiring_dot(G, H, ...)`, `semiring_closure(G, weight=..., semiring=...)`, `multi_lens_analysis(G, lenses=...)`, `provenance_paths(G, rule_attr=..., max_hops=...)`, `bottleneck_capacity(G, ...)`, `most_reliable_paths(G, ...)` | `algebrax.semiring.*`, `algebrax.matrix.{dot,power,matrix_star,matrix_plus}` |
| `topology` | `flag_complex(G, max_dim=2)` (via `nx.find_cliques`), `betti_numbers(G, ...)`, `hodge_decompose(G, flow_attr=...)`, `hodge_rank(G, comparison_attr=...)`, `persistent_clique_homology(G, weight=...)` | `algebrax.topology.{SimplicialComplex,FilteredSimplicialComplex,helmholtz_hodge_decomposition,persistent_homology}` |
| `geometry` | `forman_ricci(G, weight=..., augmented=...)`, `fiedler_partition(G, ...)`, `is_ramanujan(G)`, `cat0_audit(G)`, `enrich_graph(G, ...)` | `algebrax.analysis.{forman_ricci_curvature,fiedler_vector,spectral_bipartition,is_ramanujan_graph,is_cat0_four_point}` |
| `combinatorics` | `to_graphic_matroid(G)`, `tutte_polynomial(G)`, `all_terminal_reliability(G, p=...)`, `dag_to_poset(D)`, `poset_to_hasse_digraph(P)`, `multidigraph_to_quiver(M)` | `algebrax.lattice.{graphic_matroid,FinitePoset}`, `algebrax.category.FiniteQuiver` |
| `sheaf` | `cellular_sheaf_from_graph(G, stalk_dim_attr=..., restriction_attr=...)`, `sheaf_diffusion(G, ...)`, `connection_from_graph(G, transform_attr=...)`, `loop_holonomy_audit(G, ...)` | `algebrax.topology.{CellularSheaf,sheaf_diffusion,DiscreteOrthogonalConnection,compute_face_holonomy}` |
| `exact` | `exact_laplacian_solve(G, rhs, field=...)`, `exact_resistance_distance(G, u, v)`, `exact_spanning_tree_count(G)`, `exact_cycle_nullspace(G, field=...)` | `algebrax.algebra.{StandardField,ModularField}`, `algebrax.matrix.{solve,det,nullspace,laplacian_matrix}` |

### 3.3 Naming & Ergonomics Trade-Offs

| Package Name (PyPI) | Import Name | Assessment |
|:---|:---|:---|
| **`networkx-algebraic`** | `networkx_algebraic` (aliased `nxa`) | **Recommended.** Immediately communicates value to the much larger NetworkX audience (*"algebraic & topological extensions for NetworkX"*), echoes NetworkX ecosystem conventions, and stays expressive even if future backends/adapters appear. |
| `nx-algebrax` | `nx_algebrax` | Strong brand coupling to AlgebraX (similar to `nx-cugraph`, `nx-parallel`), though `nx-*` on PyPI increasingly implies an NXEP 200 backend plugin — which could create false expectations if it is a compositional library rather than a drop-in backend. |
| `algebrax-networkx` | `algebrax_networkx` | Clear for existing AlgebraX users, slightly less discoverable for NetworkX-first users searching PyPI. |

### 3.4 Future Escape Hatch: Optional NXEP 200 Backend Hook

Keeping `networkx-algebraic` independent preserves an attractive future option: if a narrow subset of functions (e.g., exact rational `laplacian_matrix` or `fiedler_vector` with zero-SciPy fallback) ever warrants an NXEP 200 backend entry point, `networkx-algebraic` can expose an optional `networkx.backends` entry point *without* ever coupling `algebrax` itself to NetworkX's dispatch API.

---

## 4. The Verdict / Actionable Design

Adopt **Option 4 (Two-Tier Architecture)** via a disciplined three-stage incubation path:

1. **Stage 0 — Living Proof-of-Concept Recipe (Immediate):**
   Author [`recipes/networkx_algebraic_supercharge.py`](../../../recipes/networkx_algebraic_supercharge.py) demonstrating the full end-to-end round-trip on a multi-attribute regional mesh network:
   * Semiring-aware `nx_to_sparse` / `sparse_to_nx` prototype boundary helpers (testing `0.0`-weight edges under `TropicalSemiring`, `MultiDiGraph` $\oplus$-aggregation, and isolated node preservation).
   * Four polymorphic semiring lenses (`Tropical`, `Viterbi`, `Bottleneck`, `Provenance`) projected from one `nx.DiGraph`.
   * Clique/flag-complex lifting via `nx.find_cliques` → `SimplicialComplex` → `helmholtz_hodge_decomposition` with verified $L^2$ orthogonality and energy conservation.
   * `forman_ricci_curvature`, `fiedler_vector`, and `graphic_matroid` Tutte spanning-tree parity against `nx.number_of_spanning_trees`.
   * Immutable attribute enrichment back onto a fresh NetworkX graph copy.
2. **Stage 1 — Core Boundary Symmetry (`EP-0270`):**
   Review and ratify [`EP-0270`](../../../docs/proposals/EP-0270-networkx-converters-and-structure-lifters.md) to land lazy, zero-hard-dependency `from_networkx` and `to_networkx` converters in `algebrax.converters` — closing the NumPy / SciPy / GraphBLAS / NetworkX symmetry gap while keeping `algebrax` focused purely on transport, not workflow wrappers.
3. **Stage 2 — Companion Package Extraction (`networkx-algebraic`, Separate Repository):**
   Once `EP-0270` lands and real usage validates the ergonomics of the Stage 0 recipe patterns, spin out a dedicated repository (`erivlis/networkx-algebraic`) implementing the six functional modules (`semiring`, `topology`, `geometry`, `combinatorics`, `sheaf`, `exact`) directly on top of `algebrax.converters.{from_networkx, to_networkx}`.

### Open Decisions Before Stage 2 Spin-Out

* Confirm preferred PyPI / import naming (`networkx-algebraic` vs. `nx-algebrax`).
* Decide whether structure lifters (`flag_complex`, `to_graphic_matroid`, `dag_to_poset`, `multidigraph_to_quiver`) should live strictly in `networkx-algebraic` (keeping `EP-0270` ultra-lean with matrix converters only) or if lightweight constructors belong in `EP-0270`. *(This exploration recommends keeping `EP-0270` strictly focused on matrix/graph conversion plus optional thin lifters only if they fit naturally in `converters.py`, deferring multi-step workflows like Hodge enrichment and multi-lens analysis entirely to `networkx-algebraic`.)*

---

## 5. Related Enhancement Proposals & Artifacts

* **Standards-Track Proposal:** [`EP-0270: Lazy NetworkX Ecosystem Converters & Semiring-Aware Graph Bridges`](../../../docs/proposals/EP-0270-networkx-converters-and-structure-lifters.md)
* **Prior Ecosystem Bridges & Oracles:**
  * [`EP-0182: Comparative Verification — Graph Calculus, Spectral Theory & Path Semirings`](../../../docs/proposals/EP-0182-comparative-verification-graphs-spectral-semirings.md)
  * [`EP-0268: GraphBLAS Bridges, Semiring Oracles, Benchmarks & Expanded NetworkX Verification`](../../../docs/proposals/EP-0268-graphblas-and-expanded-networkx-differential-oracles.md)
* **Related Core Scope Exploration:**
  * [`EXP-0017: Core Scope — Pro-Contraction and Pro-Atlas Plans`](../EXP-0017-core-contraction-recipe-demotion/README.md)
* **Executable Stage 0 Showcase Recipes:**
  * [`recipes/networkx_algebraic_supercharge.py`](../../../recipes/networkx_algebraic_supercharge.py) (Semiring lenses, flag-complex Hodge flows, Forman–Ricci curvature, Tutte spanning trees & immutable enrichment)
  * [`recipes/networkx_exotic_carriers.py`](../../../recipes/networkx_exotic_carriers.py) (Exotic carriers inside NetworkX: $\mathrm{GF}(2^8)$ Butterfly RLNC, $\mathbb{C}$ quantum interference & AC circuits, Dual-number expectation/autodiff & certified `TropicalDualSemiring`)
