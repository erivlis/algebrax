---
title: "EP-0265: Total Group Invertibility Witness & GroupWithZero Protocols"
description: "Introduce LawTotalInv and pointed GroupWithZero / CommGroupWithZero protocols to separate total multiplicative groups from division rings and fields at runtime and in the unified structure registry."
icon: lucide/shield-check
status: final
---

# EP-0265: Total Group Invertibility Witness & GroupWithZero Protocols

| Field             | Value                                                                      |
|:------------------|:---------------------------------------------------------------------------|
| **EP**            | 0265                                                                       |
| **Title**         | Total Group Invertibility Witness & GroupWithZero Protocols                |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                |
| **Sponsor**       | Core Maintainers                                                           |
| **Delegate**      | ⚖️ Noether (Symmetry), 🧩 Russell (Consistency) & 🔬 Popper (Falsifiability) |
| **Status**        | Final                                                                      |
| **Type**          | Standards Track                                                            |
| **Created**       | 2026-12-02                                                                 |
| **Updated**       | 2026-12-02                                                                 |
| **Replaces**      | —                                                                          |
| **Superseded-By** | —                                                                          |

---

## Abstract

This proposal eliminates the structural protocol overlap between multiplicative groups (`Group`, `CommGroup`) and zero-pointed division structures (`DivisionRing`, `Field`). It introduces a Layer-1 equational law witness `LawTotalInv` ($\forall a \in V,\, a \cdot a^{-1} = a^{-1} \cdot a = \mathbf{1}$) on `Group` and `CommGroup`, adds Lean 4 `Mathlib`-inspired `GroupWithZero` and `CommGroupWithZero` Layer-2 protocols capturing zero annihilation and nonzero invertibility with AlgebraX's `ZeroDivisionError` contract, provides concrete `ZeroAdjoinedGroup` and `ZeroAdjoinedCommGroup` structures in `algebrax.group`, removes `'Group'` and `'CommGroup'` from `_non_inferable_protocols()`, and adds corresponding registry and law-verification oracles.

---

## Motivation

In Python `@runtime_checkable` structural subtyping, `isinstance(obj, P)` holds whenever `obj` exposes a superset of `P`'s attributes:

- **`Group`** currently requires `{one, mul, inv, div, is_associative}`.
- **`DivisionRing`** requires `{zero, is_zero, add, neg, sub, one, mul, inv, div, is_associative}`.
- **`Field`** adds `is_commutative`.

Because every `DivisionRing` and `Field` exposes every attribute of `Group` (and `Field` exposes every attribute of `CommGroup`), two soundness defects arise today:

1. **False Runtime `isinstance` Conformance**:
   - `isinstance(StandardField(float), Group)` and `isinstance(StandardField(float), CommGroup)` evaluate to `True`, even though `0.0` has no multiplicative inverse (`inv(0.0)` raises `ZeroDivisionError`).
   - Any real-with-zero counterexample (including `RealMultWithZero` in `docs/guide/algebra/groups_and_symmetries.md`) falsely passes `isinstance(..., Group)` at runtime.
2. **Registry Quarantine Workaround**:
   - [`src/algebrax/registry.py`](https://github.com/erivlis/algebrax/blob/main/src/algebrax/registry.py) currently works around the overlap by listing `'Group'` and `'CommGroup'` inside `_non_inferable_protocols()`, preventing structural registry inference from attaching `Group` to fields, while leaving `isinstance(field, Group)` broken everywhere outside the registry.

Meanwhile, `DivisionRing` and `Field` already implement an authentic multiplicative algebra on $V \setminus \{\mathbf{0}\}$ with absorbing $\mathbf{0}$ — precisely Lean 4 `Mathlib`'s `GroupWithZero` / `CommGroupWithZero` abstraction — yet AlgebraX has no protocol capturing pointed nonzero invertibility independently of ring addition (`+`, `-`).

---

## Rationale

Aligned with the Grand Council pillars:

- **🧩 Bertrand Russell (Consistency)**: Under structural subtyping ($A \subset B \implies B <: A$), placing an axiom witness on the *larger* protocol (`Field`) can never shrink `Field` out of `Group`. Just as [`EP-0262`](EP-0262-non-classical-and-quantum-logics-heyting-mv-and-orthomodular.md) separated `BooleanAlgebra` from `MVAlgebra` via `LawComplemented`, separating `Group` from `Field`/`DivisionRing`/`GroupWithZero` requires placing `LawTotalInv` on the *stricter* total protocols (`Group` and `CommGroup`).
- **⚖️ Emmy Noether (Symmetry)**: Partitioning invertible multiplicative monoids into a clean 2×2 matrix—total vs. zero-pointed × non-commutative vs. commutative (`Group`, `CommGroup`, `GroupWithZero`, `CommGroupWithZero`)—aligns directly with Lean 4 `Mathlib` while keeping `Group` and `GroupWithZero` disjoint at runtime.
- **🔬 Karl Popper (Falsifiability)**: Adding explicit `LawTotalInv` verification inside `verify_law_witnesses()` plus `verify_group_with_zero_laws` and `verify_comm_group_with_zero_laws` turns both contracts into empirically falsifiable assertions (rejecting missing `ZeroDivisionError` guards, nonzero inverse failures, and `0 * a != 0`).
- **💡 Richard Feynman (Clean Cuts & Zero Surprises)**: AlgebraX's existing [`DivisionRing`](EP-0191-rings-fields-modules-and-exact-solvers.md) contract mandates that `inv(b)` and `div(a, b)` raise `ZeroDivisionError` when `is_zero(b)` holds. Preserving this contract on `GroupWithZero` (rather than adopting Lean 4's $0^{-1} = 0$ totalization) keeps `DivisionRing <: GroupWithZero` and `Field <: CommGroupWithZero` 100% consistent.

---

## Specification

### 1. Layer-1 Total Invertibility Witness (`src/algebrax/algebra/_mixins.py`)

Add the following flat Layer-1 witness protocol and export it in `src/algebrax/algebra/__init__.py`:

```python
@runtime_checkable
class LawTotalInv(Protocol):
    r"""Equational axiom witness: multiplicative inversion is total ($\forall a \in V,\, a \cdot a^{-1} = a^{-1} \cdot a = \mathbf{1}$)."""

    @property
    def is_total_inv(self) -> Literal[True]:
        return True
```

### 2. Total Group Updates & Pointed `GroupWithZero` Protocols (`src/algebrax/algebra/_group.py`)

1. **Tighten `Group` and `CommGroup`** with `LawTotalInv` (flat depth-2 inheritance, zero diamond MROs per [`EP-0005`](EP-0005-universal-algebraic-protocol-architecture.md)):
   - `class Group(HasOne[V], HasMul[V], HasInv[V], LawAssociative, LawTotalInv, Protocol)` with `is_total_inv -> Literal[True]`.
   - `class CommGroup(HasOne[V], HasMul[V], HasInv[V], LawAssociative, LawCommutative, LawTotalInv, Protocol)` with `is_total_inv -> Literal[True]`.
2. **Introduce `GroupWithZero` and `CommGroupWithZero`** and export both from `src/algebrax/algebra/__init__.py` and `src/algebrax/group/__init__.py`:
   - `class GroupWithZero(HasZero[V], HasZeroPred[V], HasOne[V], HasMul[V], HasInv[V], LawAssociative, Protocol)` with `is_associative -> Literal[True]`:
     - **Zero annihilation**: $\forall a \in V,\ \mathbf{0} \cdot a = a \cdot \mathbf{0} = \mathbf{0}$.
     - **Nonzero two-sided inverses**: $\forall a \in V,\ \neg\operatorname{is\_zero}(a) \implies a \cdot a^{-1} = a^{-1} \cdot a = \mathbf{1}$ and $a / b = a \cdot b^{-1}$ when $\neg\operatorname{is\_zero}(b)$.
     - **Zero-division guard**: `is_zero(b)` MUST cause `inv(b)` and `div(a, b)` to raise `ZeroDivisionError`.
   - `class CommGroupWithZero(HasZero[V], HasZeroPred[V], HasOne[V], HasMul[V], HasInv[V], LawAssociative, LawCommutative, Protocol)` adding `LawCommutative` (`is_commutative -> Literal[True]`).
3. **Concrete Pointed Unit Constructions (`src/algebrax/group/pointed.py`)**:
   - `ZeroAdjoinedGroup(GroupWithZero[V | Z], Generic[V, Z])`: slotted wrapper adjoining a reflexive, disjoint absorbing zero element (default `None`) to any `Group[V]`, validating `zero` disjointness from `group.one` and `HasContains`, raising `ZeroDivisionError` on `inv(zero)` / `div(a, zero)`, and supporting `as_commutative()`.
   - `ZeroAdjoinedCommGroup(ZeroAdjoinedGroup[V, Z], CommGroupWithZero[V | Z], Generic[V, Z])`: abelian specialization strictly requiring a `CommGroup[V]` (or abelian `FiniteGroup` promoted via `as_commutative()`).

Resulting runtime subtyping and protocol-attribute relations (noting Python raises `TypeError` on `issubclass()` for property-bearing `@runtime_checkable` protocols):
- `attrs(GroupWithZero) < attrs(DivisionRing)` and `isinstance(d, GroupWithZero)` for every `DivisionRing` instance `d`.
- `attrs(CommGroupWithZero) < attrs(Field)` and `isinstance(f, CommGroupWithZero)` for every `Field` instance `f`.
- `isinstance(ZeroAdjoinedGroup(g), GroupWithZero)` and `isinstance(ZeroAdjoinedCommGroup(cg), CommGroupWithZero)`.
- `not (attrs(Group) <= attrs(GroupWithZero))`, `not (attrs(Group) <= attrs(DivisionRing))`, `not (attrs(CommGroup) <= attrs(Field))`.
- `not isinstance(f, Group)`, `not isinstance(f, CommGroup)`, `not isinstance(ZeroAdjoinedGroup(g), Group)`.

### 3. Registry & Structural Inference (`src/algebrax/registry.py`)

- Register `LawTotalInv` in `_build_laws()`.
- Register `GroupWithZero` and `CommGroupWithZero` in `_build_protocols()`.
- Register `ZeroAdjoinedGroup` (alias `G_0`) and `ZeroAdjoinedCommGroup` (alias `CommG_0`) in `_build_catalog()` (`kind='group'`, `domain='group'`, `tags={'pointed'}`).
- Remove `'Group'` and `'CommGroup'` from `_non_inferable_protocols()` (every `Group` / `CommGroup` subclass or `LawTotalInv`-witnessed type now infers `Group` / `CommGroup` cleanly, while `DivisionRing` / `Field` / `ZeroAdjoinedGroup` infer `GroupWithZero` / `CommGroupWithZero` instead).
- Update `_infer_kind_and_domain()` to handle `'GroupWithZero'` / `'CommGroupWithZero'` fallback classification cleanly (keeping `'Field'`, `'DivisionRing'`, `'Ring'`, and `'CommRing'` precedence ahead of `'GroupWithZero'`).

### 4. Verification Oracles (`src/algebrax/verification/`)

- **`src/algebrax/verification/_magma_group.py`** (exported via `src/algebrax/verification/__init__.py`):
  - `verify_group_with_zero_laws(gwz: GroupWithZero[V], samples: Iterable[V], tol: float = 1e-7, min_count: int = 2) -> dict[str, bool]`: verifies `monoid` laws (identity + associativity), `left_zero_annihilation` / `right_zero_annihilation`, `zero_pred_consistency` (`is_zero(zero)` and uniqueness up to `tol`), `zero_division_guard` (`inv(zero)` and `div(a, zero)` raise `ZeroDivisionError`), `nonzero_left_inverse`, `nonzero_right_inverse`, and `nonzero_quotient_consistency`. Requires at least one non-zero element so nonzero checks cannot pass vacuously.
  - `verify_comm_group_with_zero_laws(gwz: CommGroupWithZero[V], samples: Iterable[V], tol: float = 1e-7, min_count: int = 2) -> dict[str, bool]`: extends `verify_group_with_zero_laws` with `mul_commutativity`.
- **`src/algebrax/verification/_registry_bridge.py`**:
  - Map `GroupWithZero: verify_group_with_zero_laws` and `CommGroupWithZero: verify_comm_group_with_zero_laws` in `PROTOCOL_VERIFIERS` and `_dispatch_protocol()`.
  - Register `ZeroAdjoinedGroup` and `ZeroAdjoinedCommGroup` verification fixtures in `_fixture_builders()`.
  - Add `elif law is LawTotalInv:` branch in `verify_law_witnesses()` checking `eq(mul(inv(a), a), one) and eq(mul(a, inv(a)), one)` across all `elems` (catching `ZeroDivisionError` / `ValueError` cleanly as `False`).

### 5. Acceptance Criteria

1. `isinstance(StandardField(float), Group)` is `False` and `isinstance(StandardField(float), CommGroup)` is `False`.
2. `isinstance(StandardField(float), CommGroupWithZero)` is `True` and `isinstance(ModularField(7), GroupWithZero)` is `True`.
3. `isinstance(symmetric_group(3), Group)` is `True` and `isinstance(cyclic_group(4), CommGroup)` is `True`.
4. `isinstance(ZeroAdjoinedGroup(dihedral_group(3)), GroupWithZero)` is `True` while `isinstance(..., Group)` is `False`; `isinstance(ZeroAdjoinedCommGroup(cyclic_group(4)), CommGroupWithZero)` is `True`.
5. `LawTotalInv` is in `registry.laws()`, `'Group'` and `'CommGroup'` are absent from `_non_inferable_protocols()`, and `verify_structure('StandardField')` / `verify_structure('FiniteGroup')` / `verify_structure('ZeroAdjoinedGroup')` pass with 100% protocol honesty (`test_invariant_i2_protocol_and_law_honesty_across_all_entries`).
6. `verify_law_witnesses(StandardField(float), [LawTotalInv], [0.0, 1.0, 2.0])` returns `{'LawTotalInv': False}`, and `verify_group_with_zero_laws` returns `False` on deliberately broken zero-annihilation, missing `ZeroDivisionError`, or wrong nonzero inverse fixtures (Popper negative controls).

---

## Backwards Compatibility

- **Intentional Breaking Cut for Un-witnessed Duck-Typed Groups**: External user classes that define `one`, `mul`, and `inv` *without* inheriting `Group`, `CommGroup`, or `LawTotalInv` (or defining `is_total_inv = True`) will no longer match `isinstance(obj, Group)` at runtime; migrating them simply requires inheriting `Group[V]`/`CommGroup[V]` or mixing in `LawTotalInv`.
- **Internal Audit**:
  - `FiniteGroup` and `FiniteCommGroup` in `src/algebrax/group/finite.py`, plus existing group fixtures in `tests/algebrax/test_algebra.py`, `test_hopf.py`, `test_semiring_propagation.py`, and `tests/verifications/test_pit_symbolic.py`, already inherit `Group` or `CommGroup`.
  - Pure duck-typed helper `TrivialGroup` in `tests/algebrax/test_verification.py` only tests `verify_group_laws` directly (with `# type: ignore[arg-type]`).
  - `RealMultWithZero` in `docs/guide/algebra/groups_and_symmetries.md` is strengthened from an informal counterexample into a `CommGroupWithZero` illustration that explicitly fails `isinstance(..., Group)`.

---

## How to Teach This / Documentation Plan

- Update `docs/guide/algebra/groups_and_symmetries.md`: add `LawTotalInv`, `GroupWithZero`, `CommGroupWithZero`, `ZeroAdjoinedGroup`, and `ZeroAdjoinedCommGroup`, and strengthen `RealMultWithZero` into a verified `CommGroupWithZero` example.
- Update `docs/guide/algebra/rings_and_fields.md` to document that `DivisionRing` refines `GroupWithZero` and `Field` refines `CommGroupWithZero` (rather than total `Group`).
- Update `docs/verification.md` with `verify_group_with_zero_laws` / `verify_comm_group_with_zero_laws` traceability entries.
- Register `EP-0265` in `docs/eps.md`.

---

## Reference Implementation

Implemented across:
- `src/algebrax/algebra/_mixins.py` (`LawTotalInv`)
- `src/algebrax/algebra/_group.py` (`Group`, `CommGroup`, `GroupWithZero`, `CommGroupWithZero`)
- `src/algebrax/algebra/__init__.py`
- `src/algebrax/group/pointed.py` (`ZeroAdjoinedGroup`, `ZeroAdjoinedCommGroup`), `src/algebrax/group/__init__.py`
- `src/algebrax/registry.py` (`_build_laws`, `_build_protocols`, `_non_inferable_protocols`, `_infer_kind_and_domain`, `_build_catalog`)
- `src/algebrax/verification/_magma_group.py` (`verify_group_with_zero_laws`, `verify_comm_group_with_zero_laws`), `src/algebrax/verification/__init__.py`, `src/algebrax/verification/_registry_bridge.py`
- `tests/algebrax/test_algebra.py`, `tests/algebrax/test_group.py`, `tests/algebrax/test_type_safety.py`, `tests/algebrax/test_registry_invariants.py`, `tests/algebrax/test_verification.py`

---

## Rejected Ideas

1. **Adding `GroupWithZero` / `CommGroupWithZero` *Without* `LawTotalInv` on `Group`**:
   - *Rejected*: Because `attrs(Group) ⊂ attrs(GroupWithZero) ⊂ attrs(Field)`, both `GroupWithZero` and `Field` would still evaluate `isinstance(..., Group) == True`.
2. **Adding `LawNoZeroDiv` ($a \cdot b = 0 \implies a = 0 \lor b = 0$) to `Field` / `DivisionRing`**:
   - *Rejected*: Enlarges the already-larger signature (`Field`) while `Group` remains a subset of its attributes, leaving the structural overlap untouched; furthermore, `Group` has no $\mathbf{0}$ element.
3. **Totalizing Multiplicative Inversion with `0⁻¹ = 0` (Meadows / Lean 4 `inv_zero`) or `0⁻¹ = ∞` (Wheels)**:
   - *Rejected*: Violates AlgebraX's explicit `ZeroDivisionError` safety contract on [`DivisionRing`](EP-0191-rings-fields-modules-and-exact-solvers.md) / [`Field`](EP-0191-rings-fields-modules-and-exact-solvers.md), and still fails total group invertibility ($\forall a,\ a \cdot a^{-1} = \mathbf{1}$) at $\mathbf{0}$, $\infty$, or $\bot = 0/0$.
4. **Keeping `'Group'` and `'CommGroup'` Permanently Inside `_non_inferable_protocols()`**:
   - *Rejected*: Hides the bug inside registry introspection while leaving runtime `isinstance(StandardField(float), Group) == True` broken across user code.

---

## Open Questions

- [x] Should `algebrax` ship concrete `ZeroAdjoinedGroup` / `ZeroAdjoinedCommGroup` structures registered under `GroupWithZero` / `CommGroupWithZero`? -> **Resolved (Yes)**: Shipped and registered in `algebrax.group` & `algebrax.registry` with `verify_structure` fixtures.
- [x] Approve promoting from `Draft` to `Accepted` / `Final` and implementing the breaking cut on un-witnessed duck-typed `Group` classes? -> **Resolved (Yes)**: Implemented, verified across the full test suite and registry invariants, and promoted to `Final`.

---

## Change Log

* **2026-12-02:**
    * Initial Draft authored from the architectural comparison with Lean 4 `Mathlib`'s `GroupWithZero` / `CommGroupWithZero` and Python structural protocol subtyping.
    * Promoted to `Final`: shipped `LawTotalInv`, `GroupWithZero`, `CommGroupWithZero`, `ZeroAdjoinedGroup`, `ZeroAdjoinedCommGroup`, verification oracles, registry updates, tests, and documentation guides.
    * Grand Council hardening pass: widened `zpow` to `Group[V] | GroupWithZero[V]`, eliminated phantom `TypeVar` / `Any` erasure and unsafe `verify_commutative=False` bypass on `ZeroAdjoinedGroup`/`ZeroAdjoinedCommGroup` (adding `__slots__` and zero-reflexivity guard), closed `div(0, b)` / `div(0, 0)` / zero-omitting sample blind spots in `verify_group_with_zero_laws`, `verify_division_ring_laws`, and `verify_law_witnesses(LawTotalInv)`.
    * Extracted `ZeroAdjoinedGroup` and `ZeroAdjoinedCommGroup` from `src/algebrax/group/finite.py` into dedicated `src/algebrax/group/pointed.py` (keeping `algebrax.group` public exports unchanged).
