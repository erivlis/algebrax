---
title: "EP-0269: Algebraic Hierarchy Protocol Integrity & Law-Witness Soundness"
description: "Close additive/multiplicative law-witness gaps across Layer-2 algebraic protocols, bond fragile default-method mixins to their prerequisite capabilities, and preserve bare duck-typing on Semiring."
icon: lucide/scale
status: final
---

# EP-0269: Algebraic Hierarchy Protocol Integrity & Law-Witness Soundness

| Field             | Value                                                                              |
|:------------------|:-----------------------------------------------------------------------------------|
| **EP**            | 0269                                                                               |
| **Title**         | Algebraic Hierarchy Protocol Integrity & Law-Witness Soundness                     |
| **Author**        | AlgebraX Author                                                                    |
| **Sponsor**       | Core Maintainers                                                                   |
| **Delegate**      | ⚖️ Noether (Symmetry) & 🧩 Russell (Consistency)                                   |
| **Status**        | Final                                                                              |
| **Type**          | Standards Track                                                                    |
| **Created**       | 2026-12-04                                                                         |
| **Updated**       | 2026-12-07                                                                         |
| **Replaces**      | —                                                                                  |
| **Superseded-By** | —                                                                                  |

---

## Abstract

AlgebraX documents its Layer-1 mixins (`HasZero`, `HasAdd`, `HasMul`, …) and Layer-2 protocols (`Semiring`, `Ring`, `Field`, `Module`, `Algebra`, `Quantale`, …) with precise algebraic signatures and equational laws ([EP-0005](EP-0005-universal-algebraic-protocol-architecture.md)). An empirical structural audit uncovered two concrete protocol soundness gaps:

1. **Missing additive and multiplicative `Law*` witnesses across Layer-2 protocols**: `CommSemiring`, `StarSemiring`, `KleeneAlgebra`, `ActionAlgebra`, `NonAssocRing`, `Ring`, `CommRing`, `DivisionRing`, `Field`, `Semimodule`, `Module`, `VectorSpace`, `NonAssocAlgebra`, `Algebra`, non-associative algebras/quantales, Hopf/coalgebra protocols, and normed spaces all claim an additive abelian monoid/group (and, for associative semirings, associative multiplication) in their docstrings without witnessing `LawAddAssociative`, `LawAddCommutative`, or `LawAssociative`. Consequently, `isinstance(StandardField(float), AddCommGroup)` and `isinstance(TropicalSemiring(), LawAssociative)` both evaluated to `False`.
2. **Unbonded default-method mixins**: `HasZeroPred.is_zero`, `HasNeg.sub`, and `HasInv.div` called `self.zero`, `self.add`, and `self.mul` via `# type: ignore[attr-defined]` without declaring `HasZero`, `HasAdd`, and `HasMul` in their own protocol bases.

This EP closes both gaps while preserving **bare duck-typing on `Semiring`** (`{'zero', 'one', 'add', 'mul'}`) and upholding the **Law of Flat Protocol Composition** (zero Layer-2-to-Layer-2 inheritance and zero diamond inheritance).

## Motivation

Python's `@runtime_checkable` `Protocol` inspects structural attribute existence only — it does not check equational laws. AlgebraX solves this with `Law*` witness mixins (`LawAddAssociative`, `LawAddCommutative`, `LawAssociative`, `LawCommutative`, `LawIdempotent`, …). However, empirical verification of `src/algebrax/algebra/` revealed concrete inconsistencies:

1. **Broken additive/multiplicative structural subsumption.**
   - Every `Ring`, `Field`, `Module`, `VectorSpace`, `Algebra`, `Coalgebra`, `HopfAlgebra`, and `NormedSpace` is mathematically an additive abelian group (`AddCommGroup`), yet `isinstance(StandardField(float), AddCommGroup)` returned `False` because none of those protocols witnessed `LawAddAssociative` or `LawAddCommutative`.
   - Every `CommSemiring`, `StarSemiring`, and `KleeneAlgebra` has associative, commutative addition and associative multiplication, yet `isinstance(TropicalSemiring(), LawAssociative)`, `isinstance(TropicalSemiring(), LawAddAssociative)`, and `isinstance(TropicalSemiring(), LawAddCommutative)` all returned `False` while `ActionAlgebra` already witnessed `LawAssociative`.
   - Non-associative quantales (`JordanQuantale`, `AlternativeQuantale`, `FlexibleAlternativeQuantale`, `MoufangQuantale`) have an associative, commutative join-addition (`LawAddAssociative`, `LawAddCommutative`) while deliberately excluding `LawAssociative` on multiplication.
2. **Fragile default-method mixins (`# type: ignore[attr-defined]`).**
   - `HasZeroPred.is_zero` defaulted to `a == self.zero` without inheriting `HasZero[V]`.
   - `HasNeg.sub` defaulted to `self.add(a, self.neg(b))` without inheriting `HasAdd[V]`.
   - `HasInv.div` defaulted to `self.mul(a, self.inv(b))` without inheriting `HasMul[V]`.
   - A standalone consumer implementing `HasZeroPred` without `HasZero` (or `HasNeg` without `HasAdd`, or `HasInv` without `HasMul`) passed `isinstance` and crashed with `AttributeError` at runtime, and static type-checking required `# type: ignore[attr-defined]`.

An earlier draft of this EP also proposed four additional changes (Layer-2-to-Layer-2 protocol inheritance, dropping `LawModular` from `DistributiveLattice`, constraining scalar type parameter `R` to algebraic protocol objects, and removing `Semiring.__protocol_attrs__` / Layer-3 nominal protocol inheritance). Empirical audit showed each of those contradicted either Python structural subtyping, EP-0005's flat diamond-free architecture, or unboxed scalar polymorphism; they are documented in [Rejected Ideas](#rejected-ideas).

## Rationale

Aligned with the Grand Council pillars:

- **⚖️ Emmy Noether (Symmetry):** Protocol subsumption mirrors mathematical correspondence: every `Ring`, `Field`, `Module`, and `Algebra` is structurally an `AddCommGroup`, and every `CommSemiring`/`StarSemiring`/`KleeneAlgebra`/`ActionAlgebra` structurally witnesses `LawAddAssociative`, `LawAddCommutative`, and `LawAssociative`.
- **🧩 Bertrand Russell (Consistency):** Preserves the Law of Flat Protocol Composition (`EP-0005`): zero Layer-2-to-Layer-2 inheritance and zero diamond inheritance (`test_diamond_free_protocol_inheritance`), while making `HasZeroPred`, `HasNeg`, and `HasInv` self-contained typed protocols with zero `# type: ignore[attr-defined]` suppressions.
- **🔬 Karl Popper (Falsifiability):** Illegal states become unrepresentable: an object providing only `neg`/`sub` without `add` is no longer accepted as `HasNeg`, and `algebrax.registry` automatically derives and verifies `AddGroup` / `AddCommGroup` laws for every registered ring, field, module, and algebra.
- **🤝 Steward (Pragmatic Ergonomics):** Keeping `Semiring` minimal (`{'zero', 'one', 'add', 'mul'}`) preserves bare duck-typed user semirings passed to `matrix.dot(..., semiring=custom_rig)` without forcing boilerplate witness properties on ad-hoc 4-method rigs.

## Specification

### 1. Bond Default-Method Layer-1 Mixins (`src/algebrax/algebra/_mixins.py`)

Each Layer-1 mixin that provides a derived default helper now inherits directly from the single prerequisite Layer-1 capability it invokes:

- `HasZeroPred(HasZero[V], Protocol)` — `is_zero(self, a: V) -> bool` calls `self.zero` with full static type safety (zero `# type: ignore`).
- `HasNeg(HasAdd[V], Protocol)` — `sub(self, a: V, b: V) -> V` calls `self.add(a, self.neg(b))` with full static type safety (zero `# type: ignore`).
- `HasInv(HasMul[V], Protocol)` — `div(self, a: V, b: V) -> V` calls `self.mul(a, self.inv(b))` with full static type safety (zero `# type: ignore`).

To preserve **zero diamond inheritance** across Layer-2 protocols, every Layer-2 protocol that includes `HasZeroPred`, `HasNeg`, or `HasInv` drops the now-redundant direct `HasZero`, `HasAdd`, or `HasMul` base from its class header (inheriting it cleanly along a single linear path through the bonded mixin). Duplicate `sub(...)` overrides on `Coalgebra`, `Bialgebra`, `HopfAlgebra`, `NormedSpace`, and `InnerProductSpace` are removed in favor of the inherited `HasNeg.sub` default.

### 2. Complete Additive & Multiplicative Law Witnesses on Layer-2 Protocols

1. **Minimal `Semiring` preserved (`src/algebrax/algebra/_semiring.py`)**:
   - `Semiring[V]` remains `(HasZero[V], HasAdd[V], HasOne[V], HasMul[V], Protocol)` with `__protocol_attrs__ = frozenset({'zero', 'one', 'add', 'mul'})` so minimal 4-attribute duck-typed rigs remain structurally accepted.
   - `CommSemiring[V]`, `StarSemiring[V]`, and `KleeneAlgebra[V]` add `LawAddAssociative`, `LawAddCommutative`, and `LawAssociative` (inheriting the default `Literal[True]` witness properties from `_mixins.py`).
   - `ActionAlgebra[V]` (`src/algebrax/algebra/_action.py`) adds `LawAddAssociative` and `LawAddCommutative` alongside its existing `LawAssociative` and `LawIdempotent`.

2. **Rings & Fields (`src/algebrax/algebra/_ring.py`, `_field.py`)**:
   - `NonAssocRing[V]`, `Ring[V]`, `CommRing[V]`, `DivisionRing[V]`, and `Field[V]` add `LawAddAssociative` and `LawAddCommutative`, making every ring and field structurally an `AddGroup` and `AddCommGroup`.

3. **Modules, Vector Spaces & Algebras (`src/algebrax/algebra/_module.py`)**:
   - `Semimodule[R, M]`, `Module[R, M]`, `VectorSpace[R, M]`, `NonAssocAlgebra[R, M]`, and `Algebra[R, M]` add `LawAddAssociative` and `LawAddCommutative`.

4. **Non-Associative Algebras & Quantales (`src/algebrax/algebra/_non_assoc.py`, `src/algebrax/lattice/_quantale.py`)**:
   - `JordanAlgebra`, `AlternativeAlgebra`, `MalcevAlgebra`, `PoissonAlgebra`, `JordanQuantale`, `AlternativeQuantale`, `FlexibleAlternativeQuantale`, and `MoufangQuantale` add `LawAddAssociative` and `LawAddCommutative` (without adding multiplicative `LawAssociative`).
   - Concrete `FiniteUnitalQuantale` and `FiniteUnitalNonAssocQuantale` inherit `LawAddAssociative` and `LawAddCommutative`, preserving `FiniteUnitalQuantale`'s structural conformance to `ActionAlgebra`/`KleeneAlgebra`/`StarSemiring` while keeping `FiniteUnitalNonAssocQuantale` excluded from `LawAssociative`.

5. **Coalgebras, Hopf Algebras, Semibialgebras & Normed Spaces (`src/algebrax/algebra/_hopf.py`, `_normed.py`)**:
   - `Coalgebra`, `Bialgebra`, `HopfAlgebra`, `Semibialgebra`, `KleeneHopfBialgebra`, `NormedSpace`, and `InnerProductSpace` add `LawAddAssociative` and `LawAddCommutative`.

6. **Groups (`src/algebrax/algebra/_group.py`)**:
   - `Group`, `CommGroup`, `GroupWithZero`, `CommGroupWithZero`, `AddGroup`, and `AddCommGroup` retain their exact existing law witnesses (`AddGroup` remains non-abelian with `LawAddAssociative` only; `AddCommGroup` witnesses both) and drop redundant `HasZero`/`HasAdd`/`HasMul` direct bases superseded by bonded `HasZeroPred`/`HasNeg`/`HasInv`.

## Backwards Compatibility

- **Intentional protocol tightening**:
  - Structural checks against `CommSemiring`, `StarSemiring`, `KleeneAlgebra`, `ActionAlgebra`, `NonAssocRing`, `Ring`, `CommRing`, `DivisionRing`, `Field`, `Semimodule`, `Module`, `VectorSpace`, `NonAssocAlgebra`, `Algebra`, non-associative protocols, Hopf/coalgebra protocols, and normed spaces now require `is_add_associative` and `is_add_commutative` (and `is_associative` on `CommSemiring`/`StarSemiring`/`KleeneAlgebra`). Any class inheriting from its Layer-2 protocol receives these automatically with zero boilerplate.
  - Purely duck-typed classes that omit `LawAdd*` witnesses must either inherit their Layer-2 protocol or define the witness properties (while bare 4-method `Semiring` duck-types continue to work unchanged).
  - Standalone implementations of `HasZeroPred`, `HasNeg`, or `HasInv` without `zero`, `add`, or `mul` respectively now fail `isinstance` rather than passing and raising `AttributeError` when calling `is_zero`, `sub`, or `div`.
- **New structural subsumptions**:
  - `isinstance(field_or_ring_or_algebra, AddCommGroup)` and `isinstance(..., AddGroup)` are now `True`.
  - `isinstance(tropical, (LawAssociative, LawAddAssociative, LawAddCommutative))` is now `True` (while `Monoid` and `AddCommMonoid` remain minimal un-witnessed protocols and were already satisfied by `Semiring`).
  - `algebrax.registry` automatically surfaces `AddGroup` and `AddCommGroup` in derived protocol lists and verifies their laws via `verify_structure()`.

## How to Teach This / Documentation Plan

- Updated [`EP-0005`](EP-0005-universal-algebraic-protocol-architecture.md) to document bonded default-method mixins (`HasZeroPred(HasZero)`, `HasNeg(HasAdd)`, `HasInv(HasMul)`) and complete additive/multiplicative `Law*` witnesses across Layer-2 protocols.
- Updated [`docs/concepts.md`](../concepts.md), [`docs/guide/algebra/groups_and_symmetries.md`](../guide/algebra/groups_and_symmetries.md), [`docs/guide/algebra/rings_and_fields.md`](../guide/algebra/rings_and_fields.md), [`docs/guide/algebra/semirings_overview.md`](../guide/algebra/semirings_overview.md), [`docs/guide/algebra/modules_and_vector_spaces.md`](../guide/algebra/modules_and_vector_spaces.md), [`docs/guide/algebra/coalgebras_and_hopf.md`](../guide/algebra/coalgebras_and_hopf.md), and [`docs/guide/algebra/exact_matrix_solvers.md`](../guide/algebra/exact_matrix_solvers.md) with accurate mixin tables and notes on protocol soundness and bare `Semiring` duck-typing.
- Updated [`docs/eps.md`](../eps.md) status to `Final`.

## Reference Implementation

- `src/algebrax/algebra/_mixins.py`: Bonded `HasZeroPred(HasZero[V])`, `HasNeg(HasAdd[V])`, `HasInv(HasMul[V])`; removed `# type: ignore[attr-defined]`.
- `src/algebrax/algebra/_group.py`: Deduplicated bases for bonded mixins (zero diamond inheritance).
- `src/algebrax/algebra/_semiring.py`, `_action.py`: Minimal `Semiring` preserved; `LawAddAssociative`, `LawAddCommutative`, `LawAssociative` added to `CommSemiring`, `StarSemiring`, `KleeneAlgebra`, `ActionAlgebra`.
- `src/algebrax/algebra/_ring.py`, `_field.py`, `_module.py`, `_non_assoc.py`, `_hopf.py`, `_normed.py`: Added `LawAddAssociative` and `LawAddCommutative`; deduplicated bases and removed redundant `sub` overrides.
- `src/algebrax/lattice/_quantale.py`: Added `LawAddAssociative` and `LawAddCommutative` to `FiniteUnitalQuantale` and `FiniteUnitalNonAssocQuantale`.
- `tests/algebrax/test_type_safety.py`: Updated structural protocol attribute lattice assertions and added `test_protocol_soundness_and_bonded_mixins`.
- `tests/algebrax/test_rings_fields.py`: Aligned test fixtures `LieAlgebra3D` and `SparseVectorModule` with Layer-2 protocol inheritance.

## Rejected Ideas

1. **Adding `LawAddAssociative`, `LawAddCommutative`, and `LawAssociative` to `Semiring` (and single-operation `Monoid`/`AddMonoid`) itself:**
   - *Rejected:* Breaks bare 4-method duck-typed semirings (`zero`, `one`, `add`, `mul`) passed to generic matrix/tensor routines. Keeping `Semiring` (and consequently the single-operation `_magma.py`/`_monoid.py` protocols so `attrs(Monoid) < attrs(Semiring)` and `attrs(AddMonoid) < attrs(Semiring)` hold) minimal while equipping `CommSemiring`, `StarSemiring`, `KleeneAlgebra`, and `ActionAlgebra` with full law witnesses balances structural ergonomics with axiomatic soundness.
2. **Layer-2-to-Layer-2 protocol inheritance (`Field(DivisionRing)`, `Algebra(NonAssocAlgebra)`, `Quantale(CompleteLattice)`, `CommSemiring(Semiring)`):**
   - *Rejected:* Based on a false premise — Python structural subtyping already evaluates `isinstance(field, DivisionRing)`, `isinstance(algebra, NonAssocAlgebra)`, and `isinstance(quantale, CompleteLattice)` to `True`. Introducing Layer-2 inheritance violates EP-0005's Law of Flat Protocol Composition, triggers diamond inheritance in `test_diamond_free_protocol_inheritance`, and `CommSemiring(Semiring)` would leak `Semiring`'s utility methods and custom `__subclasshook__`.
3. **Removing `LawModular` from `DistributiveLattice`, `BooleanAlgebra`, and `HeytingAlgebra`:**
   - *Rejected:* Under flat structural typing, `ModularLattice` requires `LawModular` (`is_modular_law`). Removing it breaks `isinstance(dist_lattice, ModularLattice)` and violates the lattice subsumption invariant verified in `test_structural_protocol_attrs_lattice`.
4. **Constraining two-sorted scalar type parameter `R` on `Module[R, M]` / `VectorSpace[R, M]` to be a `Ring` / `Field` protocol:**
   - *Rejected:* Category error under AlgebraX's unboxed carrier architecture (`EP-0004`). `R` is the unboxed scalar *element* type (e.g., `float`, `Fraction`, `int`), not the scalar algebraic *structure* object (`StandardField`).
5. **Removing nominal Layer-2 Protocol inheritance from concrete Layer-3 classes (`GaloisField`, `OctonionAlgebra`, `SymmetricMatrixJordanAlgebra`):**
   - *Rejected:* Contradicts EP-0005 §4. Nominal Layer-2 protocol inheritance is the intentional mechanism by which concrete structures inherit zero-boilerplate `Law*` witness properties and canonical derived operators (`sub`, `div`, `associator`, `jordan_triple`, `quadratic_repr`).
6. **Removing `Semiring.__protocol_attrs__`:**
   - *Rejected:* `__protocol_attrs__` is Python 3.12+ standard library protocol metadata intentionally restricted on `Semiring` to `frozenset({'zero', 'one', 'add', 'mul'})` so factory/registry helpers (`normalize`, `catalog`, `default`, `create`, `registry`) are excluded from structural `isinstance` checks and `algebrax.registry` protocol derivation.
7. **Runtime equational verification inside `isinstance`:**
   - *Rejected:* Prohibitively expensive for infinite or large carriers; violates zero-overhead carrier invariance. Law witnesses remain static structural markers verified empirically by `algebrax.verification` (`EP-0003`).
8. **Removing default methods from `HasZeroPred`/`HasNeg`/`HasInv`:**
   - *Rejected:* Bonding them to `HasZero`/`HasAdd`/`HasMul` preserves zero-boilerplate ergonomics while making missing-capability states unrepresentable.

## Open Questions

All open questions from the initial draft have been resolved:

- [x] Should `BooleanAlgebra` and `HeytingAlgebra` drop `LawModular`? **No** — required for structural `isinstance(..., ModularLattice)`.
- [x] Should `Quantale` extend `CompleteLattice`? **No** — flat composition already satisfies structural subsumption without diamond inheritance.
- [x] Should `Module[R, M]` enforce `isinstance(R, Ring)` at protocol level? **No** — `R` is the unboxed element type, not the scalar structure object.
- [x] Should concrete classes stop inheriting `@runtime_checkable` Layer-2 protocols? **No** — nominal Layer-2 inheritance is canonical per EP-0005 §4.
- [x] Should `Semiring` itself require `Law*` witnesses? **No** — keep `Semiring` minimal for bare duck-typing; place `LawAddAssociative`, `LawAddCommutative`, and `LawAssociative` on `CommSemiring`, `StarSemiring`, `KleeneAlgebra`, and `ActionAlgebra`.

## Change Log

* **2026-12-04:**
  * Initial Draft authored from structural review of `src/algebrax/algebra/` Layer-1 mixins and Layer-2 protocols.
* **2026-12-07:**
  * Audited draft empirically against `EP-0005`, `EP-0004`, and Python 3.11–3.14 structural typing; narrowed scope to bonded default-method mixins (`HasZeroPred(HasZero)`, `HasNeg(HasAdd)`, `HasInv(HasMul)`) and complete additive/multiplicative `Law*` witnesses while preserving minimal bare duck-typing on `Semiring`.
  * Implemented across `src/algebrax/algebra/` and `src/algebrax/lattice/_quantale.py`, verified with `pytest` (Python 3.11 & 3.14), `ruff`, and `pyrefly`, updated documentation, and promoted to **Final**.