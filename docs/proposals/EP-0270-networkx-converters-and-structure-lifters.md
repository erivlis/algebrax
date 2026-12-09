---
title: "EP-0270: Lazy NetworkX Ecosystem Converters & Semiring-Aware Graph Bridges"
description: "Add lazy, zero-hard-dependency from_networkx and to_networkx converters in algebrax.converters with semiring-aware zero semantics, MultiGraph aggregation, and isolated-node preservation."
icon: lucide/network
status: draft
---

# EP-0270: Lazy NetworkX Ecosystem Converters & Semiring-Aware Graph Bridges

| Field             | Value                                                                                           |
|:------------------|:------------------------------------------------------------------------------------------------|
| **EP**            | 0270                                                                                            |
| **Title**         | Lazy NetworkX Ecosystem Converters & Semiring-Aware Graph Bridges                               |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                                     |
| **Sponsor**       | Core Maintainers                                                                                |
| **Delegate**      | ⚖️ Emmy Noether (Symmetry), ⚡ Claude Shannon (Sparsity) & 🛡️ The Golem (Safety)                |
| **Status**        | Draft                                                                                           |
| **Type**          | Standards Track                                                                                 |
| **Created**       | 2026-12-09                                                                                      |
| **Updated**       | 2026-12-09                                                                                      |
| **Replaces**      | —                                                                                               |
| **Superseded-By** | —                                                                                               |

---

## Abstract

This proposal closes an ecosystem-bridge asymmetry in `algebrax.converters` by introducing two lazy-import, zero-hard-dependency converters — `from_networkx` and `to_networkx` — symmetric with the existing NumPy (`to_numpy` / `from_numpy`), SciPy (`to_scipy` / `from_scipy`), and SuiteSparse:GraphBLAS (`to_graphblas` / `from_graphblas`) bridges. Both functions preserve arbitrary hashable keys directly (requiring no integer reindexing), honor semiring-aware zero semantics so `0.0`-weight edges remain intact under `TropicalSemiring` / `ArcticSemiring` / `BottleneckSemiring`, aggregate parallel edges in `MultiGraph` / `MultiDiGraph` cleanly via a semiring's $\oplus$ operator or custom reducer, and preserve isolated vertices across round-trips. Higher-order workflow wrappers (multi-lens semiring queries, Hodge enrichment, sheaf builders) are intentionally excluded from `algebrax` core and evaluated separately for a companion package (`networkx-algebraic`) in [EXP-0018](../../references/explorations/EXP-0018-networkx-synergy-and-algebraic-companion/README.md).

---

## Motivation

AlgebraX was directly inspired by NetworkX's arbitrary-key sparse dictionary model (`dict[u, dict[v, ...]]`), and the two libraries form complementary halves of a complete graph-algebra pipeline:

* **NetworkX** owns the mutable combinatorial substrate: GraphML/GEXF/DOT/JSON I/O, random/real-world graph generators, `VF2++` isomorphism, clique enumeration, max-flow, matchings, and visualization layouts.
* **AlgebraX** owns the immutable algebraic and topological functors over sparse mappings: 33 polymorphic semirings (`Tropical`, `Viterbi`, `Bottleneck`, `Provenance`), exact drift-free fields ($\mathbb{Q}, \mathbb{F}_p, \mathrm{GF}(p^m), \mathbb{Q}_p$), Helmholtz–Hodge decomposition, Forman–Ricci curvature, cellular sheaves, gauge connections, graphic matroids & Tutte polynomials, and finite posets.

Three concrete gaps motivate this proposal:

1. **Converter Asymmetry in `algebrax.converters`**:
   AlgebraX already ships lazy bridges for NumPy, SciPy, and GraphBLAS (`EP-0268`), and `networkx` is already declared in `[dependency-groups].test` for differential verification (`EP-0182`, `EP-0268`). Yet users bridging a NetworkX graph into AlgebraX must repeatedly hand-roll conversion loops.
2. **Subtle Semantic Traps in Ad-Hoc Glue Code**:
   Naive conversions (`{u: {v: d.get('weight', 1) for v, d in nbrs.items()} for u, nbrs in G.adj.items()}`) fail silently on four real edge cases:
   * **Zero-weight edges (`weight=0.0`)**: Dropping falsy/zero entries corrupts `TropicalSemiring` and `ArcticSemiring`, where `0.0` is the multiplicative identity $\mathbb{1}$, not the absent additive zero $\mathbb{0} = \pm\infty$.
   * **Isolated nodes**: Degree-0 nodes present in `G.nodes` vanish from a sparse edge matrix unless explicitly tracked and passed back on round-trip.
   * **MultiGraphs (`nx.MultiGraph` / `nx.MultiDiGraph`)**: Nested adjacency maps have an extra edge-key layer (`G.adj[u][v][edge_key][attr]`), crashing naive 2-level dict comprehensions.
   * **Undirected vs. Directed & Self-Loops**: Exporting an asymmetric `SparseMatrix` into an undirected `nx.Graph` silently overwrites one direction unless validated or explicitly symmetrized.
3. **Clean Transport Foundation for Companion Tooling (`EXP-0018`)**:
   Establishing a rock-solid, minimal `from_networkx` / `to_networkx` boundary in `algebrax.converters` enables both standalone recipes (`recipes/networkx_algebraic_supercharge.py`) and any future companion library (`networkx-algebraic`) to rely on one canonical, battle-tested conversion contract.

---

## Rationale

Aligned with the Grand Council pillars (`PRINCIPLES.md`):

* **⚖️ Symmetry (Noether)**: Completes the quartet of lazy PyData/graph bridges in `algebrax.converters` (`numpy`, `scipy`, `graphblas`, `networkx`) with consistent parameter names (`semiring`, `prune_zeros`) and symmetric error semantics.
* **⚡ Efficiency (Shannon)**: Preserves arbitrary hashable keys directly in $O(|V| + |E|)$ without integer-relabeling tables, densification, or wrapper indirection. Leaves `[project].dependencies` untouched (`mappingtools` remains the sole runtime dependency).
* **🛡️ Safety (The Golem — State Gravity & Immutability)**: Converts at the boundary into fresh plain `dict[K, dict[K, V]]` mappings (or fresh `nx.Graph` / `nx.DiGraph` instances), never mutating input graphs or coupling AlgebraX's pure kernels to NetworkX's mutable `AdjacencyView` objects.
* **🔬 Falsifiability (Popper)**: Every edge case — zero-weight tropical edges, negative/exact `Fraction` weights, non-numeric provenance polynomials, isolated nodes, self-loops, disconnected components, and parallel multiedges — is directly testable via Hypothesis round-trip and differential suites using the already-installed `networkx` test dependency.
* **🤝 Harmony (The Steward)**: Keeps `algebrax.converters` strictly focused on **data transport**, preventing NetworkX workflow sprawl inside AlgebraX core while giving `EXP-0018` (`networkx-algebraic`) a clean foundation.

---

## Specification

### 1. Public Exports (`src/algebrax/converters.py`)

Add two public functions to `algebrax.converters.__all__` (re-exported via `algebrax.converters`):

* `from_networkx`
* `to_networkx`

Both functions lazily import `networkx` via an internal helper `_import_networkx(func_name: str)` mirroring `_import_graphblas`, raising an actionable `ImportError` when `networkx` is not installed:

```python
def _import_networkx(func_name: str) -> Any:
    """Lazily import `networkx` with an actionable installation hint."""
    try:
        import networkx as nx
    except ImportError as err:
        raise ImportError(
            f'{func_name}() requires networkx. Install with: pip install networkx'
        ) from err
    return nx
```

---

### 2. `from_networkx` Contract

```python
def from_networkx(
    graph: Any,
    *,
    weight: str | Callable[[Any, Any, Mapping[str, Any]], Any] | None = 'weight',
    default: Any = 1,
    semiring: Any | None = None,
    prune_zeros: bool = False,
    multiedge_op: Callable[[Any, Any], Any] | None = None,
    return_nodes: bool = False,
) -> SparseMatrix[Any, Any] | tuple[SparseMatrix[Any, Any], list[Any]]:
```

#### Behavioral Rules

1. **Input Validation**:
   * Validates `isinstance(graph, nx.Graph)` (covers `Graph`, `DiGraph`, `MultiGraph`, `MultiDiGraph`). Raises `TypeError` otherwise.
   * Rejects passing both `semiring is not None` and `prune_zeros=True` with `ValueError` (matching `from_graphblas`).
2. **Weight Extraction (`weight` & `default`)**:
   * If `weight is None`: every present edge maps to `default` (useful for unweighted binary/Boolean adjacency extraction, e.g. `weight=None, default=True`).
   * If `isinstance(weight, str)`: extracts `edge_data.get(weight, default)`.
   * If `callable(weight)`: invokes `weight(u, v, edge_data)` to compute the algebraic carrier value (e.g., `lambda u, v, d: {(d['rule'],): 1}` for `ProvenanceSemiring`, or exact `Fraction(d['num'], d['den'])` for `StandardField(Fraction)`).
3. **Semiring-Aware Zero Pruning**:
   * Reuses `_resolve_graphblas_zero_predicate` (refactored into a shared internal `_resolve_sparse_zero_predicate(semiring, prune_zeros)` helper):
     * Default (`semiring=None, prune_zeros=False`): preserves **every** structurally present edge verbatim, including `0.0` weights.
     * `semiring=...`: resolves `Semiring.normalize` / class / instance and prunes entries matching `make_zero_predicate(structure)` (e.g., `+inf` for `TropicalSemiring`, keeping `0.0`).
     * `prune_zeros=True`: prunes entries where numeric `val == 0`.
4. **Undirected & Directed Handling**:
   * Iterating `graph.adj.items()` naturally yields both `(u, v)` and `(v, u)` for undirected `nx.Graph` (producing a symmetric `SparseMatrix`) and only outgoing `(u, v)` for `nx.DiGraph`.
   * Self-loops `(u, u)` are preserved once without double-counting.
5. **Parallel Edge Aggregation (`MultiGraph` / `MultiDiGraph`)**:
   * When `graph.is_multigraph()` is `True`, multiple parallel edges between `(u, v)` are folded in insertion order via a binary aggregator `agg(acc, val)`:
     * If `multiedge_op is not None`: use `multiedge_op`.
     * Else if `semiring is not None`: use the resolved structure's `.add` ($\oplus$) operation (e.g., `min` under `TropicalSemiring`, `max` under `BottleneckSemiring`, `+` under `StandardSemiring`, polynomial sum under `ProvenanceSemiring`).
     * Else: raise `ValueError` explaining that parallel edges in a multigraph require either `semiring=...` or an explicit `multiedge_op=...` (honoring **Explicit over Implicit** / The Golem when ambiguity exists).
   * After folding all parallel edges between `(u, v)`, apply the zero predicate (if active) before inserting into the sparse row so additive cancellations (e.g. `+3 + (-3) == 0` in a ring) are cleanly pruned.
6. **Isolated Node Preservation (`return_nodes`)**:
   * Empty rows are omitted from the returned `SparseMatrix` (preserving AlgebraX's pruned sparse matrix invariant).
   * When `return_nodes=False` (default): returns `SparseMatrix[K, V]`.
   * When `return_nodes=True`: returns `(matrix, list(graph.nodes()))`, preserving exact node order including isolated vertices.

---

### 3. `to_networkx` Contract

```python
def to_networkx(
    matrix: SparseMatrix[K, V],
    *,
    directed: bool = True,
    weight: str | None = 'weight',
    nodes: Iterable[K] | None = None,
    semiring: Any | None = None,
    prune_zeros: bool = False,
    create_using: Any | None = None,
    validate_symmetry: bool = True,
    tol: float = 1e-12,
) -> Any:
```

#### Behavioral Rules

1. **Graph Type Construction**:
   * If `create_using is not None`: instantiate via `create_using()` if a class/callable, or validate `isinstance(create_using, nx.Graph)` and populate a fresh copy (never mutating a caller-supplied graph instance in place — preserving State Gravity). Passing both explicit `directed=False` and a directed `create_using` (or vice versa) raises `ValueError` only when contradictory, or `create_using` takes precedence when explicitly supplied (documented clearly; `directed` ignored only if not explicitly conflicting — specifically, default `create_using=None` selects `nx.DiGraph()` when `directed=True` and `nx.Graph()` when `directed=False`).
2. **Node Registration**:
   * If `nodes is not None`, calls `G.add_nodes_from(nodes)` first so isolated degree-0 vertices are preserved in `G.nodes`.
   * Every row/column key appearing in surviving edges is added automatically.
3. **Semiring-Aware Zero Filtering**:
   * Uses the same `_resolve_sparse_zero_predicate(semiring, prune_zeros)` helper. By default (`semiring=None, prune_zeros=False`), every stored sparse entry (including `0.0`) becomes an edge.
4. **Undirected Symmetry Safety (`validate_symmetry`)**:
   * When constructing an undirected graph (`not G.is_directed()`) and `validate_symmetry=True`, verifies that for every surviving `(u, v, val)`, the transpose entry `(v, u)` exists and matches `val` (using `_entries_close(..., tol=tol)`). Raises `ValueError` on asymmetric matrices rather than silently dropping one edge weight.
   * Callers intentionally collapsing an upper-triangular or asymmetric matrix into an undirected graph can pass `validate_symmetry=False`.
5. **Edge Attribute Naming (`weight`)**:
   * If `weight is not None` (default `'weight'`): adds edges as `G.add_edge(u, v, **{weight: val})`.
   * If `weight is None`: adds unweighted edges `G.add_edge(u, v)` without storing an attribute dictionary entry.

---

### 4. Verification Plan (`tests/algebrax/test_converters.py` & `tests/verifications/differential/`)

1. **Unit & Edge-Case Tests (`tests/algebrax/test_converters.py`)**:
   * Round-trip fidelity for `nx.Graph` and `nx.DiGraph` with arbitrary keys (`str`, `tuple`, `int`), isolated nodes (`return_nodes=True` → `nodes=...`), self-loops, and empty graphs.
   * Semiring-zero preservation: `weight=0.0` survives under `semiring=TropicalSemiring()` and default mode, while `+inf` is pruned under `TropicalSemiring()`, and `0.0` is pruned only when `prune_zeros=True` or `semiring=StandardSemiring()`.
   * `MultiGraph` / `MultiDiGraph` aggregation via `semiring=TropicalSemiring()` (`min`), `semiring=BottleneckSemiring()` (`max`), `semiring=StandardSemiring()` (`+`), custom `multiedge_op`, and explicit `ValueError` when neither is supplied.
   * Callable `weight` extractor (e.g., constructing `ProvenanceSemiring` monomials or `Fraction` weights directly from edge attribute dicts).
   * Undirected `to_networkx(..., directed=False)` symmetry check raising `ValueError` on asymmetric input and succeeding with `validate_symmetry=False`.
   * Lazy-import `ImportError` diagnostics tested via monkeypatching `sys.modules['networkx'] = None`.
2. **Property-Based & Differential Round-Trip Tests**:
   * Hypothesis strategies generating random weighted directed/undirected/multigraphs with adversarial `0.0` weights and isolated nodes verifying `from_networkx(to_networkx(M)) == M` and parity between `ax.matrix.matrix_star(from_networkx(G, semiring='tropical'), semiring='tropical')` and `nx.floyd_warshall`.

---

## Backwards Compatibility

100% backwards-compatible:

* Purely additive exports in `algebrax.converters` (`from_networkx`, `to_networkx`).
* Zero changes to `[project].dependencies` in `pyproject.toml`; `networkx` remains strictly an optional runtime bridge and existing `[dependency-groups].test` oracle.
* Refactors `_resolve_graphblas_zero_predicate` into a shared internal `_resolve_sparse_zero_predicate` helper with zero behavior change to `from_graphblas` / `from_graphblas_vector`.

---

## How to Teach This / Documentation Plan

1. **Ecosystem Interoperability (`docs/comparison.md`)**: Add a concise NetworkX round-trip snippet alongside the NumPy example in Section 4, and update Section 2.5 (`algebrax` vs. `networkx`) to highlight complementary usage.
2. **Ecosystem Bridges Guide (`docs/guide/matrix/core.md`)**: Document `from_networkx` and `to_networkx` alongside `to_numpy`, `to_scipy`, and `to_graphblas`, highlighting semiring-zero preservation and multigraph $\oplus$-reduction.
3. **Applied Showcase Recipe (`recipes/networkx_algebraic_supercharge.py` & `docs/recipes.md`)**: Demonstrate the full end-to-end NetworkX ↔ AlgebraX workflow (four semirings on one graph, clique-complex Helmholtz–Hodge flow decomposition, Forman–Ricci curvature, graphic matroid Tutte verification, and immutable attribute enrichment back onto NetworkX).

---

## Reference Implementation

A runnable prototype of the `nx_to_sparse` / `sparse_to_nx` boundary contract — exercising semiring-zero preservation (`0.0`-latency Tropical links), `MultiDiGraph` $\oplus$-aggregation, isolated-node tracking, and full round-trip enrichment — is implemented and executed in:

* [`recipes/networkx_algebraic_supercharge.py`](../../recipes/networkx_algebraic_supercharge.py)

Once this EP transitions to `Accepted`, the production implementation will reside in `src/algebrax/converters.py` alongside `to_graphblas` / `from_graphblas`, reusing `_resolve_sparse_zero_predicate` and `_entries_close`.

---

## Rejected Ideas

1. **Adding `networkx` to `[project].dependencies`**:
   Rejected. Violates AlgebraX's foundational zero-heavy-dependency invariant (`mappingtools` only). Lazy imports inside `converters.py` provide full interoperability at zero install cost for non-NetworkX users.
2. **Accepting `nx.Graph` Directly in `algebrax.matrix` / `algebrax.analysis` / `algebrax.topology` Kernels**:
   Rejected. Leaks external library coupling and mutable state into pure algebraic kernels, degrades inner-loop performance via `AdjacencyView` + edge-dict indirection, and breaks symmetry with `numpy` / `scipy` / `graphblas`.
3. **Silently Overwriting Parallel Edges in `MultiGraph` / `MultiDiGraph` (Last-Write-Wins)**:
   Rejected. Violates **Safety (The Golem)** and **Symmetry (Noether)** — edge iteration order should never silently discard parallel edges when an algebraic $\oplus$ reducer or explicit `multiedge_op` makes aggregation exact and deterministic.
4. **Bundling High-Level NetworkX Supercharging Workflows (Hodge Enrichers, Sheaf Builders, Multi-Lens Dashboards) into `algebrax.converters`**:
   Rejected. Those multi-step patterns are best served by a dedicated companion package (`networkx-algebraic`, evaluated in [EXP-0018](../../references/explorations/EXP-0018-networkx-synergy-and-algebraic-companion/README.md)), keeping `algebrax.converters` small, symmetrical, and strictly focused on transport.
5. **Implementing an NXEP 200 `networkx.backends` Plugin Inside `algebrax`**:
   Rejected. NetworkX's backend dispatch API targets accelerating existing fixed-signature NetworkX functions rather than exposing novel algebraic/topological capabilities (semirings, Hodge decomposition, exact fields, Tutte polynomials).

---

## Open Questions

- [ ] **Structure Lifters Scope**: Should thin, single-call structural lifters (`flag_complex_from_networkx`, `poset_from_networkx`, `graphic_matroid_from_networkx`, `quiver_from_networkx`) be deferred entirely to the standalone `networkx-algebraic` companion package ([EXP-0018](../../references/explorations/EXP-0018-networkx-synergy-and-algebraic-companion/README.md)), or should any minimal lifter live in `algebrax.converters`? *(Current draft recommends deferring all lifters to `networkx-algebraic` so `algebrax.converters` remains strictly matrix/vector transport.)*
- [ ] **Default `MultiGraph` Behavior When `semiring=None` and `multiedge_op=None`**: Confirm whether raising `ValueError` (strict explicitness) is preferred over defaulting to standard `+` summation when converting a `MultiGraph` without specifying a semiring or reducer.
- [ ] **`create_using` vs. `directed` Precedence**: Confirm whether passing both `directed=False` and `create_using=nx.DiGraph` should raise `ValueError` rather than silently letting `create_using` override `directed`.

---

## Change Log

* **2026-12-09:**
    * Initial Draft authored from [EXP-0018](../../references/explorations/EXP-0018-networkx-synergy-and-algebraic-companion/README.md) with runnable prototype in `recipes/networkx_algebraic_supercharge.py`.
