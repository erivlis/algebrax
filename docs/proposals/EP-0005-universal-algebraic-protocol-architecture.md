---
title: "EP-0005: Universal Algebraic Protocol Architecture — Capabilities, Law Witnesses & Canonical Operations"
description: "Establishes the 3-pillar algebraic protocol architecture in AlgebraX: Layer 1 Operational Mixins (Has*), Layer 1 Law Witness Mixins (Law*), Layer 2 Flat Protocols, and Characteristic Derived Methods, resolving signature vs. equational theory blindness."
icon: lucide/layers
status: active
---

# EP-0005: Universal Algebraic Protocol Architecture — Capabilities, Law Witnesses & Canonical Operations

| Field             | Value                                                                                                                     |
|:------------------|:--------------------------------------------------------------------------------------------------------------------------|
| **EP**            | 0005                                                                                                                      |
| **Title**         | Universal Algebraic Protocol Architecture — Capabilities, Law Witnesses & Canonical Operations                             |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                                                               |
| **Sponsor**       | The Grand Council                                                                                                         |
| **Delegate**      | 🧩 Bertrand Russell (Type Theory & Deductive Order) & ⚖️ Emmy Noether (Symmetries & Invariants)                            |
| **Status**        | Active                                                                                                                    |
| **Type**          | Standards Track                                                                                                           |
| **Created**       | 2026-11-12                                                                                                                |
| **Updated**       | 2026-12-10                                                                                                                |
| **Replaces**      | [EP-0194](EP-0194-atomic-algebraic-mixins-and-protocol-composition.md)                                                    |
| **Superseded-By** | —                                                                                                                         |

---

## Abstract

This proposal establishes the permanent, constitutional **Universal Algebraic Protocol Architecture** across `algebrax.algebra`. It reconciles abstract algebra's classical dual nature—the **Signature** $\Sigma$ (operations and arities) versus the **Equational Theory** $E$ (axioms and laws)—within Python's structural typing system (`typing.Protocol` and `@runtime_checkable`).

Synthesizing [EP-0194](EP-0194-atomic-algebraic-mixins-and-protocol-composition.md) and the empirical findings of EXP-0008 (`references/explorations/EXP-0008-equational-theories-and-typeclass-axioms/`), this architecture formalizes three interconnected pillars:

```text
                       Layer 2 Named Protocol
                    (e.g., JordanAlgebra[R, M])
                               │
         ┌─────────────────────┼─────────────────────┐
         ▼                     ▼                     ▼
   [Pillar 1]            [Pillar 2]            [Pillar 3]
Atomic Operational    Layer 1 Law Witness   Canonical Derived
   Capabilities             Mixins              Operations
(HasScale, HasZero,   (LawCommutative,      (jordan_triple,
 HasAdd, HasNeg,      LawJordan)            quadratic_repr)
 HasMul)
```

1. **Pillar 1: Layer 1 Operational Capabilities ($\Sigma$)**: Diamond-free atomic mixins (`HasZero`, `HasAdd`, `HasNeg`, `HasMul`, `HasScale`, `HasBracket`) defining syntactic operations and derived generators (`sub`, `div`, `is_zero`).
2. **Pillar 2: Layer 1 Law Witness Mixins ($E$)**: Zero-runtime-cost marker protocols (`LawCommutative`, `LawAnticommutative`, `LawAssociative`, `LawJordan`, `LawAlternative`, `LawMalcev`, ...) providing default `@property def is_...() -> Literal[True]: return True` implementations directly on each `Law*` mixin (inherited automatically by Layer 2 protocols and concrete Layer 3 classes). This resolves the long-standing "algebraic isomer" blindness where `isinstance(so3, JordanAlgebra)` falsely evaluated to `True`.
3. **Pillar 3: Canonical Characteristic Operations**: Equipping specialized algebras with intrinsic mathematical operators derived directly from their axioms (`associator` on `AlternativeAlgebra`, `jordan_triple` and `quadratic_repr` on `JordanAlgebra`, `jacobian` on `MalcevAlgebra`).

This proposal formally supersedes and canonizes [EP-0194](EP-0194-atomic-algebraic-mixins-and-protocol-composition.md) into the single-digit foundational canon.

---

## Motivation

In Universal Algebra (Birkhoff's variety theorem), an algebraic variety $\mathcal{V} = (\Sigma, E)$ requires both its operations $\Sigma$ and its identities $E$.

In [EP-0194](EP-0194-atomic-algebraic-mixins-and-protocol-composition.md), AlgebraX established the **Law of Flat Protocol Composition**, eliminating deep inheritance diamonds by composing Layer 2 protocols from Layer 1 mixins. While this solved operational MRO diamonds, it left the **Equational Theory ($E$)** unrepresented in the type system:

1. **The Algebraic Isomer Dilemma**:
   `JordanAlgebra`, `AlternativeAlgebra`, and `MalcevAlgebra` all inherited identical bases:
   `(HasScale[R, M], HasZero[M], HasAdd[M], HasNeg[M], HasMul[M], Protocol[R, M])`.
   Similarly, `Ring`, `CommRing`, and `NonAssocRing` shared identical operational signatures.
2. **False-Positive Runtime Collisions**:
   Because `@runtime_checkable` inspects only method names, `isinstance(so_n(3), JordanAlgebra)` evaluated to **`True`** at runtime, conflating an anticommutative Lie algebra $[x, y] = -[y, x]$ with a commutative quantum observable algebra $x \circ y = y \circ x$ satisfying $(x \circ y) \circ x^2 = x \circ (y \circ x^2)$.
3. **Static Type Indistinguishability**:
   Type checkers (`mypy`, `pyright`) treated these distinct mathematical varieties as interchangeable structural types.
4. **Missing Canonical Computational Operators**:
   A user working with an alternative algebra had no direct `associator(x, y, z)` method on the protocol, and a user working with a Jordan algebra had no `jordan_triple(x, y, z)` or quadratic representation $U_x(y)$ operator.

---

## Rationale & Council Alignment

- **🧩 Bertrand Russell (Deductive Soundness & The Theory of Types)**:
  Aligns with Lean 4 Mathlib's `Prop`-valued typeclasses (Baanen 2022) and Axiom's category attributes. Preserves the **Law of Flat Protocol Composition**: Layer 1 Law Mixins inherit only from `Protocol`. Layer 2 Named Protocols inherit only from Layer 1 Mixins and `Protocol`. **Zero diamond inheritance is introduced**.
- **⚖️ Emmy Noether (Symmetry & Invariants)**:
  Restores the algebraic symmetries that govern physical conservation laws. Anticommutativity ($[x, y] = -[y, x]$) and commutativity ($x \circ y = y \circ x$) are now formally distinguishable in the type system.
- **⚡ Claude Shannon (Zero Overhead & Native Carrier Invariance)**:
  Law witnesses are pure virtual properties returning `Literal[True]`. They introduce **zero memory allocations, zero boxing of scalars, and zero wrapper classes**. Concrete Layer 3 classes inherit them statically with **zero extra lines of code**.
- **🔬 Karl Popper (Falsifiability & Automated Oracles)**:
  Bridges directly to `algebrax.verification`: a generic verification runner can inspect `isinstance(struct, LawJordan)` to automatically dispatch `verify_jordan_laws`.
- **💡 Richard Feynman (The Freshman Test & Educational Clarity)**:
  Canonical derived operations (`associator`, `jordan_triple`, `jacobian`) provide immediate pedagogical and practical utility: students and scientists can compute the associator or Jordan triple product directly without manual parenthesis tracking.

---

## Specification

### 1. Pillar 1: Layer 1 Atomic Operational Mixins (`src/algebrax/algebra/_mixins.py`, `src/algebrax/category/_mixins.py` & `src/algebrax/variety/_mixins.py`)

Retains all **31 orthogonal single-principle algebraic capabilities** in `algebrax.algebra._mixins` (shown with their normative PEP 544 positional-only `/` signatures, enforced incrementally via Meta-test 3 in `EP-0003 §2.2`):
- **Arithmetic & Inversion**:
  - `HasZero[V]`: `@property def zero(self) -> V: ...`
  - `HasZeroPred[V]` (extends `HasZero[V]`): `def is_zero(self, a: V, /) -> bool: return a == self.zero` (bonded derived generator)
  - `HasOne[V]`: `@property def one(self) -> V: ...`
  - `HasAdd[V]`: `def add(self, a: V, b: V, /) -> V: ...`
  - `HasNeg[V]` (extends `HasAdd[V]`): `def neg(self, a: V, /) -> V: ...` (bonded derived generator `def sub(self, a: V, b: V, /) -> V: return self.add(a, self.neg(b))`)
  - `HasMul[V]`: `def mul(self, a: V, b: V, /) -> V: ...`
  - `HasInv[V]` (extends `HasMul[V]`): `def inv(self, a: V, /) -> V: ...` (bonded derived generator `def div(self, a: V, b: V, /) -> V: return self.mul(a, self.inv(b))`)
  - `HasScale[R, M]`: `def smul(self, r: R, m: M, /) -> M: ...`
- **Closure, Residuation & Abstract Operations**:
  - `HasStar[V]`: `def star(self, a: V, /) -> V: ...`
  - `HasPlus[V]`: `def plus(self, a: V, /) -> V: ...`
  - `HasConvStar[V]`: `def conv_star(self, a: V, /) -> V: ...`
  - `HasResiduals[V]`: `def ldiv(self, a: V, b: V, /) -> V: ...`, `def rdiv(self, a: V, b: V, /) -> V: ...`
  - `HasOp[V]`: `def op(self, a: V, b: V, /) -> V: ...`
  - `HasIdentity[V]`: `@property def identity(self) -> V: ...`
  - `HasBracket[V]`: `def bracket(self, a: V, b: V, /) -> V: ...`
  - `HasDerivation[V]`: `def diff(self, a: V, var_index: int = 0) -> V: ...`
- **Order, Lattice & Logic**:
  - `HasJoin[V]`: `def join(self, a: V, b: V, /) -> V: ...`
  - `HasMeet[V]`: `def meet(self, a: V, b: V, /) -> V: ...`
  - `HasBounds[V]`: `@property def bot(self) -> V: ...`, `@property def top(self) -> V: ...`
  - `HasComplement[V]`: `def complement(self, a: V, /) -> V: ...`
  - `HasImplication[V]`: `def implies(self, a: V, b: V, /) -> V: ...`
  - `HasOrthocomplement[V]`: `def ortho(self, a: V, /) -> V: ...`
- **Ideals, Generators & Substructures**:
  - `HasContains[V]`: `def contains(self, element: V, /) -> bool: ...`
  - `HasReduce[V]`: `def reduce(self, element: V, /) -> V: ...`
  - `HasGenerator[V]`: `@property def generator(self) -> V: ...`
  - `HasBasis[V]`: `@property def basis(self) -> tuple[V, ...]: ...`
- **Coalgebras, Hopf Algebras & Normed/Inner-Product Spaces**:
  - `HasCoproduct[C]`, `HasCounit[R, C]`, `HasAntipode[H]`, `HasNorm[V]`, `HasInner[R, V]`.

And the orthogonal single-principle **categorical capabilities** (`algebrax.category._mixins`, enacted in [EP-0208](EP-0208-categorical-type-theory-and-homotopy-groupoids.md)):
- `HasQuiver[Obj, Mor]`: `def source(self, f: Mor, /) -> Obj: ...`, `def target(self, f: Mor, /) -> Obj: ...`
- `HasCatId[Obj, Mor]`: `def id(self, x: Obj, /) -> Mor: ...`
- `HasCompose[Mor]`: `def compose(self, f: Mor, g: Mor, /) -> Mor: ...`
- `HasMorInv[Mor]`: `def inv(self, morphism: Mor, /) -> Mor: ...`
- `HasTerminal[Obj]`: `@property def terminal(self) -> Obj: ...`
- `HasProducts[Obj, Mor]`: `def product(self, a: Obj, b: Obj, /) -> Obj: ...`, `proj1`, `proj2`, `pair`
- `HasExponentials[Obj, Mor]`: `def exponential(self, base: Obj, exp: Obj, /) -> Obj: ...`, `eval_mor`, `curry`, `uncurry`
- `HasMapObj[Obj, Obj_co]`: `def map_obj(self, x: Obj, /) -> Obj_co: ...`
- `HasMapMor[Mor, Mor_co]`: `def map_mor(self, f: Mor, /) -> Mor_co: ...`

And the **geometric variety capabilities** (`algebrax.variety._mixins`): `HasPointLocus[P]`, `HasDimension`, `HasCoordinateRing[V]`, and `HasTangentLocus[V]`, composing flatly into `GeometricVariety` and `SmoothableVariety`.

These compose into flat Layer-2 categorical protocols (`Quiver`, `Category`, `Groupoid`, `CartesianCategory`, `CartesianClosedCategory`, `Functor`) and geometric protocols with zero Layer-2-to-Layer-2 inheritance.

*PEP 544 Positional-Only Mandate*: All operational parameters on Layer-1 `Has*` methods (e.g., `def add(self, a: V, b: V, /) -> V: ...`, `def smul(self, r: R, m: M, /) -> M: ...`) must be positional-only (`/`) so conforming structures can use domain-natural parameter names (such as `x, y` or `u, v`) without violating static structural assignability.

---

### 2. Pillar 2: Layer 1 Law Witness Mixins (`src/algebrax/algebra/_mixins.py`)

Equational and order axioms are modeled as zero-cost, `@runtime_checkable` marker protocols. Each `Law*` mixin provides its own default `@property def is_...(self) -> Literal[True]: return True` implementation directly, eliminating boilerplate on Layer-2 protocols and Layer-3 classes.

The complete live catalog of **19 Layer-1 `Law*` mixins** in `src/algebrax/algebra/_mixins.py`:

| Law Witness Mixin | Property (`Literal[True]`) | Axiom / Equational Identity |
|:---|:---|:---|
| `LawCommutative` | `is_commutative` | Multiplicative/binary commutativity ($a \cdot b = b \cdot a$) |
| `LawAnticommutative` | `is_anticommutative` | Skew-symmetry ($[a, b] = -[b, a]$) |
| `LawAssociative` | `is_associative` | Multiplicative associativity ($(a \cdot b) \cdot c = a \cdot (b \cdot c)$) |
| `LawAddAssociative` | `is_add_associative` | Additive associativity ($(a + b) + c = a + (b + c)$) |
| `LawAddCommutative` | `is_add_commutative` | Additive commutativity ($a + b = b + a$) |
| `LawJordan` | `is_jordan` | Jordan identity ($(a \circ b) \circ a^2 = a \circ (b \circ a^2)$) |
| `LawAlternative` | `is_alternative` | Artin alternativity ($(a \cdot a) \cdot b = a \cdot (a \cdot b)$ and $(b \cdot a) \cdot a = b \cdot (a \cdot a)$) |
| `LawMalcev` | `is_malcev` | Malcev identity ($J(x, y, x \cdot z) = J(x, y, z) \cdot x$) |
| `LawLie` | `is_lie` | Jacobi identity ($[[x, y], z] + [[y, z], x] + [[z, x], y] = \mathbf{0}$) |
| `LawIdempotent` | `is_idempotent` | Additive idempotence ($a \oplus a = a$) |
| `LawModular` | `is_modular_law` | Lattice modularity ($a \le c \implies a \vee (b \wedge c) = (a \vee b) \wedge c$) |
| `LawDistributive` | `is_distributive_law` | Lattice distributivity ($a \wedge (b \vee c) = (a \wedge b) \vee (a \wedge c)$) |
| `LawComplemented` | `is_complemented_law` | Lattice complementation ($a \vee \neg a = \top$ and $a \wedge \neg a = \bot$) |
| `LawOrthomodular` | `is_orthomodular_law` | Orthomodular law ($a \le b \implies b = a \vee (a^\perp \wedge b)$) |
| `LawComplete` | `is_complete_law` | Completeness (all subsets admit $\bigvee S$ and $\bigwedge S$) |
| `LawTotalInv` | `is_total_inv` | Total multiplicative inversion ($\forall a \in V,\, a \cdot a^{-1} = a^{-1} \cdot a = \mathbf{1}$) |
| `LawFlexible` | `is_flexible` | Flexibility identity ($(a \cdot b) \cdot a = a \cdot (b \cdot a)$) |
| `LawMoufang` | `is_moufang` | Left, right, and middle Moufang identities |
| `LawCocommutative` | `is_cocommutative` | Coalgebraic cocommutativity ($\tau \circ \Delta = \Delta$) |

---

### 3. Pillar 3: Flat Layer 2 Protocol Composition with Canonical Derived Operations

Layer 2 Named Protocols compose Layer 1 Operational Mixins (using bonded bases like `HasNeg` without redundant `HasAdd`) and Layer 1 Law Witness Mixins, adding Pillar-3 canonical mathematical derived operators:

#### 3.1 Non-Associative & Quantum Algebras (`_non_assoc.py`)
```python
@runtime_checkable
class JordanAlgebra(
    HasScale[R, M], HasZero[M], HasNeg[M], HasMul[M],
    LawAddAssociative, LawAddCommutative, LawCommutative, LawJordan,
    Protocol[R, M],
):
    def jordan_triple(self, x: M, y: M, z: M) -> M:
        r"""Jordan triple product $\{x, y, z\} = (x \circ y) \circ z + x \circ (y \circ z) - y \circ (x \circ z)$."""
        xy_z = self.mul(self.mul(x, y), z)
        x_yz = self.mul(x, self.mul(y, z))
        y_xz = self.mul(y, self.mul(x, z))
        return self.add(self.add(xy_z, x_yz), self.neg(y_xz))

    def quadratic_repr(self, x: M, y: M) -> M:
        r"""Quadratic representation operator $U_x(y) = 2 x \circ (x \circ y) - x^2 \circ y$."""
        x_xy = self.mul(x, self.mul(x, y))
        two_x_xy = self.add(x_xy, x_xy)
        x2_y = self.mul(self.mul(x, x), y)
        return self.add(two_x_xy, self.neg(x2_y))


@runtime_checkable
class AlternativeAlgebra(
    HasScale[R, M], HasZero[M], HasNeg[M], HasMul[M],
    LawAddAssociative, LawAddCommutative, LawAlternative,
    Protocol[R, M],
):
    def associator(self, x: M, y: M, z: M) -> M:
        r"""Associator $[x, y, z] = (x \cdot y) \cdot z - x \cdot (y \cdot z)$."""
        xy_z = self.mul(self.mul(x, y), z)
        x_yz = self.mul(x, self.mul(y, z))
        return self.add(xy_z, self.neg(x_yz))


@runtime_checkable
class MalcevAlgebra(
    HasScale[R, M], HasZero[M], HasNeg[M], HasMul[M],
    LawAddAssociative, LawAddCommutative, LawAnticommutative, LawMalcev,
    Protocol[R, M],
):
    def jacobian(self, x: M, y: M, z: M) -> M:
        r"""Jacobian operator $J(x, y, z) = (x \cdot y) \cdot z + (y \cdot z) \cdot x + (z \cdot x) \cdot y$."""
        xy_z = self.mul(self.mul(x, y), z)
        yz_x = self.mul(self.mul(y, z), x)
        zx_y = self.mul(self.mul(z, x), y)
        return self.add(self.add(xy_z, yz_x), zx_y)
```

#### 3.2 Rings & Commutative Rings (`_ring.py`)
```python
@runtime_checkable
class Ring(
    HasZero[V], HasNeg[V], HasOne[V], HasMul[V],
    LawAddAssociative, LawAddCommutative, LawAssociative,
    Protocol[V],
):
    # `is_add_associative`, `is_add_commutative`, and `is_associative` default to Literal[True]
    # on their respective Law* mixins in `_mixins.py`.
    ...


@runtime_checkable
class CommRing(
    HasZero[V], HasNeg[V], HasOne[V], HasMul[V],
    LawAddAssociative, LawAddCommutative, LawAssociative, LawCommutative,
    Protocol[V],
):
    ...
```

#### 3.3 Semirings, Star Semirings & Kleene Algebras (`_semiring.py`)
To preserve true algebraic subtyping ($\text{Semiring} \subset \text{Ring} \subset \text{Field}$) and bare 4-method duck-typing, `Semiring` defines pure rig operations (`{'zero', 'one', 'add', 'mul'}`) without requiring Kleene closure or `Law*` witnesses. Specialized semiring protocols witness their additive/multiplicative monoid laws (`LawAddAssociative`, `LawAddCommutative`, `LawAssociative`) alongside their defining axioms (`EP-0197`, `EP-0269`):
- `Semiring[V]`: $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot \rangle$ (`HasZero`, `HasAdd`, `HasOne`, `HasMul`) — minimal duck-typing surface
- `CommSemiring[V]`: `Semiring` signature + `LawAddAssociative`, `LawAddCommutative`, `LawAssociative`, `LawCommutative`
- `StarSemiring[V]`: $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot, ^*, ^+ \rangle$ (`HasZero`, `HasAdd`, `HasOne`, `HasMul`, `HasStar`, `HasPlus`, `LawAddAssociative`, `LawAddCommutative`, `LawAssociative`)
- `KleeneAlgebra[V]`: $\langle V, \mathbf{0}, +, \mathbf{1}, \cdot, ^*, ^+ \rangle$ with $a \oplus a = a$ (`StarSemiring` signature + `LawIdempotent`)

---

### 4. Zero Boilerplate for Layer 3 Concrete Implementations

Because concrete Layer 3 classes nominally inherit from their primary Layer 2 protocol (as required by EP-0194):
```python
class SymmetricMatrixJordanAlgebra(JordanAlgebra[float, SparseMatrix[Any, float]]):
    ...
```
`SymmetricMatrixJordanAlgebra` automatically inherits `is_commutative = True`, `is_jordan = True`, `jordan_triple(...)`, and `quadratic_repr(...)` **with zero lines of extra code**.

At runtime:
```python
jordan = SymmetricMatrixJordanAlgebra()
assert isinstance(jordan, JordanAlgebra)
assert isinstance(jordan, LawJordan)
assert isinstance(jordan, LawCommutative)

lie_so3 = so_n(3)
assert isinstance(lie_so3, LawLie)
assert isinstance(lie_so3, LawAnticommutative)
assert not isinstance(lie_so3, JordanAlgebra)  # Correctly False!
assert not isinstance(lie_so3, LawCommutative) # Correctly False!
```

---

### 5. Multi-Sorted Parameter Ordering Constraint

All two-sorted protocols using `HasScale` (`Semimodule`, `Module`, `VectorSpace`, `NormedSpace`, `InnerProductSpace`, `Coalgebra`, `Bialgebra`, `HopfAlgebra`, `NonAssocAlgebra`, `JordanAlgebra`, `AlternativeAlgebra`, `MalcevAlgebra`, `PoissonAlgebra`, `Algebra`) must place `HasScale[R, ...]` first in their base tuple alongside explicit `Protocol[R, ...]`. This guarantees that `cls.__parameters__` evaluates strictly to `(R, M)` / `(R, V)` / `(R, C)` (enforced in CI by Meta-test 2 in `EP-0003 §2.2`):

```python
assert JordanAlgebra.__parameters__ == (R, M)
```

---

### 6. Constitutional Protocol Governance Rules

The following normative protocol rules govern all new work and are enforced continuously in CI via `EP-0003 §2.2` (with legacy debt tracked in shrinking exact-equality allowlists):

1. **Constructive Honesty & Minimal Defining Data**:
   As mandated in `EP-0001`, every Layer-3 constructor claiming a Layer-2 protocol $P$ must validate $P$'s mathematical preconditions in `__init__` (`isinstance`, non-`bool`, finiteness, domain bounds) and accept only the minimal independent defining data determining the structure.
2. **Scalar Centrality & Strict Semiring / Ring / Algebra Stratification**:
   Never conflate subtraction-free semirings, non-commutative rings, and bilinear algebras:
   - `*Semiring` constructions accept `Semiring`; `*Ring` constructions accept `Ring`.
   - Concrete constructors and verifiers for `Algebra[R, M]`, `NonAssocAlgebra[R, M]`, and `MonoidAlgebra` **must** require commutative scalars (`CommRing[R]`) so scalar centrality $r \cdot (a \cdot b) = (r \cdot a) \cdot b = a \cdot (r \cdot b)$ holds.
   - Non-unital quotients must never inherit `HasOne`.
3. **Protocol Purity, Positional-Only Parameters (`/`) & Zero Appeasement Unions**:
   - Layer-1 and Layer-2 `@runtime_checkable` protocols must contain **only** operational capabilities (`Has*`), `Law*` witnesses, and Pillar-3 pure mathematical derived operations—never `_repr_html_`, `_repr_latex_`, registry/factory classmethods, custom `__subclasshook__`, `__protocol_attrs__` monkey-patches, or upward/lazy imports of `display` or Layer-3 modules.
   - All operational protocol parameters must be positional-only (`/`) per PEP 544.
   - Never mask protocol impurity with mathematically redundant union types (e.g., `Semiring[V] | Ring[V]`: every `Ring` is already a `Semiring` when `Semiring` is pure).
4. **Complete Isomer Disambiguation, Non-Inferable Lawless Isomers & Zero Silent Duck-Fallbacks**:
   - Every distinct mathematical variety (`CommMonoid`, `Ideal` / `LeftIdeal` / `RightIdeal` vs `LieIdeal`, specialized morphisms) must be distinguishable via `Law*` or structural capability mixins. Until remaining lawless isomers (`Semigroup`, `Band`, `CommMonoid`, `AddCommMonoid`, `OpCommMonoid`, `VectorSpace`, `AddSemigroup`, `OpSemigroup`, `Quasigroup`) receive complete witnesses, `algebrax.registry._non_inferable_protocols()` explicitly blocks structural inference outside nominal MRO.
   - Concrete implementations must never silently fall back to Python unary `-c`, raw `== zero` bypassing `make_zero_predicate` (`algebrax.converters`), `type(zero)(1)`, or `getattr(..., None)`.
   - Standardize constructor parameter names across the codebase: `coeff_semiring` (`Semiring`), `coeff_ring` (`Ring`/`CommRing` for polynomials, monoid algebras, and ideals), `field` (`Field`), and `base_ring` / `ambient_ring` (quotient structures).
5. **Functorial Views Over Inheritance Bloat**:
   When a single carrier admits multiple canonical *derived* algebraic structures whose operations or axioms collide under inheritance (e.g., associative `Ring` $\to$ commutator Lie ring / `LieAlgebra` $A^-$, special `JordanAlgebra` $A^+$ when $2 \in R^\times$, opposite ring $A^{\mathrm{op}}$, additive vs. multiplicative monoids; idempotent `Semiring` $\to$ natural-order `Poset`; `BooleanAlgebra` $\to$ Boolean `Ring`), manifest them via **stateless, zero-element-boxing functorial view constructors** (`EP-0006`) and document them under AMDS `Induced Aspects:` (`EP-0002`)—never by polluting Layer-2 protocols with conversion methods or mutating dynamic instance flags (`self.is_lie = True`).

---

## Backwards Compatibility

1. **Non-Breaking Runtime Behavior**: Existing code calling `.zero`, `.add`, `.mul`, `.smul`, etc., continues to operate with identical semantics and performance.
2. **Replaces EP-0194**: All specifications from `EP-0194` (the Law of Flat Protocol Composition, atomic mixin definitions, and generic parameter ordering) are preserved and elevated to foundational canon status in `EP-0005`.

---

## How to Teach This / Documentation Plan

- **Guide Update**: `docs/guide/algebra/modules_and_vector_spaces.md` is updated to highlight the 3-pillar model (Capabilities, Law Witnesses, and Canonical Operations).
- **Interactive Verification**: Property tests and notebook tutorials demonstrate how `isinstance(obj, LawJordan)` enables automated verification dispatch.

---

## Reference Implementation

- **Research Compendium & Prototype**: `references/explorations/EXP-0008-equational-theories-and-typeclass-axioms/README.md` and `references/explorations/EXP-0008-equational-theories-and-typeclass-axioms/sources/prototype_axioms.py`.
- **Core Modules**: `src/algebrax/algebra/_mixins.py`, `_non_assoc.py`, `_ring.py`, `_group.py`.
- **Precedent & Hardening Proposals**:
  - [`docs/proposals/EP-0194-atomic-algebraic-mixins-and-protocol-composition.md`](EP-0194-atomic-algebraic-mixins-and-protocol-composition.md)
  - [`docs/proposals/EP-0250-protocol-integrity-law-witnesses-and-algebraic-soundness.md`](EP-0250-protocol-integrity-law-witnesses-and-algebraic-soundness.md) (Phase 8.5 protocol-integrity & law-witness enforcement)
  - [`docs/proposals/EP-0269-algebraic-hierarchy-protocol-integrity-and-law-witness-soundness.md`](EP-0269-algebraic-hierarchy-protocol-integrity-and-law-witness-soundness.md) (Bonded default-method mixins & complete additive/multiplicative `Law*` witnesses across Layer-2 protocols)

---

## Rejected Ideas

1. **Relying Exclusively on Docstrings for Mathematical Axioms**:
   *Rejected*: Leaves static type checkers and `@runtime_checkable` blind to equational identities, leading to false-positive collisions (`isinstance(so3, JordanAlgebra) == True`).
2. **Deep Chained Nominal Protocol Inheritance**:
   *Rejected*: Introduces exponential MRO diamonds and inter-module coupling. The Law of Flat Protocol Composition is non-negotiable.
3. **Heavy Runtime Proof Objects**:
   *Rejected*: Storing proof instances or AST objects at runtime violates the Shannon Zero-Overhead Carrier Invariant. Marker properties returning `Literal[True]` resolve in nanoseconds with zero heap allocation.
4. **Adding Conversion Methods (`as_lie()`, `opposite()`) Directly to Layer-2 Protocols**:
   *Rejected*: Violates Protocol Purity and introduces circular imports across `_ring.py`, `_non_assoc.py`, `_lattice.py`, and `category/`. Stateless functorial views (`EP-0006`) achieve the same expressiveness with zero protocol pollution.

---

## Open Questions

None. The prototype has been verified, benchmarked, and reviewed by the Grand Council.

---

## Change Log

- **2026-11-01**: Authored initial flat mixin composition proposal as EP-0194.
- **2026-11-12**: Unified with EXP-0008 findings (Law Witnesses & Canonical Operations) and elevated to foundational canon as EP-0005.
- **2026-11-26**: Cross-referenced Phase 8.5 protocol-integrity and law-witness enforcement (`EP-0250`) and promoted to `Active` status as living foundational canon.
- **2026-12-07**: Synced with `EP-0269` — bonded Layer-1 default-method mixins (`HasZeroPred(HasZero)`, `HasNeg(HasAdd)`, `HasInv(HasMul)`) and complete additive/multiplicative `Law*` witnesses across Layer-2 protocols while preserving minimal bare duck-typing on `Semiring`.
- **2026-12-10**: Synced Pillar 2 with all 19 live `Law*` mixins in `_mixins.py`, cleaned Pillar 3 bonded-mixin examples, and added §6 constitutional protocol governance rules (positional-only `/`, protocol purity, scalar centrality & stratification, zero appeasement unions, non-inferable lawless isomer tracking, and functorial views), originating from `EXP-0020`.
