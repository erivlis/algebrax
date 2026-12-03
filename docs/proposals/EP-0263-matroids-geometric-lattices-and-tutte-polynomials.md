---
title: "EP-0263: Matroids, Geometric Lattices, Characteristic & Tutte Polynomials"
description: "Introduce zero-dependency bitmask FiniteMatroid, graphic and exact finite-field linear matroids, the Whitney-Rota geometric flat lattice cryptomorphism, Rota Mobius characteristic polynomials, and Tutte polynomials."
icon: lucide/shapes
status: final
---

# EP-0263: Matroids, Geometric Lattices, Characteristic & Tutte Polynomials

| Field             | Value                                                                                          |
|:------------------|:-----------------------------------------------------------------------------------------------|
| **EP**            | 0263                                                                                           |
| **Title**         | Matroids, Geometric Lattices, Characteristic & Tutte Polynomials                               |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                                    |
| **Sponsor**       | Core Maintainers                                                                               |
| **Delegate**      | ⚡ Shannon (Bitmask Flats & D/C), ⚖️ Noether (Whitney–Rota Cryptomorphism) & 🧭 Explorer       |
| **Status**        | Final                                                                                          |
| **Type**          | Standards Track                                                                                |
| **Created**       | 2026-11-28                                                                                     |
| **Updated**       | 2026-12-03                                                                                     |
| **Replaces**      | —                                                                                              |
| **Superseded-By** | —                                                                                              |

---

## Abstract

This proposal implements **Phase 12, Wave 4** on top of [`EP-0260`](EP-0260-lattice-protocol-soundness-finite-posets-and-lattices.md) and [`EP-0251`](EP-0251-sparse-linear-algebra-kernel-decompositions-and-hot-paths.md), bringing combinatorial geometry and matroid theory into `algebrax.lattice._matroid`. It delivers a zero-dependency bitmask-backed `FiniteMatroid`, canonical constructors (`uniform_matroid`, `graphic_matroid`, exact `linear_matroid` over `ModularField`/`GaloisField`/`StandardField(Fraction)` via `algebrax.matrix.eliminate.rank`, `fano_matroid`, and `non_fano_matroid`), the bidirectional **Whitney–Rota cryptomorphism** between simple matroids and geometric lattices, exact **characteristic polynomials** $\chi_M(t)$ computed directly from `EP-0260`'s Rota Möbius matrix, and bivariate **Tutte polynomials** $T_M(x, y)$ stored in unboxed sparse `dict` carriers.

---

## Motivation

Matroids unify linear independence (vector spaces over fields), graphic acyclicity (spanning forests), algebraic transcendence, and tropical geometry (`EP-0222`):

1. **Missing Combinatorial Bridge Between Linear Algebra, Graphs & Lattices:** AlgebraX already computes exact ranks over $\mathbb{Q}$ and $\mathbb{F}_p$ (`EP-0251`), simplicial/graph complexes (`EP-0165`), and finite lattices (`EP-0260`), yet lacks the unifying abstraction (`FiniteMatroid`) whose flats form a **geometric lattice** (atomistic + upper semimodular).
2. **Characteristic & Tutte Polynomials Without External CAS Dependencies:** Chromatic polynomials of graphs, flow polynomials, spanning-tree counts (Cayley's formula), reliability polynomials, and Jones-polynomial specializations on alternating links (`EP-0215`) are all exact evaluations of a single universal matroid invariant—the **Tutte polynomial** $T_M(x, y)$—whose specialization $\chi_M(t) = (-1)^{r(M)} T_M(1 - t, 0)$ equals the Rota Möbius characteristic polynomial of its flat lattice.
3. **Tropical Bergman Fan Foundation:** Future tropical linear spaces and Dressians (`EP-0222`) are parameterized directly by the lattice of flats of a matroid.

---

## Rationale

Validated in [**EXP-0013**](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0013-lattice-and-order-continent/README.md) (Region IV prototype on graphic matroid $M(K_4)$: `15` flats, `is_geometric() == True`, exact Rota Möbius characteristic polynomial $\chi_{K_4}(t) = t^3 - 6t^2 + 11t - 6 = (t - 1)(t - 2)(t - 3)$, and Tutte specialization $T_{K_4}(1, 1) = 16 = 4^{4-2}$ spanning trees):

- **⚖️ Emmy Noether (Whitney–Rota Cryptomorphism & Matroid Duality):**
  Establishes two exact dualities as executable laws:
  1. *Cryptomorphism:* Simple matroids $M \longleftrightarrow$ geometric lattices $\mathcal{L}(M)$ via `matroid.flat_lattice()` and `matroid_from_geometric_lattice(L)`.
  2. *Matroid Duality:* $r_{M^*}(S) = |S| + r_M(E \setminus S) - r_M(E)$, satisfying the exact Tutte symmetry $T_{M^*}(x, y) = T_M(y, x)$.
- **⚡ Claude Shannon (Zero-Duplicate Linear Rank & Memoized Deletion–Contraction):**
  `linear_matroid` delegates directly to `EP-0251`'s `Field[V]`-polymorphic `algebrax.matrix.eliminate.rank`, adding zero duplicate Gaussian elimination code. Subsets are packed as Python `int` bitmasks; Tutte deletion–contraction memoizes isomorphic minor bitmask pairs `(available_mask, contracted_mask)` and stores polynomials in unboxed `dict[int, int]` and `dict[tuple[int, int], int]` carriers (`EP-0004`).
- **🔬 Karl Popper (Cross-Theorem Oracle Verification):**
  Computing $\chi_M(t)$ independently via (a) the Rota Möbius matrix on $\mathcal{L}(M)$ (`EP-0260`) and (b) the Tutte specialization $(-1)^{r(M)} T_M(1 - t, 0)$ provides an internal, zero-external-dependency cross-verification oracle.

---

## Specification

### 1. `FiniteMatroid[E]` (`src/algebrax/lattice/_matroid.py`)

```python
class FiniteMatroid(Generic[E]):
    r"""Finite matroid $M = (E, r)$ backed by bitmask rank caching and exact cryptomorphisms."""

    def __init__(
        self,
        ground: Sequence[E],
        rank_fn: Callable[[frozenset[E]], int],
        *,
        validate: bool = True,
    ) -> None: ...

    @classmethod
    def from_bases(
        cls,
        ground: Sequence[E],
        bases: Iterable[Iterable[E]],
        *,
        validate: bool = True,
    ) -> FiniteMatroid[E]: ...

    @classmethod
    def from_circuits(
        cls,
        ground: Sequence[E],
        circuits: Iterable[Iterable[E]],
        *,
        validate: bool = True,
    ) -> FiniteMatroid[E]: ...

    @property
    def ground(self) -> tuple[E, ...]: ...
    def rank(self, subset: Iterable[E] | None = None) -> int: ...
    def is_independent(self, subset: Iterable[E]) -> bool: ...
    def is_loop(self, element: E) -> bool: ...
    def is_coloop(self, element: E) -> bool: ...
    def is_simple(self) -> bool: ...
    def closure(self, subset: Iterable[E]) -> frozenset[E]: ...
    def is_flat(self, subset: Iterable[E]) -> bool: ...
    def bases(self, *, max_bases: int = 10_000) -> tuple[frozenset[E], ...]: ...
    def circuits(self, *, max_circuits: int = 10_000) -> tuple[frozenset[E], ...]: ...
    def flats(self, *, max_flats: int = 10_000) -> tuple[frozenset[E], ...]: ...
    def hyperplanes(self, *, max_flats: int = 10_000) -> tuple[frozenset[E], ...]: ...
    def flat_lattice(self, *, max_flats: int = 10_000) -> FiniteLattice[frozenset[E]]: ...
    def dual(self) -> FiniteMatroid[E]: ...
    def delete(self, element: E) -> FiniteMatroid[E]: ...
    def contract(self, element: E) -> FiniteMatroid[E]: ...
    def characteristic_polynomial(self, *, max_flats: int = 10_000) -> dict[int, int]: ...
    def tutte_polynomial(self, *, allow_large: bool = False, max_ground_size: int = 18) -> dict[tuple[int, int], int]: ...
    # Overloaded: (int, int) -> int; any Fraction argument -> Fraction
    def evaluate_tutte(
        self,
        x: int | Fraction,
        y: int | Fraction,
        *,
        allow_large: bool = False,
        max_ground_size: int = 18,
    ) -> int | Fraction: ...
```

### 2. Canonical Constructors & Cryptomorphism Inverse (`src/algebrax/lattice/_matroid.py`)

```python
def uniform_matroid(r: int, n: int) -> FiniteMatroid[int]:
    r"""Uniform matroid $U_{r, n}$ of rank $r$ on $n$ elements."""
    ...


def graphic_matroid(
    edges: Sequence[tuple[Hashable, Hashable]] | Mapping[Hashable, Mapping[Hashable, Any]],
) -> FiniteMatroid[int]:
    r"""Cycle matroid $M(G)$ of an undirected multigraph or sparse adjacency mapping (edges indexed $0 \dots |E|-1$)."""
    ...


def linear_matroid(
    columns: Sequence[SparseVector[R, V]],
    field: Field[V],
) -> FiniteMatroid[int]:
    r"""Vector matroid represented by sparse columns over an exact `Field[V]` (`ModularField`, `GaloisField`, `StandardField(Fraction)`).

    Rejects inexact `float` and `complex` fields with `TypeError` because tolerance-pivoted rank can violate matroid submodularity.
    """
    ...


def fano_matroid() -> FiniteMatroid[int]:
    r"""The rank-3 Fano matroid $F_7$ (representable strictly over characteristic 2)."""
    ...


def non_fano_matroid() -> FiniteMatroid[int]:
    r"""The rank-3 non-Fano matroid $F_7^-$ (representable strictly over characteristic $\neq 2$)."""
    ...


def matroid_from_geometric_lattice(lattice: FiniteLattice[T]) -> FiniteMatroid[T]:
    r"""Recover the unique simple matroid on the atoms of a finite geometric lattice (Whitney–Rota inverse)."""
    ...
```

### 3. Verification Oracles (`src/algebrax/verification/`)

- `verify_matroid_rank_axioms(matroid, *, max_ground_size=12)`: checks $r(\emptyset) = 0$, $0 \le r(A) \le |A|$, monotonicity $A \subseteq B \implies r(A) \le r(B)$, and exact local submodularity $r(A \cup \{x, y\}) + r(A) \le r(A \cup \{x\}) + r(A \cup \{y\})$ in $O(n^2 2^n)$ time, cleanly falsifying negative-rank `validate=False` impostors without crashing.
- `verify_matroid_cryptomorphism(matroid, *, max_flats=10_000)`: verifies `matroid.flat_lattice().is_geometric() == True` and exact Whitney–Rota round-trip recovery via `matroid_from_geometric_lattice`.
- `verify_tutte_identities(matroid, *, allow_large=False, max_ground_size=18, max_flats=10_000)`: checks:
  1. Exact Rota–Tutte identity $\chi_M(t) = (-1)^{r(M)} T_M(1 - t, 0)$.
  2. Duality identity $T_{M^*}(x, y) = T_M(y, x)$.
  3. Basis count $T_M(1, 1) = |\mathcal{B}(M)|$.
  4. Total subset count $T_M(2, 2) = 2^{|E|}$.

---

## Backwards Compatibility

Strictly additive inside `src/algebrax/lattice/` and `src/algebrax/verification/`. Zero breaking changes.

---

## How to Teach This / Documentation Plan

1. Added Section 7 (**"Matroids, Geometric Lattices & Tutte Polynomials"**) to [`docs/guide/algebra/lattices_and_order.md`](../guide/algebra/lattices_and_order.md) showcasing $M(K_4)$'s chromatic polynomial via Rota Möbius inversion, Cayley's spanning-tree count $T_{K_4}(1, 1) = 16$, and the Fano ($F_7$) vs. Non-Fano ($F_7^-$) characteristic-2 representability split over `ModularField(2)` vs. `ModularField(3)`.
2. Added Tier-4 recipe [`recipes/matroids_geometric_lattices_and_tutte.py`](https://github.com/erivlis/algebrax/blob/main/recipes/matroids_geometric_lattices_and_tutte.py) (and synced `.ipynb`) connecting `graphic_matroid`, `flat_lattice()`, `tutte_polynomial()`, exact rational network reliability, and the $F_7$ vs. $F_7^-$ representability split.

---

## Reference Implementation

- **Core Module:** `src/algebrax/lattice/_matroid.py` (exported in `src/algebrax/lattice/__init__.py`)
- **Verification Oracles:** `src/algebrax/verification/_lattice.py` (exported in `src/algebrax/verification/__init__.py`)
- **Test Suite:** `tests/algebrax/test_matroid.py`
- **Tier-4 Recipe:** `recipes/matroids_geometric_lattices_and_tutte.py`
- **Research Compendium:** [`references/explorations/EXP-0013-lattice-and-order-continent/README.md`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0013-lattice-and-order-continent/README.md) (Section 2.2, Region IV)

---

## Rejected Ideas

1. **Re-Implementing Matrix Rank Inside `_matroid.py`:**
   *Rejected*: Duplicates `EP-0251`'s `algebrax.matrix.eliminate.rank` and risks diverging on finite-field or exact `Fraction` pivoting.
2. **Dense `2^|E|` Precomputation of All Subsets on `__init__`:**
   *Rejected*: Prevents creating matroids with $|E| > 16$ even when users only query `rank()`, `is_independent()`, or `closure()`. Rank caching is lazy per bitmask, while exhaustive methods (`flats()`, `bases()`, `circuits()`, `tutte_polynomial()`) guard reasonable size bounds cleanly.
3. **Boxing Polynomial Outputs in Custom `TuttePolynomial` Wrapper Classes:**
   *Rejected*: Violates `EP-0004`'s unboxed storage invariant. Returning `dict[int, int]` (univariate) and `dict[tuple[int, int], int]` (bivariate) keeps outputs directly interoperable with `PolynomialAlgebra` and `MultivariatePolynomialAlgebra` (`EP-0220`).
4. **Accepting Inexact Floating-Point Fields (`StandardField(float)` / `StandardField(complex)`) in `linear_matroid`:**
   *Rejected (Grand Council Review)*: Tolerance-pivoted elimination breaks transitivity of linear dependence near the pivot threshold (empirically verified to violate matroid submodularity on three near-collinear columns over `StandardField(float)`). `linear_matroid` strictly requires an exact `Field[V]`.
5. **Matroid Simplification (`simplify()`), Direct Sum (`direct_sum()`), and Connectivity (`components()`, `is_connected()`) in EP-0263:**
   *Deferred (Grand Council Review)*: Deliberately deferred to keep the Wave 4 API surface lean. Simplification $\mathrm{si}(M)$ is already available directly via `matroid_from_geometric_lattice(m.flat_lattice())`, and memoized deletion–contraction with $O(1)$ loop/coloop base-case short-circuits already evaluates disconnected matroids such as $5 K_3$ (15 edges) in under 7 ms. Direct-sum and connected-component APIs will be revisited only when an active downstream consumer (such as Tropical Bergman fans / Dressians in `EP-0222` or matroid intersection) requires them.

---

## Open Questions

- [x] *Resolved*: `graphic_matroid` accepts both a `Sequence[tuple[Hashable, Hashable]]` edge list (supporting multigraph parallel edges and self-loops) and a sparse adjacency `Mapping[Hashable, Mapping[Hashable, Any]]` (`SparseMatrix`) directly, extracting canonical undirected edges (validating row mappings, rejecting `NaN` weights, ignoring zero weights, and preserving self-loops) for seamless `algebrax.analysis` interoperability.
- [x] *Resolved*: `tutte_polynomial()` and `evaluate_tutte()` enforce a default ground-set guardrail of `max_ground_size=18`, bypassed cleanly with `allow_large=True` (or a custom `max_ground_size`).
- [x] *Resolved*: `simplify()`, `direct_sum()`, `components()`, and `is_connected()` are explicitly deferred (see *Rejected Ideas* #5).

---

## Change Log

* **2026-12-03 (Grand Council Hardening Pass):**
    * Rejected inexact `float`/`complex` fields in `linear_matroid` (`TypeError`) to preserve exact matroid submodularity.
    * Fixed `flat_lattice()` / `hyperplanes()` `max_flats` guardrail ordering with warm caches and shared `_flat_masks_cache` across `flats()`, `hyperplanes()`, and `flat_lattice()`.
    * Hardened `graphic_matroid()` adjacency extraction against non-`Mapping` rows (`TypeError`) and `NaN` weights (`ValueError`).
    * Hardened `verify_matroid_rank_axioms()` to falsify negative-rank `validate=False` impostors without crashing, validate `max_ground_size`, and use the unified $O(n^2 2^n)$ exact local submodularity check.
    * Added $O(1)$ all-loop / all-coloop terminal short-circuits to `tutte_polynomial()`, `validate: bool = True` symmetry to `from_bases()` / `from_circuits()`, and `@overload` return-type narrowing to `evaluate_tutte()`.
    * Documented deliberate deferral of `simplify()`, `direct_sum()`, `components()`, and `is_connected()`.
* **2026-12-03:**
    * Promoted to `Final`: implemented `FiniteMatroid`, canonical constructors (`uniform_matroid`, `graphic_matroid`, `linear_matroid`, `fano_matroid`, `non_fano_matroid`, `matroid_from_geometric_lattice`), verification oracles (`verify_matroid_rank_axioms`, `verify_matroid_cryptomorphism`, `verify_tutte_identities`), unit test suite (`tests/algebrax/test_matroid.py`), guide section (`docs/guide/algebra/lattices_and_order.md`), and Tier-4 recipe (`recipes/matroids_geometric_lattices_and_tutte.py`).
* **2026-11-28:**
    * Initial Draft authored from `EXP-0013` as Phase 12 Wave 4.
