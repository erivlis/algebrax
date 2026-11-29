---
title: User Guide Overview
description: Navigate AlgebraX's deductive algebraic hierarchy from magmas and monoids to rings, fields, modules, geometric algebras, and topological sheaves.
icon: lucide/compass
---

# User Guide Overview

Welcome to the **AlgebraX User Guide**. AlgebraX is organized deductively along the **Pure Algebraic Hierarchy** — starting from single-operation building blocks (`Magma`, `Monoid`, `Group`) and ascending through two-operation systems (`Lattice`, `Semiring`), additive inverses (`Ring`, `Field`), two-sorted linear actions (`Module`, `VectorSpace`, `Algebra`), and topological complexes (`Homology`, `Cohomology`, `DEC`, `CellularSheaf`).

---

## 1. The Axiom Staircase

Every step up the algebraic staircase adds a single operational mixin (`Has*`) and unlocks a new class of computational algorithms:

```mermaid
flowchart TD
    Magma["<b>Magma / Semigroup</b><br/>⟨V, ·⟩ — Parallel Reduction"] --> Monoid["<b>Monoid</b><br/>⟨V, 1, ·⟩ — Safe Empty Folding"]
    AddMagma["<b>AddMagma / AddSemigroup</b><br/>⟨V, +⟩ — Additive Reduction"] --> AddMonoid["<b>AddCommMonoid</b><br/>⟨V, 0, +⟩ — Sparse Accumulation"]
    Monoid --> Group["<b>Group</b><br/>⟨V, 1, ·, ⁻¹⟩ — Symmetries & Undo"]
    AddMonoid --> AddGroup["<b>AddCommGroup</b><br/>⟨V, 0, +, -⟩ — Reversible Deltas"]
    AddMonoid --> Semiring["<b>Semiring</b><br/>⟨V, 0, +, 1, ·⟩ — Shortest Paths & DP"]
    Monoid --> Semiring
    AddGroup --> Ring["<b>Ring / CommRing</b><br/>⟨V, 0, +, -, 1, ·⟩ — Polynomials & Laplacians"]
    Monoid --> Ring
    Ring --> Field["<b>DivisionRing / Field</b><br/>⟨V, 0, is_zero, +, -, 1, ·, ⁻¹⟩ — Exact LU & Solvers"]
    Ring --> Ideal["<b>Ideal & QuotientRing</b><br/>⟨R/I, contains, reduce⟩ — Modular & Taylor Quotients"]
    Ring --> Module["<b>Module / VectorSpace</b><br/>⟨R, M, ·ₛ, 0, +, -⟩ — Cochains & Linear Forms"]
    Module --> Algebra["<b>NonAssocAlgebra / Algebra</b><br/>⟨R, M, ·ₛ, 0, +, -, 1, ·⟩ — Clifford, Lie & Cohomology Rings"]
    Semiring --> MatCat["<b>MatrixCategory Mat(S)</b><br/>⟨Obj, SparseMatrix, id, dot⟩ — Enriched Categories & Lawvere Metrics"]
```

---

## 2. The Hacker's Translation Box (Jargon Decoder)

Abstract mathematical vocabulary exists to tell you **what operations are legal** and **what optimizations are safe**:

| Mathematical Term | Atomic Mixin Composition                                                              | Concrete Analogy                                                          | Computational Superpower                                                                    |
|:------------------|:--------------------------------------------------------------------------------------|:--------------------------------------------------------------------------|:--------------------------------------------------------------------------------------------|
| **Magma**         | `(HasMul[V])`                                                                         | Mixing paints: `mix(red, blue) -> purple`.                                | Basic closure: combining two items of type $V$ into a $V$.                                  |
| **Semigroup**     | `(HasMul[V])`                                                                         | String concatenation: `("a"+"b")+"c" == "a"+("b"+"c")`.                   | **Parallel computing!** Splitting and reducing across CPU cores (`MapReduce`).              |
| **Monoid**        | `(HasOne[V], HasMul[V])`                                                              | Adding $0$, multiplying by $1$, empty string `""`.                        | Safe reduction over empty streams (`fold_mul`) without `if len == 0:` guards.               |
| **Group**         | `(HasOne[V], HasMul[V], HasInv[V])`                                                   | Permutation shuffles, Git revert patches, 3D rotations.                   | **Guaranteed undo!** Every transformation has an exact inverse $a^{-1}$.                    |
| **Lattice**       | `(HasJoin[V], HasMeet[V])`                                                            | Set union $\cup$ and intersection $\cap$, `max` and `min`.                | **Conflict-free state merging** (CRDTs, access-control security clearances).                |
| **Semiring**      | `(HasZero[V], HasAdd[V], HasOne[V], HasMul[V])`                                       | Matrix multiplication with custom $(\oplus, \otimes)$ aggregators.       | **Polymorphic algebra!** Pure rig foundations; every Ring is a Semiring.                   |
| **StarSemiring**  | `(HasZero[V], HasAdd[V], HasOne[V], HasMul[V], HasStar[V])`                           | Path aggregation with Kleene closure $a^* = \mathbf{1} + a a^*$.         | **Transitive paths & series!** (Taylor derivatives, infinite reachability, Conway rigs).  |
| **KleeneAlgebra** | `(HasZero[V], HasAdd[V], HasOne[V], HasMul[V], HasStar[V], LawIdempotent)`           | Idempotent star semiring ($a \oplus a = a$) such as Tropical $(\min, +)$. | **Extremal path finding & automata!** (Bellman-Ford, Viterbi, regex matching).             |
| **Ring**          | `(HasZero[V], HasAdd[V], HasNeg[V], HasOne[V], HasMul[V])`                            | Integers $\mathbb{Z}$, polynomials $R[x]$, graph Laplacians $L = D - W$.  | **Cancellation!** Subtracting terms ($a - b$) enables error codes and wave diffusion.       |
| **Ideal**         | `(HasContains[V], HasReduce[V])`                                                      | Multiples of $n$ ($n\mathbb{Z}$), Taylor tails $(x^k)$, polynomial Gröbner ideals $I$. | **Canonical quotienting!** Zero-overhead modular arithmetic & coordinate rings $R/I$ via `ideal.reduce(x)`. |
| **Field**         | `(HasZero[V], HasZeroPred[V], HasAdd[V], HasNeg[V], HasOne[V], HasMul[V], HasInv[V])` | Rationals $\mathbb{Q}$, prime fields $\mathbb{F}_p$, Galois $\mathrm{GF}(p^m)$, $p$-adics $\mathbb{Q}_p$. | **Exact Linear & Polynomial Algebra!** Gaussian elimination, LU, Gröbner bases, and solvers with zero drift. |
| **Module**        | `(HasScale[R, M], HasZero[M], HasAdd[M], HasNeg[M])`                                  | Sparse vectors scaled by integers or polynomials.                         | Discrete differential forms, simplicial chains $C_k(K; R)$, integer lattices.               |
| **Algebra**       | `(HasScale[R, M], HasZero[M], HasAdd[M], HasNeg[M], HasOne[M], HasMul[M])`            | Vectors that can also be multiplied together (rotors, Lie brackets).      | **3D/4D physics**, rigid-body kinematics ($\mathfrak{so}(3)$), Dirac spinors, cup products. |
| **Category**      | `Category[Obj, Mor]` / `MatrixCategory[K, V]`                                         | Directed graphs where paths compose by matrix multiplication `dot(f, g)`. | **Functorial duality & Lawvere metrics** ($\mathbf{Mat}(\mathcal{S})^{\mathrm{op}} \cong \mathbf{Mat}(\mathcal{S})$ via transpose). |

---

## 3. Fast-Track Elevators by Discipline

Jump directly to the guide matching your engineering domain:

- 🚀 **The Graph & Network Engineer**: Jump straight to [Semirings & Optimization](semirings/optimization.md) for shortest paths, widest bottleneck capacity, and transitive closures, or [Spectral Graph Theory](transforms/spectral.md) & [Discrete Calculus](analysis/discrete_calculus.md) for Laplacians, Fiedler cuts, Ramanujan expander verification, and Hecke walk operators.
- 🎯 **The Exact Math, Gröbner, Varieties, $p$-Adic & Crypto Solver**: Jump straight to [Exact Matrix Solvers](algebra/exact_matrix_solvers.md), [Polynomials, Gröbner Ideals & Quotients](algebra/polynomials_and_quotients.md), [Affine Varieties, Coordinate Rings & Stickelberger Solvers](algebra/varieties_and_geometry.md), and [Rings & Fields](algebra/rings_and_fields.md) for drift-free rational LU, exact multivariate Gröbner bases ($F_4$ & Buchberger), Stickelberger polynomial root solvers, finite-field elliptic curves, Galois field $\operatorname{GF}(p^m)$ arithmetic, and non-archimedean $p$-adic fields $\mathbb{Q}_p$.
- 🛰️ **The Robotics, 3D & Physics Engineer**: Jump straight to [Clifford Geometric Algebra](algebra/clifford_geometric_algebra.md), [Affine Varieties & Stickelberger Kinematics](algebra/varieties_and_geometry.md), [Lie Algebras](algebra/lie_algebras.md), [Lie Representations & Clebsch–Gordan](algebra/lie_representations.md), and [Quantum Groups & Braids](algebra/quantum_groups_and_braids.md) for gimbal-lock-free rotor rotations, exact inverse kinematics varieties, BCH dynamics, angular-momentum coupling, universal $R$-matrices, and Jones knot invariants.
- 🌐 **The Data & Shape Explorer**: Jump straight to [Simplicial Homology](topology/homology.md), [Cohomology Rings](topology/cohomology.md), [Discrete Exterior Calculus](topology/dec.md), [Quiver Representations & Gabriel's ADE Theorem](algebra/quivers_and_gabriel.md), and [Topological K-Theory & Chern Classes](topology/k_theory.md) for persistent barcodes, quiver persistence modules, cellular sheaves, Hodge star operators, Helmholtz–Hodge flow decomposition, quantized Chern invariants, and simplicial path groupoids $\Pi_1(K)$.

---

## 4. Quick Tour of the 7 Guide Tiers

1. **[Single-Operation Structures](algebra/magmas_and_monoids.md)**: Atomic operational mixins (`Has*`), magmas, semigroups, bands, monoids, and [groups & permutation symmetries](algebra/groups_and_symmetries.md).
2. **[Two-Operation Systems](algebra/lattices_and_order.md)**: Order-theoretic [lattices & Boolean algebras](algebra/lattices_and_order.md) and the [33 built-in semirings & algebras](semirings/index.md).
3. **[Additive Inverses (Rings, Ideals, Varieties & Fields)](algebra/rings_and_fields.md)**: [Rings, Grothendieck completions, exact `GaloisField` & $p$-adic fields](algebra/rings_and_fields.md), [homomorphisms, multivariate polynomials, exact Gröbner ideals & canonical quotients](algebra/polynomials_and_quotients.md), [affine algebraic varieties, coordinate rings & Stickelberger solvers](algebra/varieties_and_geometry.md), and [exact sparse matrix solvers](algebra/exact_matrix_solvers.md).
4. **[Two-Sorted Systems (Modules, Algebras & Tensors)](algebra/modules_and_vector_spaces.md)**: [Semimodules, modules & vector spaces](algebra/modules_and_vector_spaces.md), [Clifford geometric algebras](algebra/clifford_geometric_algebra.md), [Lie algebras, Langlands duals & Hecke algebras](algebra/lie_algebras.md), [coalgebras & Hopf algebras](algebra/coalgebras_and_hopf.md), [group representations & character tables](algebra/representations.md), [induced representations & Frobenius–Mackey theory](algebra/induced_representations.md), [Lie representations & Clebsch–Gordan tensors](algebra/lie_representations.md), [invariant theory, Molien series & cubic Casimir](algebra/invariant_theory.md), [quantum groups, Yang–Baxter & braids](algebra/quantum_groups_and_braids.md), [quiver representations, path algebras & Gabriel's ADE theorem](algebra/quivers_and_gabriel.md), and sparse [tensors & einsum](tensor/einsum.md).
5. **[Discrete Geometry & Topology](topology/homology.md)**: Simplicial homology, graded cohomology rings, persistent homology barcodes, Discrete Exterior Calculus (DEC), [cellular sheaves & fiber bundles](topology/sheaf.md), and [topological K-theory & characteristic Chern classes](topology/k_theory.md).
6. **[Categories, Automata & Dynamics](discrete/category.md)**: Matrix categories $\mathbf{Mat}(\mathcal{S})$, Lawvere metric spaces, Cartesian Closed Categories, semiring coeffects, path groupoids $\Pi_1(K)$, Kleisli composition, weighted finite automata, information theory, spectral graph theory, Ramanujan expanders, and discrete graph calculus.
7. **[Ecosystem Bridges & Decompositions](matrix/decompositions.md)**: Matrix decompositions (LU, QR, SVD, Cholesky), CodSpeed micro-benchmarks, and academic reference operators.

---

## 5. Unified Structure Registry, Structure Cards & CLI

AlgebraX ships a read-only, pure-data structure catalog at **`algebrax.registry`** (`ax.registry`) covering all built-in concrete 0-cell algebraic structures (classes and canonical factory families) without introducing any nominal `Structure` base class:

```python
import algebrax as ax

# Read-only MappingProxyType views
cat = ax.registry.catalog()           # All 98 concrete 0-cell structures
entry = ax.registry.get('GaloisField') # Case-insensitive key, class name, or alias
print(entry.domain, entry.kind, [p.__name__ for p in entry.protocols])

# Pure functional extension (never mutates the global catalog)
custom_cat = ax.registry.extend_catalog({'MyRing': my_entry})

# Introspect any registered or unregistered structure (key, class, factory, or instance)
info = ax.registry.describe(ax.semiring.TropicalSemiring())
html_card = ax.display.structure_card(info)  # HTML-escaped Jupyter structure card
```

### Command-Line Interface (`python -m algebrax`)

The unified 4-subcommand CLI is backed directly by `algebrax.registry` and `algebrax.verification`:

- **`python -m algebrax catalog [--domain ...] [--kind ...] [--protocol ...] [--law ...] [--verifiable] [--format text|json]`**: Browse and filter the full structure catalog or emit a machine-readable JSON manifest (`--format json`).
- **`python -m algebrax describe <name> [--format text|json|html]`**: Inspect a structure's import path, AMDS signature, protocols, law witnesses, and constructor requirements (or render an HTML card via `display.structure_card`).
- **`python -m algebrax inspect <file|-> [--semiring NAME] [--power N] [--dot FILE] [--format text|json|html]`**: Inspect and operate on sparse JSON matrices using any zero-arg semiring (parameterized semirings exit non-zero with required parameter diagnostics).
- **`python -m algebrax verify [name] [--semiring NAME] [--all] [--domain ...] [--kind ...] [--format text|json]`**: Run protocol-aware axiom and law-witness verification (`algebrax.verification.verify_structure`) on one or all registered structures.

### Registration Checklist for New Structures (Phases 9–12)

Whenever a new concrete 0-cell algebraic structure class or canonical factory family is added in future proposals (`EP-0222`, `EP-0230`–`EP-0232`, `EP-0240`–`EP-0243`, `EP-0260`–`EP-0264`), complete this four-step checklist (enforced by CI in `tests/algebrax/test_registry_invariants.py`):

1. **AMDS Docstring (`EP-0002`)**: Include a raw docstring (`r"""..."""`) with an `Algebraic Signature:` block (`I-3`).
2. **Registry Entry (`src/algebrax/registry.py`)**: Register a `StructureEntry` via `_make_entry(...)` with a canonical `example=` factory if `zero_arg=False` (`I-1`, `I-4`, `I-5`).
3. **Verification Fixture (`src/algebrax/verification/_registry_bridge.py`)**: Add a `StructureFixture` so `verify_structure(key)` empirically verifies every declared protocol and `Law*` witness (`I-2`).
4. **Non-0-Cell Classification**: If a new exported class is a carrier, 1-cell morphism/functor/sheaf, ideal, or solver rather than a 0-cell structure provider, add it explicitly to `EXPLICIT_EXCLUSIONS` in `tests/algebrax/test_registry_invariants.py`.



