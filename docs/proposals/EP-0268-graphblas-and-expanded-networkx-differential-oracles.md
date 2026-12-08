---
title: "EP-0268: GraphBLAS Bridges, Semiring Oracles, Benchmarks & Expanded NetworkX Verification"
description: "Add lazy python-graphblas converters in algebrax.converters, SuiteSparse:GraphBLAS semiring differential oracles and scaling benchmarks, and expanded NetworkX differential verification for finite posets, graphic matroids, and finite quivers."
icon: lucide/shield-check
status: final
---

# EP-0268: GraphBLAS Bridges, Semiring Oracles, Benchmarks & Expanded NetworkX Verification

| Field             | Value                                                                                               |
|:------------------|:----------------------------------------------------------------------------------------------------|
| **EP**            | 0268                                                                                                |
| **Title**         | GraphBLAS Bridges, Semiring Oracles, Benchmarks & Expanded NetworkX Verification                    |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                                         |
| **Sponsor**       | Core Maintainers                                                                                    |
| **Delegate**      | 🔬 Karl Popper (Falsifiability), ⚡ Claude Shannon (Sparsity) & 🧪 Francis Bacon (Empiricism)       |
| **Status**        | Final                                                                                               |
| **Type**          | Standards Track                                                                                     |
| **Created**       | 2026-12-04                                                                                          |
| **Updated**       | 2026-12-08                                                                                          |
| **Replaces**      | —                                                                                                   |
| **Superseded-By** | —                                                                                                   |

---

## Abstract

This proposal expands AlgebraX's ecosystem interoperability, benchmark baselines, and multi-layered verification harness ([EP-0003](EP-0003-axiomatic-verification-and-property-based-testing.md), [EP-0182](EP-0182-comparative-verification-graphs-spectral-semirings.md)) across four cohesive deliverables while preserving 100% zero heavy runtime dependencies in `pyproject.toml`:

1. **Public Lazy GraphBLAS Converters (`src/algebrax/converters.py`)**: Exposes `to_graphblas`, `from_graphblas`, `to_graphblas_vector`, and `from_graphblas_vector` behind lazy `import graphblas` guards (mirroring `to_numpy`/`from_numpy` and `to_scipy`/`from_scipy`), preserving GraphBLAS structural sparsity and semiring-aware zero semantics (never silently dropping `0.0` weights for `Tropical`/`Arctic`/`Bottleneck` semirings).
2. **SuiteSparse:GraphBLAS Semiring Matrix Oracles (`tests/verifications/differential/test_semiring_graphblas.py`)**: Adds `python-graphblas[default]` as an optional `[dependency-groups].test` oracle behind `pytest.importorskip('graphblas')`, directly cross-checking AlgebraX's polymorphic sparse matrix/vector kernels (`dot`, `mat_vec`, `vec_mat`, `inner`, `add`, `element_wise_binary_op`, `transpose`, `power`, `matrix_star`, `matrix_plus`) across all seven native GraphBLAS semirings (`Tropical`, `Arctic`, `Bottleneck`, `MinTimes`, `Viterbi`/`Reliability`, `Boolean`, `Standard`) using the public converters.
3. **Expanded NetworkX Combinatorial & Order-Theoretic Oracles (`tests/verifications/differential/test_posets_and_matroids.py`)**: Expands the already-installed NetworkX test oracle to cross-verify Phase 12 order-theoretic and combinatorial structures—`FinitePoset` (Hasse covers, transitive closure/reduction, order sets, topological sorting, duals), `graphic_matroid` (rank, circuits, bases, bridges/coloops, loops, spanning-tree count $T_M(1, 1)$), and `FiniteQuiver` path enumeration.
4. **GraphBLAS Sparse Semiring Scaling Benchmarks (`benchmarks/test_benchmarks.py`)**: Adds optional SuiteSparse:GraphBLAS reference baselines (in `[dependency-groups].benchmark`) for sparse `Tropical` and `Boolean` `dot` scaling curves alongside AlgebraX's pure-Python sparse kernels and documents the comparison in `docs/guide/matrix/benchmarks.md`.

---

## Motivation

AlgebraX's ecosystem bridges and comparative verification suite ([`docs/verification.md`](../verification.md)) currently bridge standard linear algebra to NumPy/SciPy, cross-check graph spectral theory and path closures against NetworkX/`scipy.sparse.csgraph`, verify symbolic algebra against SymPy, and prove algebraic invariants with Z3. Three concrete gaps remain:

1. **No First-Class Semiring Sparse Bridge or Direct Kernel Oracle**:
   - Today, `algebrax.converters` bridges sparse dicts to NumPy and SciPy (`to_numpy`, `from_numpy`, `to_scipy`, `from_scipy`), both of which assume classical numeric-zero (`0.0`) sparsity and standard `(+ , *)` arithmetic. Neither provides a natural interchange format for non-standard semirings (`Tropical`, `Arctic`, `Bottleneck`, `Boolean`) where `0.0` can be a valid multiplicative identity $\mathbb{1}$ rather than an absent zero $\mathbb{0}$.
   - Likewise, `ax.matrix.dot`, `ax.matrix.mat_vec`, `ax.matrix.vec_mat`, `ax.matrix.add`, `ax.matrix.power`, `ax.matrix.matrix_star`, and `ax.matrix.matrix_plus` over non-standard semirings are verified mainly *indirectly* via all-pairs shortest-path / reachability closures (`test_path_semirings.py`) or single-step algebraic law checks.
   - The subtlest defect class in dictionary-backed sparse semiring engines is **structural absence vs. algebraic zero vs. numeric `0.0`**—for example, a zero-weight edge `0.0` in `TropicalSemiring` (where $\mathbb{0} = +\infty$ and $\mathbb{1} = 0.0$) must *never* be pruned as falsy or treated as absent, whereas `float('inf')` *must* be pruned; symmetrically, `0.0` in `ArcticSemiring` ($\mathbb{0} = -\infty, \mathbb{1} = 0.0$) and `0.0` in `BottleneckSemiring` ($\mathbb{0} = -\infty, \mathbb{1} = +\infty$) are valid non-zero entries.
   - **SuiteSparse:GraphBLAS** (via `python-graphblas`) is the canonical C reference implementation of the GraphBLAS mathematical standard specifically designed for sparse matrix/vector algebra over semirings with structural sparsity semantics. Providing lazy `to_graphblas`/`from_graphblas` converters and differential tests closes both the user-interoperability gap and the kernel-verification gap simultaneously.

2. **Phase 12 Order Theory & Matroids Lack External Graph-Theoretic Cross-Checks**:
   - `FinitePoset` ([EP-0260](EP-0260-lattice-protocol-soundness-finite-posets-and-lattices.md)), `graphic_matroid` ([EP-0263](EP-0263-matroids-geometric-lattices-and-tutte-polynomials.md)), and `FiniteQuiver` ([EP-0266](EP-0266-quiver-categorical-alignment-and-symmetric-representations.md)) currently rely on internal invariants and unit tests rather than differential cross-checking against an independent graph library.
   - `networkx` is *already* installed in `[dependency-groups].test` (`pyproject.toml`) and registered in `tests/verifications/conftest.py`, so adding NetworkX differential oracles for poset transitive reduction (`nx.transitive_reduction`), transitive closure (`nx.transitive_closure`), graphic matroid rank/circuits/spanning trees (`nx.number_connected_components`, `nx.bridges`, `nx.simple_cycles`, `nx.number_of_spanning_trees`), and quiver path enumeration carries **zero new dependency cost**.

3. **No Empirical C/Sparse Reference Baseline for Semiring Benchmarks**:
   - `benchmarks/test_benchmarks.py` currently benchmarks `ax.matrix.dot` against naive Python dense multiplication (`matrix-dot-vs-naive`) and runs standalone `matrix-dot-tropical` timings without an external sparse semiring baseline. Adding an optional SuiteSparse:GraphBLAS baseline quantifies the exact pure-Python-vs-C-library trade-off across sparsity regimes and validates when to stay in pure polymorphic Python versus exporting via `to_graphblas()`.

---

## Rationale

Aligned with the Grand Council pillars:

- **🔬 Karl Popper (Falsifiability & Independent Oracles)**:
  Pits AlgebraX's dictionary-based sparse semiring engine against an independently architected C/SuiteSparse implementation (`python-graphblas`), and pits bitmask posets/matroids against NetworkX's graph algorithms. Hypothesis strategies deliberately inject adversarial entries (`0.0` edge weights under Tropical/Arctic/Bottleneck, empty rows/columns, isolated vertices, self-loops, disconnected components, and parallel/bridge edges) to actively hunt for pruning and identity bugs.
- **⚡ Claude Shannon (Zero Heavy Runtime Dependencies & Sparse Structural Parity)**:
  `python-graphblas` stays strictly out of `[project].dependencies`; public bridges in `src/algebrax/converters.py` import `graphblas` lazily inside function bodies (matching `to_numpy` and `to_scipy`) with actionable `ImportError` diagnostics, and preserve structural sparsity without ever densifying intermediate buffers.
- **🧪 Francis Bacon (Empiricism & Measurable Evidence)**:
  Every differential test maps directly into [`docs/verification.md`](../verification.md) with explicit tolerance bounds verified by CI traceability checks, and `benchmarks/test_benchmarks.py` produces reproducible scaling numbers comparing pure-Python sparse dicts against SuiteSparse:GraphBLAS.
- **⚖️ Emmy Noether (Domain-Exact Semiring Mappings)**:
  Explicitly models the domain nuances between AlgebraX semirings and GraphBLAS `FP64`/`BOOL` monoids (such as `ViterbiSemiring`'s $[0, 1]$ carrier vs. GraphBLAS `max_times`'s $-\infty$ additive identity, `MinTimesSemiring`'s $\mathbb{R}_{\ge 0}$ distributivity domain, and preserving structural `0.0` in `from_graphblas` unless a `semiring` or `prune_zeros=True` is explicitly supplied).
- **🌿 The Steward (Graceful Degradation Across Python Versions)**:
  Because compiled `suitesparse-graphblas` wheels can briefly lag bleeding-edge Python releases (e.g., Python 3.15 pre-releases), `pyproject.toml` guards `python-graphblas[default]` with `python_version < '3.15'`, while tests and benchmarks skip cleanly via `pytest.importorskip('graphblas')` when unavailable.

---

## Specification

### 1. Optional Dependency Groups & Pytest Fixture Wiring

#### 1.1 `pyproject.toml`
Add `python-graphblas[default]` to both `[dependency-groups].test` and `[dependency-groups].benchmark` with a Python-version marker guarding bleeding-edge pre-releases lacking pre-built `suitesparse-graphblas` wheels:

```toml
[dependency-groups]
test = [
    # ... existing test dependencies ...
    "networkx",
    "python-graphblas[default]; python_version < '3.15'",
    # ...
]
benchmark = [
    "pytest-benchmark>=4.0.0",
    "pytest-codspeed>=3.0.0",
    "hypothesis>=6.165.1",
    "numpy",
    "python-graphblas[default]; python_version < '3.15'",
]
```

*(Never add `python-graphblas` or `networkx` to `[project].dependencies`.)*

#### 1.2 `tests/verifications/conftest.py`
Extend the existing capability flags and fixtures symmetrically with `HAS_NUMPY`, `HAS_SCIPY`, and `HAS_NETWORKX`:

```python
HAS_GRAPHBLAS = importlib.util.find_spec('graphblas') is not None


@pytest.fixture
def requires_graphblas() -> None:
    """Skip test if python-graphblas is not available."""
    if not HAS_GRAPHBLAS:
        pytest.skip('python-graphblas is required for this differential test')
```

Update the `differential` marker description in `pytest_configure` to include `GraphBLAS`.

---

### 2. Public Lazy GraphBLAS Converters (`src/algebrax/converters.py`)

Mirroring the existing lazy PyData bridges (`to_numpy`/`from_numpy`, `to_scipy`/`from_scipy`), export four lazy-import converters in `algebrax.converters.__all__`:

1. **`to_graphblas(matrix: SparseMatrix[K, V], shape: tuple[int, int] | None = None, dtype: Any | None = None, return_keys: bool = False) -> Any`**:
   - Lazily imports `graphblas as gb` inside the function body, raising `ImportError("to_graphblas() requires python-graphblas. Install with: pip install 'python-graphblas[default]'")` when absent.
   - When `return_keys=False`, validates non-negative `int` (non-`bool`) keys via `_validate_non_negative_int_key` and optional `shape` via `_validate_shape` (identical to `to_scipy`).
   - When `return_keys=True`, maps arbitrary hashable keys via `get_matrix_keys` and `_resolve_keyed_shape`, returning `(gb_matrix, row_keys, col_keys)`.
   - **Dtype inference (`dtype=None`)**: Infers `gb.dtypes.BOOL` if all stored values are `bool`, `gb.dtypes.INT64` if all stored values are non-`bool` `int`, `gb.dtypes.FC64` if any value is `complex`, otherwise `gb.dtypes.FP64` (defaulting to `FP64` for empty matrices). Accepts explicit GraphBLAS dtypes or dtype names (`'FP64'`, `'INT64'`, `'BOOL'`, `'FC64'`, etc.).
   - **Structural sparsity preservation**: Builds `gb.Matrix.from_coo(rows, cols, data, nrows=h, ncols=w, dtype=resolved_dtype)` directly from stored entries (or `gb.Matrix(resolved_dtype, nrows=h, ncols=w)` when empty) **without filtering `0.0`**, so zero-weight edges in `Tropical`, `Arctic`, and `Bottleneck` semirings round-trip intact.

2. **`from_graphblas(gb_matrix: Any, *, semiring: Any | None = None, prune_zeros: bool = False) -> SparseMatrix[int, Any]`**:
   - Lazily imports `graphblas as gb` and validates `isinstance(gb_matrix, gb.Matrix)` (raising `TypeError` otherwise).
   - Extracts `(rows, cols, vals) = gb_matrix.to_coo()` and converts scalar entries to native Python types (`val.item()` when available).
   - **Semiring-aware pruning**:
     - Default (`semiring=None, prune_zeros=False`): Preserves every *structurally stored* entry verbatim (1:1 structural sparsity fidelity with GraphBLAS; explicit `0.0` is kept).
     - `semiring is not None`: Hoists `make_zero_predicate(semiring)` and prunes entries matching the active algebraic zero (`+inf` for `TropicalSemiring`, `-inf` for `ArcticSemiring`, `False` for `BooleanSemiring`, `0.0` for `StandardSemiring`).
     - `semiring is None and prune_zeros=True`: Prunes entries where `val == 0` for standard linear algebra parity with `from_scipy`.

3. **`to_graphblas_vector(vector: SparseVector[K, V], size: int | None = None, dtype: Any | None = None, return_keys: bool = False) -> Any`** and **`from_graphblas_vector(gb_vector: Any, *, semiring: Any | None = None, prune_zeros: bool = False) -> SparseVector[int, Any]`**:
   - Symmetric 1D `gb.Vector` bridges following identical lazy-import, key-validation, dtype-inference, and structural-sparsity contracts, supporting `mat_vec`, `vec_mat`, and `inner`.

4. **Unit Tests (`tests/algebrax/test_converters.py`)**:
   - Test round-trips across `FP64`, `INT64`, `BOOL`, and `FC64`, `return_keys=True` with string/tuple keys, empty matrices/vectors, explicit `shape`/`size` bounds, `semiring=` and `prune_zeros=` modes (verifying `0.0` survives under `TropicalSemiring` while `+inf` is pruned), and invalid type/key/shape error diagnostics.

---

### 3. GraphBLAS Semiring Differential Suite (`tests/verifications/differential/test_semiring_graphblas.py`)

Guarded at module top with `gb = pytest.importorskip('graphblas')`, `hypothesis = pytest.importorskip('hypothesis')`, and tagged `pytestmark = [pytest.mark.verification, pytest.mark.differential]`. Uses the public `ax.converters.to_graphblas`, `ax.converters.from_graphblas`, `ax.converters.to_graphblas_vector`, and `ax.converters.from_graphblas_vector` bridges directly (simultaneously stress-testing the public converters under Hypothesis fuzzing).

#### 3.1 Semiring Correspondence Table & Domain Contracts

| AlgebraX Semiring | Carrier & Domain | GraphBLAS Semiring | GraphBLAS `ewise_add` BinaryOp | `dtype` | Semantic Notes |
|:---|:---|:---|:---|:---|:---|
| `TropicalSemiring()` | $\mathbb{R} \cup \{+\infty\}$ | `gb.semiring.min_plus` | `gb.binary.min` | `FP64` | Explicitly test `0.0` (multiplicative identity $\mathbb{1}$) and negative edge weights (for non-closure ops). |
| `ArcticSemiring()` | $\mathbb{R} \cup \{-\infty\}$ | `gb.semiring.max_plus` | `gb.binary.max` | `FP64` | Explicitly test `0.0` ($\mathbb{1}$) and negative weights. |
| `BottleneckSemiring()` | $\mathbb{R} \cup \{\pm\infty\}$ | `gb.semiring.max_min` | `gb.binary.max` | `FP64` | Explicitly test `0.0` and negative capacities; note `BottleneckSemiring.one == +inf`. |
| `MinTimesSemiring()` | $\mathbb{R}_{\ge 0} \cup \{+\infty\}$ | `gb.semiring.min_times` | `gb.binary.min` | `FP64` | Inputs restricted to $x \ge 0$ (required for distributivity $\min(ab, ac) = a\min(b, c)$); explicitly test `0.0` and `1.0`. |
| `ViterbiSemiring()` / `ReliabilitySemiring()` | $[0, 1]$ | `gb.semiring.max_times` | `gb.binary.max` | `FP64` | Stored entries drawn from $(0, 1]$ so GraphBLAS structural absence matches `0.0` exactly; separate test verifies explicit `0.0` pruning parity. |
| `BooleanSemiring()` | $\{\text{False}, \text{True}\}$ | `gb.semiring.lor_land` | `gb.binary.lor` | `BOOL` | Exact boolean equality (`==`); verifies `False` pruning vs. structural absence. |
| `StandardSemiring(float)` / `StandardSemiring(int)` | $\mathbb{R}$ / $\mathbb{Z}$ | `gb.semiring.plus_times` | `gb.binary.plus` | `FP64` / `INT64` | Exact cancellation test (`a + (-a) == 0` pruned cleanly) and exact integer arithmetic. |

#### 3.2 Required GraphBLAS Differential Tests

1. **`test_differential_graphblas_mxm_all_semirings`**:
   - Parameterized across all 7 semiring families on rectangular sparse matrices $A \in S^{m \times k}, B \in S^{k \times n}$ (including empty rows, empty columns, and explicit `0.0` weights).
   - Verifies `ax.matrix.dot(A, B, semiring=sr)` equals `from_graphblas(A_gb.mxm(B_gb, gb_sr).new(), semiring=sr)` entry-for-entry (both support equality and value closeness within `1e-12` / exact `==` for `BOOL` & `INT64`).
2. **`test_differential_graphblas_mxv_vxm_and_inner`**:
   - Verifies `ax.matrix.mat_vec(A, x, semiring=sr)` vs. `A_gb.mxv(x_gb, gb_sr)`, `ax.matrix.vec_mat(x, A, semiring=sr)` vs. `x_gb.vxm(A_gb, gb_sr)`, and `ax.matrix.inner(x, y, semiring=sr)` vs. `x_gb.inner(y_gb, gb_sr)` across all 7 semirings.
3. **`test_differential_graphblas_add_ewise_and_transpose`**:
   - Verifies `ax.matrix.add(A, B, semiring=sr)` vs. `A_gb.ewise_add(B_gb, gb_add_op)` (union semantics), `ax.matrix.element_wise_binary_op(A, B, sr.mul)` vs. `A_gb.ewise_mult(B_gb, gb_mul_op)` (intersection / Hadamard semantics), and `ax.matrix.transpose(A)` vs. `A_gb.T`.
4. **`test_differential_graphblas_matrix_power_and_conway_closure`**:
   - Verifies `ax.matrix.power(A, k, semiring=sr)` for $k \in \{0, 1, 2, 3, 5\}$ against repeated `mxm` in GraphBLAS.
   - Verifies Conway block closure `ax.matrix.matrix_star(A, semiring=sr)` and `ax.matrix.matrix_plus(A, semiring=sr)` against $(I \oplus A)^{n-1}$ and $A \otimes (I \oplus A)^{n-1}$ computed in GraphBLAS for `TropicalSemiring` (non-negative weights), `ArcticSemiring` (strictly upper-triangular DAGs), `BottleneckSemiring`, `ViterbiSemiring`, `MinTimesSemiring` ($w \ge 1$), and `BooleanSemiring`.
5. **`test_differential_graphblas_structural_absence_vs_explicit_zero`**:
   - Targeted regression test specifically injecting `0.0` entries alongside absent entries in `TropicalSemiring`, `ArcticSemiring`, `BottleneckSemiring`, and `MinTimesSemiring`, plus explicit `sr.zero` entries (`+inf`, `-inf`, `False`, `0.0`) to confirm identical structural support and values between AlgebraX and GraphBLAS.
6. **`test_hypothesis_differential_graphblas_sparse_mxm`**:
   - Hypothesis property-based fuzzing across random sparse shapes $(m, k, n) \in [1, 8]^3$, varying sparsity densities (including completely empty matrices), and the 7 GraphBLAS semirings (`max_examples=40` per semiring to keep CI runtime $< 3\text{s}$).

---

### 4. Expanded NetworkX Differential Suite (`tests/verifications/differential/test_posets_and_matroids.py`)

Guarded at module top with `nx = pytest.importorskip('networkx')`, `hypothesis = pytest.importorskip('hypothesis')`, and tagged `pytestmark = [pytest.mark.verification, pytest.mark.differential]`.

#### 4.1 Required NetworkX Differential Tests

1. **`test_differential_finite_poset_vs_networkx_dag_reduction_and_closure`**:
   - Constructs random DAGs via NetworkX (and Hypothesis-generated edge lists on $n \in [2, 14]$ vertices), converts to `FinitePoset.from_relations(...)`, and verifies:
     - `poset.covers()` and `poset.hasse_diagram()` match `nx.transitive_reduction(G).edges()` exactly (`==`).
     - `poset.leq(u, v)` for all $u \ne v$ matches `nx.transitive_closure(G).has_edge(u, v)` exactly (`==`).
     - `poset.upper_set(u) - {u} == nx.descendants(G, u)` and `poset.lower_set(u) - {u} == nx.ancestors(G, u)`.
     - `poset.minimal_elements()` matches `{v for v, d in G.in_degree() if d == 0}` and `poset.maximal_elements()` matches `{v for v, d in G.out_degree() if d == 0}`.
     - `poset.topological_order()` respects every directed edge $(u, v) \in E(G)$ (valid linear extension, cross-checked against `nx.is_directed_acyclic_graph(G)`).
     - `poset.dual()` matches `nx.transitive_reduction(G.reverse())`.
     - Cyclic directed graphs from NetworkX reliably raise `ValueError` in `FinitePoset.from_relations`.
2. **`test_differential_graphic_matroid_vs_networkx_graphs`**:
   - Tests canonical graphs ($K_4, K_5$ minus edges, Petersen subgraph, cycles $C_n$, trees, disconnected unions, graphs with bridges and self-loops) plus deterministic random Erdős–Rényi graphs ($|E| \le 12$ for fast exact enumeration).
   - Builds `M = graphic_matroid(adj)` and verifies against `nx.Graph`:
     - **Rank formula**: `M.rank(S) == |V| - nx.number_connected_components(G_S)` for all sampled/exhaustive edge subsets $S \subseteq E$.
     - **Bases & spanning trees**: `len(M.bases()) == round(nx.number_of_spanning_trees(G))` (for connected graphs) and every basis induces a spanning forest (`nx.is_forest` and maximal edge count).
     - **Tutte spanning-tree specialization**: `M.evaluate_tutte(1, 1) == len(M.bases()) == round(nx.number_of_spanning_trees(G))`.
     - **Bridges / coloops & self-loops**: `M.is_coloop(e)` matches `e in set(nx.bridges(G))`, and `M.is_loop(e)` matches self-loop edges `(u, u)`.
     - **Circuits**: Every circuit in `M.circuits()` induces a simple cycle in `G` (connected 2-regular subgraph or self-loop), and the circuit set matches `nx.simple_cycles(G)` (undirected simple cycles).
3. **`test_differential_finite_quiver_paths_vs_networkx`**:
   - Cross-checks `FiniteQuiver` (`algebrax.category.FiniteQuiver`) vertex/edge incidence (`source`, `target`) and finite acyclic path enumeration (`all_paths` / path basis of `PathAlgebra`) against `nx.MultiDiGraph` / `nx.all_simple_paths` on ADE Dynkin quivers ($A_n, D_n, E_6$) and multi-arrow Kronecker quivers.

---

### 5. GraphBLAS Sparse Semiring Benchmarks (`benchmarks/test_benchmarks.py`)

Extend `benchmarks/test_benchmarks.py` with optional SuiteSparse:GraphBLAS reference baselines (skipping gracefully via `pytest.importorskip('graphblas')` inside the benchmark functions when `graphblas` is absent so existing benchmarks remain unaffected):

1. **`test_benchmark_matrix_dot_tropical_vs_graphblas`** (`group='matrix-dot-tropical-vs-graphblas'`):
   - Parameterized over `implementation in ['algebrax', 'graphblas']` and `density in [0.05, 0.25, 0.50]` on $60 \times 60$ sparse matrices (matching the existing `matrix-dot-tropical` scenario), comparing `ax.matrix.dot(m_a, m_b, semiring=TropicalSemiring())` against pre-converted `a_gb.mxm(b_gb, gb.semiring.min_plus).new()` (using `ax.converters.to_graphblas`).
2. **`test_benchmark_matrix_dot_boolean_vs_graphblas`** (`group='matrix-dot-boolean-vs-graphblas'`):
   - Parameterized over `implementation in ['algebrax', 'graphblas']` and `density in [0.02, 0.10, 0.25]` on $100 \times 100$ boolean adjacency matrices, comparing `ax.matrix.dot(m_a, m_b, semiring=BooleanSemiring())` against `a_gb.mxm(b_gb, gb.semiring.lor_land).new()`.
3. **`test_benchmark_converters_graphblas_roundtrip`** (`group='converters-graphblas'`):
   - Measures the bridge overhead of `to_graphblas` and `from_graphblas` on $100 \times 100$ sparse matrices (`density=0.05`) so users can accurately evaluate the amortization crossover between pure-Python sparse operations and offloading to SuiteSparse:GraphBLAS.

---

### 6. Traceability & CI Integration

- Update [`docs/verification.md`](../verification.md):
  - Add **GraphBLAS (`SuiteSparse:GraphBLAS`)** to the verification methodology introduction and Section 2 traceability tables (mapping `ax.matrix.{dot,mat_vec,vec_mat,add,power,matrix_star,matrix_plus,element_wise_binary_op,transpose}`, `ax.converters.{to_graphblas,from_graphblas,to_graphblas_vector,from_graphblas_vector}`, `FinitePoset`, `graphic_matroid`, and `FiniteQuiver` to exact `differential/*.py::test_*` targets).
- Update [`EP-0003`](EP-0003-axiomatic-verification-and-property-based-testing.md) Section 2 directory tree to list `test_semiring_graphblas.py` and `test_posets_and_matroids.py`.
- Verify the existing `docs/verification.md` traceability CI test passes 100%.

---

## Acceptance Criteria

1. `python-graphblas[default]` is declared exclusively in `[dependency-groups].test` and `[dependency-groups].benchmark` (`pyproject.toml`); `[project].dependencies` remains solely `mappingtools>=0.10.0`.
2. `src/algebrax/converters.py` exports `to_graphblas`, `from_graphblas`, `to_graphblas_vector`, and `from_graphblas_vector` behind lazy `import graphblas` guards, with unit tests in `tests/algebrax/test_converters.py` passing (and skipping cleanly if `graphblas` is absent) and zero top-level `graphblas` imports when importing `algebrax`.
3. `tests/verifications/conftest.py` exposes `HAS_GRAPHBLAS` and `requires_graphblas`; running `uv run pytest tests/verifications/differential/test_semiring_graphblas.py` passes when `python-graphblas` is installed and skips cleanly (zero errors) when absent.
4. All 6 GraphBLAS differential test functions pass across all 7 native semiring families (`Tropical`, `Arctic`, `Bottleneck`, `MinTimes`, `Viterbi`/`Reliability`, `Boolean`, `Standard`), including explicit `0.0` vs. structural-absence regression checks and Conway `matrix_star`/`matrix_plus` closure parity, in $< 5\text{s}$.
5. All 3 NetworkX combinatorial differential test functions in `tests/verifications/differential/test_posets_and_matroids.py` pass across `FinitePoset`, `graphic_matroid` (rank, bases, bridges/coloops, circuits, and $T_M(1, 1)$ spanning-tree count), and `FiniteQuiver`, in $< 3\text{s}$.
6. `benchmarks/test_benchmarks.py` runs cleanly with `--group benchmark` and reports comparative `matrix-dot-tropical-vs-graphblas`, `matrix-dot-boolean-vs-graphblas`, and `converters-graphblas` groups (skipping GraphBLAS benchmarks cleanly if unavailable).
7. [`docs/verification.md`](../verification.md), [`docs/guide/matrix/benchmarks.md`](../guide/matrix/benchmarks.md), [`docs/development/architecture.md`](../development/architecture.md), and [`EP-0003`](EP-0003-axiomatic-verification-and-property-based-testing.md) are updated, and CI hygiene/traceability tests (`test_hygiene.py`) pass 100%.

---

## Backwards Compatibility

Purely additive public lazy converters in `algebrax.converters`, optional `[dependency-groups].test` / `[dependency-groups].benchmark` dependencies, verification test modules, and benchmark groups. Zero breaking changes to existing APIs or runtime installation requirements. Environments without `python-graphblas` receive an actionable `ImportError` only when calling `to_graphblas*`/`from_graphblas*` directly, and skip GraphBLAS tests/benchmarks cleanly via `pytest.importorskip('graphblas')`.

---

## How to Teach This / Documentation Plan

1. Update [`docs/verification.md`](../verification.md) with:
   - GraphBLAS in the opening oracle roster and traceability rows mapping sparse semiring matrix/vector operations and converters to SuiteSparse:GraphBLAS.
   - NetworkX rows covering Phase 12 `FinitePoset`, `graphic_matroid`, and `FiniteQuiver`.
2. Update [`docs/guide/matrix/benchmarks.md`](../guide/matrix/benchmarks.md) with:
   - A **Sparse Semiring Scaling vs. SuiteSparse:GraphBLAS** section comparing pure-Python polymorphic `Tropical`/`Boolean` `dot` against `python-graphblas`, plus a short reproduction snippet using `ax.converters.to_graphblas` / `ax.converters.from_graphblas` (with zero `EP-XXXX` references).
3. Update [`docs/guide/matrix/core.md`](../guide/matrix/core.md) (or ecosystem bridges overview) and [`docs/development/architecture.md`](../development/architecture.md) to list `graphblas` alongside `numpy` and `scipy` as lazy optional bridges in `algebrax.converters`.
4. Update [`EP-0003`](EP-0003-axiomatic-verification-and-property-based-testing.md) Section 2 harness diagram to document the two new differential test files.
5. Keep `README.md`, `src/`, and `docs/guide/` free of `EP-XXXX` citations per EP non-leakage rules.

---

## Reference Implementation

Implemented across:
- `pyproject.toml` (`[dependency-groups].test` and `[dependency-groups].benchmark`)
- `src/algebrax/converters.py` (`to_graphblas`, `from_graphblas`, `to_graphblas_vector`, `from_graphblas_vector`)
- `tests/algebrax/test_converters.py` (unit tests for GraphBLAS matrix & vector converters and lazy-import isolation)
- `tests/verifications/conftest.py` (`HAS_GRAPHBLAS`, `requires_graphblas`)
- `tests/verifications/differential/test_semiring_graphblas.py`
- `tests/verifications/differential/test_posets_and_matroids.py`
- `benchmarks/test_benchmarks.py` (Tropical/Boolean GraphBLAS baselines & converter round-trip benchmark)
- `docs/verification.md`, `docs/guide/matrix/benchmarks.md`, `docs/guide/matrix/core.md`, `docs/development/architecture.md`, and `docs/proposals/EP-0003-axiomatic-verification-and-property-based-testing.md`

---

## Rejected Ideas

1. **Silently Pruning Numeric `0.0` by Default in `from_graphblas()` (Matching `from_scipy()`)**:
   - *Rejected*: Unlike SciPy sparse matrices (which assume classical `+`/`*` where `0.0` is always zero), GraphBLAS matrices routinely represent `Tropical`, `Arctic`, and `Bottleneck` graphs where `0.0` is a valid non-zero entry ($\mathbb{1} = 0.0$ in Tropical/Arctic). Defaulting `from_graphblas()` to preserve all structurally stored entries—while offering explicit `semiring=` and `prune_zeros=True` options—prevents silent data corruption.
2. **Overloading `to_graphblas()` / `from_graphblas()` to Accept Both Matrices and Vectors**:
   - *Rejected*: A polymorphic `SparseMatrix | SparseVector -> gb.Matrix | gb.Vector` signature weakens static typing (`pyrefly`) and introduces ambiguity for empty `{}` mappings (which are valid empty matrices *and* valid empty vectors). Providing explicit `to_graphblas`/`from_graphblas` (matrices, mirroring `to_numpy`/`to_scipy`) plus `to_graphblas_vector`/`from_graphblas_vector` (vectors) is unambiguous and cleanly typed.
3. **Replacing Existing NetworkX / `scipy.sparse.csgraph` Path-Closure Tests with GraphBLAS**:
   - *Rejected*: NetworkX and `csgraph` verify the *combinatorial* equivalence (Floyd–Warshall, Dijkstra, maximum spanning tree) against AlgebraX's algebraic closures; GraphBLAS verifies *algebraic sparse matrix-kernel* parity (`mxm`, `mxv`, `ewise_add`, Conway closure). Both provide orthogonal correctness evidence.
4. **Forcing GraphBLAS Verification on Custom / Algebraic Carriers (`Fraction`, `DualNumberAlgebra`, `GaloisField`, `StatisticalMomentSemiring`)**:
   - *Rejected*: GraphBLAS natively accelerates fixed-width scalar dtypes (`BOOL`, `INT64`, `FP64`, `FC64`); encoding Python objects or arbitrary-precision rationals via GraphBLAS UDTs adds brittle CFFI complexity with no benefit over AlgebraX's existing SymPy and Z3 oracles.
5. **Adding `python-graphblas` as a Mandatory CI Failure Gate on Bleeding-Edge Python Pre-Releases**:
   - *Rejected*: Compiled `suitesparse-graphblas` binary wheels may trail Python `.0a`/`.0b` releases (e.g., Python 3.15). Using `python_version < '3.15'` in `pyproject.toml` plus `pytest.importorskip('graphblas')` guarantees zero CI breakage on pre-release interpreters while running unconditionally on Python 3.11–3.14.

---

## Open Questions

- [x] **Q1 (`converters.py` public GraphBLAS bridges)**: *Resolved (Yes, included in this EP)* — Expose public lazy `to_graphblas`, `from_graphblas`, `to_graphblas_vector`, and `from_graphblas_vector` converters in `src/algebrax/converters.py` alongside `to_numpy`/`to_scipy`, and have `test_semiring_graphblas.py` consume them directly.
- [x] **Q2 (Benchmarking parity)**: *Resolved (Yes, included in this EP)* — Add optional `python-graphblas[default]` to `[dependency-groups].benchmark` and include `Tropical`, `Boolean`, and converter-roundtrip reference baselines in `benchmarks/test_benchmarks.py` and `docs/guide/matrix/benchmarks.md`.

---

## Change Log

* **2026-12-08:**
  * Promoted to **Final**: Implemented lazy GraphBLAS matrix/vector bridges (`to_graphblas`, `from_graphblas`, `to_graphblas_vector`, `from_graphblas_vector`) in `src/algebrax/converters.py` with unit and lazy-import isolation tests; wired `python-graphblas[default]` (verified on Python 3.14 with `suitesparse-graphblas 10.5.2.0`) into `[dependency-groups].test` and `[dependency-groups].benchmark`; landed `test_semiring_graphblas.py` (all 7 native GraphBLAS semirings + Hypothesis fuzzing) and `test_posets_and_matroids.py` (FinitePoset, graphic_matroid, FiniteQuiver vs NetworkX); added SuiteSparse:GraphBLAS scaling and bridge-overhead benchmarks and documented measured results across `docs/guide/matrix/benchmarks.md`, `docs/guide/matrix/core.md`, `docs/verification.md`, `docs/development/architecture.md`, and `EP-0003`.
* **2026-12-04 (Rev 2):**
  * Resolved Open Questions Q1 and Q2 affirmatively: expanded Specification, Acceptance Criteria, Documentation Plan, and Reference Implementation to include public lazy GraphBLAS matrix/vector converters in `src/algebrax/converters.py` and SuiteSparse:GraphBLAS sparse semiring scaling benchmarks in `benchmarks/test_benchmarks.py`.
* **2026-12-04:**
  * Initial Draft specifying optional SuiteSparse:GraphBLAS semiring matrix differential oracles (`test_semiring_graphblas.py`) and expanded NetworkX differential oracles for Phase 12 posets, graphic matroids, and finite quivers (`test_posets_and_matroids.py`).

