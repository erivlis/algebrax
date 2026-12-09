---
title: "EP-0272: Conformal Geometric Algebra Cl(d+1, 1), Möbius Versors & Witt Mother Algebras Cl(n, n)"
description: "Extend algebrax.clifford with unboxed Conformal Geometric Algebra (CGA) primitives, conformal Möbius versors, closed-form sphere/circle intersections, and Witt Mother Algebra Cl(n, n) to Grassmann CAR fermion bridges over canonical orthonormal storage."
icon: lucide/globe
status: draft
---

# EP-0272: Conformal Geometric Algebra Cl(d+1, 1), Möbius Versors & Witt Mother Algebras Cl(n, n)

| Field             | Value                                                                                                                   |
|:------------------|:------------------------------------------------------------------------------------------------------------------------|
| **EP**            | 0272                                                                                                                    |
| **Title**         | Conformal Geometric Algebra $\mathcal{C}\ell(d+1, 1)$, Möbius Versors & Witt Mother Algebras $\mathcal{C}\ell(n, n)$   |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                                                             |
| **Sponsor**       | Core Maintainers                                                                                                        |
| **Delegate**      | ⚖️ Emmy Noether (Symmetry), ⚡ Claude Shannon (Sparsity), 🔬 Karl Popper (Falsifiability) & 🛡️ The Golem (Safety)       |
| **Status**        | Draft                                                                                                                   |
| **Type**          | Standards Track                                                                                                         |
| **Created**       | 2026-12-09                                                                                                              |
| **Updated**       | 2026-12-09                                                                                                              |
| **Replaces**      | —                                                                                                                       |
| **Superseded-By** | —                                                                                                                       |

---

## Abstract

This proposal executes **Wave 2 of Phase 13 — The Geometric Algebra Continent** ([EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md)), adding `src/algebrax/clifford/_cga.py` on top of the promoted `src/algebrax/clifford/` package and cached bitmask kernel established by [EP-0271](EP-0271-signature-aware-clifford-versors-and-pga.md). Retaining **100% canonical orthonormal blade storage** (`dict[tuple[int, ...], float]`) on `CliffordAlgebra(d + 1, 1, 0)` and `CliffordAlgebra(n, n, 0)` — proven in `EXP-0019` to preserve the $O(1)$ diagonal bitmask multiplication invariant with zero loss of sparsity on generic points, spheres, and dilators — this EP specifies: (1) named `.cga(dim=3)` and `.mother(n)` constructors on `CliffordAlgebra`; (2) unboxed Conformal Geometric Algebra (CGA) IPNS/OPNS object constructors and extractors (null points, point-pairs, spheres, circles, planes, lines); (3) full Möbius / Conformal group versors (translators, rotators, dilators, transversions, and spherical inversions via twisted sandwiching); (4) invertible Witt null-basis converters (`to_witt_basis` / `from_witt_basis`) and the algebraic $\mathcal{C}\ell(n, n) \leftrightarrow$ Grassmann CAR fermion operator bridge connecting to `exterior_wedge` and `interior_contraction` (`EP-0267`); and (5) `verify_cga_conformal_laws` paired with `SciPy`/`NumPy` Möbius-group and sphere-intersection differential oracles.

---

## Motivation

Wave 1 ([EP-0271](EP-0271-signature-aware-clifford-versors-and-pga.md)) equips `algebrax.clifford` with arbitrary $(p, q, r)$ bivector exponentials, twisted $\mathrm{Pin}(p, q, r)$ sandwiching, and degenerate Projective Geometric Algebra (PGA $\mathcal{C}\ell(3, 0, 1)$) for flat Euclidean rigid-body kinematics (points, lines, planes, screws). However, **flat projective geometry cannot natively represent curved objects or angle-preserving (conformal) symmetries**:

1. **Curved Primitives & Closed-Form Intersections (Robotics, Graphics & Computational Geometry)**:
   In 3D Conformal Geometric Algebra $\mathcal{C}\ell(4, 1, 0)$, points, point-pairs, circles, spheres, lines, and planes are all uniform blades inside one 32-dimensional algebra. Intersecting two spheres to obtain a circle, intersecting a sphere and a plane, or solving a 3-link robotic arm's inverse kinematics (IK) reduces to a single outer product (`S1 ^ S2`) or dual meet (`S1 & S2`) followed by closed-form point-pair extraction — with zero transcendental trigonometry or iterative Jacobian solvers.
2. **Unified Möbius / Conformal Symmetry Group $\mathrm{Conf}(\mathbb{R}^d) \cong \mathrm{SO}^+(d+1, 1)$**:
   Translations, rotations, isotropic scalings (dilations), special conformal transformations (transversions), and spherical inversions all act linearly as versor sandwich products $V X \widetilde{V}$ (or twisted $-V \widehat{X} V^{-1}$ for odd inversions) on *every* geometric primitive simultaneously — points, spheres, circles, planes, and lines transform with the exact same code path.
3. **Symplectic / Split-Signature Mother Algebras $\mathcal{C}\ell(n, n, 0)$ & Fermionic CAR Unification**:
   In mathematical physics and multilinear algebra, the neutral split-signature Clifford algebra $\mathcal{C}\ell(n, n, 0)$ ("Mother Algebra" of $V \oplus V^*$) decomposes into Witt null creation/annihilation generators $\psi_k^\dagger = \frac{1}{2}(e_k + e_{n+k})$ and $\psi_k = \frac{1}{2}(e_k - e_{n+k})$ satisfying the exact Canonical Anticommutation Relations $\{\psi_j, \psi_k^\dagger\} = \delta_{jk}$. Today, `algebrax.clifford` has both `CliffordAlgebra(n, n, 0)` and Grassmann `exterior_wedge` / `interior_contraction` (`EP-0267`), but no explicit algebraic bridge uniting them.
4. **Preventing the Witt-Storage Trap**:
   Many textbook CGA implementations store multivectors directly in the non-orthogonal null basis $(e_1, \dots, e_d, e_o, e_\infty)$, requiring a bespoke multiplication engine because $e_o e_\infty = -1 + e_o \wedge e_\infty$ produces two output blades per basis pair. `EXP-0019` empirically proved that canonical orthonormal storage on `CliffordAlgebra(d+1, 1, 0)` has identical sparsity (`nnz`) on generic points (`5 vs 5`), spheres (`5 vs 5`), and dilators (`2 vs 2`) while inheriting Wave 1's **9.55× cached bitmask kernel** and full versor engine with zero duplication.

---

## Rationale

This design aligns with the Grand Council pillars (`PRINCIPLES.md`) and the empirical benchmarks of [EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md):

* **⚖️ Symmetry (Noether)**:
  * **One Engine, Zero Duplicate Algebras**: `CliffordAlgebra.cga(dim=3)` returns a standard `CliffordAlgebra(4, 1, 0)` instance; `CliffordAlgebra.mother(n)` returns a standard `CliffordAlgebra(n, n, 0)`. Every Wave 1 method (`mul`, `outer_product`, `left_contraction`, `exp_bivector`, `sandwich`, `reflect`, `poincare_dual`) works out of the box without special casing.
  * **IPNS / OPNS Duality**: Because CGA has non-degenerate signature $r = 0$, the pseudoscalar $I = e_1 \dots e_d e_+ e_-$ is invertible ($I^2 \ne 0$). Metric duality $X^* = X I^{-1}$ maps cleanly between Inner Product Null Space (IPNS) spheres/planes and Outer Product Null Space (OPNS) point-wedge blades.
  * **Unboxed Carrier (`EP-0004`)**: Every CGA point, sphere, circle, plane, line, and conformal versor is a plain `dict[tuple[int, ...], float]`.
* **⚡ Efficiency (Shannon)**:
  * Orthonormal storage preserves the 1-to-1 diagonal basis-pair property ($e_A e_B = \pm e_{A \triangle B}$), inheriting the **9.55×** cached bitmask speedup measured in `EXP-0019` (`versor * point`: `0.3731 ms → 0.0390 ms`) and avoiding the $2^k$ output-blade branching of native Witt multiplication in $\mathcal{C}\ell(n, n)$.
  * Closed-form conformal versors (`cga_translator`, `cga_dilator`, `cga_transversion`) construct exact sparse 2-blade / $(d+1)$-blade dictionaries directly without iterative matrix exponentials.
* **🛡️ Safety (The Golem)**:
  * Every extractor (`cga_extract_point`, `cga_extract_sphere`, `cga_extract_point_pair`) validates scale/weight non-degeneracy ($w = -(P \cdot e_\infty) \ne 0$), null-cone tolerance ($|P^2| \le \text{tol}$), and real vs. imaginary point-pair discriminant ($A^2 \ge 0$ vs. $A^2 < 0$), raising descriptive `ValueError` exceptions instead of silently returning `NaN` or wrong signs.
  * Explicit sign conventions for $e_o$, $e_\infty$, IPNS spheres ($P \cdot S > 0$ inside, $< 0$ outside), dilators ($D_\lambda = \exp(\frac{\ln\lambda}{2} e_o \wedge e_\infty)$), and transversions ($K_{\mathbf{k}} = 1 - \mathbf{k} e_o$) are algebraically locked and tested.
* **🔬 Falsifiability (Popper)**:
  * `verify_cga_conformal_laws` verifies null-cone invariance, pairwise squared distance $P(\mathbf{x}) \cdot P(\mathbf{y}) = -\frac{1}{2}\|\mathbf{x}-\mathbf{y}\|^2$, Möbius cross-ratio invariance under arbitrary compositions of translations/rotations/dilations/transversions/inversions, sphere-sphere intersection geometry, and Witt/CAR anticommutation $\{\psi_j, \psi_k^\dagger\} = \delta_{jk}$.
  * Independent `NumPy`/`SciPy` differential oracles verify direct Euclidean Möbius formulas, analytical 3-sphere intersection coordinates, and 3-link inverse kinematics joint positions.
* **💡 Clarity (Feynman)**:
  * Explicit `to_witt_basis` and `from_witt_basis` converters let users inspect or author multivectors in human-readable $(e_o, e_\infty)$ or $(\psi_k^\dagger, \psi_k)$ notation whenever pedagogy or symbolic display calls for it, without compromising the orthonormal compute engine.

---

## Specification

All Wave 2 functionality resides in `src/algebrax/clifford/_cga.py` and is re-exported cleanly from `algebrax.clifford`.

### 1. Named Factories on `CliffordAlgebra`

Extend `CliffordAlgebra` (`src/algebrax/clifford/_core.py`) with two named signature factories:

```python
class CliffordAlgebra(QuotientMonoidAlgebra[tuple[int, ...], float]):
    @classmethod
    def cga(cls, dim: int = 3) -> CliffordAlgebra:
        """Return d-dimensional Conformal Geometric Algebra Cl(dim + 1, 1, 0).

        Basis convention (1-based):
            e_1, ..., e_dim      : Euclidean basis (e_i^2 = +1)
            e_{dim+1} (= e_+)    : positive Minkowski basis (e_+^2 = +1)
            e_{dim+2} (= e_-)    : negative Minkowski basis (e_-^2 = -1)
        """

    @classmethod
    def mother(cls, n: int) -> CliffordAlgebra:
        """Return split-signature Mother / Witt Clifford Algebra Cl(n, n, 0).

        Basis convention (1-based):
            e_1, ..., e_n        : positive basis (e_k^2 = +1)
            e_{n+1}, ..., e_{2n} : negative basis (e_{n+k}^2 = -1)
        """
```

Validation: `dim >= 1` for `.cga(dim)` and `n >= 1` for `.mother(n)` (else `ValueError`).

---

### 2. Canonical CGA Null Vectors & Metric Duality

For a `dim`-dimensional CGA `cl = CliffordAlgebra.cga(dim)` (total generators $N = d + 2$, with $e_+ = e_{d+1}$ and $e_- = e_{d+2}$):

$$e_o = \tfrac{1}{2}(e_- - e_+), \qquad e_\infty = e_- + e_+$$

satisfying the exact algebraic identities:

$$e_o^2 = 0, \qquad e_\infty^2 = 0, \qquad e_o \cdot e_\infty = -1, \qquad e_o \wedge e_\infty = -e_+ \wedge e_-, \qquad (e_o \wedge e_\infty)^2 = +1.$$

```python
MV = dict[tuple[int, ...], float]

def cga_origin(dim: int = 3) -> MV:
    """Return null origin vector e_o = 0.5 * (e_- - e_+) in Cl(dim + 1, 1, 0)."""

def cga_infinity(dim: int = 3) -> MV:
    """Return point-at-infinity null vector e_inf = e_- + e_+ in Cl(dim + 1, 1, 0)."""

def cga_dual(cl: CliffordAlgebra, mv: MV, *, tol: float = 1e-12) -> MV:
    """Compute the metric dual M* = M I^{-1} in non-degenerate CGA (r = 0)."""

def cga_undual(cl: CliffordAlgebra, mv: MV, *, tol: float = 1e-12) -> MV:
    """Compute the inverse metric dual M^{-*} = M I in non-degenerate CGA (r = 0)."""
```

---

### 3. Unboxed CGA Geometric Primitives & Extractors

All primitives return plain `dict[tuple[int, ...], float]` blades stored in the canonical orthonormal basis of `CliffordAlgebra.cga(dim)`.

#### 3.1 Null Points

```python
def cga_point(coords: Sequence[float]) -> MV:
    """Embed Euclidean point x in R^d as normalized null vector P(x) = x + 0.5*||x||^2 e_inf + e_o."""

def cga_extract_point(
    point: MV,
    *,
    dim: int | None = None,
    tol: float = 1e-9,
) -> tuple[float, ...]:
    """Normalize a conformal null point P by w = -(P . e_inf) and return Euclidean coordinates x in R^d.

    Raises ValueError if |w| <= tol (point at infinity / zero) or if P fails nullity |P^2| > tol.
    """
```

#### 3.2 IPNS & OPNS Spheres, Planes, Circles, Lines & Point-Pairs

```python
def cga_sphere(
    center: Sequence[float],
    radius: float,
    *,
    imaginary: bool = False,
) -> MV:
    """Return IPNS sphere 1-blade S = P(c) -/+ 0.5 * r^2 * e_inf.

    Convention: P(x) . S = 0.5 * (r^2 - ||x - c||^2) (> 0 inside, 0 on, < 0 outside)
    for real spheres (imaginary=False), with S^2 = +r^2 (or -r^2 when imaginary=True).
    """

def cga_extract_sphere(
    sphere: MV,
    *,
    dim: int | None = None,
    tol: float = 1e-9,
) -> tuple[tuple[float, ...], float, bool]:
    """Extract (center, radius, is_imaginary) from an IPNS sphere 1-blade.

    Raises ValueError if weight w = -(S . e_inf) is zero (indicating a flat plane, not a sphere).
    """

def cga_plane(normal: Sequence[float], distance: float = 0.0) -> MV:
    """Return IPNS plane 1-blade Pi = n_hat + distance * e_inf (normal normalized to unit length).

    Satisfies P(x) . Pi = x . n_hat - distance and Pi . e_inf = 0.
    """

def cga_point_pair(p1: MV, p2: MV, *, cl: CliffordAlgebra | None = None) -> MV:
    """Return OPNS point-pair 2-blade A = p1 ^ p2."""

def cga_extract_point_pair(
    pair: MV,
    *,
    dim: int | None = None,
    tol: float = 1e-9,
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """Extract the two Euclidean points from a real OPNS point-pair 2-blade A (A^2 >= 0).

    Uses the closed-form projector P_+/- ~ (A +/- sqrt(A^2)) (-e_inf |_ A).
    Raises ValueError if A^2 < -tol (imaginary / non-intersecting pair) or -e_inf |_ A is degenerate.
    """

def cga_circle(p1: MV, p2: MV, p3: MV, *, cl: CliffordAlgebra | None = None) -> MV:
    """Return OPNS circle 3-blade C = p1 ^ p2 ^ p3."""

def cga_line(p1: MV, p2: MV, *, cl: CliffordAlgebra | None = None) -> MV:
    """Return OPNS line 3-blade L = p1 ^ p2 ^ e_inf."""

def cga_meet(cl: CliffordAlgebra, ipns_a: MV, ipns_b: MV) -> MV:
    """Compute the IPNS intersection blade ipns_a ^ ipns_b (e.g. sphere & sphere -> IPNS circle 2-blade).

    Dualizing with cga_dual(cl, ...) yields the corresponding OPNS blade directly.
    """
```

---

### 4. Conformal / Möbius Group Versors ($\mathrm{Conf}(\mathbb{R}^d)$)

All versors act uniformly on any CGA primitive $X$ (point, point-pair, sphere, circle, plane, line) via Wave 1's `cl.sandwich(versor, X)` (using `twisted=True` automatically for odd versors such as `cga_inversion`):

| Function | Algebraic Formula | Action on Euclidean Point $\mathbf{x} \in \mathbb{R}^d$ | Grade Parity |
|:---|:---|:---|:---|
| `cga_translator(t)` | $T_{\mathbf{t}} = \exp(-\frac{1}{2}\mathbf{t} \wedge e_\infty) = 1 - \frac{1}{2}\mathbf{t} e_\infty$ | $\mathbf{x} \mapsto \mathbf{x} + \mathbf{t}$ | Even (Rotor) |
| `cga_rotor(bivector, angle_rad, dim=3)` | $R = \exp(-\frac{\theta}{2}\hat{B})$, $\hat{B} \in \Lambda^2(\mathbb{R}^d)$ | $\mathbf{x} \mapsto R \mathbf{x} \widetilde{R}$ (rotation about origin) | Even (Rotor) |
| `cga_dilator(scale, dim=3)` | $D_\lambda = \exp(\frac{\ln\lambda}{2} e_o \wedge e_\infty)$ ($\lambda > 0$) | $\mathbf{x} \mapsto \lambda \mathbf{x}$ | Even (Rotor) |
| `cga_transversion(k)` | $K_{\mathbf{k}} = \exp(-\mathbf{k} \wedge e_o) = 1 - \mathbf{k} e_o$ | $\mathbf{x} \mapsto \dfrac{\mathbf{x} + \|\mathbf{x}\|^2 \mathbf{k}}{1 + 2\mathbf{k}\cdot\mathbf{x} + \|\mathbf{k}\|^2 \|\mathbf{x}\|^2}$ | Even (Rotor) |
| `cga_inversion(sphere)` | $V = S(\mathbf{c}, r)$ (or $S / r$ normalized) | $\mathbf{x} \mapsto \mathbf{c} + \dfrac{r^2}{\|\mathbf{x} - \mathbf{c}\|^2}(\mathbf{x} - \mathbf{c})$ via `cl.sandwich(V, P)` | Odd (Versor) |

```python
def cga_translator(offset: Sequence[float]) -> MV: ...
def cga_rotor(bivector: MV, angle_rad: float, *, dim: int = 3) -> MV: ...
def cga_dilator(scale: float, *, dim: int = 3) -> MV: ...
def cga_transversion(vector: Sequence[float]) -> MV: ...
def cga_inversion(center: Sequence[float], radius: float = 1.0) -> MV: ...
```

Validation: `cga_dilator` requires finite `scale > 0`; `cga_inversion` requires finite `radius > 0`; `cga_rotor` validates that `bivector` lies strictly within Euclidean indices `1..dim`.

---

### 5. Witt Null-Basis Converters & $\mathcal{C}\ell(n, n) \leftrightarrow$ CAR Fermion Bridge

To support human-readable CGA inspection and connect the split-signature **Mother Algebra** `CliffordAlgebra.mother(n)` ($\mathcal{C}\ell(n, n, 0)$) to `algebrax.clifford`'s existing Grassmann exterior/interior CAR calculus (`EP-0267`), `_cga.py` provides invertible basis-change operators and fermionic ladder constructors:

```python
def witt_fermion_operators(n: int) -> tuple[list[MV], list[MV]]:
    """Return (creators, annihilators) in Cl(n, n, 0) orthonormal storage.

    For k = 1, ..., n:
        psi_k^dagger = 0.5 * (e_k + e_{n+k})
        psi_k        = 0.5 * (e_k - e_{n+k})

    Satisfies exact Canonical Anticommutation Relations (CAR):
        {psi_j, psi_k^dagger} = delta_{jk},  {psi_j, psi_k} = 0,  {psi_j^dagger, psi_k^dagger} = 0.
    """

def to_witt_basis(
    cl: CliffordAlgebra,
    mv: MV,
    *,
    mode: Literal['cga', 'car'] = 'cga',
    tol: float = 1e-12,
) -> dict[tuple[str, ...], float]:
    """Convert an orthonormal-stored multivector into a symbolic Witt null-basis dictionary.

    * mode='cga' (requires Cl(d+1, 1, 0)): labels ('e1', ..., 'ed', 'eo', 'einf')
      using e_+ = 0.5*einf - eo, e_- = 0.5*einf + eo.
    * mode='car' (requires Cl(n, n, 0)): labels ('psi1+', ..., 'psin+', 'psi1', ..., 'psin')
      using e_k = psi_k^+ + psi_k, e_{n+k} = psi_k^+ - psi_k.
    """

def from_witt_basis(
    cl: CliffordAlgebra,
    witt_mv: Mapping[tuple[str, ...], float],
    *,
    mode: Literal['cga', 'car'] = 'cga',
    tol: float = 1e-12,
) -> MV:
    """Invert to_witt_basis, mapping a symbolic Witt null-basis dict back to orthonormal storage."""

def fock_vacuum_projector(cl: CliffordAlgebra) -> MV:
    """Return the primitive vacuum idempotent f_0 = prod_{k=1}^n (psi_k * psi_k^dagger) in Cl(n, n, 0).

    Satisfies f_0^2 = f_0 and psi_k * f_0 = 0 for all k = 1, ..., n.
    """
```

Bridging law to `EP-0267` (`exterior_wedge` & `interior_contraction`): for any Fock basis state $\psi_{i_1}^\dagger \cdots \psi_{i_m}^\dagger f_0 \in \mathcal{C}\ell(n, n) f_0$, left multiplication by $\psi_k^\dagger$ corresponds bijectively to `exterior_wedge(k, state)` and left multiplication by $\psi_k$ corresponds bijectively to `interior_contraction(k, state)`.

---

### 6. Verification Laws & Independent Differential Oracles

Add `verify_cga_conformal_laws` to `src/algebrax/verification/_clifford.py` (re-exported via `algebrax.verification`):

```python
def verify_cga_conformal_laws(
    cl: CliffordAlgebra,
    points: Sequence[Sequence[float]],
    *,
    tol: float = 1e-9,
) -> dict[str, bool]:
    """Verify Conformal Geometric Algebra invariants on Cl(d+1, 1, 0).

    Checks:
      1. null_basis_identities     : e_o^2 = 0, e_inf^2 = 0, e_o . e_inf = -1
      2. point_null_cone           : P(x)^2 == 0 and P(x) . e_inf == -1
      3. pairwise_distance_law     : P(x) . P(y) == -0.5 * ||x - y||^2
      4. mobius_versor_roundtrip   : translator, rotor, dilator, transversion, inversion match analytic R^d maps
      5. cross_ratio_invariance    : Möbius cross-ratio (d12*d34)/(d13*d24) invariant under composite conformal versors
      6. sphere_intersection_law   : two spheres intersect in a circle whose points satisfy both sphere equations
      7. witt_basis_roundtrip      : from_witt_basis(to_witt_basis(M)) == M
    """
```

Differential test suite (`tests/verifications/differential/test_lie_galois_and_clifford.py`):

* **Möbius / Conformal Transformation Oracle**: Verify random compositions of `cga_translator`, `cga_rotor`, `cga_dilator`, `cga_transversion`, and `cga_inversion` against direct `NumPy` vector formulas in 2D and 3D (plus 2D complex Möbius fractional linear maps $z \mapsto \frac{az+b}{cz+d}$).
* **Analytical 3-Sphere Intersection Oracle**: Verify `cga_extract_point_pair(cga_dual(cl, cga_meet(cl, cga_meet(cl, S1, S2), S3)))` against closed-form trilateration solved in `NumPy` / `SciPy`.
* **CAR Fermion Fock Space Oracle**: Verify `witt_fermion_operators(n)` acting on `fock_vacuum_projector(cl)` produces identical matrix elements to `exterior_wedge` / `interior_contraction` (`EP-0267`) and dense Jordan–Wigner Kronecker matrices in `NumPy`.

---

## Backwards Compatibility

* **100% Backwards Compatible**: Purely additive module `src/algebrax/clifford/_cga.py`, two new classmethods (`.cga`, `.mother`) on `CliffordAlgebra`, and one new verifier `verify_cga_conformal_laws` in `algebrax.verification`.
* Zero changes to existing signatures, behavior, or `[project].dependencies`.

---

## How to Teach This / Documentation Plan

1. **User Guide (`docs/guide/algebra/clifford_geometric_algebra.md`)**:
   * Add a dedicated **Conformal Geometric Algebra ($\mathcal{C}\ell(d+1, 1)$) & Witt Mother Algebras ($\mathcal{C}\ell(n, n)$)** section with 30-second runnable snippets: intersecting two spheres to get a circle, applying a composite dilation + inversion + translation versor, and inspecting Witt/CAR fermion operators.
2. **Applied Recipe (`recipes/conformal_geometry_and_inverse_kinematics.py` & `.ipynb`, registered in `docs/recipes.md`)**:
   * End-to-end showcase solving: (a) **Closed-Form 3-Link Robotic Arm Inverse Kinematics (IK)** in 3D CGA $\mathcal{C}\ell(4, 1, 0)$ via pure sphere-sphere-plane intersections and point-pair extraction (zero trig heuristics, zero iterative Jacobians); (b) **Apollonian Circle / Sphere Inversion** using a single odd versor; (c) **Fermionic Fock Space** inside Mother Algebra $\mathcal{C}\ell(3, 3, 0)$ bridged to Grassmann CAR operators.
3. **Verification Traceability (`docs/verification.md`)**:
   * Register `verify_cga_conformal_laws` and the `NumPy`/`SciPy` Möbius, trilateration, and Jordan–Wigner differential oracles in the Verification Matrix.

---

## Reference Implementation

Empirical justification and prototype validation are already recorded in the repository:

* [`references/explorations/EXP-0019-geometric-algebra-continent/README.md`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md) — Fork 3 analysis proving orthonormal storage matches Witt sparsity on generic points (`5 vs 5`), spheres (`5 vs 5`), and dilators (`2 vs 2`) while preserving the **9.55×** cached bitmask speedup.
* [`references/explorations/EXP-0019-geometric-algebra-continent/prototypes/ga_architecture_probe.py`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/prototypes/ga_architecture_probe.py) — Reference `cga_point`, `cga_sphere`, `cga_dilator`, and `cga_translator` implementations over orthonormal `CliffordAlgebra(4, 1, 0)`.

Depends on **Wave 1** ([EP-0271](EP-0271-signature-aware-clifford-versors-and-pga.md)) being accepted and implemented first; feeds exact-field CGA insphere/orientation predicates into **Wave 3** ([EP-0273](EP-0273-clifford-spinors-bott-periodicity-and-exact-predicates.md)).

---

## Rejected Ideas

1. **Storing CGA Multivectors Natively in the Witt Null Basis $(e_1, \dots, e_d, e_o, e_\infty)$**:
   Rejected ([EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md) Fork 3). Breaks the 1-to-1 diagonal basis-pair invariant ($e_o e_\infty = -1 + e_o \wedge e_\infty$ produces 2 output blades per null pair, and up to $2^k$ in $\mathcal{C}\ell(n, n)$), requires duplicating the entire multiplication/versor engine, and yields zero sparsity gain on generic points, spheres, or dilators. Explicit `to_witt_basis` / `from_witt_basis` converters deliver all pedagogical clarity with zero compute penalty.
2. **Adding Dedicated Conic / Quadric Geometric Algebra Helpers (CCGA $\mathcal{C}\ell(6, 3)$, QCGA $\mathcal{C}\ell(9, 6)$)**:
   Rejected ([EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md)). $\mathcal{C}\ell(9, 6)$ has $2^{15} = 32{,}768$ blades, causing severe combinatorial blowup for general quadrics while serving a very narrow niche. Advanced users can already instantiate `CliffordAlgebra(9, 6, 0)` directly via Wave 1's arbitrary-precision bitmask kernel.
3. **Introducing Boxed `CGAPoint`, `CGASphere`, `CGACircle` Wrapper Classes**:
   Rejected. Violates `EP-0004` (Unboxed Storage & Sparse Carrier Invariance). Plain `dict[tuple[int, ...], float]` blades flow seamlessly into `cl.mul`, `cl.outer_product`, `cl.sandwich`, and exact `Ring[V]` carriers (`EP-0273`).

---

## Open Questions

- [ ] **Default Representation for `cga_circle` / `cga_line` vs. `cga_sphere` / `cga_plane`**: `cga_sphere` and `cga_plane` are most natural in IPNS (grade 1, so `S1 ^ S2` intersects them and `P . S` tests incidence), whereas `cga_point_pair`, `cga_circle`, and `cga_line` constructed from points are most natural in OPNS (`p1 ^ p2`, `p1 ^ p2 ^ p3`, `p1 ^ p2 ^ e_inf`). Should `cga_sphere` and `cga_plane` also accept an optional `representation: Literal['ipns', 'opns'] = 'ipns'` keyword, or stay strictly IPNS with `cga_dual` handling conversions explicitly?
- [ ] **Circle & Line Parameter Extractors**: Should Wave 2 also ship `cga_extract_circle(circle) -> (center, normal, radius)` and `cga_extract_line(line) -> (point_on_line, direction)` in the initial release, or start with `cga_extract_point`, `cga_extract_sphere`, and `cga_extract_point_pair` and expand based on recipe ergonomics?
- [ ] **2D Spacetime Conformal / Twistor Convenience Constructor**: Should `CliffordAlgebra` also expose `.conformal_spacetime()` for $\mathcal{C}\ell(2, 4, 0)$ (Twistor / 4D conformal group $\mathrm{SU}(2, 2)$) alongside `.cga(dim=3)` and `.mother(n)`?

---

## Change Log

* **2026-12-09:**
    * Initial Draft authored as Wave 2 of Phase 13 — The Geometric Algebra Continent ([EXP-0019](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0019-geometric-algebra-continent/README.md)).
