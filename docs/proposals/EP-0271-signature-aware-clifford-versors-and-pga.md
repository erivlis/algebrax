---
title: "EP-0271: Signature-Aware Clifford Versors, Spin(p, q, r) Rotors & Projective Geometric Algebra"
description: "Extend algebrax.clifford with grade/involution operators, general bivector exponentials, Pin/Spin(p, q, r) twisted sandwich actions, Cartan–Dieudonné reflections, and degenerate-safe Projective Geometric Algebra (PGA) motors and meet/join duality."
icon: lucide/orbit
status: draft
---

# EP-0271: Signature-Aware Clifford Versors, Spin(p, q, r) Rotors & Projective Geometric Algebra

| Field             | Value                                                                                                   |
|:------------------|:--------------------------------------------------------------------------------------------------------|
| **EP**            | 0271                                                                                                    |
| **Title**         | Signature-Aware Clifford Versors, Spin(p, q, r) Rotors & Projective Geometric Algebra                   |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                                             |
| **Sponsor**       | Core Maintainers                                                                                        |
| **Delegate**      | ⚖️ Emmy Noether (Symmetry), ⚡ Claude Shannon (Sparsity), 🔬 Karl Popper (Falsifiability) & 🛡️ The Golem (Safety) |
| **Status**        | Draft                                                                                                   |
| **Type**          | Standards Track                                                                                         |
| **Created**       | 2026-12-09                                                                                              |
| **Updated**       | 2026-12-09                                                                                              |
| **Replaces**      | —                                                                                                       |
| **Superseded-By** | —                                                                                                       |

---

## Abstract

This proposal executes **Wave 1 of Phase 13 — The Geometric Algebra Continent** ([EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md)), promoting `src/algebrax/clifford.py` into a 100% backwards-compatible package `src/algebrax/clifford/` and extending `CliffordAlgebra(p, q, r)` into a fast, signature-aware **Cayley–Klein Geometric Algebra** engine over arbitrary metric and semi-metric spaces. Building on the unboxed sparse multivector carrier `dict[tuple[int, ...], float]` (`EP-0004`), it specifies: (1) an internal cached integer-bitmask blade kernel delivering an empirically verified **8.7× – 10.6×** speedup across PGA, CGA, and 6D Twistor products without boxing; (2) canonical multivector grade projections, involutions (reverse $\widetilde{M}$, grade involution $\widehat{M}$, Clifford conjugate $\overline{M}$), metric contractions ($A \rfloor B$, $A \lfloor B$), general exterior wedge ($A \wedge B$), and degenerate-safe Poincaré duality / regressive join ($A \vee B$); (3) named Cayley–Klein signature factories (Euclidean, Elliptic, Hyperbolic/STA, Euclidean PGA, Poincaré PGA, Galilean/Bargmann, Carrollian) paired with general bivector exponentials $\exp(B)$ and principal logarithms $\log(R)$; (4) Cartan–Dieudonné hyperplane reflections and the exact twisted adjoint $\mathrm{Pin}(p, q, r)$ sandwich action $\mathrm{Ad}'_V(X)$; and (5) an axiomatic verifier `verify_clifford_versor_laws` paired with `SciPy`/`NumPy` differential oracles.

---

## Motivation

`algebrax.clifford` currently implements `CliffordAlgebra(p, q, r)`, `geometric_product`, single-generator `exterior_wedge` / `interior_contraction` (`EP-0267`), a coordinate-axis `lorentz_boost`, and a recently hardened coordinate-plane `rotor_rotation` that dispatches on $B^2 = -e_a^2 e_b^2 \in \{-1, +1, 0\}$. While this covers single-plane Euclidean rotations, Minkowski boosts, and parabolic shears, five architectural gaps block real geometric algebra workflows in robotics, computer graphics, physics, and projective geometry:

1. **Missing Multivector Algebra Primitives (Grade, Involutions, Wedge, Contractions, Versor Inverse)**:
   Users cannot project a multivector onto grade $k$ ($\langle M \rangle_k$), compute its reverse $\widetilde{M}$, grade involution $\widehat{M}$, or Clifford conjugate $\overline{M}$, compute the general multivector outer product $A \wedge B$ or left contraction $A \rfloor B$, or invert a versor $V^{-1}$ without writing ad-hoc blade loops.
2. **Coordinate-Plane Limitation for Rotors & Motors**:
   `rotor_rotation(v, bivector=(a, b), angle_rad=phi, p, q, r)` only accepts a single axis-aligned coordinate blade $(a, b)$. Real applications require exponentiating *arbitrary* bivectors $B = \sum_{i < j} b_{ij} e_{ij}$:
   * **Projective Geometric Algebra (PGA $\mathcal{C}\ell(3, 0, 1)$)**: Rigid-body screw motions (motors) are exponentials of non-simple bivectors $B = -\frac{1}{2}(\theta \mathbf{L} + d e_4 \mathbf{n})$ combining rotation and translation in a single element of $\mathrm{Spin}(3, 0, 1) \cong \mathrm{SE}(3) \times_{\mathbb{Z}_2} \mathbb{Z}_2$, with geodesic ScLERP interpolation via $M(t) = M_0 \exp(t \log(\widetilde{M}_0 M_1))$.
   * **Spacetime Algebra (STA $\mathcal{C}\ell(1, 3, 0)$) & Poincaré PGA ($\mathcal{C}\ell(1, 3, 1)$)**: Composing two non-collinear Lorentz boosts produces a combined boost + spatial Wigner rotation (Thomas precession), whose generator is a non-simple bivector $B = B_{\text{boost}} + B_{\text{rot}}$ with $B^2 = \alpha + \beta I \notin \mathbb{R}$.
   * **Full Cayley–Klein Family**: Elliptic ($\mathcal{C}\ell(d+1, 0, 0)$), Hyperbolic ($\mathcal{C}\ell(d, 1, 0)$), Galilean/Bargmann ($\mathcal{C}\ell(d, 0, 2)$), and Carrollian ($\mathcal{C}\ell(1, 0, d)$) kinematics emerge naturally from the exact same $\exp(B)$ and sandwich operator.
3. **Degenerate-Metric Trap in Duality & Meet/Join**:
   In non-degenerate $\mathcal{C}\ell(p, q, 0)$, the pseudoscalar $I = e_{1 \dots n}$ is invertible and defines the metric dual $M^* = M I^{-1}$. In degenerate PGA ($r > 0$), $I^2 = 0$ so $I^{-1}$ does not exist. Providing an explicit non-metric **Poincaré dual** $J(M)$ and **regressive product (join)** $A \vee B = J^{-1}(J(A) \wedge J(B))$ makes points, lines, planes, and incidence geometry work identically across both degenerate and non-degenerate signatures.
4. **Missing Reflection / $\mathrm{Pin}(p, q, r)$ Unification**:
   By the **Cartan–Dieudonné Theorem**, every orthogonal transformation in $\mathrm{O}(p, q, r)$ factors into at most $n$ hyperplane reflections. Without `reflect` and a parity-aware twisted sandwich operator $\mathrm{Ad}'_V(X)$, odd versors (reflections, rotoreflections) cannot compose seamlessly with even versors (rotors, motors).
5. **Blade-Pair Multiplication Overhead at $2^4$–$2^6$ Blades**:
   Empirical benchmarking in `EXP-0019` demonstrated that inheriting `QuotientMonoidAlgebra.mul` (which runs per-pair tuple concatenation, $O(k^2)$ insertion sort, and 1-element list allocation) is **8.7× – 10.6× slower** than an internal cached integer-bitmask kernel over the exact same unboxed `dict[tuple[int, ...], float]` carrier.

---

## Rationale

This design follows the Grand Council pillars (`PRINCIPLES.md`) and the empirical findings of [EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md):

* **⚖️ Symmetry (Noether)**:
  * Unifies Euclidean rotations ($\mathrm{SO}(n)$), Elliptic/Hyperbolic geometries, Lorentz/Poincaré transformations ($\mathrm{SO}^+(1, n)$, $\mathrm{ISO}^+(1,3)$), Galilean/Carrollian contractions, and 3D rigid-body motions ($\mathrm{SE}(3)$ via PGA $\mathcal{C}\ell(3, 0, 1)$) under **one algebraic mechanism**: bivector exponentials $\exp(B)$ and twisted versor sandwiching $\mathrm{Ad}'_V(X)$.
  * Preserves the canonical `algebrax.clifford` namespace (matching `algebrax.lie` and `algebrax.galois` without colliding with `variety`, `topology`, or `metrics`) while promoting `clifford.py` to a structured package `src/algebrax/clifford/`.
  * Honors `EP-0004` (**Unboxed Storage Invariance**): multivectors remain plain `dict[tuple[int, ...], float]` mappings with zero wrapper-object overhead.
* **⚡ Efficiency (Shannon)**:
  * Internal arbitrary-precision integer bitmask blade reduction with `@lru_cache` pair lookup accelerates geometric product by **8.7× – 10.6×** (3D PGA `motor * motor`: `0.351 ms → 0.033 ms`; 3D CGA `versor * point`: `0.373 ms → 0.039 ms`; 6D Twistor: `1.052 ms → 0.121 ms`) while also turning `outer_product` (`m1 & m2 == 0`), `left_contraction` (`(m1 & m2) == m1`), and `poincare_dual` (`full_mask ^ m`) into $O(1)$ bit operations.
  * Closed-form bivector exponentials and logarithms for simple bivectors (any $n$) and general 4D bivectors (PGA $\mathcal{C}\ell(3, 0, 1)$ and STA $\mathcal{C}\ell(1, 3, 0)$) compute in constant blade operations without series truncation error or dense $2^n \times 2^n$ matrices.
  * For high-dimensional non-simple bivectors ($n > 4$), scaling-and-squaring in the sparse Clifford algebra preserves sparsity without dense matrix conversion.
* **🛡️ Safety (The Golem)**:
  * Strictly validates 1-based generator indices (`1 <= idx <= p + q + r`), finiteness of scalars, and non-null preconditions ($n^2 \ne 0$ for `reflect`, invertible Study/scalar norm for `versor_inverse`, pure-bivector input for `exp_bivector`).
  * Uses the exact twisted adjoint representation $\mathrm{Ad}'_V(X)$ so reflecting scalars, vectors, and higher $k$-blades always produces the mathematically valid outermorphism without silent sign corruption.
  * Explicitly handles degenerate pseudoscalars ($I^2 = 0$) via Poincaré duality rather than silently dividing by zero.
* **🔬 Falsifiability (Popper)**:
  * Introduces `verify_clifford_versor_laws` in `algebrax.verification` to falsify involution anti-automorphisms, grade preservation, quadratic-form invariance, Cartan–Dieudonné composition, $\mathrm{Spin} \to \mathrm{SO}$ double-cover ($-R \equiv R$), and $\exp(\log(R)) = R$.
  * Pairs every algebraic law with independent `SciPy`/`NumPy` differential oracles: `scipy.linalg.expm` on $\mathfrak{so}(p, q, r)$ generators, $4 \times 4$ $\mathrm{SE}(3)$ rigid-body matrices for PGA motors, $4 \times 4$ $\mathrm{SO}^+(1, 3)$ Lorentz matrices for STA Thomas precession, and explicit Householder reflection matrices.
* **💡 Clarity (Feynman)**:
  * Preserves the existing 1-based basis ordering of `CliffordAlgebra(p, q, r)` ($1 \dots p$ positive, $p+1 \dots p+q$ negative, $p+q+1 \dots p+q+r$ degenerate) and provides clear named Cayley–Klein constructors so users never miscount $(p, q, r)$ tuples.

---

## Specification

### 0. Package Promotion & Cached Bitmask Kernel (`src/algebrax/clifford/`)

Promote `src/algebrax/clifford.py` into a 100% backwards-compatible package (mirroring `algebrax/harmonic/` and `algebrax/lattice/`):

```text
src/algebrax/clifford/
├── __init__.py       # Re-exports all public symbols (100% backwards-compatible)
├── _core.py          # CliffordAlgebra, cached bitmask kernel, Cayley-Klein factories
├── _versors.py       # Grades, involutions, wedge/contractions/Poincare dual/join,
│                     # versor_inverse, exp_bivector, log_rotor, sandwich, reflect,
│                     # rotor_from_vectors, rotor_rotation, lorentz_boost
├── _exterior.py      # Characteristic-free exterior_wedge & interior_contraction (EP-0267)
└── _generalized.py   # GeneralizedCliffordAlgebra, QuantumCliffordAlgebra, gca/quantum products
```

#### Bitmask Blade Kernel Contract (`_core.py`)

* Public inputs and outputs remain plain `dict[tuple[int, ...], float]` with 1-based strictly increasing blade tuples (`1 <= idx <= p + q + r`).
* Internally, each blade `b` maps to an arbitrary-precision Python integer bitmask `mask = sum(1 << (i - 1) for i in b)` with signature masks:
  * `neg_mask = ((1 << q) - 1) << p`
  * `zero_mask = ((1 << r) - 1) << (p + q)`
* Basis-pair geometric multiplication uses a bounded `@lru_cache(maxsize=65536)` helper `_bitmask_blade_mul(m1, m2, neg_mask, zero_mask) -> tuple[int, int] | None` returning `None` if `(m1 & m2) & zero_mask` else `(m1 ^ m2, sign)` where `sign` combines swap parity and `(m1 & m2 & neg_mask).bit_count() & 1`.
* Input validation still rejects any out-of-range (`< 1` or `> p + q + r`), unsorted/duplicate, or non-integer generator index before bitmask conversion.

---

### 1. Named Cayley–Klein Signature Factories on `CliffordAlgebra`

Add classmethod constructors to `CliffordAlgebra` (preserving the canonical 1-based index layout: $e_1, \dots, e_p$ with $e_i^2 = +1$; $e_{p+1}, \dots, e_{p+q}$ with $e_i^2 = -1$; $e_{p+q+1}, \dots, e_{p+q+r}$ with $e_i^2 = 0$):

```python
class CliffordAlgebra(QuotientMonoidAlgebra[tuple[int, ...], float]):
    @classmethod
    def euclidean(cls, dim: int = 3) -> CliffordAlgebra:
        """Return Euclidean Geometric Algebra Cl(dim, 0, 0)."""

    @classmethod
    def elliptic(cls, dim: int = 3) -> CliffordAlgebra:
        """Return Elliptic / Spherical Projective GA Cl(dim + 1, 0, 0)."""

    @classmethod
    def hyperbolic(cls, dim: int = 3) -> CliffordAlgebra:
        """Return Hyperbolic (Lobachevsky) Projective GA Cl(dim, 1, 0)."""

    @classmethod
    def spacetime(
        cls,
        spatial_dim: int = 3,
        *,
        signature: Literal['mostly-minus', 'mostly-plus'] = 'mostly-minus',
    ) -> CliffordAlgebra:
        """Return Minkowski Spacetime Algebra Cl(1, spatial_dim, 0) or Cl(spatial_dim, 1, 0)."""

    @classmethod
    def pga(cls, dim: int = 3) -> CliffordAlgebra:
        """Return Euclidean Projective Geometric Algebra Cl(dim, 0, 1) with ideal generator e_{dim+1}^2 = 0."""

    @classmethod
    def poincare_pga(cls, spatial_dim: int = 3) -> CliffordAlgebra:
        """Return Poincaré Spacetime PGA Cl(1, spatial_dim, 1) (Lorentz + spacetime translations)."""

    @classmethod
    def galilean(cls, spatial_dim: int = 3, *, projective: bool = False) -> CliffordAlgebra:
        """Return Galilean GA Cl(spatial_dim, 0, 1) or Bargmann/projective Cl(spatial_dim, 0, 2)."""

    @classmethod
    def carrollian(cls, spatial_dim: int = 3) -> CliffordAlgebra:
        """Return Carrollian (c -> 0) Spacetime GA Cl(1, 0, spatial_dim)."""
```

> **Convention Note (PGA Ideal Generator)**: In `CliffordAlgebra.pga(3)` ($\mathcal{C}\ell(3, 0, 1)$), the three Euclidean generators are `e_1, e_2, e_3` ($e_i^2 = +1$) and the single degenerate ideal generator is `e_4` ($e_4^2 = 0$), consistent with AlgebraX's universal 1-based `(p, q, r)` ordering across all Clifford algebras.

Also add `basis_vector(idx: int) -> dict[tuple[int, ...], float]` and `pseudoscalar() -> dict[tuple[int, ...], float]` (`{tuple(range(1, dim + 1)): 1.0}`) helpers on `CliffordAlgebra`, plus `dim` property (`p + q + r`) and `signature` property (`(p, q, r)`).

---

### 2. Grade Operations & Involutions ($O(\mathrm{nnz})$)

Methods on `CliffordAlgebra` (with validation of generator index bounds via `_validate_mv_bounds` and zero-cleaning threshold `tol: float = 1e-14`):

| Method | Mathematical Definition | Sign on Grade-$k$ Blade | Algebraic Property |
|:---|:---|:---|:---|
| `grade(mv, k: int) -> MV` | $\langle M \rangle_k$ | $1$ if $\lvert b \rvert = k$ else $0$ | Linear projection, $\sum_k \langle M \rangle_k = M$ |
| `grades(mv) -> tuple[int, ...]` | Sorted non-empty grades present in `mv` | — | `()` for zero multivector |
| `scalar_part(mv) -> float` | $\langle M \rangle_0$ | — | Returns `float(mv.get((), 0.0))` |
| `reverse(mv) -> MV` | $\widetilde{M}$ | $(-1)^{k(k-1)/2}$ (`+, +, -, -, +, +, ...`) | Anti-automorphism: $\widetilde{AB} = \widetilde{B}\widetilde{A}$ |
| `grade_involution(mv) -> MV` | $\widehat{M}$ | $(-1)^k$ (`+, -, +, -, ...`) | Automorphism: $\widehat{AB} = \widehat{A}\widehat{B}$ |
| `clifford_conjugate(mv) -> MV` | $\overline{M} = \widetilde{\widehat{M}}$ | $(-1)^{k(k+1)/2}$ (`+, -, -, +, +, -, ...`) | Anti-automorphism: $\overline{AB} = \overline{B}\overline{A}$ |
| `norm_sq(mv) -> float` | $\langle M \widetilde{M} \rangle_0$ | — | Quadratic form $Q(v) = v^2$ on vectors; may be positive, negative, or zero in indefinite/degenerate signatures |

---

### 3. Grade-Filtered Products, Poincaré Duality & Regressive Join

Methods on `CliffordAlgebra`:

1. **`outer_product(a, b) -> MV`** ($A \wedge B$):
   $$\langle \langle A \rangle_r \langle B \rangle_s \rangle_{r + s}$$
   Metric-independent exterior product for arbitrary multivectors (pruning terms where blades share any generator index, computing insertion-sort permutation parity in $O(|b_1||b_2|)$ directly without invoking metric reduction). Also exposed at module level as `outer_product(a, b, p=3, q=0, r=0)`.
2. **`left_contraction(a, b) -> MV`** ($A \rfloor B$):
   $$\sum_{r \le s} \langle \langle A \rangle_r \langle B \rangle_s \rangle_{s - r}$$
   Dorst's canonical metric-aware left contraction (generalizing the vector inner product $u \cdot v = u \rfloor v$ and dual projection).
3. **`right_contraction(a, b) -> MV`** ($A \lfloor B$):
   $$\sum_{r \ge s} \langle \langle A \rangle_r \langle B \rangle_s \rangle_{r - s}$$
4. **`scalar_product(a, b) -> float`** ($A * B = \langle A B \rangle_0$):
   Computes only matching blade pairs $b_1 = b_2$ in $O(\min(\mathrm{nnz}(A), \mathrm{nnz}(B)))$ time without materializing non-scalar terms.
5. **`poincare_dual(mv) -> MV`** ($J(M)$) and **`poincare_undual(mv) -> MV`** ($J^{-1}(M)$):
   Non-metric Hodge/Poincaré isomorphism defined cleanly for **all** signatures including degenerate $r > 0$:
   For each basis blade $e_A$ with complement $A^c = \{1, \dots, n\} \setminus A$ in ascending order,
   $$J(e_A) = \operatorname{sgn}(A, A^c)\, e_{A^c}, \qquad \text{where } e_A \wedge J(e_A) = e_{1 \dots n},$$
   and $J^{-1}(e_B) = (-1)^{|B|(n - |B|)} J(e_B)$ so $J^{-1}(J(M)) = M$ identically for every $M \in \mathcal{C}\ell(p, q, r)$.
6. **`regressive_product(a, b) -> MV`** ($A \vee B$, the **join** in PGA):
   $$A \vee B = J^{-1}\!\bigl(J(A) \wedge J(B)\bigr)$$
   Associative, metric-independent dual of the wedge (meet) product. In PGA $\mathcal{C}\ell(3, 0, 1)$, two planes meet at a line ($P_1 \wedge P_2$), and two points join to form a line ($p_1 \vee p_2$).

---

### 4. Versor Inversion & Normalization (Including PGA Study Numbers)

```python
def versor_inverse(self, v: MV, *, tol: float = 1e-12) -> MV: ...
def normalize_versor(self, v: MV, *, tol: float = 1e-12) -> MV: ...
```

#### Behavioral Contract

Compute $N = V \widetilde{V}$:

1. **Scalar Norm Case** ($N = \lambda \in \mathbb{R}$, i.e. all non-scalar blades of $N$ satisfy $|N_b| \le \text{tol}$):
   * If $|\lambda| \le \text{tol}$: raise `ValueError` (null/degenerate element is not invertible).
   * `versor_inverse(v)` returns $\widetilde{V} / \lambda$ (exact, verified $V V^{-1} = 1$).
   * `normalize_versor(v)` returns $V / \sqrt{|\lambda|}$ so $V_{\text{unit}} \widetilde{V}_{\text{unit}} = \operatorname{sgn}(\lambda) \in \{+1, -1\}$.
2. **PGA Study-Number Case** ($\mathcal{C}\ell(3, 0, 1)$ or any even-dimensional algebra with $r \ge 1$ where $N = a + b I$ with $I = e_{1 \dots n}$, $I^2 = 0$, and all other grades vanish within `tol`):
   * If $|a| \le \text{tol}$: raise `ValueError` (ideal/null motor has zero Euclidean part and cannot be inverted).
   * Since $(a + b I)(a - b I) = a^2$, the exact inverse is:
     $$V^{-1} = \widetilde{V}\,\frac{a - b I}{a^2}.$$
   * For $a > \text{tol}$, the exact Study square root is $\sqrt{a + b I} = \sqrt{a}\!\left(1 + \frac{b}{2a} I\right)$, giving the unit motor:
     $$V_{\text{unit}} = V \cdot \frac{1}{\sqrt{a}}\!\left(1 - \frac{b}{2a} I\right), \qquad V_{\text{unit}} \widetilde{V}_{\text{unit}} = 1.$$
3. **Non-Versor Rejection**:
   * If $V \widetilde{V}$ contains non-vanishing intermediate blades (e.g., an arbitrary mixed-grade multivector that is not a versor), raise `ValueError` rather than returning a mathematically invalid pseudo-inverse.

---

### 5. Unified Cayley–Klein Bivector Exponential & Logarithm

```python
def exp_bivector(self, bivector: MV, *, tol: float = 1e-12) -> MV: ...
def log_rotor(self, rotor: MV, *, tol: float = 1e-12) -> MV: ...
```

#### Input Precondition for `exp_bivector`

* `bivector` must be a pure grade-2 multivector (or empty `{}` $\implies \{(): 1.0\}$). Non-bivector blades with $|c| > \text{tol}$ raise `ValueError`. All coefficients must be finite real numbers.

#### Exact Dispatch Hierarchy

1. **Simple Bivector ($B \wedge B = 0$, any dimension $n$)**:
   Then $B^2 = \lambda \in \mathbb{R}$ is purely scalar:
   * **Elliptic ($\lambda < -\text{tol}$)**: $\alpha = \sqrt{-\lambda}$,
     $$\exp(B) = \cos(\alpha) + \frac{\sin(\alpha)}{\alpha}\,B.$$
   * **Hyperbolic ($\lambda > +\text{tol}$)**: $\alpha = \sqrt{\lambda}$,
     $$\exp(B) = \cosh(\alpha) + \frac{\sinh(\alpha)}{\alpha}\,B.$$
   * **Parabolic / Null ($|\lambda| \le \text{tol}$)**: $B^2 = 0$,
     $$\exp(B) = 1 + B.$$
2. **General 4D PGA Motor Bivector ($\mathcal{C}\ell(3, 0, 1)$, $B \wedge B \ne 0$)**:
   Decompose $B = B_E + B_I$ where $B_E$ contains Euclidean blades $(1, 2), (1, 3), (2, 3)$ and $B_I$ contains ideal blades $(1, 4), (2, 4), (3, 4)$ ($B_I^2 = 0$).
   * Compute Euclidean squared norm $\theta^2 = -B_E^2 > 0$ (if $\theta \le \text{tol}$, $B$ is purely ideal/parabolic and reduces to Case 1: $\exp(B) = 1 + B$).
   * Compute invariant screw pitch via $B_E \wedge B_I = p\, e_{1234}$ (Chasles' theorem: every 3D rigid displacement is a screw along an axis line $\hat{\mathbf{L}}$):
     Split $B = \theta \hat{B}_1 + d \hat{B}_2$ into commuting simple blades ($\hat{B}_1^2 = -1$, $\hat{B}_2^2 = 0$, $\hat{B}_1 \hat{B}_2 = \hat{B}_2 \hat{B}_1$), yielding the exact closed-form motor:
     $$\exp(B) = \exp(\theta \hat{B}_1)\,\exp(d \hat{B}_2) = \bigl(\cos\theta + \sin\theta\,\hat{B}_1\bigr)\bigl(1 + d \hat{B}_2\bigr).$$
3. **General 4D Non-Degenerate Bivector (Spacetime Algebra $\mathcal{C}\ell(1, 3, 0)$, $\mathcal{C}\ell(3, 1, 0)$, $\mathcal{C}\ell(4, 0, 0)$, $\mathcal{C}\ell(2, 2, 0)$)**:
   In 4D non-degenerate space, $B^2 = \alpha + \beta I$ where $I = e_{1234}$ satisfies $I^2 = \sigma \in \{+1, -1\}$ (specifically $I^2 = -1$ in Minkowski $\mathcal{C}\ell(1, 3, 0)$ and $\mathcal{C}\ell(3, 1, 0)$; $I^2 = +1$ in $\mathcal{C}\ell(4, 0, 0)$ and $\mathcal{C}\ell(2, 2, 0)$).
   * Solve the invariant decomposition $B = B_+ + B_-$ into two commuting simple bivectors ($B_+ \wedge B_+ = 0$, $B_- \wedge B_- = 0$, $B_+ B_- = B_- B_+$) with scalar squares $\lambda_\pm = \frac{1}{2}(\alpha \pm \sqrt{\alpha^2 - \sigma \beta^2})$ (using the standard Dorst–De Keninck / Hestenes closed-form invariant split when $\alpha^2 - \sigma \beta^2 \ge 0$, covering all of Minkowski STA $\mathcal{C}\ell(1, 3, 0)$ where $\sigma = -1 \implies \alpha^2 + \beta^2 \ge 0$ unconditionally!).
   * Return $\exp(B) = \exp(B_+)\,\exp(B_-)$ via two calls to Case 1 (exact to machine precision, including null electromagnetic bivectors where $\alpha = \beta = 0 \implies \exp(B) = 1 + B$).
4. **General $n$-Dimensional Non-Simple Bivector Fallback ($n > 4$ or complex split eigenvalues)**:
   Scaling-and-squaring in `CliffordAlgebra`: choose $s = \max(0, \lceil \log_2(\|B\|_1 / 0.25) \rceil)$, evaluate truncated Horner Taylor polynomial $\sum_{k=0}^{16} (B / 2^s)^k / k!$ in `self.mul`, and square $s$ times.

#### Principal Logarithm `log_rotor(rotor)`

* Supports unit even rotors in simple planes (all signatures: `atan2` for elliptic, `atanh` for hyperbolic, linear bivector extraction for parabolic) and 4D PGA unit motors (closed-form Chasles screw logarithm enabling geodesic ScLERP: `m_t = cl.mul(m0, cl.exp_bivector(cl.smul(t, cl.log_rotor(cl.mul(cl.reverse(m0), m1)))))`).
* Validates even-grade unit-rotor precondition ($R \widetilde{R} \approx 1$) and raises `ValueError` for non-rotors or branch-cut antipodal singularities when unambiguous extraction is impossible (handling $R \approx -1$ explicitly via documented convention or `ValueError` — see Open Questions).

---

### 6. Twisted Adjoint Sandwich Product & Cartan–Dieudonné Reflections

```python
def sandwich(self, versor: MV, target: MV, *, twisted: bool = True, tol: float = 1e-12) -> MV: ...
def reflect(self, target: MV, normal: MV, *, tol: float = 1e-12) -> MV: ...
def rotor_from_vectors(self, u: MV, v: MV, *, tol: float = 1e-12) -> MV: ...
```

1. **Twisted Adjoint $\mathrm{Pin}(p, q, r)$ Action (`sandwich`)**:
   * Inspect parity of `versor`:
     * Purely even grades ($\text{all } k \equiv 0 \pmod 2$): $\mathrm{Ad}'_V(X) = V X V^{-1}$.
     * Purely odd grades ($\text{all } k \equiv 1 \pmod 2$): $\mathrm{Ad}'_V(X) = V \widehat{X} V^{-1}$ (when `twisted=True`, the default), which is an exact algebra automorphism on every grade:
       * Scalars ($k=0$): $V s V^{-1} = s$
       * Vectors ($k=1$): $-V v V^{-1}$ (exact Householder reflection!)
       * Bivectors ($k=2$): $+V B V^{-1}$ (exact outermorphism of vector reflections!)
     * Mixed even + odd grades: raise `ValueError` (a valid versor in $\mathrm{Pin}(p, q, r)$ is homogeneous in $\mathbb{Z}_2$ parity).
   * Setting `twisted=False` computes the raw untwisted sandwich $V X V^{-1}$ (useful when working directly with PGA anti-wedge / plane-reflection conventions).
   * Computes $V^{-1}$ via `versor_inverse(versor, tol=tol)` (avoiding redundant inversion when $V \widetilde{V} = 1$).
2. **Hyperplane Reflection (`reflect`)**:
   * Validates that `normal` is a pure grade-1 vector with $|n^2| > \text{tol}$.
   * Delegates to `self.sandwich(normal, target, twisted=True, tol=tol)`, guaranteeing $\mathrm{reflect}(\mathrm{reflect}(X, n), n) = X$ and exact preservation of $Q(v) = v^2$ across all $(p, q, r)$ signatures (including reflecting across spacelike or timelike hyperplanes in Minkowski $\mathcal{C}\ell(1, 3, 0)$ and reflecting points/lines/planes in PGA $\mathcal{C}\ell(3, 0, 1)$).
   * Also exposed at module level: `reflect(v, normal, p=3, q=0, r=0)`.
3. **Minimal Rotor Between Equal-Norm Vectors (`rotor_from_vectors`)**:
   * Given non-null grade-1 vectors $u, v$ with equal nonzero quadratic norm $u^2 = v^2 \ne 0$:
     computes $R = \mathrm{normalize\_versor}(1 + v u^{-1})$ so $R u \widetilde{R} = v$ in the $u \wedge v$ plane (works in Euclidean, anti-Euclidean, and same-causal-sheet Lorentzian spaces; raises a clear `ValueError` if $u^2 \ne v^2$, $u^2 = 0$, or $u + v = 0$ where the reflection plane is non-unique).
4. **Module-Level Exports (`algebrax.clifford.__all__`)**:
   Keep `CliffordAlgebra` methods as the primary object-oriented interface and expose concise module-level counterparts only for core standalone operations (`outer_product`, `reflect`, `sandwich`, `exp_bivector`) alongside existing `geometric_product`, `rotor_rotation`, `lorentz_boost`, `exterior_wedge`, `interior_contraction`.

---

### 7. Axiomatic Verification (`algebrax.verification`) & Differential Oracles

1. **New Axiomatic Verifier (`src/algebrax/verification/_clifford.py`, exported from `algebrax.verification`)**:
   ```python
   def verify_clifford_versor_laws(
       cl: CliffordAlgebra,
       versors: Sequence[SparseVector[tuple[int, ...], float]],
       vectors: Sequence[SparseVector[tuple[int, ...], float]],
       *,
       bivectors: Sequence[SparseVector[tuple[int, ...], float]] = (),
       tol: float = 1e-9,
   ) -> dict[str, bool]:
   ```
   Returns a named dict of falsifiable law checks:
   * `reverse_involution` ($\widetilde{\widetilde{M}} = M$) and `reverse_anti_automorphism` ($\widetilde{AB} = \widetilde{B}\widetilde{A}$)
   * `grade_involution_automorphism` ($\widehat{AB} = \widehat{A}\widehat{B}$) and `clifford_conjugate_consistency` ($\overline{M} = \widetilde{\widehat{M}}$)
   * `versor_inverse_identity` ($V V^{-1} = V^{-1} V = 1$)
   * `grade_preservation` ($\mathrm{Ad}'_V(v)$ remains pure grade 1)
   * `quadratic_form_invariance` ($Q(\mathrm{Ad}'_V(v)) = Q(v)$)
   * `versor_homomorphism` ($\mathrm{Ad}'_{V_2}(\mathrm{Ad}'_{V_1}(v)) = \mathrm{Ad}'_{V_2 V_1}(v)$)
   * `spin_double_cover` ($\mathrm{Ad}'_{-V}(v) = \mathrm{Ad}'_V(v)$)
   * `bivector_exp_unit_rotor` ($\exp(B)\widetilde{\exp(B)} = 1$ for supplied bivectors)
   * `poincare_duality_involution` ($J^{-1}(J(M)) = M$) and `regressive_associativity` ($(A \vee B) \vee C = A \vee (B \vee C)$)

2. **Differential Oracles (`tests/verifications/differential/test_lie_galois_and_clifford.py` & `docs/verification.md`)**:
   * **General $\mathrm{Spin}(p, q, r)$ Exponential vs. `scipy.linalg.expm`**: Construct the matrix representation of $\mathrm{ad}_B(v) = [B, v]$ on $\mathbb{R}^{p+q+r}$ and verify $\exp(-B/2) v \exp(+B/2) = \operatorname{expm}(\mathrm{ad}_{-B/2}) v$ across non-simple 4D STA bivectors, 4D PGA motors, split-signature $\mathcal{C}\ell(2, 2, 0)$, and 5D/6D fallback bivectors.
   * **PGA $\mathcal{C}\ell(3, 0, 1)$ Motors vs. Homogeneous $4 \times 4$ $\mathrm{SE}(3)$ Matrices**: Verify 3D point/line/plane rigid-body transformations, motor composition, and ScLERP interpolation endpoints/midpoints against `scipy.spatial.transform.Rotation` + translation vectors.
   * **STA $\mathcal{C}\ell(1, 3, 0)$ Thomas Precession vs. $4 \times 4$ Minkowski Lorentz Matrices**: Compose two non-collinear Lorentz boosts $R = R_2 R_1$ and verify $R v \widetilde{R} = (\Lambda_2 \Lambda_1) v$ and Wigner rotation extraction to $10^{-11}$.
   * **Cartan–Dieudonné Reflections vs. Householder Matrices**: Verify `cl.reflect(v, n)` against $(I - 2 \frac{n n^T \eta}{n^T \eta n}) v$ across Euclidean, Minkowski, and degenerate signatures, plus verifying that any 3D rotation factors into two reflections.

---

## Backwards Compatibility

100% backwards-compatible:

* All existing `CliffordAlgebra` methods (`mul`, `add`, `sub`, `neg`, `smul`, `exterior_wedge`, `interior_contraction`), `GeneralizedCliffordAlgebra`, `QuantumCliffordAlgebra`, `geometric_product`, `rotor_rotation`, and `lorentz_boost` preserve their exact signatures, return types, and semantics.
* `lorentz_boost` retains its 0-based `{0: t, 1: x, ...}` convention untouched; documentation will cross-reference `CliffordAlgebra.spacetime()` and `exp_bivector` for general covariant STA / multi-boost workflows.
* Purely additive exports in `algebrax.clifford` and `algebrax.verification`. Zero changes to `[project].dependencies`.

---

## How to Teach This / Documentation Plan

1. **User Guide (`docs/guide/algebra/clifford_geometric_algebra.md`)**:
   * Add sections on **Grade Operations & Involutions**, **Cayley–Klein Bivector Exponentials** (elliptic / hyperbolic / parabolic unified table), **Projective Geometric Algebra (PGA $\mathcal{C}\ell(3, 0, 1)$) Motors & Meet/Join Incidence**, and **Cartan–Dieudonné Reflections**.
   * Include executable, copy-pasteable 30-second snippets for 3D PGA rigid-body motion and Minkowski Thomas precession.
2. **Applied Recipe (`recipes/pga_motors_and_spacetime_rotors.py` & `.ipynb`, registered in `docs/recipes.md`)**:
   * End-to-end showcase solving: (a) 3D robotic arm rigid-body screw motion + ScLERP trajectory interpolation in PGA $\mathcal{C}\ell(3, 0, 1)$ with zero matrices; (b) relativistic Wigner rotation (Thomas precession) from two perpendicular boosts in $\mathcal{C}\ell(1, 3, 0)$; (c) Galilean boost limit in $\mathcal{C}\ell(3, 0, 1)$ as the $c \to \infty$ contraction of Lorentz rotors.
3. **Verification Traceability (`docs/verification.md`)**:
   * Register `verify_clifford_versor_laws` and the new SciPy/NumPy differential oracles (PGA $\mathrm{SE}(3)$, STA Lorentz composition, Householder reflections) in the Verification Matrix.
4. **Benchmarks (`benchmarks/`)**:
   * Add micro-benchmarks for `exp_bivector`, PGA motor `sandwich`, and `outer_product` / `regressive_product` to establish baseline throughput and validate sparse overhead.

---

## Reference Implementation

The foundational single-plane Cayley–Klein dispatch and the cached bitmask blade kernel prototype are already implemented and verified in the repository:

* [`src/algebrax/clifford.py`](https://github.com/erivlis/algebrax/blob/main/src/algebrax/clifford.py) — `_basis_square` and signature-aware `rotor_rotation` handling $B^2 \in \{-1, +1, 0\}$.
* [`tests/verifications/differential/test_lie_galois_and_clifford.py`](https://github.com/erivlis/algebrax/blob/main/tests/verifications/differential/test_lie_galois_and_clifford.py) — `test_differential_clifford_signature_rotors_vs_scipy_expm` verifying `rotor_rotation` against `scipy.linalg.expm(phi * K)` with $K^T \eta + \eta K = 0$ across 10 $(p, q, r)$ signature cases.
* [`references/explorations/EXP-0019-geometric-algebra-continent/prototypes/ga_architecture_probe.py`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/prototypes/ga_architecture_probe.py) — `CachedBitmaskCliffordKernel` demonstrating **8.7× – 10.6×** speedup over `QuotientMonoidAlgebra.mul` with bit-for-bit parity (`1e-12`) across 3D PGA, 3D CGA, and 6D Twistor workloads.

Illustrative core implementation pattern for twisted `sandwich`:

```python
def _sandwich_versor(cl: CliffordAlgebra, versor: MV, target: MV, *, twisted: bool = True, tol: float = 1e-12) -> MV:
    grades_v = cl.grades(versor)
    if not grades_v:
        raise ValueError('Cannot form sandwich product with zero versor.')
    parities = {g % 2 for g in grades_v}
    if len(parities) > 1:
        raise ValueError(f'Versor must have homogeneous grade parity (even or odd), got grades {grades_v}.')
    v_inv = cl.versor_inverse(versor, tol=tol)
    inner_target = cl.grade_involution(target) if (twisted and 1 in parities) else target
    return cl.mul(cl.mul(versor, inner_target), v_inv)
```

Once this EP transitions to `Accepted`, the full Wave 1 implementation will reside in the promoted `src/algebrax/clifford/` package (`_core.py`, `_versors.py`, `_exterior.py`, `_generalized.py`, `__init__.py`) and `src/algebrax/verification/_clifford.py`, establishing the foundation for **Wave 2** ([EP-0272](EP-0272-conformal-geometric-algebra-and-witt-mother-algebras.md)) and **Wave 3** ([EP-0273](EP-0273-clifford-spinors-bott-periodicity-and-exact-predicates.md)).

---

## Rejected Ideas

1. **Introducing a Boxed `Multivector` Wrapper Class with Operator Overloading (`*`, `^`, `~`, `&`)**:
   Rejected. Violates `EP-0004` (Unboxed Storage & Sparse Carrier Invariance). Boxing multivectors into wrapper objects breaks seamless interoperability with `SparseVector` utilities, `algebrax.matrix`, and `QuotientMonoidAlgebra` semirings, while adding allocation overhead per inner-loop operation.
2. **Extending `lorentz_boost` In-Place with Arbitrary Metric Signatures**:
   Rejected. `lorentz_boost` uses a 0-based flat vector convention `{0: t, 1: x, ...}` with physical velocity parameter $\beta = v/c \in (-1, 1)$ that has no meaningful definition for Euclidean rotations (where $|\beta|$ is unbounded via $\tan\theta$) or degenerate/parabolic metrics. Keeping `lorentz_boost` focused on Minkowski velocity boosts while unifying arbitrary $(p, q, r)$ transformations in `CliffordAlgebra` (`exp_bivector`, `sandwich`, `rotor_rotation`) avoids breaking contracts or inventing awkward parameters.
3. **Using Metric Hodge Dual $M I^{-1}$ for PGA Regressive Products**:
   Rejected. In degenerate Clifford algebras ($r > 0$, including PGA $\mathcal{C}\ell(3, 0, 1)$), the pseudoscalar satisfies $I^2 = 0$ and has no inverse. Poincaré duality $J(e_A) = \operatorname{sgn}(A, A^c) e_{A^c}$ works uniformly for all $(p, q, r)$ without singularity.
4. **Adding a Separate `algebrax.pga` Top-Level Module or Renaming to `algebrax.geometry`**:
   Rejected ([EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md)). PGA is literally $\mathcal{C}\ell(3, 0, 1)$ (or $\mathcal{C}\ell(d, 0, 1)$), and renaming `algebrax.clifford` to `algebrax.geometry` would collide with algebraic/tropical geometry (`variety`), discrete differential geometry (`topology`), and metric geometry (`metrics`) while misplacing qudit/quantum Clifford algebras.
5. **Re-indexing Degenerate Generators to `0` (`e_0^2 = 0`) Inside `CliffordAlgebra.pga()`**:
   Rejected. Mixing 0-based `(0,)` for PGA with 1-based `(1,).. (n,)` for all other `CliffordAlgebra(p, q, r)` instances violates **Symmetry (Noether)** and **Safety (The Golem)**, since `_clifford_blade_mul` enforces `1 <= idx <= p + q + r` everywhere. Keeping `e_{dim+1}` as the degenerate generator preserves one invariant across the entire module.

---

## Open Questions

- [x] **Package Promotion Threshold** *(Resolved by `EXP-0019`)*: Promote `src/algebrax/clifford.py` immediately in Wave 1 into a 100% backwards-compatible `src/algebrax/clifford/` package (`_core.py`, `_versors.py`, `_exterior.py`, `_generalized.py`, `__init__.py`), establishing clean module boundaries for Wave 2 (`_cga.py`, [EP-0272](EP-0272-conformal-geometric-algebra-and-witt-mother-algebras.md)) and Wave 3 (`_spinors.py`, [EP-0273](EP-0273-clifford-spinors-bott-periodicity-and-exact-predicates.md)).
- [x] **Exact Field / `Fraction` Carrier Polymorphism** *(Resolved by `EXP-0019`)*: Scoped cleanly into Wave 3 ([EP-0273](EP-0273-clifford-spinors-bott-periodicity-and-exact-predicates.md)) so Wave 1 ships the fast native `float` bitmask kernel and Cayley–Klein versor engine without scope creep, while Wave 3 layers optional `ring: Ring[V] | None = None` exact arithmetic over the same bitmask sign logic.
- [ ] **PGA Point/Plane/Line Encoding Helpers**: Should `EP-0271` include lightweight, unboxed PGA geometry constructors (e.g., `pga_point(x, y, z)`, `pga_plane(a, b, c, d)`, `pga_translator(dx, dy, dz)`, `pga_rotor(axis, angle)`) returning plain blade dicts, or keep the initial release purely signature-generic (`exp_bivector`, `sandwich`, `outer_product`, `regressive_product`) and let recipes demonstrate the embeddings?
- [ ] **Antipodal Rotor Branch Cut in `log_rotor(R)`**: When $R = -1$ ($\theta = 2\pi$ in an elliptic plane), the principal logarithm is non-unique (any unit bivector $\pi \hat{B}$ satisfies $\exp(\pi \hat{B}) = -1$). Should `log_rotor({(): -1.0})` raise `ValueError` (strict explicitness) or return `{}` after canonicalizing the double-cover sign $R \sim -R$ (ensuring `R[()] >= 0` for shortest-arc ScLERP)?

---

## Change Log

* **2026-12-09 (Rev 2 — `EXP-0019` Wave 1 Alignment):**
    * Incorporated the architectural verdicts of [EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md): immediate promotion to `src/algebrax/clifford/`, internal cached bitmask blade kernel (8.7×–10.6× benchmarked speedup), and full Cayley–Klein factories (`.elliptic`, `.hyperbolic`, `.poincare_pga`, `.galilean`, `.carrollian`).
    * Closed package-promotion and `Ring[V]` open questions and cross-linked Phase 13 Wave 2 ([EP-0272](EP-0272-conformal-geometric-algebra-and-witt-mother-algebras.md)) and Wave 3 ([EP-0273](EP-0273-clifford-spinors-bott-periodicity-and-exact-predicates.md)).
* **2026-12-09 (Rev 1):**
    * Initial Draft authored following signature-aware `rotor_rotation` hardening ($B^2 \in \{-1, +1, 0\}$) and `scipy.linalg.expm` differential verification.
