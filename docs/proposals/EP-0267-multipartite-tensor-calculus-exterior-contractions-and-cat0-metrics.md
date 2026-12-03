---
title: "EP-0267: Multipartite Tensor Calculus, Exterior Contractions & CAT(0) Metric Geometry"
description: "Introduce Strassen multipartite tensor semiring operations and cut-flattening ranks, polymorphic Grassmann exterior wedge and interior contraction operators satisfying CAR, Alexandrov CAT(0) and Mendel-Naor metric invariants, and falsifiable law verifiers."
icon: lucide/layers
status: final
---

# EP-0267: Multipartite Tensor Calculus, Exterior Contractions & CAT(0) Metric Geometry

| Field             | Value                                                                                    |
|:------------------|:-----------------------------------------------------------------------------------------|
| **EP**            | 0267                                                                                     |
| **Title**         | Multipartite Tensor Calculus, Exterior Contractions & CAT(0) Metric Geometry             |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                              |
| **Sponsor**       | Core Maintainers                                                                         |
| **Delegate**      | ⚖️ Noether (Symmetry), ⚡ Shannon (Sparsity) & 🔬 Popper (Falsifiability)                |
| **Status**        | Final                                                                                    |
| **Type**          | Standards Track                                                                          |
| **Created**       | 2026-12-03                                                                               |
| **Updated**       | 2026-12-03                                                                               |
| **Replaces**      | —                                                                                        |
| **Superseded-By** | —                                                                                        |

---

## Abstract

Stemming from the **Asymptotic Tensor Geometry & Hadamard Spectral Spaces Exploration** ([EXP-0016](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0016-asymptotic-tensor-geometry-and-hadamard-spectral-spaces/README.md)), this proposal introduces four orthogonal, zero-dependency primitive families and two falsifiable verification oracles across `algebrax`:

1. **`algebrax.tensor.multipartite`** (re-exported in `algebrax.tensor`): Strassen's multipartite tensor semiring operations (`diagonal_tensor`, `party_direct_sum`, `party_kronecker`, `flattening_matrix`, and `flattening_rank`) over arbitrary `Semiring[V]` and `Field[V]` carriers.
2. **`algebrax.clifford`**: Polymorphic left exterior wedge (`exterior_wedge`) and signed left interior contraction (`interior_contraction`) over any `Ring[V]` (or native numeric carrier), plus `CliffordAlgebra.exterior_wedge` and `CliffordAlgebra.interior_contraction`, satisfying the canonical anticommutation relation (CAR) $D_j L_i + L_i D_j = \delta_{ij} I$ in all characteristics.
3. **`algebrax.analysis.metric_geometry`** (re-exported in `algebrax.analysis`): Finite-metric Alexandrov $\mathrm{CAT}(0)$ four-point curvature auditing (`is_cat0_four_point`), Mendel–Naor nonlinear Poincaré ratio (`nonlinear_poincare_ratio`), convex support function (`support_function`), and exact planar Cauchy–Crofton mean width (`planar_mean_width`).
4. **`algebrax.verification`**: Falsifiable property-based oracles `verify_flattening_spectral_point_laws` and `verify_exterior_car_laws`.

---

## Motivation

In Strassen's theory of the asymptotic spectrum of tensors and its geometric characterization via Hadamard ($\mathrm{CAT}(0)$) wire metrics and Euclidean mean width ([EXP-0016](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0016-asymptotic-tensor-geometry-and-hadamard-spectral-spaces/README.md)), four algebraic mechanisms recur across tensor complexity, quantum information, exterior algebra, and discrete metric geometry:

1. **Multipartite Tensor Semiring Operations**:
   - While `algebrax.tensor.einsum` and `outer_product` contract and concatenate tensor axes, Strassen's asymptotic tensor calculus operates on a *fixed* party set $J = \{0, \dots, k - 1\}$ via party-wise direct sum $X \oplus_J Y$ (disjoint local blocks per active party), party-wise Kronecker product $X \otimes_J Y$ (paired local indices per party), shared-label diagonal tensors $\Delta_S(q)$, and bipartition cut-flattening ranks $\operatorname{rank}_{\mathbb{F}}(\operatorname{flat}_{A|B}(T))$.
2. **Characteristic-Free Exterior Contractions**:
   - `algebrax.clifford` provides `CliffordAlgebra(p, q, r)` over `float` (including Grassmann algebras `CliffordAlgebra(0, 0, n)`), yet lacks the dual signed interior contraction operator $D_j = \iota_{e_j^*}$ and polymorphic `Ring[V]` / integer support required to verify characteristic-free canonical anticommutation relations ($D_j L_i + L_i D_j = \delta_{ij} I$) over $\mathbb{Z}$, $\mathbb{Q}$, and $\mathbb{F}_p$.
3. **Finite $\mathrm{CAT}(0)$ Metric Curvature & Planar Mean Width**:
   - `algebrax.analysis` provides Forman–Ricci edge curvature, spectral Laplacians, and normed spaces, but lacks finite-metric Alexandrov $\mathrm{CAT}(0)$ four-point comparison, Mendel–Naor nonlinear Poincaré ratios $\mathcal{V}(d) / \mathcal{E}_G(d)$ on reversible Markov graphs, and convex support / planar Cauchy–Crofton mean width $W(S) = \frac{1}{2}\operatorname{per}(\operatorname{conv}(S))$.
4. **Executable Spectral-Point & CAR Verification**:
   - Without first-class verifiers in `algebrax.verification`, users cannot audit Strassen's spectral-point semiring axioms or CAR anticommutators with Popperian negative controls.

---

## Rationale

Aligned with the Grand Council pillars:

- **⚖️ Emmy Noether (Symmetry & Characteristic Invariance)**: Both `flattening_rank(..., field=field)` and `exterior_wedge` / `interior_contraction(..., ring=ring)` remain polymorphic across characteristic $0$ (`int`, `float`, `StandardField(Fraction)`) and prime characteristic (`ModularField(p)`). Every bipartition cut $A \sqcup B = J$ induces a genuine Strassen spectral-point homomorphism over *every* field $\mathbb{F}$.
- **⚡ Claude Shannon (Sparsity & Zero-Allocation Trie Keys)**: `party_direct_sum` tags active party indices as `(0, idx)` vs. `(1, idx)` and `party_kronecker` pairs indices as `(idx_a, idx_b)` directly inside `AlgebraicTrie`, avoiding dense dimension padding or $O(\prod d_i)$ zero materialization.
- **🔬 Karl Popper (Falsifiability)**:
  - `verify_flattening_spectral_point_laws` empirically distinguishes genuine spectral points (cut ranks) from naive geometric-mean combinations that fail direct-sum additivity.
  - `verify_exterior_car_laws` enforces anti-vacuity sample guards and falsifies sign-corrupted contractions or non-nilpotent generators.
  - `is_cat0_four_point` and `nonlinear_poincare_ratio` separate Hadamard $\mathrm{CAT}(0)$ metrics from $\ell_1$ / $\ell_\infty$ cut and graph metrics.
- **🛡️ Golem (Zero Dependencies & Clean Scope)**: Pure Python 3.11+ (`math`, `collections.abc`, `itertools`), strictly O(support) on sparse tensors and $O(|V|^4)$ / $O(n \log n)$ on finite metric / planar point sets, explicitly excluding complexity-theoretic Turing/RAM reductions.

---

## Specification

### 1. Multipartite Tensor Semiring & Cut-Flattening (`src/algebrax/tensor/multipartite.py`)

Re-exported in `src/algebrax/tensor/__init__.py`:

- `diagonal_tensor(arity: int, dimension: int, active_axes: Iterable[int] | None = None, *, semiring: Semiring[V] | type[Semiring[V]] | str | None = None) -> AlgebraicTrie[Any, Any]`:
  - Constructs the shared-label diagonal tensor $\Delta_S(\text{dimension}) = \sum_{s=0}^{\text{dimension}-1} \bigotimes_{p \in S} e_s^{(p)} \otimes \bigotimes_{p \notin S} e_0^{(p)}$ over `arity >= 1` parties and `dimension >= 0` labels, accumulating entries via `trie.add(key, sr.one)` (so empty `active_axes=()` yields `dimension` copies of `sr.one` at `(0, ..., 0)`).
- `party_direct_sum(tensor_a: Any, tensor_b: Any, *, arity: int | None = None, active_axes: Iterable[int] | None = None, semiring: Semiring[V] | type[Semiring[V]] | str | None = None) -> AlgebraicTrie[Any, Any]`:
  - Computes $A \oplus_S B$ by tagging active party coordinates as `(0, k[i])` for `tensor_a` and `(1, k[i])` for `tensor_b`, leaving inactive party coordinates untagged so shared inactive slots add cleanly. Canonicalizes values through `sr.add(sr.zero, val)` (ensuring quotient/modular ring reduction and zero pruning) and infers `arity` from non-empty operands when `arity is None` (raising `ValueError` if both operands are empty and `arity is None`, or if key lengths mismatch).
- `party_kronecker(tensor_a: Any, tensor_b: Any, *, arity: int | None = None, semiring: Semiring[V] | type[Semiring[V]] | str | None = None) -> AlgebraicTrie[Any, Any]`:
  - Computes $A \otimes_J B$ with paired party keys `tuple((ka[i], kb[i]) for i in range(resolved_arity))` and semiring product `sr.mul(va, vb)`.
- `flattening_matrix(tensor: Any, row_axes: Iterable[int], *, arity: int | None = None, semiring: Semiring[V] | type[Semiring[V]] | str | None = None) -> dict[tuple[Any, ...], dict[tuple[Any, ...], Any]]`:
  - Reshapes `tensor` across bipartition `row_axes` vs. complementary `col_axes` in ascending party order, canonicalizing entries via `sr.add(sr.zero, val)`, accumulating duplicate projected keys with `sr.add`, and pruning semiring zeros. Rejects negative, duplicate, or out-of-range axes with `ValueError` even on empty tensors.
- `flattening_rank(tensor: Any, row_axes: Iterable[int], *, arity: int | None = None, field: Field[Any] | None = None, tol: float = 1e-9) -> int`:
  - Computes the matrix rank of `flattening_matrix(tensor, row_axes, arity=arity, semiring=field)` via `algebrax.matrix.eliminate.rank(..., field=field, tol=tol)`. When `field` is supplied and raw integer coefficients appear in a plain mapping, coerces entries consistently via `algebrax.matrix.eliminate.rank`.

### 2. Exterior Wedge & Signed Interior Contraction (`src/algebrax/clifford.py`)

Exported in `src/algebrax/clifford.py` `__all__`:

- `exterior_wedge(idx: int, multivector: Mapping[tuple[int, ...], V], *, ring: Ring[V] | None = None, tol: float = 1e-14) -> dict[tuple[int, ...], V]`:
  - Left exterior multiplication $L_{\text{idx}}(e_{i_1} \wedge \dots \wedge e_{i_b}) = e_{\text{idx}} \wedge e_{i_1} \wedge \dots \wedge e_{i_b}$ on strictly increasing integer blade tuples `tuple[int, ...]`. Raises `ValueError` if an input blade tuple is not strictly increasing. Supports arbitrary `Ring[V]` (`ring.add`, `ring.neg`, `ring.is_zero`) or native numeric arithmetic (`int`, `float`, `Fraction`, `complex`) when `ring is None`.
- `interior_contraction(idx: int, multivector: Mapping[tuple[int, ...], V], *, ring: Ring[V] | None = None, tol: float = 1e-14) -> dict[tuple[int, ...], V]`:
  - Dual signed left interior contraction $D_{\text{idx}}(e_{i_1} \wedge \dots \wedge e_{i_b}) = \sum_{a=1}^b (-1)^{a-1} \delta_{\text{idx}, i_a}\, e_{i_1} \wedge \dots \wedge \widehat{e_{i_a}} \wedge \dots \wedge e_{i_b}$ on strictly increasing integer blade tuples over `Ring[V]` or native numeric scalars.
- Methods on `CliffordAlgebra`:
  - `CliffordAlgebra.exterior_wedge(self, idx: int, mv: SparseVector[tuple[int, ...], float]) -> SparseVector[tuple[int, ...], float]`
  - `CliffordAlgebra.interior_contraction(self, idx: int, mv: SparseVector[tuple[int, ...], float]) -> SparseVector[tuple[int, ...], float]`
  - Both validate `1 <= idx <= self.p + self.q + self.r` AND every generator index present in `mv` to strictly enforce `CliffordAlgebra`'s 1-based generator indexing.

### 3. $\mathrm{CAT}(0)$ Curvature, Nonlinear Poincaré Ratio & Planar Mean Width (`src/algebrax/analysis/metric_geometry.py`)

Re-exported in `src/algebrax/analysis/__init__.py` (all four primitives explicitly reject `NaN` / $\pm\infty$ inputs with `ValueError`):

- `is_cat0_four_point(distance_matrix: SparseMatrix[K, float], *, nodes: Iterable[K] | None = None, tol: float = 1e-9) -> tuple[bool, float]`:
  - Evaluates Alexandrov's four-point $\mathrm{CAT}(0)$ condition $d(a, c)^2 + d(b, d)^2 \le d(a, b)^2 + d(b, c)^2 + d(c, d)^2 + d(d, a)^2$ via exact $D_4$-symmetry-reduced checks across all unordered 3-vertex degenerate quadruples (for all $|V| \ge 3$) and all 3 diagonal pairings on unordered 4-subsets, returning `(max_violation <= tol, max_violation)`.
- `nonlinear_poincare_ratio(adjacency: SparseMatrix[K, float], distance_matrix: SparseMatrix[K, float], *, nodes: Iterable[K] | None = None, stationary: Mapping[K, float] | Literal['uniform', 'degree'] = 'uniform', tol: float = 1e-12) -> tuple[float, float, float]`:
  - Row-normalizes positive `adjacency` weights into a Markov transition kernel $G$, resolves stationary measure $\pi$ (`'uniform'` for regular/vertex-transitive graphs, `'degree'` for reversible irregular undirected graphs $\pi_u = \deg(u) / \sum_w \deg(w)$, or an explicit probability mapping), computes global variance $\mathcal{V}_\pi(d) = \sum_{u,v \in V} \pi_u \pi_v\, d(u, v)^2$ and Dirichlet step energy $\mathcal{E}_{G,\pi}(d) = \sum_{u,v \in V} \pi_u G_{uv}\, d(u, v)^2$, and returns `(ratio, variance, energy)`. Raises `ValueError` on empty node sets, non-finite/negative weights, invalid stationary specs, or isolated zero-degree rows.
- `support_function(points: Sequence[Sequence[float]], direction: Sequence[float]) -> float`:
  - Evaluates $s_S(u) = \max_{x \in S} \langle u, x \rangle$, raising `ValueError` on empty `points`, non-finite coordinates, or mismatched dimensions.
- `planar_mean_width(points: Sequence[tuple[float, float]]) -> float`:
  - Computes Cauchy–Crofton mean width $W(S) = \frac{1}{2}\operatorname{per}(\operatorname{conv}(S))$ in $\mathbb{R}^2$ via Andrew's $O(n \log n)$ monotone-chain convex hull (returning `0.0` for singletons, Euclidean length $\|p_1 - p_0\|$ for degenerated line segments, and half-perimeter for non-degenerate polygons; raises `ValueError` on empty or non-finite `points`).

### 4. Verification Oracles (`src/algebrax/verification/_multipartite.py`)

Re-exported in `src/algebrax/verification/__init__.py`:

- `verify_flattening_spectral_point_laws(tensor_a: Any, tensor_b: Any, row_axes: Iterable[int] | None = None, *, arity: int, field: Field[Any] | None = None, tol: float = 1e-9, functional: Callable[[Any], float] | None = None) -> dict[str, bool]`:
  - Rejects empty `tensor_a` or `tensor_b` (anti-vacuity guard) and requires `row_axes` ($1 \le |\text{row\_axes}| < \text{arity}$) whenever `functional is None`.
  - Verifies Strassen's spectral-point homomorphism laws for either the cut flattening rank (`functional is None`) or a user-supplied candidate functional:
    - `'zero_normalization'`: $F(\mathbf{0}) = 0$
    - `'unit_normalization'`: $F(\Delta_J(1)) = 1$
    - `'diagonal_calibration'`: $F(\Delta_J(3)) = 3$
    - `'direct_sum_additivity'`: $F(A \oplus_J B) = F(A) + F(B)$
    - `'kronecker_multiplicativity'`: $F(A \otimes_J B) = F(A) \cdot F(B)$
- `verify_exterior_car_laws(generators: Sequence[int], samples: Sequence[Mapping[tuple[int, ...], V]], *, ring: Ring[V] | None = None, tol: float = 1e-9, wedge_fn: Callable[...] | None = None, contraction_fn: Callable[...] | None = None) -> dict[str, bool]`:
  - Raises `ValueError` if `generators` is empty, `samples` is empty, or all samples are zero (anti-vacuity guard).
  - Verifies across all `i, j in generators` and `v in samples`, checking nilpotency ($L_i^2 = 0$, $D_i^2 = 0$) directly when $i = j$ so characteristic-2 rings cannot hide non-nilpotent operators:
    - `'wedge_anticommutation_and_nilpotency'`: $L_i^2(v) = \mathbf{0}$ and $(L_i L_j + L_j L_i)(v) = \mathbf{0}$
    - `'contraction_anticommutation_and_nilpotency'`: $D_i^2(v) = \mathbf{0}$ and $(D_i D_j + D_j D_i)(v) = \mathbf{0}$
    - `'canonical_anticommutation_relation'`: $(D_j L_i + L_i D_j)(v) = \delta_{ij} v$

---

## Backwards Compatibility

100% additive and backwards-compatible:

- Existing `algebrax.tensor`, `algebrax.clifford`, `algebrax.analysis`, and `algebrax.verification` signatures and behaviors remain untouched.
- Only pure functions (and two methods on existing `CliffordAlgebra`) are added to domain `__all__` exports, preserving all registry invariants (`I-1` through `I-5`) and zero-verification-import isolation on fresh domain imports.

---

## How to Teach This / Documentation Plan

1. **Flagship Recipe**: `recipes/asymptotic_tensor_geometry.py` (and paired `recipes/asymptotic_tensor_geometry.ipynb` registered in `docs/recipes.md`) demonstrates Strassen's multipartite semiring laws, the square geometric-mean counterexample, triangle shared-bit vs. matrix-multiplication cut ranks, CAR + Theorem 4.1 integral shifted crossing compression, and Hadamard $\mathrm{CAT}(0)$ / Grassmannian $\operatorname{Gr}(2, \mathbb{F}_2^4)$ / planar mean-width geometry.
2. **User Guide & Verification Docs**:
   - `docs/guide/tensor/einsum.md`: Multipartite tensor semiring operations & cut-flattening ranks.
   - `docs/guide/algebra/clifford_geometric_algebra.md`: Exterior wedge, interior contraction & CAR over arbitrary rings.
   - `docs/guide/analysis/discrete_calculus.md`: Alexandrov $\mathrm{CAT}(0)$ four-point curvature, nonlinear Poincaré ratios & planar mean width.
   - `docs/verification.md`: `verify_flattening_spectral_point_laws` and `verify_exterior_car_laws`.

---

## Reference Implementation

- `src/algebrax/tensor/multipartite.py` and `src/algebrax/tensor/__init__.py`
- `src/algebrax/clifford.py`
- `src/algebrax/analysis/metric_geometry.py` and `src/algebrax/analysis/__init__.py`
- `src/algebrax/verification/_multipartite.py` and `src/algebrax/verification/__init__.py`
- `recipes/asymptotic_tensor_geometry.py` and `recipes/asymptotic_tensor_geometry.ipynb`
- `tests/algebrax/test_asymptotic_tensor_geometry.py`

---

## Rejected Ideas

1. **General Asymptotic Spectrum / Asymptotic Rank Solver**: Computing arbitrary points of $\Delta(\mathcal{T}_J)$ or asymptotic tensor rank $\underset{\sim}{R}(T)$ (including matrix multiplication $\omega$) is computationally intractable and non-constructive in general; AlgebraX restricts itself to exact, constructive algebraic primitives and computable cut-rank spectral points.
2. **Complexity-Theoretic Turing/RAM Circuit Gadgets in Library Core**: Advised RAM traces, AKS/Batcher sorting-network checkers, and universal circuit diagonalization scaffolding from complexity-theory reductions are domain-specific proof gadgets rather than reusable algebraic primitives and are excluded from `src/algebrax/`.
3. **Dense Array Padding for Multipartite Direct Sums**: Materializing dense zero blocks of size $(d_1 + d_1') \times \dots \times (d_k + d_k')$ violates Shannon's sparsity mandate; tagged tuple keys `(0, idx)` and `(1, idx)` in `AlgebraicTrie` achieve exact $O(\operatorname{nnz}(A) + \operatorname{nnz}(B))$ complexity.

---

## Open Questions

None. Future work may explore slice-rank / quantum functionals ($F_\theta$) over complex tensors on top of `flattening_matrix` and `svd` if concrete scientific computing applications warrant it.

---

## Change Log

- **2026-12-03**: Initial specification and reference implementation finalized (`Status: Final`).
