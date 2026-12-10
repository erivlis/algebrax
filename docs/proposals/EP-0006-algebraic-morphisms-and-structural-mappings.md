---
title: "EP-0006: Morphisms, Homomorphisms & Structural Mappings"
description: "Establishes universal structure-preserving mappings across AlgebraX: algebraic homomorphisms (groups, rings, modules, Lie), categorical arrows and functors, and natural dualities."
icon: lucide/arrow-right-left
status: active
---

# EP-0006: Morphisms, Homomorphisms & Structural Mappings

| Field             | Value                                                                             |
|:------------------|:----------------------------------------------------------------------------------|
| **EP**            | 0006                                                                              |
| **Title**         | Morphisms, Homomorphisms & Structural Mappings                                     |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                       |
| **Sponsor**       | The Grand Council                                                                 |
| **Delegate**      | ⚖️ Emmy Noether (Invariants & Duality) & 🧭 The Explorer (Categorical Arrows)      |
| **Status**        | Active                                                                            |
| **Type**          | Standards Track                                                                   |
| **Created**       | 2026-11-12                                                                        |
| **Updated**       | 2026-12-10                                                                        |
| **Replaces**      | [EP-0201](EP-0201-algebraic-homomorphisms-ideals-quotients.md) (Morphisms Spec)   |
| **Superseded-By** | —                                                                                 |

---

## Abstract

In modern mathematics, objects alone do not define a theory; **arrows (morphisms) between objects govern the structure**. As mandated by [EP-0001](EP-0001-mathematical-manifesto-core-invariants-and-foundational-canon.md), AlgebraX treats structure-preserving mappings as first-class mathematical entities alongside objects.

This proposal establishes the universal **Morphism & Homomorphism Architecture** of AlgebraX:
1. **Algebraic Homomorphisms (`algebrax.algebra._homomorphisms`)**:
   - `Homomorphism[Dom, Cod]`: Base callable protocol for maps between carriers $\phi: \mathrm{Dom} \to \mathrm{Cod}$.
   - `GroupHom[Dom, Cod]`: Group homomorphisms preserving binary product and identity ($\phi(a \cdot b) = \phi(a) \cdot \phi(b)$).
   - `RingHom[Dom, Cod]`: Unital ring homomorphisms preserving addition, multiplication, zero, and one.
   - `LinearMap[R, Dom, Cod]`: Module and vector space homomorphisms preserving linear combinations ($\phi(r \cdot u + v) = r \cdot \phi(u) + \phi(v)$).
   - `LieAlgebraHom[Dom, Cod]`: Commutator-preserving maps ($\phi([x, y]) = [\phi(x), \phi(y)]$).
   - `CallableHomomorphism[Dom, Cod]`: Composable arrow abstraction providing $(\phi_2 \circ \phi_1)(x)$.
2. **Categorical Morphisms & Functors (`algebrax.category`)**:
   - `Category[Obj, Mor]`: Small categories with identities and associative composition.
   - `Functor[Obj, Mor, Obj_co, Mor_co]`: Structure-preserving maps between categories assigning objects to objects and arrows to arrows.
   - `OppositeCategory`: Dualization functor $\mathbf{C}^\mathrm{op}$.
   - Matrix categories $\mathbf{Mat}(S)$, Kleisli monadic arrows $f: A \to T(B)$, and Kan extensions.
3. **Morphism Verification Oracles (`algebrax.verification`)**:
   - Automated testing oracles: `verify_ring_homomorphism_laws`, `verify_category_laws`, `verify_functor_laws`.

---

## Motivation

Earlier phases of AlgebraX treated mathematical operations primarily within isolated structures (e.g. multiplying elements within a single group or ring). However, computational mathematics frequently demands **translating between structures**:

1. **Change of Base & Embeddings**: Embedding integers into rationals ($\mathbb{Z} \hookrightarrow \mathbb{Q}$), modular reductions ($\mathbb{Z} \twoheadrightarrow \mathbb{Z}/n\mathbb{Z}$), or complex embeddings into real $2 \times 2$ matrices.
2. **Linear Representations**: Mapping abstract group or Lie elements into matrix linear transformations ($\rho: G \to \mathrm{GL}(V)$).
3. **Dualities & Adjunctions**: Mapping cochain complexes to chain complexes via matrix transposes, and composing effectful probabilistic pipelines via Kleisli monads.

Without a unified morphism protocol standard, functions mapping between algebras were implemented as arbitrary Python callables without type-checked preservation laws or composition operators.

---

## Rationale & Council Alignment

- **⚖️ Emmy Noether (Symmetry, Morphisms & Conserved Quantities)**:
  The first isomorphism theorem ($\mathrm{Dom}/\ker(\phi) \cong \mathrm{im}(\phi)$) is the cornerstone of modern algebra. Structure is conserved under homomorphism.
- **🧭 The Explorer (Arrows, Categories & Compositionality)**:
  Category theory teaches that an object is entirely characterized by its incoming and outgoing arrows (the Yoneda lemma). Providing first-class morphisms unlocks functorial constructions across all domains.
- **🧩 Bertrand Russell (Type Safety & Variance)**:
  `Homomorphism[Dom, Cod]` uses strict variance annotations: contravariant domain `Dom` and covariant codomain `Cod`, matching mathematical function space typing $\mathrm{Hom}(A, B)$.
- **⚡ Claude Shannon (Zero Boxing Overhead)**:
  Homomorphisms are callable protocols. Any plain Python function or lambda `lambda x: ...` satisfies `Homomorphism[Dom, Cod]` without needing to be wrapped in a container class.

---

## Specification

### 1. Algebraic Homomorphisms (`src/algebrax/algebra/_homomorphisms.py`)

The normative callable protocol contract (with PEP 544 positional-only `/` parameters and specialized morphism marker disambiguation enforced incrementally via Meta-test 3 in `EP-0003 §2.2`):

```python
from collections.abc import Callable
from typing import Generic, Protocol, TypeVar, runtime_checkable

Dom = TypeVar('Dom', contravariant=True)
Cod = TypeVar('Cod', covariant=True)
R = TypeVar('R')
V = TypeVar('V')
W = TypeVar('W')
K = TypeVar('K')


@runtime_checkable
class Homomorphism(Protocol[Dom, Cod]):
    r"""Base duck-typed protocol for any mathematical mapping $\phi: \mathrm{Dom} \to \mathrm{Cod}$."""
    def __call__(self, x: Dom, /) -> Cod: ...


@runtime_checkable
class GroupHom(Protocol[Dom, Cod]):
    r"""Group homomorphism $\phi: G_1 \to G_2$ preserving group multiplication and identity.

    Target refinement (§1.1): carries a nominal preservation marker distinguishing
    it from arbitrary bare callables and from other morphism varieties.
    """
    def __call__(self, x: Dom, /) -> Cod: ...


@runtime_checkable
class RingHom(Protocol[Dom, Cod]):
    r"""Unital ring homomorphism $\phi: R_1 \to R_2$ preserving addition, multiplication, 0, and 1.

    Target refinement (§1.1): carries a nominal preservation marker distinguishing
    it from arbitrary bare callables and from other morphism varieties.
    """
    def __call__(self, x: Dom, /) -> Cod: ...


@runtime_checkable
class LinearMap(Protocol[R, Dom, Cod]):
    r"""Linear map $\phi: V \to W$ over scalar ring/field $R$ preserving addition and scalar multiplication.

    Target refinement (§1.1): carries a nominal preservation marker and binds
    the scalar structure $R$ rather than leaving $R$ as an unused phantom parameter.
    """
    def __call__(self, x: Dom, /) -> Cod: ...


@runtime_checkable
class LieAlgebraHom(Protocol[Dom, Cod]):
    r"""Lie algebra homomorphism $\phi: \mathfrak{g}_1 \to \mathfrak{g}_2$ preserving Lie brackets.

    Target refinement (§1.1): carries a nominal preservation marker distinguishing
    it from arbitrary bare callables and from other morphism varieties.
    """
    def __call__(self, x: Dom, /) -> Cod: ...


class CallableHomomorphism(Homomorphism[V, W], Generic[V, W]):
    r"""Composable homomorphism wrapper supporting arrow composition $\phi_2 \circ \phi_1$."""
    def __init__(self, fn: Callable[[V], W]) -> None:
        self._fn = fn

    def __call__(self, x: V, /) -> W:
        return self._fn(x)

    def compose(self, other: Homomorphism[K, V]) -> CallableHomomorphism[K, W]:
        return CallableHomomorphism(lambda x: self._fn(other(x)))
```

#### 1.1 Positional-Only Callability, Variance & Morphism Isomer Disambiguation
- **Positional-Only `__call__`**: Per PEP 544, `__call__(self, x: Dom, /) -> Cod` uses a positional-only parameter `/` so any plain callable (`lambda val: ...`, `float`, `def phi(a): ...`) conforms structurally under strict static type checkers regardless of parameter name (tracked by Meta-test 3's shrinking Wave B allowlist).
- **Variance Alignment**: `Homomorphism[Dom, Cod]` is contravariant in `Dom` and covariant in `Cod` ($\mathrm{Hom}(A, B)$). `CallableHomomorphism[V, W]` uses invariant `V, W` because `compose` exposes `V` in both contravariant and covariant positions.
- **Morphism Isomer Disambiguation**: Bare `Homomorphism[Dom, Cod]` intentionally preserves duck-typed compatibility with plain Python callables. Specialized morphism varieties (`GroupHom`, `RingHom`, `LinearMap`, `LieAlgebraHom`) must **not** remain structurally indistinguishable isomers at runtime or in static typing; as morphism hardening lands, specialized morphism protocols carry explicit preservation markers (and non-phantom scalar bindings for `LinearMap`) distinguishing them from arbitrary callables and from each other.

---

### 2. Categorical Morphisms & Functors (`src/algebrax/category/`)

Per `EP-0005`'s Law of Flat Protocol Composition, `Category` and `Functor` in `src/algebrax/category/core.py` compose flatly from Layer-1 categorical mixins (`src/algebrax/category/_mixins.py`), with `Category.compose(f, g)` following **diagrammatic order** ($f$ followed by $g$, i.e. $g \circ f$, matching `OppositeCategory` and `verify_category_laws`):

```python
@runtime_checkable
class Category(
    HasQuiver[Obj, Mor],
    HasCatId[Obj, Mor],
    HasCompose[Mor],
    Protocol[Obj, Mor],
):
    r"""A small category $\mathcal{C} = \langle \mathrm{Obj}, \mathrm{Hom}, \mathrm{id}, \circ \rangle$.

    `compose(f, g)` denotes diagrammatic composition $f ; g = g \circ f$
    (requiring `target(f) == source(g)`).
    """


@runtime_checkable
class Functor(
    HasMapObj[Obj, Obj_co],
    HasMapMor[Mor, Mor_co],
    Protocol[Obj, Mor, Obj_co, Mor_co],
):
    r"""A covariant functor $F: \mathcal{C} \to \mathcal{D}$ mapping objects and morphisms."""
```

#### 2.1 Stateless Forgetful & Structural View Functors
When a single carrier admits multiple canonical *derived* algebraic structures whose operations or axioms would collide under inheritance, AlgebraX manifests them as **stateless, zero-element-boxing functorial views** (matching Mathlib's `Additive`, `Multiplicative`, `MulOpposite`, `LieRing.ofAssociativeRing` and AlgebraX's existing `OppositeCategory` and `FinitePoset.dual()`).

The following table specifies the **target canonical functorial view constructors** (scheduled for dedicated view-layer implementation alongside the Layer-2 `LieAlgebra` protocol):

| Target View Constructor | Source Category | Target Derived Aspect | Derived Law / Operation |
|:---|:---|:---|:---|
| `as_lie_algebra(ring_or_alg)` | Associative `Ring` (Lie ring, $\mathbb{Z}$-action) or associative $R$-`Algebra` | Commutator Lie ring / `LieAlgebra` $A^-$ | $[a, b] = ab - ba$ |
| `as_jordan_algebra(alg)` | Associative $R$-`Algebra` with $2 \in R^\times$ (e.g., field of $\operatorname{char} \neq 2$) | Special `JordanAlgebra` $A^+$ | $a \circ b = \tfrac{1}{2}(ab + ba)$ |
| `opposite_ring(ring)` | Associative `Ring` | Opposite `Ring` $A^{\mathrm{op}}$ | $a \cdot_{\mathrm{op}} b = ba$ |
| `additive_monoid(sr)` / `multiplicative_monoid(sr)` | `Semiring` / `Ring` | `AddCommMonoid` / `Monoid` | Explicit forgetful monoid selection |
| `natural_order(idempotent_sr)` | Idempotent `Semiring` | `JoinSemilattice` / `Poset` | $a \le b \iff a \oplus b = b$ |
| `as_boolean_ring(ba)` | `BooleanAlgebra` | Boolean `CommRing` | $a + b = a \triangle b$, $a \cdot b = a \wedge b$ |

One stateless adapter instance wraps the *structure*—elements remain 100% unboxed native Python carriers (`EP-0004`), and Layer-2 protocols remain free of conversion methods (`EP-0005`).

---

### 3. Falsifiability & Verification Oracles (`src/algebrax/verification/`)

Verification oracles test whether any callable mapping (`Homomorphism[Dom, Cod]`, including plain functions or `CallableHomomorphism`) empirically satisfies the preservation laws of a target morphism variety:

```python
from fractions import Fraction

from algebrax.algebra import StandardField
from algebrax.verification import verify_ring_homomorphism_laws

# Verify canonical field embedding phi: Q -> R satisfies all unital ring homomorphism laws
res = verify_ring_homomorphism_laws(
    hom=float,
    ring_dom=StandardField(Fraction),
    ring_cod=StandardField(float),
    samples=[Fraction(0), Fraction(1), Fraction(-1, 2), Fraction(3, 4)],
)
assert all(res.values())
```

---

## Backwards Compatibility

1. **Non-Breaking**: Extends the existing `algebrax.algebra._homomorphisms` and `algebrax.category` APIs without breaking any call signatures.
2. **Elevates EP-0201**: The morphism specifications from `EP-0201` are elevated and canonized as `EP-0006`.

---

## How to Teach This / Documentation Plan

- **Guide**: `docs/guide/category/` and `docs/guide/algebra/` document homomorphisms, change of base, and representation maps.
- **Notebooks**: Interactive examples in `recipes/categorical_kleisli_monads.ipynb` demonstrate morphism composition and string diagrams.

---

## Reference Implementation

- **Homomorphism Modules**: `src/algebrax/algebra/_homomorphisms.py`.
- **Category Modules**: `src/algebrax/category/core.py` and `src/algebrax/category/_mixins.py`.
- **Verification Engine**: `src/algebrax/verification/`.

---

## Rejected Ideas

1. **Requiring Every Function to Subclass a Heavy Morphism Base Class**:
   *Rejected*: Violates Pythonic duck-typing and the Shannon Invariant. Pure lambdas and callables satisfy `Homomorphism[Dom, Cod]` naturally.

---

## Open Questions

None. The morphism and category protocols have been verified across algebra, topology, and enriched matrices.

---

## Change Log

- **2026-10-27**: Morphisms introduced in EP-0201.
- **2026-11-12**: Unified and elevated to single-digit foundational canon as EP-0006.
- **2026-11-26**: Promoted to `Active` status as living foundational canon and updated `src/algebrax/verification/` reference.
- **2026-12-10**: Codified PEP 544 positional-only `/` on `__call__`, `Category`, and `Functor`, Morphism Isomer Disambiguation & `CallableHomomorphism` variance alignment, and §2.1 Stateless Forgetful & Structural View Functors; replaced nonexistent `IntegerField()` in §3 with `StandardField(Fraction)` $\hookrightarrow$ `StandardField(float)` (originating from `EXP-0020`).
