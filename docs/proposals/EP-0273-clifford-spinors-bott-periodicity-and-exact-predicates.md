---
title: "EP-0273: Clifford Spinor Representations, Bott Periodicity & Exact-Field Geometric Predicates"
description: "Extend algebrax.clifford with Bott periodicity classification, faithful sparse Pauli/Dirac/Weyl/Majorana matrix representations, algebraic minimal left-ideal spinors, and Ring[V] exact-field Clifford arithmetic for drift-free Fraction and finite-field geometric predicates."
icon: lucide/atom
status: draft
---

# EP-0273: Clifford Spinor Representations, Bott Periodicity & Exact-Field Geometric Predicates

| Field             | Value                                                                                                                           |
|:------------------|:--------------------------------------------------------------------------------------------------------------------------------|
| **EP**            | 0273                                                                                                                            |
| **Title**         | Clifford Spinor Representations, Bott Periodicity & Exact-Field Geometric Predicates                                            |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                                                                     |
| **Sponsor**       | Core Maintainers                                                                                                                |
| **Delegate**      | ⚖️ Emmy Noether (Symmetry), ⚡ Claude Shannon (Sparsity), 🔬 Karl Popper (Falsifiability), 🛡️ The Golem (Safety) & 📐 Russell |
| **Status**        | Draft                                                                                                                           |
| **Type**          | Standards Track                                                                                                                 |
| **Created**       | 2026-12-09                                                                                                                      |
| **Updated**       | 2026-12-09                                                                                                                      |
| **Replaces**      | —                                                                                                                               |
| **Superseded-By** | —                                                                                                                               |

---

## Abstract

This proposal executes **Wave 3 of Phase 13 — The Geometric Algebra Continent** ([EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md)), completing the `src/algebrax/clifford/` continent with two deep algebraic capabilities built directly atop Wave 1 ([EP-0271](EP-0271-signature-aware-clifford-versors-and-pga.md)) and Wave 2 ([EP-0272](EP-0272-conformal-geometric-algebra-and-witt-mother-algebras.md)): (1) **Exact-Field / `Ring[V]` Carrier Polymorphism** on `CliffordAlgebra`, allowing an optional `ring: Ring[V] | None = None` parameter that preserves the 10× native `float` bitmask kernel by default while unlocking exact `Fraction` rational reflections, PGA incidence, drift-free CGA orientation/insphere predicates, and finite-field Clifford algebras $\mathcal{C}\ell(p, q, r; \mathbb{F}_p)$ over the same bitmask sign logic; and (2) **Spinor Representations & Bott Periodicity** (`src/algebrax/clifford/_spinors.py`), delivering the 8-fold Bott periodicity classifier $\mathcal{C}\ell(p, q) \cong M_d(\mathbb{K})$, faithful sparse matrix representations (Pauli $\mathcal{C}\ell(3, 0)$, Dirac/Weyl/Majorana $\gamma^\mu$ matrices for $\mathcal{C}\ell(1, 3)$ and $\mathcal{C}\ell(3, 1)$, and general Brauer–Weyl Kronecker generators for arbitrary $(p, q)$) returning plain `SparseMatrix` dictionaries without import cycles, plus algebraic minimal left-ideal spinors via maximal commuting primitive idempotents $f = \prod_{j=1}^k \frac{1}{2}(1 + B_j)$ and chiral projectors $P_\pm = \frac{1}{2}(1 \pm \gamma_5)$.

---

## Motivation

Waves 1 and 2 ([EP-0271](EP-0271-signature-aware-clifford-versors-and-pga.md), [EP-0272](EP-0272-conformal-geometric-algebra-and-witt-mother-algebras.md)) make `algebrax.clifford` a complete Cayley–Klein, PGA, CGA, and Mother-Algebra geometric engine over floating-point scalars. Two fundamental mathematical gaps remain to turn `algebrax.clifford/` into a first-class bridge between computational geometry, quantum physics, and exact algebra:

1. **Floating-Point Catastrophic Cancellation in Geometric Predicates**:
   Computational geometry predicates — orientation tests, PGA line/plane coplanarity ($A \wedge B = 0$), and CGA insphere tests ($P(\mathbf{x}) \cdot S(\mathbf{c}, r) \lesseqqgtr 0$) — fail silently near boundaries in IEEE-754 `float64`. As demonstrated empirically in [EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md), testing the point $(3, 4, 10^{-9})$ strictly outside a sphere of radius $5$ centered at the origin underflows in `float64` ($3^2 + 4^2 + 10^{-18} = 25.0 \implies P \cdot S = 0.0$, misclassifying the point as *on* the sphere), whereas `StandardField(Fraction)` evaluates the exact residual $P \cdot S = -\frac{1}{2\,000\,000\,000\,000\,000\,000} < 0$. Because `CliffordAlgebra` already subclasses `QuotientMonoidAlgebra`, supporting an optional `ring: Ring[V] | None = None` matches `exterior_wedge` / `interior_contraction` (`EP-0267`) and unlocks both exact rational geometry and finite-field Clifford algebras over `ModularField(p)`.
2. **Missing Bott Periodicity Classification & Faithful Spinor Matrix Representations**:
   In mathematical physics and representation theory, Clifford algebras $\mathcal{C}\ell(p, q)$ are classified by **8-fold Bott periodicity** ($\mathcal{C}\ell(p+8, q) \cong \mathcal{C}\ell(p, q) \otimes M_{16}(\mathbb{R})$) and act on spinors either via **faithful matrix representations** (Pauli matrices $\sigma_1, \sigma_2, \sigma_3$ in $\mathcal{C}\ell(3, 0)$, Dirac/Weyl/Majorana $\gamma^\mu$ matrices in $\mathcal{C}\ell(1, 3)$ and $\mathcal{C}\ell(3, 1)$, Brauer–Weyl Kronecker products in arbitrary $\mathcal{C}\ell(p, q)$) or **intrinsically** as elements of a **minimal left ideal** $\mathcal{S} = \mathcal{C}\ell(p, q) f$ generated by a primitive idempotent $f^2 = f$. Today, users must hand-code Pauli/Dirac matrices and verify $\{\gamma^\mu, \gamma^\nu\} = 2\eta^{\mu\nu} I$ ad hoc.
3. **Preserving the Acyclic Continent Import DAG**:
   `algebrax.lie.classical` and `algebrax.semiring` already import `algebrax.clifford`. Spinor matrix representations must produce plain `SparseMatrix[int, complex | float]` dictionaries (`algebrax.matrix` primitives only), keeping `algebrax.clifford` strictly **below** `algebrax.lie` and `algebrax.rep` in the import graph with zero circular dependencies.

---

## Rationale

This design upholds the Grand Council pillars (`PRINCIPLES.md`) and the verified import-DAG and prototype results of [EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md):

* **⚖️ Symmetry (Noether)**:
  * **Dual Views of Spinors**: Supports both the *extrinsic* matrix homomorphism $\rho: \mathcal{C}\ell(p, q) \hookrightarrow M_N(\mathbb{K})$ (Pauli, Dirac, Weyl, Majorana, Brauer–Weyl) and the *intrinsic* algebraic minimal left ideal $\mathcal{S} = \mathcal{C}\ell(p, q) f$ — and verifies that left multiplication in $\mathcal{C}\ell(p, q) f$ agrees with matrix-vector action $\rho(M) \psi$.
  * **Ring Polymorphism Without Regressions**: `CliffordAlgebra(p, q, r, ring=None)` retains the zero-overhead native `float` bitmask path by default, while `CliffordAlgebra(p, q, r, ring=StandardField(Fraction))` or `ModularField(p)` reuses the *exact same* bitmask sign kernel `(m1 ^ m2, sign)` and simply routes scalar addition/multiplication/zero-checks through `Ring[V]`.
  * **Exact Equivalence to `EP-0272` Fock Vacuum**: For the Mother Algebra $\mathcal{C}\ell(n, n, 0) \cong M_{2^n}(\mathbb{R})$, `primitive_idempotent(cl)` produces $f_0 = \prod_{j=1}^n \frac{1}{2}(1 + e_j e_{n+j}) = \prod_{j=1}^n \psi_j \psi_j^\dagger$, unifying spinor ideals with fermionic Fock space.
* **⚡ Efficiency (Shannon)**:
  * All Pauli, Dirac, Weyl, Majorana, and Brauer–Weyl generator matrices are **monomial matrices** (exactly 1 non-zero entry per row and column — $N$ non-zeros instead of $N^2$!). Storing them as unboxed sparse `SparseMatrix` (`dict[int, dict[int, complex | float]]`) exploits extreme sparsity even for high dimensions like 6D Twistor $\mathcal{C}\ell(2, 4)$ ($8 \times 8$ matrices with only 8 non-zeros per generator) or 10D $\mathcal{C}\ell(1, 9)$ ($32 \times 32$ matrices with only 32 non-zeros per generator).
  * `ring=None` keeps the 8.7×–10.6× cached bitmask float kernel completely untouched on the hot path.
* **🛡️ Safety (The Golem)**:
  * Transcendental real-only methods (`exp_bivector`, `log_rotor`, `rotor_from_vectors`) explicitly raise `TypeError` when called on an exact/non-float `Ring[V]` algebra (e.g., `Fraction` or `ModularField`) rather than silently coercing `Fraction` to `float` and destroying exactness!
  * Explicitly distinguishes **West-coast** $\mathcal{C}\ell(1, 3) \cong M_2(\mathbb{H})$ (complexified $M_4(\mathbb{C})$ Dirac/Weyl, purely imaginary Majorana $\gamma^\mu$) from **East-coast** $\mathcal{C}\ell(3, 1) \cong M_4(\mathbb{R})$ (purely real Majorana $\gamma^\mu$), preventing the #1 sign-convention bug in relativistic physics code.
  * Guardrails prevent accidental exponential blowup in `clifford_matrix_rep(p, q)` (raising `ValueError` if $p + q > 16$ unless explicitly overridden via `max_dim`, since $2^8 = 256$ matrix dimension already yields $65{,}536$-element dense algebras if expanded).
* **🔬 Falsifiability (Popper)**:
  * `verify_clifford_spinor_representation` falsifies the defining anticommutation relation $\Gamma_i \Gamma_j + \Gamma_j \Gamma_i = 2 \eta_{ij} I$, full algebra homomorphism $\rho(AB) = \rho(A)\rho(B)$, faithfulness (injectivity on basis blades), idempotency $f^2 = f$, and left-ideal closure $M (\mathcal{C}\ell f) \subseteq \mathcal{C}\ell f$.
  * `verify_exact_geometric_predicates` tests exact `Fraction` reflections, PGA orientation/incidence, and CGA insphere classification on near-singular adversarial inputs where `float64` underflows.
  * Paired with independent `NumPy` and `SymPy` differential oracles.
* **📐 Foundation (Russell)**:
  * `classify_clifford_algebra(p, q)` implements the complete Cartan–Bott 8-fold periodicity theorem over $\mathbb{R}$, $\mathbb{C}$, and $\mathbb{H}$ for *all* non-negative integers $(p, q)$ without table-lookup caps.

---

## Specification

### 1. Exact-Field / `Ring[V]` Polymorphism on `CliffordAlgebra` (`_core.py`)

Extend `CliffordAlgebra` to accept an optional `ring: Ring[V] | None = None`:

```python
class CliffordAlgebra(QuotientMonoidAlgebra[tuple[int, ...], V]):
    def __init__(
        self,
        p: int,
        q: int = 0,
        r: int = 0,
        *,
        ring: Ring[V] | None = None,
    ) -> None: ...
```

#### Semantics & Guarantees

* **Default Float Fast Path (`ring is None`)**: Uses `StandardField(float)` semantics backed by Wave 1's cached bitmask float kernel (zero performance regression, 100% backwards-compatible).
* **Exact Ring Path (`ring is not None`)**:
  * Supports any `Ring[V]` / `Field[V]` (notably `StandardField(Fraction)`, `StandardField(complex)`, `ModularField(prime)` with $\operatorname{char} \ne 2$ for reflections/inverses, or any commutative ring for `mul`, `outer_product`, `left_contraction`, `right_contraction`, `reverse`, `grade_involution`, `clifford_conjugate`, `poincare_dual`, `regressive_product`).
  * Reuses `_bitmask_blade_mul(m1, m2, neg_mask, zero_mask)` for exact integer signs `±1`, applying `ring.mul(v1, v2)`, `ring.neg(...)`, `ring.add(...)`, and `ring.is_zero(...)` with zero floating-point conversion.
  * `versor_inverse`, `sandwich`, and `reflect` work cleanly over any `Field[V]` (e.g., `StandardField(Fraction)`, `ModularField(prime)` for odd primes) using `ring.inv(...)` without `float` rounding.
  * **Guardrail**: Transcendental functions (`exp_bivector`, `log_rotor`, `rotor_from_vectors`, `rotor_rotation`) require real `float` mode (`ring is None` or `float` scalar domain) and raise `TypeError` on exact rational or finite-field rings.
* **Exact CGA Predicate Support**: Update `_cga.py` primitives (`cga_origin`, `cga_infinity`, `cga_point`, `cga_sphere`, `cga_plane`) to accept an optional `ring: Field[V] | None = None` (default `None` for fast `float`), enabling exact `Fraction` CGA incidence & insphere predicates:
  * `cga_insphere_sign(cl, point, sphere) -> int` returning `-1` (outside), `0` (on), or `+1` (inside) from the exact scalar product $P \cdot S$.
  * `pga_orientation_sign(cl, p1, p2, p3, p4) -> int` returning exact orientation `{-1, 0, +1}` from the pseudoscalar coefficient of $P_1 \vee P_2 \vee P_3 \vee P_4$ (or dual wedge).

---

### 2. Bott Periodicity Classifier (`src/algebrax/clifford/_spinors.py`)

Implement the exact Cartan–Bott 8-fold periodicity classification for every non-degenerate real Clifford algebra $\mathcal{C}\ell(p, q)$ ($n = p + q$, $s = (p - q) \bmod 8$):

| $(p - q) \bmod 8$ | Isomorphism $\mathcal{C}\ell(p, q) \cong$ | `base_field` | `matrix_dim` | `is_double` | Notable Examples |
|:---:|:---|:---:|:---:|:---:|:---|
| `0` | $M_{2^{n/2}}(\mathbb{R})$ | `'R'` | $2^{n/2}$ | `False` | $\mathcal{C}\ell(0,0) \cong \mathbb{R}$, $\mathcal{C}\ell(1,1) \cong M_2(\mathbb{R})$, $\mathcal{C}\ell(n,n) \cong M_{2^n}(\mathbb{R})$ |
| `1` | $M_{2^{(n-1)/2}}(\mathbb{R}) \oplus M_{2^{(n-1)/2}}(\mathbb{R})$ | `'R'` | $2^{(n-1)/2}$ | `True` | $\mathcal{C}\ell(1,0) \cong \mathbb{R} \oplus \mathbb{R}$, $\mathcal{C}\ell(2,1) \cong M_2(\mathbb{R}) \oplus M_2(\mathbb{R})$ |
| `2` | $M_{2^{n/2}}(\mathbb{R})$ | `'R'` | $2^{n/2}$ | `False` | $\mathcal{C}\ell(2,0) \cong M_2(\mathbb{R})$, East-coast STA $\mathcal{C}\ell(3,1) \cong M_4(\mathbb{R})$ |
| `3` | $M_{2^{(n-1)/2}}(\mathbb{C})$ | `'C'` | $2^{(n-1)/2}$ | `False` | Pauli $\mathcal{C}\ell(3,0) \cong M_2(\mathbb{C})$, 3D CGA $\mathcal{C}\ell(4,1) \cong M_4(\mathbb{C})$ |
| `4` | $M_{2^{(n-2)/2}}(\mathbb{H})$ | `'H'` | $2^{(n-2)/2}$ | `False` | $\mathcal{C}\ell(4,0) \cong M_2(\mathbb{H})$, $\mathcal{C}\ell(0,4) \cong M_2(\mathbb{H})$ |
| `5` | $M_{2^{(n-3)/2}}(\mathbb{H}) \oplus M_{2^{(n-3)/2}}(\mathbb{H})$ | `'H'` | $2^{(n-3)/2}$ | `True` | $\mathcal{C}\ell(0,3) \cong \mathbb{H} \oplus \mathbb{H}$ |
| `6` | $M_{2^{(n-2)/2}}(\mathbb{H})$ | `'H'` | $2^{(n-2)/2}$ | `False` | Quaternions $\mathcal{C}\ell(0,2) \cong \mathbb{H}$, West-coast STA $\mathcal{C}\ell(1,3) \cong M_2(\mathbb{H})$, Twistor $\mathcal{C}\ell(2,4) \cong M_4(\mathbb{H})$ |
| `7` | $M_{2^{(n-1)/2}}(\mathbb{C})$ | `'C'` | $2^{(n-1)/2}$ | `False` | $\mathcal{C}\ell(0,1) \cong \mathbb{C}$ |

```python
@dataclass(frozen=True)
class CliffordClassification:
    """Bott periodicity structure of a non-degenerate real Clifford algebra Cl(p, q)."""
    p: int
    q: int
    matrix_dim: int
    base_field: Literal['R', 'C', 'H']
    is_double: bool
    real_spinor_dim: int
    idempotent_rank: int
    algebra_str: str

def classify_clifford_algebra(p: int, q: int = 0) -> CliffordClassification:
    """Classify Cl(p, q) via 8-fold Bott periodicity."""
```

Where:
* `real_spinor_dim`: real dimension of an irreducible real pinor/spinor module ($d \cdot \dim_{\mathbb{R}} \mathbb{K}$, with $\dim_{\mathbb{R}} \mathbb{K} \in \{1, 2, 4\}$).
* `idempotent_rank`: number $k$ of mutually commuting unit-square involutions in a primitive idempotent $f = \prod_{j=1}^k \frac{1}{2}(1 + B_j)$, given by $k = \log_2(\text{matrix\_dim}) + (1 \text{ if is\_double else } 0)$ (so $\dim_{\mathbb{R}} \mathcal{C}\ell(p, q) f = 2^{p+q-k}$ equals `real_spinor_dim`).
* `algebra_str`: human-readable canonical name, e.g. `'M_2(C)'`, `'M_4(R)'`, `'M_2(H)'`, `'H + H'`.

---

### 3. Faithful Sparse Matrix Representations (`_spinors.py`)

All matrix representation builders return **unboxed `SparseMatrix[int, complex]`** (or `SparseMatrix[int, float]` for strictly real representations such as East-coast Majorana $\mathcal{C}\ell(3, 1)$), i.e., plain `dict[int, dict[int, complex | float]]` using 0-based matrix row/column indices compatible with `algebrax.matrix`.

```python
SparseMat = dict[int, dict[int, complex]]

def pauli_matrices() -> tuple[SparseMat, SparseMat, SparseMat]:
    """Return sparse 2x2 Pauli matrices (sigma_1, sigma_2, sigma_3) for Cl(3, 0)."""

def dirac_gamma_matrices(
    representation: Literal['dirac', 'weyl', 'majorana'] = 'dirac',
    *,
    signature: Literal['+---', '-+++'] = '+---',
) -> tuple[SparseMat, SparseMat, SparseMat, SparseMat]:
    """Return sparse 4x4 gamma matrices (gamma_0, gamma_1, gamma_2, gamma_3).

    * signature='+---' (West-coast Cl(1, 3)): gamma_0^2 = +I, gamma_k^2 = -I.
      - 'dirac'    : standard Dirac-Pauli block representation
      - 'weyl'     : chiral representation (gamma_5 diagonal = diag(-I_2, +I_2))
      - 'majorana' : purely imaginary gamma^mu (so -i * gamma^mu are real)
    * signature='-+++' (East-coast Cl(3, 1)): gamma_0^2 = -I, gamma_k^2 = +I.
      - 'majorana' : strictly real 4x4 matrices in M_4(R)
      - 'dirac' / 'weyl' : scaled by i from '+---' to satisfy {gamma_mu, gamma_nu} = 2 * eta_{mu,nu} * I
    """

def dirac_gamma5(
    representation: Literal['dirac', 'weyl', 'majorana'] = 'dirac',
    *,
    signature: Literal['+---', '-+++'] = '+---',
) -> SparseMat:
    """Return the chirality matrix gamma_5 = i * gamma_0 * gamma_1 * gamma_2 * gamma_3 (gamma_5^2 = +I)."""

def chiral_projectors(
    representation: Literal['dirac', 'weyl', 'majorana'] = 'dirac',
    *,
    signature: Literal['+---', '-+++'] = '+---',
) -> tuple[SparseMat, SparseMat]:
    """Return left/right chiral projectors P_L = 0.5*(I - gamma_5), P_R = 0.5*(I + gamma_5)."""

def clifford_matrix_rep(
    p: int,
    q: int = 0,
    *,
    faithful: bool = True,
    max_generators: int = 12,
) -> list[SparseMat]:
    """Construct sparse Brauer–Weyl Kronecker generator matrices [Gamma_1, ..., Gamma_{p+q}] for Cl(p, q).

    * Satisfies Gamma_i @ Gamma_j + Gamma_j @ Gamma_i = 2 * eta_{ij} * I.
    * Uses m-fold Kronecker products of Pauli matrices with N = 2^floor((p+q)/2) for simple real
      algebras (s in {0, 2, 3, 4, 6, 7}) and faithful block-diagonal N = 2^(floor((p+q)/2) + 1)
      when faithful=True on split algebras (s in {1, 5}, where the pseudoscalar is central with I^2 = +1).
    * Raises ValueError if p + q > max_generators (guarding against exponential matrix dimension).
    """

def multivector_to_matrix(
    cl: CliffordAlgebra,
    mv: Mapping[tuple[int, ...], float | complex],
    *,
    generators: Sequence[SparseMat] | None = None,
    tol: float = 1e-12,
) -> SparseMat:
    """Evaluate the faithful algebra homomorphism rho: Cl(p, q) -> M_N(C) on any sparse multivector.

    Requires non-degenerate signature r == 0 (raises ValueError if r > 0).
    """
```

---

### 4. Algebraic Minimal Left-Ideal Spinors (`_spinors.py`)

Alongside matrix spinors, `_spinors.py` exposes intrinsic algebraic spinors living directly inside `CliffordAlgebra(p, q, 0)` as elements of a minimal left ideal $\mathcal{S} = \mathcal{C}\ell(p, q) f$:

```python
def primitive_idempotent(cl: CliffordAlgebra) -> MV:
    """Construct a primitive idempotent f = prod_{j=1}^k 0.5 * (1 + B_j) in non-degenerate Cl(p, q, 0).

    Properties guaranteed:
      * f * f == f (idempotent)
      * k == classify_clifford_algebra(p, q).idempotent_rank (maximal commuting unit-square blades)
      * Minimal left ideal Cl(p, q) * f has real dimension equal to real_spinor_dim
      * For Cl(n, n, 0), coincides with the fermionic Fock vacuum projector f_0 (EP-0272).
    """

def spinor_project(cl: CliffordAlgebra, mv: MV, idempotent: MV | None = None) -> MV:
    """Project a multivector onto the minimal left spinor ideal Cl(p, q) * f via right multiplication mv * f."""
```

---

### 5. Verification Laws & Independent Differential Oracles

Add two verifiers to `src/algebrax/verification/_clifford.py` (re-exported via `algebrax.verification`):

```python
def verify_clifford_spinor_representation(
    cl: CliffordAlgebra,
    generators: Sequence[SparseMat],
    *,
    tol: float = 1e-9,
) -> dict[str, bool]:
    """Verify spinor matrix representation and algebraic ideal invariants for non-degenerate Cl(p, q, 0).

    Checks:
      1. anticommutation_law      : {Gamma_i, Gamma_j} == 2 * eta_{ij} * I for all i, j
      2. homomorphism_law         : rho(A * B) == rho(A) @ rho(B) on sampled sparse multivectors
      3. faithfulness_linear_indep: distinct basis blades map to linearly independent matrices
      4. primitive_idempotent_law : f * f == f and f != 0
      5. left_ideal_closure       : M * (X * f) stays invariant under right multiplication by f
    """

def verify_exact_geometric_predicates(
    *,
    dim: int = 3,
) -> dict[str, bool]:
    """Verify drift-free exact Fraction predicates in CliffordAlgebra(..., ring=StandardField(Fraction)).

    Checks:
      1. exact_reflection_involution : reflect(n, reflect(n, v)) == v with exact Fraction equality
      2. exact_cga_insphere_boundary : distinguishes (3, 4, 1e-9) outside r=5 sphere (residual -1/(2e18) < 0)
      3. exact_pga_coplanarity       : exact 0 vs non-zero orientation determinant on near-collinear points
      4. finite_field_clifford_assoc : associativity and signature squares in Cl(p, q, 0) over ModularField(7)
    """
```

Differential test suite (`tests/verifications/differential/test_lie_galois_and_clifford.py`):

* **Bott Periodicity & Dimension Cross-Check**: Verify `classify_clifford_algebra(p, q)` real dimensions match $2^{p+q}$ for all $0 \le p, q \le 12$, plus 8-fold periodicity $\mathcal{C}\ell(p+8, q)$ and $\mathcal{C}\ell(p, q+8)$ scaling by $16 \times$ matrix dimension.
* **Pauli / Dirac / Weyl / Majorana Differential Oracle (`NumPy` & `SymPy`)**: Verify all three representations (`dirac`, `weyl`, `majorana`) in both `+---` and `-+++` signatures against independent `NumPy` dense matrix products (`gamma_mu @ gamma_nu + gamma_nu @ gamma_mu == 2 * eta * I`, `gamma_5^2 == I`, `{gamma_5, gamma_mu} == 0`, `P_L + P_R == I`, `P_L @ P_R == 0`, Hermiticity $\gamma_0 \gamma_\mu^\dagger \gamma_0 = \gamma_\mu$, and exact real entries for East-coast Majorana).
* **Exact `Fraction` vs. `SymPy.Rational` Oracle**: Verify exact `StandardField(Fraction)` Clifford products, reflections, and CGA insphere signs against `SymPy.Rational` arithmetic on adversarial $10^{-12}$ perturbations.

---

## Backwards Compatibility

* **100% Backwards Compatible**:
  * `ring: Ring[V] | None = None` defaults to `None`, preserving identical types, behavior, and 10× bitmask performance for all existing `CliffordAlgebra(p, q, r)` callers.
  * `src/algebrax/clifford/_spinors.py` and the two verification functions are purely additive exports.
  * Zero changes to `[project].dependencies` (`NumPy` and `SymPy` remain strictly in `[dependency-groups].test`).
  * Import DAG remains strictly acyclic: `algebrax.clifford._spinors` uses only `algebrax.matrix` primitives (`dot`, `scale`, `add`, `eye`, `kronecker_product`), never importing `algebrax.lie` or `algebrax.rep`.

---

## How to Teach This / Documentation Plan

1. **User Guide (`docs/guide/algebra/clifford_geometric_algebra.md`)**:
   * Add sections on **Bott Periodicity & Spinor Matrix Representations** (Pauli, Dirac/Weyl/Majorana $\gamma^\mu$, chiral projectors, algebraic minimal left ideals) and **Exact-Field Geometric Algebra (`Fraction` & $\mathbb{F}_p$)** showing the $(3, 4, 10^{-9})$ insphere underflow pitfall resolved with `StandardField(Fraction)`.
2. **Applied Recipe (`recipes/clifford_spinors_and_exact_predicates.py` & `.ipynb`, registered in `docs/recipes.md`)**:
   * End-to-end showcase demonstrating: (a) Bott periodicity table generation across signatures; (b) constructing Dirac, Weyl, and strictly-real East-coast Majorana $\gamma^\mu$ matrices and verifying chiral projection of a 4-spinor; (c) solving near-degenerate 3D Delaunay insphere & PGA coplanarity predicates exactly in `Fraction` where `float64` fails; (d) finite-field Clifford algebra $\mathcal{C}\ell(2, 1)$ over `ModularField(7)`.
3. **Verification Traceability (`docs/verification.md`)**:
   * Register `verify_clifford_spinor_representation`, `verify_exact_geometric_predicates`, and the `NumPy`/`SymPy` Dirac/Majorana and exact-rational differential oracles in the Verification Matrix.

---

## Reference Implementation

Empirical justification and prototype validation are already recorded in the repository:

* [`references/explorations/EXP-0019-geometric-algebra-continent/README.md`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md) — Fork 4 exact-`Fraction` insphere demonstration and verified acyclic cross-continent import DAG audit.
* [`references/explorations/EXP-0019-geometric-algebra-continent/prototypes/ga_architecture_probe.py`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/prototypes/ga_architecture_probe.py) — Demonstrates `float64` underflow (`0.0`) vs. exact `Fraction` residual (`-1/2000000000000000000`) on the $(3, 4, 10^{-9})$ insphere predicate.

Depends on **Wave 1** ([EP-0271](EP-0271-signature-aware-clifford-versors-and-pga.md)) and **Wave 2** ([EP-0272](EP-0272-conformal-geometric-algebra-and-witt-mother-algebras.md)).

---

## Rejected Ideas

1. **Returning Dense 2D Lists or Requiring `NumPy` for Pauli/Dirac Matrices**:
   Rejected. Violates AlgebraX's zero-heavy-dependency invariant and `EP-0004`. Pauli/Dirac/Brauer–Weyl generators are monomial matrices with $O(N)$ non-zeros; returning unboxed `SparseMatrix` dictionaries keeps them sparse, fast, and 100% pure Python.
2. **Replacing `float` Internally with `Ring[V]` Dispatch Even When `ring is None`**:
   Rejected. Routing every floating-point inner-loop blade product through polymorphic `Ring.add`/`Ring.mul` method dispatch would erase a large fraction of the **8.7× – 10.6×** cached bitmask speedup established in Wave 1. Keeping the dedicated native `float` fast path when `ring is None` gives users both maximum floating-point throughput and exact `Ring[V]` arithmetic on demand.
3. **Importing `algebrax.lie` or `algebrax.rep` Inside `algebrax.clifford._spinors`**:
   Rejected. `algebrax.lie.classical` already imports `algebrax.clifford`; importing back would introduce a circular dependency. Returning plain `SparseMatrix` generators allows `algebrax.lie` and `algebrax.rep` to consume spinor representations cleanly downstream if desired.
4. **Silently Falling Back to `float` Inside `exp_bivector` on Exact `Fraction` Algebras**:
   Rejected. Violates **Safety (The Golem)** and **Explicitness**. Transcendental functions ($\cos, \sin, \cosh, \sinh$) are irrational on rational inputs; raising `TypeError` prevents silent loss of exactness.

---

## Open Questions

- [ ] **Real Quaternionic Matrix Output vs. Complex $2d \times 2d$ Embedding**: For quaternionic algebras ($s \in \{4, 5, 6\}$, e.g., $\mathcal{C}\ell(1, 3) \cong M_2(\mathbb{H})$), should `clifford_matrix_rep` always emit complex `SparseMatrix` entries via the standard $\mathbb{H} \hookrightarrow M_2(\mathbb{C})$ embedding (uniform `SparseMatrix[int, complex]` carrier for all $(p, q)$), or also offer an optional `over_quaternions: bool = False` mode returning `SparseMatrix[int, Quaternion]` using `algebrax.clifford` / `algebrax.algebra` quaternion scalars?
- [ ] **Spinor Inner Products & Charge Conjugation Matrix $C$**: Should `_spinors.py` also include the Dirac adjoint $\bar{\psi} = \psi^\dagger \gamma_0$ and charge conjugation matrix $C$ ($C \gamma_\mu C^{-1} = -\gamma_\mu^T$) as lightweight helpers alongside `dirac_gamma5` and `chiral_projectors`?
- [ ] **Characteristic-2 Clifford Algebras (`ModularField(2)`)**: Over $\mathbb{F}_2$, $+1 = -1$ so Clifford algebras degenerate to commutative/exterior-like quotients where $e_i^2 = q_i \in \{0, 1\}$ and $e_i e_j = e_j e_i$. Should `CliffordAlgebra(..., ring=ModularField(2))` be explicitly supported for multiplication/wedge (while rejecting `reflect` since $2$ is not invertible) or should `CliffordAlgebra` reject characteristic-2 rings uniformly?

---

## Change Log

* **2026-12-09:**
    * Initial Draft authored as Wave 3 of Phase 13 — The Geometric Algebra Continent ([EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md)).
