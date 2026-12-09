# EXP-0019: The Geometric Algebra Continent (`algebrax.clifford/`) — Cayley–Klein, PGA, CGA, Mother Algebras & Spinors

| Field           | Value                                                                                                                            |
|:----------------|:---------------------------------------------------------------------------------------------------------------------------------|
| **EXP**         | 0019                                                                                                                             |
| **Title**       | The Geometric Algebra Continent (`algebrax.clifford/`) — Cayley–Klein, PGA, CGA, Mother Algebras & Spinors                       |
| **Author**      | Eran Rivlis & The Grand Council (Noether, Shannon, Russell, Popper, The Golem & The Explorer)                                    |
| **Status**      | Concluded                                                                                                                        |
| **Type**        | Architectural & Research Exploration                                                                                             |
| **Created**     | 2026-12-09                                                                                                                       |
| **Updated**     | 2026-12-09                                                                                                                       |
| **Related EPs** | [EP-0111](../../../docs/proposals/EP-0111-clifford-geometric-algebra.md), [EP-0267](../../../docs/proposals/EP-0267-multipartite-tensor-calculus-exterior-contractions-and-cat0-metrics.md), [EP-0271](../../../docs/proposals/EP-0271-signature-aware-clifford-versors-and-pga.md), [EP-0272](../../../docs/proposals/EP-0272-conformal-geometric-algebra-and-witt-mother-algebras.md), [EP-0273](../../../docs/proposals/EP-0273-clifford-spinors-bott-periodicity-and-exact-predicates.md) |

---

## 1. Abstract & Context

`algebrax.clifford` (`src/algebrax/clifford.py`, 726 LOC) currently sits as a single module housing three distinct Clifford families (`CliffordAlgebra`, `GeneralizedCliffordAlgebra`, `QuantumCliffordAlgebra`), characteristic-free Grassmann exterior/interior CAR operators (`EP-0267`), a 0-based Minkowski `lorentz_boost`, and a recently hardened signature-aware coordinate-plane `rotor_rotation` dispatching on $B^2 = -e_a^2 e_b^2 \in \{-1, +1, 0\}$.

During the signature-awareness audit of `lorentz_boost` and `rotor_rotation`, a broader architectural realization emerged: **all 27 3D Cayley–Klein geometries** (Euclidean, Elliptic/Spherical, Hyperbolic/Lobachevsky, Minkowski/Spacetime, Euclidean PGA, Poincaré PGA, Galilean/Bargmann, Carrollian, Split/Plücker, and Pure Grassmann), **Conformal Geometric Algebra (CGA $\mathcal{C}\ell(d+1, 1)$)**, **Symplectic/Mother Algebras ($\mathcal{C}\ell(n, n)$)**, and **Spinor/Dirac/Pauli representations (Bott periodicity)** are unified manifestations of the single universal algebra $\mathcal{C}\ell(p, q, r)$.

This exploration investigates **four critical architectural questions** before expanding `EP-0271` into a full **Phase 13 — Geometric Algebra Continent**:

1. **Namespace Identity**: Should `algebrax.clifford` be renamed to `algebrax.geometry`, or promoted in-place to a backwards-compatible package `src/algebrax/clifford/`?
2. **Blade Multiplication Scaling**: How can sparse geometric products over $2^4$–$2^6$ blades (3D PGA, 3D CGA, 6D Twistor) achieve an order-of-magnitude speedup while preserving AlgebraX's unboxed `dict[tuple[int, ...], float]` carrier (`EP-0004`)?
3. **CGA Basis Representation**: Should Conformal Geometric Algebra $\mathcal{C}\ell(d+1, 1, 0)$ store blades in the canonical **orthonormal basis** $(e_1, \dots, e_d, e_+, e_-)$ or directly in the **Witt null basis** $(e_1, \dots, e_d, e_o, e_\infty)$?
4. **Exact `Ring[V]` Polymorphism, Spinor Bridges & Continent Scope**: How should exact rational geometric predicates (`Fraction`), Bott-periodicity spinor matrix representations, and cross-continent links (`algebrax.lie`, `algebrax.rep`, `algebrax.topology`) be partitioned into clean, cycle-free EPs without monolith bloat?

All quantitative claims in this compendium are backed by the bundled executable probe [`prototypes/ga_architecture_probe.py`](./prototypes/ga_architecture_probe.py).

---

## 2. Exploration & Options Analysis

### 2.1 Landscape Map: Cayley–Klein & Higher Geometric Algebras

Every Cayley–Klein geometry on $\mathbb{R}^{d+1}$ is classified by a metric signature $(p, q, r)$ with diagonal entries in $\{+1, -1, 0\}$:

| Family / Geometry | Signature $\mathcal{C}\ell(p, q, r)$ | Even Subalgebra / $\mathrm{Spin}$ Group | Primary Applications | Core vs. Deferred |
|:---|:---|:---|:---|:---|
| **Euclidean GA** | $\mathcal{C}\ell(d, 0, 0)$ | $\mathrm{Spin}(d) \to \mathrm{SO}(d)$ ($d=3 \Rightarrow \mathbb{H}$) | 3D/nD rotations without gimbal lock | **Core (Wave 1)** |
| **Euclidean PGA** | $\mathcal{C}\ell(d, 0, 1)$ | $\mathrm{Spin}(d, 0, 1) \to \mathrm{SE}(d)$ ($d=3 \Rightarrow \mathbb{D}\mathbb{H}$) | Rigid-body screws, motors, ScLERP, Plücker lines | **Core (Wave 1)** |
| **Elliptic / Spherical** | $\mathcal{C}\ell(d+1, 0, 0)$ | $\mathrm{Spin}(d+1) \to \mathrm{SO}(d+1)$ | Spherical geometry $S^d$, $\mathbb{RP}^d$ | **Core (Wave 1)** |
| **Hyperbolic & Spacetime (STA)** | $\mathcal{C}\ell(1, d, 0)$ / $\mathcal{C}\ell(d, 1, 0)$ | $\mathrm{Spin}^+(1, d) \to \mathrm{SO}^+(1, d)$ | Hyperbolic $\mathbb{H}^d$, Lorentz boosts, Thomas precession, Maxwell | **Core (Wave 1)** |
| **Poincaré PGA** | $\mathcal{C}\ell(1, 3, 1)$ | $\mathrm{ISO}^+(1, 3)$ (Lorentz + spacetime translations) | Covariant relativistic rigid kinematics | **Core (Wave 1)** |
| **Galilean / Bargmann** | $\mathcal{C}\ell(d, 0, 2)$ / $\mathcal{C}\ell(d, 0, 1)$ | $\mathrm{Gal}(d)$ ($c \to \infty$ contraction) | Classical mechanics, Newton–Cartan kinematics | **Core (Wave 1)** |
| **Carrollian Spacetime** | $\mathcal{C}\ell(1, 0, d)$ / $\mathcal{C}\ell(0, 1, d)$ | $\mathrm{Carr}(d)$ ($c \to 0$ contraction) | Null hypersurfaces, flat-space holography | **Core (Wave 1)** |
| **Pure Grassmann (Exterior)** | $\mathcal{C}\ell(0, 0, n)$ | $\Lambda(\mathbb{R}^n)$ | Differential forms, exterior calculus, CAR | **Existing (`EP-0267`)** |
| **Conformal GA (CGA)** | $\mathcal{C}\ell(d+1, 1, 0)$ (3D: $(4, 1, 0)$) | $\mathrm{Conf}(\mathbb{R}^d) \cong \mathrm{SO}^+(d+1, 1)$ | Spheres, circles, dilations, inversions, closed-form IK | **Core (Wave 2)** |
| **Spacetime Conformal / Twistor** | $\mathcal{C}\ell(2, 4, 0)$ | $\mathrm{Spin}(2, 4) \cong \mathrm{SU}(2, 2)$ | Twistor geometry, conformal electrodynamics | **Supported by Wave 1–2** |
| **Mother / Symplectic / Witt GA** | $\mathcal{C}\ell(n, n, 0)$ | $\mathrm{Spin}(n, n)$ | Witt split $V \oplus V^*$, symplectic forms, CAR fermion bridge | **Core (Wave 2)** |
| **Spinors & Bott Periodicity** | All $\mathcal{C}\ell(p, q, 0)$ | $\mathcal{C}\ell(p+8, q) \cong \mathcal{C}\ell(p, q) \otimes M_{16}(\mathbb{R})$ | Pauli/Dirac/Majorana/Weyl matrices, primitive idempotents | **Core (Wave 3)** |
| **Conic / Quadric GA (CCGA/QCGA)** | $\mathcal{C}\ell(6, 3)$, $\mathcal{C}\ell(9, 6)$ | $2^9 = 512$ to $2^{15} = 32{,}768$ blades | General quadric surfaces | **Excluded** *(combinatorial explosion; already expressible generically via `CliffordAlgebra(p, q, r)`)* |

---

### 2.2 Fork 1 — Namespace Naming: `algebrax.clifford` vs. `algebrax.geometry` vs. `algebrax.ga`

| Candidate | Pros | Cons | Verdict |
|:---|:---|:---|:---|
| **`algebrax.clifford`** *(promote `.py` → package `/`)* | Zero breaking changes; matches eponymous continent canon (`algebrax.lie`, `algebrax.galois`); naturally houses `GeneralizedCliffordAlgebra` (qudits/parafermions) and `QuantumCliffordAlgebra` ($q$-braiding); avoids colliding with algebraic/tropical geometry (`variety`), discrete differential geometry (`topology`), and metric geometry (`metrics`). | Slightly less obvious to non-physicists searching specifically for "PGA/CGA" (easily solved via docs/guide titles & search keywords). | **Selected** |
| `algebrax.geometry` | Broad umbrella name. | Severe taxonomy collision: AlgebraX already houses algebraic/tropical geometry in `variety`, DEC/curvature/sheaves in `topology`, and $\mathrm{CAT}(0)$ metrics in `metrics`/`analysis`. Misplaces qudit/quantum Clifford algebras. | **Rejected** |
| `algebrax.ga` | Short import. | Cryptic 2-letter abbreviation inconsistent with full-word continent names (`algebra`, `topology`, `harmonic`, `lattice`, `variety`, `clifford`); collides conceptually with "genetic algorithms". | **Rejected** |

---

### 2.3 Fork 2 — Blade Multiplication Kernel Performance (Empirical Benchmark)

Currently, `CliffordAlgebra.mul` inherits `QuotientMonoidAlgebra.mul`, which for every pair `(k1, v1), (k2, v2)` concatenates tuples, invokes `_quotient_fn` → `_clifford_blade_mul`, runs an $O(|k_1+k_2|^2)$ insertion sort, and allocates a fresh 1-element list.

We prototyped and benchmarked an internal **bitmask-accelerated kernel** (`BitmaskCliffordKernel` and `CachedBitmaskCliffordKernel` in `prototypes/ga_architecture_probe.py`) that converts sorted 1-based blade tuples to integer bitmasks (`bit i-1` for generator $e_i$), computes `common = m1 & m2`, annihilates if `common & zero_mask`, computes swap parity + negative-signature bit count via `int.bit_count()`, and caches `(m1, m2, neg_mask, zero_mask) -> (m1 ^ m2, sign)` — **while keeping the public input and output carrier 100% unboxed `dict[tuple[int, ...], float]`**.

#### Measured Results (`prototypes/ga_architecture_probe.py`, median of 9 repeats)

| Workload | Current (`QuotientMonoidAlgebra.mul`) | Bitmask (uncached) | Cached Bitmask | Speedup |
|:---|---:|---:|---:|---:|
| 3D PGA $\mathcal{C}\ell(3, 0, 1)$ `motor * motor` ($8 \times 8$) | `0.3510 ms` | `0.0612 ms` | `0.0330 ms` | **10.64×** |
| 3D CGA $\mathcal{C}\ell(4, 1, 0)$ `versor * point` ($16 \times 5$) | `0.3731 ms` | `0.0787 ms` | `0.0390 ms` | **9.55×** |
| 6D Twistor $\mathcal{C}\ell(2, 4, 0)$ sparse ($16 \times 16$) | `1.0519 ms` | `0.2520 ms` | `0.1212 ms` | **8.68×** |

**Key Finding**: Internal bitmask reduction with pair-caching delivers an **8.7× – 10.6× speedup** across PGA, CGA, and 6D Twistor workloads with **zero API change**, **zero boxed objects**, and exact bit-for-bit parity (verified to `1e-12`). Better still, because Python `int` has arbitrary precision, bitmasks work cleanly for *any* dimension $p + q + r$ (not capped at 64 bits!), and the same `(m1, m2)` bitmask primitives accelerate `outer_product` (`if m1 & m2: continue`), `left_contraction` (`if (m1 & m2) != m1: continue`), `right_contraction` (`if (m1 & m2) != m2: continue`), and `poincare_dual` (`full_mask ^ m`) by an equally large margin!

---

### 2.4 Fork 3 — CGA $\mathcal{C}\ell(d+1, 1, 0)$ Basis Representation: Orthonormal vs. Witt Null Basis

In 3D Conformal Geometric Algebra $\mathcal{C}\ell(4, 1, 0)$, the null basis is related to the orthonormal Minkowski plane $(e_4 = e_+, e_5 = e_-)$ ($e_4^2 = +1, e_5^2 = -1$) by:
$$e_o = \tfrac{1}{2}(e_- - e_+), \qquad e_\infty = e_- + e_+, \qquad e_o^2 = e_\infty^2 = 0, \qquad e_o \cdot e_\infty = -1.$$

We compared storing CGA multivectors natively in the **orthonormal basis** vs. directly in the **Witt null basis** (`prototypes/ga_architecture_probe.py`):

| CGA Primitive / Property | Orthonormal $(e_1, e_2, e_3, e_+, e_-)$ | Witt Null $(e_1, e_2, e_3, e_o, e_\infty)$ |
|:---|---:|---:|
| Generic 3D Point $P(1, 2, 3)$ (`nnz`) | `5` | `5` |
| Origin Point $P(0, 0, 0)$ (`nnz`) | `2` ($-\frac{1}{2}e_4 + \frac{1}{2}e_5$) | `1` ($e_o$) |
| 3D Translator $T(4, -1, 2)$ (`nnz`) | `7` | `4` |
| Dilator $D_\alpha = \exp(\frac{\alpha}{2} e_o \wedge e_\infty)$ (`nnz`) | `2` (since $e_o \wedge e_\infty = -e_4 \wedge e_5$!) | `2` |
| Generic 3D Sphere $S(c, r)$ (`nnz`) | `5` | `5` |
| **Output blades per basis-pair product** | **$\le 1$ (diagonal; bitmask $O(1)$)** | **Up to $2$ per null pair ($e_o e_\infty = -1 + e_o \wedge e_\infty$)** |
| **Compatibility with `CliffordAlgebra(p, q, r)`** | **100% native (`exp_bivector`, `sandwich`, `dual`, `lie`)** | **Requires separate non-diagonal algebra class** |

**Key Finding**: The Witt null basis saves only 1–3 blades on pure origin/translator elements while **breaking the 1-to-1 diagonal basis-pair invariant** (turning every $e_o e_\infty$ multiplication into 2 output blades, and up to $2^k$ output blades in $\mathcal{C}\ell(n, n)$ Mother Algebra!).

**Verdict**: Keep **100% canonical orthonormal storage** on `CliffordAlgebra(d+1, 1, 0)` (and `CliffordAlgebra(n, n, 0)`), gaining automatic access to the 10× bitmask kernel, `exp_bivector`, `sandwich`, `reflect`, `poincare_dual`, and `clifford_lie_algebra` with zero duplication. Provide:
1. Clean unboxed CGA boundary helpers (`cga_origin`, `cga_infinity`, `cga_point`, `cga_extract_point`, `cga_sphere`, `cga_plane`, `cga_circle`, `cga_line`, `cga_translator`, `cga_dilator`, `cga_transversion`, `cga_inversion`).
2. Explicit invertible change-of-basis converters (`to_witt_basis` / `from_witt_basis`) for human-readable inspection, symbolic pedagogy, and bridging $\mathcal{C}\ell(n, n)$ Mother Algebra directly to `exterior_wedge` / `interior_contraction` CAR creation/annihilation operators ($\psi_k^\dagger = \frac{1}{2}(e_k + e_{n+k})$, $\psi_k = \frac{1}{2}(e_k - e_{n+k})$).

---

### 2.5 Fork 4 — Exact `Ring[V]` Polymorphism & Cross-Continent Import DAG

1. **Exact Geometric Predicates (`Fraction` / `ModularField`)**:
   In `prototypes/ga_architecture_probe.py`, testing a point `(3, 4, 1e-9)` strictly outside a sphere of radius $5$ centered at the origin yields:
   - **`float64`**: $3^2 + 4^2 + 10^{-18} = 25.0$ → underflows to $0.0$ (misclassified as *on* the sphere!).
   - **`StandardField(Fraction)`**: $P \cdot S = -\frac{1}{2\,000\,000\,000\,000\,000\,000} < 0$ → **exact classification with zero drift**.
   Because `CliffordAlgebra` already subclasses `QuotientMonoidAlgebra`, adding an optional `ring: Ring[V] | None = None` parameter (defaulting to the fast native `float` bitmask kernel when `ring is None`, and using exact `ring.add`/`ring.mul`/`ring.neg`/`ring.is_zero` over the same bitmask sign logic when `ring` is provided) unlocks exact rational reflections, PGA meet/join incidence, CGA insphere/orientation predicates, and finite-field Clifford algebras over $\mathbb{F}_p$ with zero code duplication. Transcendental functions (`exp_bivector`, `log_rotor`) cleanly validate float/real mode and raise `TypeError` on non-real rings.

2. **Verified Acyclic Cross-Continent Import DAG**:
   Auditing `src/algebrax/` imports shows `algebrax.lie.classical` and `algebrax.semiring` import `algebrax.clifford`, while `algebrax.clifford` depends *only* on `algebrax.algebra`, `algebrax.semiring.arithmetic`, and `algebrax.typing`.
   Therefore, Wave 3's spinor/gamma matrix representations (`_spinors.py`) will construct and return plain `SparseMatrix[int, complex | float]` dictionaries (and optionally accept/use `algebrax.matrix.core.dot` / `conjugate_transpose`), remaining strictly **below** `algebrax.lie` and `algebrax.rep` in the import hierarchy with zero circular imports.

---

## 3. Architectural Synthesis & Constraint Alignment

| Council Pillar / Constraint | How the Continent Architecture Complies |
|:---|:---|
| **Unboxed Storage (`EP-0004`)** | Every multivector remains a plain `dict[tuple[int, ...], V]` (`float` by default, or `V` over `Ring[V]`). Zero boxed `Multivector` wrapper classes. |
| **⚡ Efficiency (Shannon)** | Cached bitmask kernel gives **8.7× – 10.6×** speedup on PGA, CGA, and 6D Twistor; `outer_product`, `left_contraction`, `right_contraction`, `scalar_product`, and `poincare_dual` all exploit O(1) bitmask filters. |
| **⚖️ Symmetry (Noether)** | Single universal `CliffordAlgebra(p, q, r)` engine serves all 27 3D Cayley–Klein geometries, PGA, CGA, Mother/Witt algebras, and Spinors. `algebrax.clifford/` mirrors `lie/`, `rep/`, `harmonic/`, `lattice/`. |
| **🛡️ Safety (The Golem)** | Strict 1-based index bounds `1 <= idx <= p + q + r`, finiteness guards, degenerate-safe Poincaré duality (no $I^{-1}$ divide-by-zero), Study-number versor inversion in PGA, and exact twisted adjoint $\mathrm{Ad}'_V(X)$ for odd versors. |
| **🔬 Falsifiability (Popper)** | Dedicated `algebrax.verification._clifford` law verifiers paired with independent `SciPy`/`NumPy`/`SymPy` differential oracles (`expm`, $\mathrm{SE}(3)$, $\mathrm{SO}^+(1,3)$, Householder, Möbius group, Dirac $\gamma^\mu \gamma^\nu + \gamma^\nu \gamma^\mu = 2\eta^{\mu\nu}I$). |
| **Zero Heavy Dependencies** | 100% pure Python (`mappingtools` remains the sole runtime dependency). `SciPy`/`NumPy`/`SymPy` stay strictly in `[dependency-groups].test`. |

---

## 4. The Verdict / Actionable Design

### 4.1 Package Layout (`src/algebrax/clifford/`)

Promote `src/algebrax/clifford.py` to a 100% backwards-compatible package:

```text
src/algebrax/clifford/
├── __init__.py       # Canonical public surface (100% backwards-compatible with clifford.py)
├── _core.py          # CliffordAlgebra, cached bitmask kernel, Ring[V] support, Cayley-Klein factories
├── _versors.py       # Grades, involutions, wedge/contractions/Poincare dual/join, versor_inverse,
│                     # exp_bivector, log_rotor, twisted sandwich, reflect, rotor_rotation, lorentz_boost
├── _cga.py           # Conformal GA Cl(d+1, 1) primitives/versors & Mother/Witt Cl(n, n) <-> CAR bridge
├── _spinors.py       # Bott periodicity table, Pauli/Dirac/Majorana/Weyl sparse matrices, minimal left ideals
├── _exterior.py      # Characteristic-free Grassmann exterior_wedge & interior_contraction (EP-0267)
└── _generalized.py   # GeneralizedCliffordAlgebra, QuantumCliffordAlgebra, gca_product, quantum_clifford_product
```

### 4.2 Three-Wave Phase 13 Rollout (Avoiding Monolith Creep)

Rather than stuffing the entire continent into one oversized EP, Phase 13 executes cleanly in **three independent, verifiable waves**:

1. **Wave 1 — `EP-0271`: Package Promotion, Cached Bitmask Kernel, Cayley–Klein Versors & PGA**
   - Promotes `src/algebrax/clifford.py` → `src/algebrax/clifford/`.
   - Replaces per-pair insertion sort with the 10× cached bitmask kernel (unboxed `dict[tuple[int, ...], float]`).
   - Adds named Cayley–Klein factories (`.euclidean`, `.elliptic`, `.hyperbolic`, `.spacetime`, `.pga`, `.poincare_pga`, `.galilean`, `.carrollian`), grade/involution/wedge/contraction/Poincaré-dual/regressive-join ops, versor inverse & Study normalization, unified `exp_bivector`/`log_rotor`, twisted `sandwich`, `reflect`, `rotor_from_vectors`, and `verify_clifford_versor_laws` + `SciPy` differential oracles.
2. **Wave 2 — `EP-0272`: Conformal Geometric Algebra ($\mathcal{C}\ell(d+1, 1)$) & Mother/Witt Algebras ($\mathcal{C}\ell(n, n)$)**
   - Builds on Wave 1's orthonormal `CliffordAlgebra(d+1, 1, 0)` engine with zero duplicate multiplication code.
   - Adds unboxed CGA object constructors/extractors (points, point-pairs, spheres, circles, planes, lines), conformal versors (translators, rotators, dilators, transversions, spherical inversions), Möbius-group differential oracles, closed-form 3D inverse kinematics recipe, and invertible Witt null-basis (`to_witt_basis`/`from_witt_basis`) + $\mathcal{C}\ell(n, n) \leftrightarrow$ CAR fermion Fock bridge.
3. **Wave 3 — `EP-0273`: Spinor Representations, Bott Periodicity & Exact-Field Geometric Predicates**
   - Adds `ring: Ring[V] | None` support to `CliffordAlgebra` for exact `Fraction` / `ModularField` reflections, meet/join incidence, and drift-free CGA orientation/insphere predicates.
   - Adds Bott periodicity algebra classification ($\mathcal{C}\ell(p, q) \cong M_k(\mathbb{K})$ for all $p, q \ge 0$), faithful sparse matrix representations (Pauli $\mathcal{C}\ell(3,0)$, Dirac/Weyl/Majorana $\mathcal{C}\ell(1,3)$, general Kronecker tensor construction for arbitrary $(p, q)$), primitive idempotents & algebraic minimal left-ideal spinors, and `verify_clifford_spinor_representation` + `SymPy`/`NumPy` differential oracles.

---

## 5. Related Enhancement Proposals & Artifacts

### Resulting Phase 13 Enhancement Proposals
* **[EP-0271](../../../docs/proposals/EP-0271-signature-aware-clifford-versors-and-pga.md)**: *Signature-Aware Clifford Versors, $\mathrm{Spin}(p, q, r)$ Rotors & Projective Geometric Algebra* (Wave 1 — Draft, updated to incorporate bitmask kernel, package promotion, and full Cayley–Klein factories).
* **[EP-0272](../../../docs/proposals/EP-0272-conformal-geometric-algebra-and-witt-mother-algebras.md)**: *Conformal Geometric Algebra ($\mathcal{C}\ell(d+1, 1)$), Möbius Versors & Witt Mother Algebras ($\mathcal{C}\ell(n, n)$)* (Wave 2 — Draft).
* **[EP-0273](../../../docs/proposals/EP-0273-clifford-spinors-bott-periodicity-and-exact-predicates.md)**: *Clifford Spinor Representations, Bott Periodicity & Exact-Field Geometric Predicates* (Wave 3 — Draft).

### Bundled Research & Empirical Artifacts
* [`prototypes/ga_architecture_probe.py`](./prototypes/ga_architecture_probe.py) — Executable benchmark & mathematical verification script comparing blade kernels (8.7×–10.6× bitmask speedup), CGA orthonormal vs. Witt null-basis sparsity, and exact `Fraction` insphere predicate vs. `float64` underflow.
