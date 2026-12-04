---
title: "EP-0269: Algebraic Hierarchy Protocol Integrity & Law-Witness Soundness"
description: "Close gaps between documented algebraic axioms and runtime-checkable protocol witnesses, restore mathematical subtype correspondences, and fix fragile default-method mixins in the Layer-1/Layer-2 hierarchy."
icon: lucide/scale
status: draft
---

# EP-0269: Algebraic Hierarchy Protocol Integrity & Law-Witness Soundness

| Field             | Value                                                                              |
|:------------------|:-----------------------------------------------------------------------------------|
| **EP**            | 0269                                                                               |
| **Title**         | Algebraic Hierarchy Protocol Integrity & Law-Witness Soundness                     |
| **Author**        | AlgebraX Author                                                                    |
| **Sponsor**       | Core Maintainers                                                                   |
| **Delegate**      | ⚖️ Noether (Symmetry) & 🧩 Russell (Consistency)                                   |
| **Status**        | Draft                                                                              |
| **Type**          | Standards Track                                                                    |
| **Created**       | 2026-12-04                                                                         |
| **Updated**       | 2026-12-04                                                                         |
| **Replaces**      | —                                                                                  |
| **Superseded-By** | —                                                                                  |

---

## Abstract

AlgebraX documents its Layer-1 mixins (`HasZero`, `HasAdd`, `HasMul`, …) and Layer-2 protocols (`Semiring`, `Ring`, `Field`, `Quantale`, …) with precise algebraic signatures and equational laws. A structural review found multiple places where the **documented axioms are not witnessed by the protocol**, where **mathematically-valid subtype relationships do not hold protocol-wise**, and where **default methods reference mixins not declared in their own protocol bases**. This EP closes those gaps so that `isinstance(x, Semiring)` (etc.) is a truthful mathematical witness rather than a mere attribute-presence check.

## Motivation

Python's `@runtime_checkable` `Protocol` checks structural attribute existence only — it does **not** verify equational laws (associativity, commutativity, distributivity, annihilation, etc.). AlgebraX addresses this with `Law*` witness mixins (`LawAssociative`, `LawCommutative`, `LawDistributive`, …). However, many Layer-2 protocols document laws they do not witness, breaking the contract that an `isinstance` check implies mathematical soundness.

Concrete problems found during review of `src/algebrax/algebra/`:

1. **Missing law witnesses.** `Semiring` documents commutative/associative addition, associative multiplication, distributivity, and annihilation — but witnesses none of them as `Law*` properties. `Ring` documents abelian addition but does not witness `LawAddCommutative`. `CommSemiring` witnesses commutativity but not the additive/multiplicative associativity it depends on.

2. **Broken mathematical subsumption.** Because Layer-2 protocols use flat composition with zero Layer-2-to-Layer-2 inheritance, mathematically-valid subsumption is absent: `Field` is not a protocol-subtype of `DivisionRing`, `Algebra` is not a subtype of `NonAssocAlgebra`, `Quantale` does not extend `CompleteLattice`, and `CommGroupWithZero` duplicates `GroupWithZero` instead of extending it. `isinstance(field_instance, DivisionRing)` returns `False` even though every field is a division ring.

3. **Fragile default methods.** `HasZeroPred.is_zero` defaults to `a == self.zero` but does not extend `HasZero`. `HasNeg.sub` defaults to `self.add(a, self.neg(b))` but does not extend `HasAdd`. `HasInv.div` defaults to `self.mul(a, self.inv(b))` but does not extend `HasMul`. These work only because concrete consumers happen to include the missing mixins — a standalone `HasZeroPred` implementation would `AttributeError`.

4. **Unconstrained two-sorted scalars.** `Module[R, M]`, `VectorSpace[R, M]`, `Algebra[R, M]`, and `Semimodule[R, M]` require `HasScale[R, M]` but place no constraint on `R` being a `Semiring`, `Ring`, or `Field`. The relationship between `R`'s zero/one and `M`'s zero/one is documented but not wired into the type system.

5. **Concrete-class inheritance on protocols.** `GaloisField(QuotientMonoidAlgebraSemiring[int, int], Field[dict[int, int]])` and similar (`OctonionAlgebra(AlternativeAlgebra[...])`, `SymmetricMatrixJordanAlgebra(JordanAlgebra[...])`) mix concrete class inheritance with `@runtime_checkable` Protocol bases — fragile and unusual.

## Rationale

Aligned with the Grand Council pillars:

- **⚖️ Emmy Noether (Symmetry):** Protocol structure should mirror mathematical correspondence. Every documented law should have a witness; every mathematical subtype should be a protocol subtype where sound.
- **🧩 Bertrand Russell (Consistency):** `isinstance(x, Semiring)` must imply the semiring laws hold, not just that four attributes exist. Law witnesses are the mechanism; they must be present where axioms are claimed.
- **🔬 Karl Popper (Falsifiability):** Illegal states should be unrepresentable. A `HasZeroPred` that calls `self.zero` without `HasZero` in its bases is a representable illegal state.
- **🔬 Empiricism (Bacon):** Verification cascade — System Truth → Tool Verification → Agent Inference. The protocols themselves are the first line of verification; they must be truthful.

## Specification

### 1. Add Missing Law Witnesses to Layer-2 Protocols

In `src/algebrax/algebra/_semiring.py`:

- `Semiring`: add `LawAddAssociative`, `LawAddCommutative`, `LawAssociative` to bases.
- `CommSemiring`: retains `LawCommutative`; still inherits the additive/multiplicative law witnesses from `Semiring`.
- `StarSemiring` / `KleeneAlgebra`: inherit the law witnesses from `Semiring` (transitively), plus their own (`LawIdempotent` on `KleeneAlgebra`).

In `src/algebrax/algebra/_ring.py`:

- `Ring`: add `LawAddCommutative` to bases (addition is abelian).
- `CommRing`: retains `LawAssociative`, `LawCommutative`; inherits `LawAddCommutative` from `Ring`.
- `DivisionRing`: add `LawAddCommutative` (additive abelian group).

In `src/algebrax/algebra/_group.py`:

- `AddGroup`: add `LawAddCommutative`? No — additive groups need not be abelian. Keep `LawAddAssociative` only.
- `AddCommGroup`: retains `LawAddAssociative`, `LawAddCommutative`.

In `src/algebrax/algebra/_lattice.py`:

- `DistributiveLattice`: `LawModular` is redundant (distributive ⇒ modular) — keep or remove; harmless either way. Recommend removing `LawModular` to avoid redundancy.

### 2. Restore Mathematical Subtype Correspondences (Single-Parent Extensions)

Where mathematically valid and diamond-free, add explicit protocol inheritance:

- `Field(DivisionRing)` — every field is a division ring.
- `Algebra(NonAssocAlgebra)` — every associative algebra is a non-associative algebra.
- `Quantale(CompleteLattice)` — every quantale is a complete residuated lattice.
- `CommGroupWithZero(GroupWithZero)` — every commutative group-with-zero is a group-with-zero.
- `CommRing(Ring)` — already commutative; verify no conflict.
- `CommSemiring(Semiring)` — verify.

Note: `Group` and `AddGroup` remain separate (multiplicative vs. additive notation is a deliberate convention split, not a mathematical subtype).

### 3. Fix Fragile Default-Method Mixins

- `HasZeroPred` extends `HasZero` so `self.zero` is guaranteed.
- `HasNeg` extends `HasAdd` so `self.add` is guaranteed in `sub`.
- `HasInv` extends `HasMul` so `self.mul` is guaranteed in `div`.

Alternatively, remove the default implementations and require concrete classes to define `is_zero`/`sub`/`div` directly. Recommendation: extend the bases (keeps convenience without fragility).

### 4. Constrain Two-Sorted Scalar Parameters

In `src/algebrax/algebra/_module.py`:

- `Semimodule[R, M]`: document/constrain that `R` should be a `Semiring` (at minimum `HasZero[R]`, `HasOne[R]`, `HasAdd[R]`, `HasMul[R]`).
- `Module[R, M]`: `R` should be a `Ring`.
- `VectorSpace[R, M]`: `R` should be a `Field`.
- `Algebra[R, M]`: `R` should be a `Ring` (commutative for `CommAlgebra` if added).

Implementation: add `__subclasshook__` checks or runtime validation in `__init_subclass__` / docstring contract. At minimum, update docstrings to state the constraint explicitly and add a runtime `isinstance` guard in constructors where feasible.

### 5. Decouple Concrete Inheritance from Protocol Bases

- `GaloisField`: prefer composition over inheritance from `QuotientMonoidAlgebraSemiring`; keep `Field[dict[int, int]]` protocol conformance via delegation.
- `OctonionAlgebra`, `SymmetricMatrixJordanAlgebra`: review whether inheriting from `@runtime_checkable` Protocol base classes is intentional; if so, document it as an exception to the flat-composition rule.

### 6. Audit `__protocol_attrs__` and `__subclasshook__`

`Semiring.__protocol_attrs__ = frozenset({'zero', 'one', 'add', 'mul'})` is a non-standard attribute. Verify it is consumed by tooling (tests, registry, display) or remove it. Ensure `__subclasshook__` behavior is documented and consistent with the new law witnesses.

## Backwards Compatibility

This proposal makes intentional breaking changes to protocol structure:

- `isinstance(x, Semiring)` will now additionally require `LawAddAssociative`, `LawAddCommutative`, `LawAssociative` attributes (or inherit them from a base that provides them). Concrete semiring implementations that lack these law properties will fail the `isinstance` check — this is the intended fix (they were false positives before).
- `isinstance(field_instance, DivisionRing)` becomes `True` (was `False`).
- `isinstance(algebra_instance, NonAssocAlgebra)` becomes `True` (was `False`).
- `HasZeroPred`, `HasNeg`, `HasInv` standalone implementations that relied on the default methods without including the now-required base mixins will break — they must add `HasZero`/`HasAdd`/`HasMul` to their bases.

No concrete class behavior changes; only protocol conformance and subtype relationships change.

## How to Teach This / Documentation Plan

- Update `docs/guide/algebra/` hierarchy overview to show the corrected protocol lattice with law witnesses and subtype arrows.
- Update `EP-0005` (Universal Algebraic Protocol Architecture) and `EP-0194` (Atomic Algebraic Mixins and Protocol Composition) to reflect the new law-witness requirements.
- Ensure all 138 built-in algebraic structures in the registry comply with their protocol's law witnesses (run `tests/algebrax/test_protocol_integrity.py` or equivalent).
- Add a "Protocol Soundness" section to the developer guide explaining that `Law*` markers are truthful witnesses, not documentation ornaments.

## Reference Implementation

Target files:
- `src/algebrax/algebra/_mixins.py` (`HasZeroPred`, `HasNeg`, `HasInv` base extensions)
- `src/algebrax/algebra/_semiring.py` (`Semiring`, `CommSemiring`, `StarSemiring`, `KleeneAlgebra` law witnesses)
- `src/algebrax/algebra/_ring.py` (`Ring`, `CommRing`, `DivisionRing` law witnesses)
- `src/algebrax/algebra/_group.py` (`AddGroup`, `AddCommGroup` review)
- `src/algebrax/algebra/_lattice.py` (`DistributiveLattice` redundant `LawModular`)
- `src/algebrax/algebra/_module.py` (`Semimodule`, `Module`, `VectorSpace`, `Algebra` scalar constraints)
- `src/algebrax/algebra/_field.py` (`GaloisField` concrete/protocol inheritance review)
- `src/algebrax/algebra/__init__.py` (updated exports if new nominal classes added)

## Rejected Ideas

1. **Runtime law verification (actually checking associativity, etc. at `isinstance` time):**
   - *Rejected:* Prohibitively expensive for infinite or large carriers; violates Shannon (zero overhead). Law witnesses remain static structural markers, validated by property-based testing and oracle verification (EP-0003, EP-0180 series).

2. **Deep Layer-2 inheritance lattice (e.g., `Field(DivisionRing)(Ring)` chains):**
   - *Rejected:* Reintroduces diamond inheritance and the very complexity the flat-composition philosophy avoids. Single-parent extensions only where mathematically unambiguous.

3. **Removing default methods from `HasZeroPred`/`HasNeg`/`HasInv` entirely:**
   - *Rejected:* The defaults are convenient; extending the bases preserves them safely. Removal would force boilerplate on every concrete implementation.

## Open Questions

- [ ] Should `BooleanAlgebra` and `HeytingAlgebra` drop the redundant `LawModular` (distributive ⇒ modular)?
- [ ] Should `Quantale` extend `CompleteLattice` or remain flat with `join_all`/`meet_all` redeclared? (Flat avoids dragging in `HasBounds` duplication; extending is cleaner mathematically.)
- [ ] Should `Module[R, M]` enforce `isinstance(R, Ring)` at protocol level via `__subclasshook__`, or remain a docstring contract enforced by tests only?
- [ ] Are there other `@runtime_checkable` Protocol base classes being inherited concretely (`GaloisField`, `OctonionAlgebra`, `SymmetricMatrixJordanAlgebra`) that should be refactored to composition?

## Change Log

* **2026-12-04:**
  * Initial Draft authored from structural review of `src/algebrax/algebra/` Layer-1 mixins and Layer-2 protocols.