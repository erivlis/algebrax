---
title: "EP-0264: Quantales, Scott Domains & Subtraction-Free Non-Associative Quantales"
description: "Unify ActionAlgebras with complete Quantales and Scott domains, add missing equational law witnesses (LawFlexible, LawMoufang, LawCocommutative, HasConvStar), and ship EXP-0012's subtraction-free Jordan, Alternative/Moufang, Kleene-Hopf, and Unital-Drift structures and falsification benchmarks."
icon: lucide/atom
status: final
---

# EP-0264: Quantales, Scott Domains & Subtraction-Free Non-Associative Quantales

| Field             | Value                                                                                              |
|:------------------|:---------------------------------------------------------------------------------------------------|
| **EP**            | 0264                                                                                               |
| **Title**         | Quantales, Scott Domains & Subtraction-Free Non-Associative Quantales                              |
| **Author**        | Eran Rivlis <eran@rivlis.info>, Antigravity                                                        |
| **Sponsor**       | Core Maintainers                                                                                   |
| **Delegate**      | 🧭 Explorer (`EXP-0012` Frontier), ⚖️ Noether (Quantale & Bialgebra Duality) & 🔬 Popper (Oracles) |
| **Status**        | Final                                                                                              |
| **Type**          | Standards Track                                                                                    |
| **Created**       | 2026-11-28                                                                                         |
| **Updated**       | 2026-12-06                                                                                         |
| **Replaces**      | —                                                                                                  |
| **Superseded-By** | —                                                                                                  |

---

## Abstract

This proposal completes **Phase 12 (Wave 5)** by uniting the order-theoretic continent ([`EXP-0013`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0013-lattice-and-order-continent/README.md)) with the subtraction-free idempotent frontier discovered in [`EXP-0012`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0012-subtraction-free-idempotent-corners/README.md). It adds four independent Layer-1 mixins (`LawFlexible`, `LawMoufang`, `LawCocommutative`, `HasConvStar`) to `algebrax.algebra._mixins`, hardens `ActionAlgebra` associativity soundness, introduces flat Layer-2 protocols (`Quantale` (original associative, non-unital), `UnitalQuantale`, `NonAssocQuantale`, `UnitalNonAssocQuantale`, `JordanQuantale`, `AlternativeQuantale`, `FlexibleAlternativeQuantale`, `MoufangQuantale`, `Semibialgebra`, `KleeneHopfBialgebra`), and delivers `FiniteUnitalQuantale`, `FiniteUnitalNonAssocQuantale`, `ScottDomain`, `TropicalMatrixJordanQuantale`, subtraction-free `KleeneHopfBialgebra` models, and the Z3-verified minimal falsification benchmark suite ($J_4, E_5, A_5, F_5, M_7, D_3, DK_4$) in `algebrax.lattice._quantale` and `algebrax.verification`.

---

## Motivation

Two independent explorations (`EXP-0012` and `EXP-0013`) converged on the exact same architectural capstone: **Quantales**—complete lattices equipped with a join-preserving product—are the bridge connecting order theory (`EP-0260`–`EP-0262`) to Kleene/Action algebras (`EP-0197`, `EP-0198`), non-associative algebras (`EP-0204`), Hopf bialgebras (`EP-0206`), and derivations (`EP-0240`):

1. **Associativity Blindness on `ActionAlgebra` (Discovered in `EXP-0012`):**
   `ActionAlgebra` (`EP-0198`) documents Pratt's pure induction invariant $(a \backslash a)^* \le a \backslash a$, yet omits `LawAssociative`. Consequently, strictly non-associative models—including the 5-element exceptional Jordan quantale $E_5$ that **explicitly violates Pratt's pure induction**—falsely pass `isinstance(E_5, ActionAlgebra)` at runtime.
2. **Over-Coupled `HasNeg` / `HasScale` on Non-Associative & Coalgebraic Protocols:**
   `JordanAlgebra`, `AlternativeAlgebra`, `Coalgebra`, `Bialgebra`, and `HopfAlgebra` require `HasNeg` and `HasScale`, locking out subtraction-free idempotent counterparts (Jordan quantales, alternative/Moufang quantales, and Kleene–Hopf semibialgebras).
3. **Missing Independent Law Witnesses in Subtraction-Free Algebra:**
   Z3 finite-model synthesis in `EXP-0012` proved that dropping `HasNeg` shatters Artin's 1931 theorem into three strictly separated tiers ($A_5 \subsetneq F_5 \subsetneq M_7$) and creates a sharp 2×2 phase diagram for Kleene–Hopf convolution stars $\circledast$ depending on commutativity and cocommutativity.
4. **No Quantale or Domain-Theory Primitives:**
   AlgebraX has no `FiniteQuantale` or `ScottDomain` implementation bridging `FiniteLattice`, residuated closure, and Scott-continuous fixed-point semantics.

---

## Rationale

Directly grounded in machine-verified **Z3 5.4.1** theorems from [**EXP-0012**](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0012-subtraction-free-idempotent-corners/README.md):

- **Corner 1 — Kleene–Hopf Bialgebras (2×2 Phase Diagram):** Replacing the alternating Takeuchi antipode with the convolution Kleene star $\circledast = \bigoplus_{n \ge 0} \mu^{(n)} \circ \Delta^{(n)}$ yields exact idempotence $\circledast^2 = \circledast$ strictly on the semi-commutative L-boundary (commutative or cocommutative); on the fully non-commutative matrix bialgebra $\mathcal{O}_{\mathrm{nc}}(M_2)$, $\circledast(e_{ij})$ generates all $i \to j$ walks while $\circledast^2$ jumps to 2-strand braided walks.
- **Corner 2 — Jordan Quantales & Exceptional $E_5$:** The Endomorphism-Square Specialness Theorem proves that Pratt's pure induction $(a \multimap_\circ a)^2 \le (a \multimap_\circ a)$ holds for *every* special Jordan quantale embedding into $Q^+$ ($a \circ b = ab \oplus ba$), while $E_5$ (`n=4 UNSAT`, `n=5 SAT` on $N_5$) violates it—acting as a 5-element subtraction-free Albert algebra.
- **Corner 3 — 3-Tier Shattered Artin–Moufang Hierarchy:** $A_5$ (alternative, non-flexible; `n=4 UNSAT`), $F_5$ (flexible-alternative, non-Moufang; `n=4 UNSAT`), and $M_7$ (Moufang + 2-generator associative, non-associative; `n=6 chain UNSAT`, `n=7 SAT`) prove `LawAlternative`, `LawFlexible`, `LawMoufang`, and `LawAssociative` are strictly distinct without `HasNeg`.
- **Corner 4 — Unital-Drift Differential–Kleene Law:** On idempotent semirings with a positive Leibniz derivation $D$, $D(\mathbf{1})$ need not vanish ($D_3$, $DK_4$), modifying naive star commutation into the exact conservation law $D^*(a^*) = D^*(\mathbf{1}) \cdot (D^*(a))^*$.

Grand Council alignment:
- **🧩 Bertrand Russell:** Zero-diamond flat protocols (`EP-0005`); distinguishes multiplicative `HasStar` (`star`) from convolution `HasConvStar` (`conv_star`) so Kleene–Hopf bialgebras never collide with multiplicative Kleene stars.
- **🔬 Karl Popper:** Registers $J_4, E_5, A_5, F_5, M_7, D_3, DK_4$ as deterministic, zero-dependency falsification fixtures verifying that AlgebraX's own verification suite rejects non-associative, non-special, non-flexible, and non-Moufang impostors.
- **⚡ Claude Shannon:** Zero external runtime dependencies; `z3-solver` stays strictly in `tests/verifications/` (`EP-0186`).

---

## Specification

### 1. New Layer-1 Mixins (`src/algebrax/algebra/_mixins.py`)

```python
@runtime_checkable
class HasConvStar(Protocol[V]):
    r"""Convolution Kleene star $\circledast = \bigoplus_{n \ge 0} \mu^{(n)} \circ \Delta^{(n)}$ on idempotent bialgebras."""

    def conv_star(self, a: V) -> V: ...


@runtime_checkable
class LawFlexible(Protocol):
    r"""Equational axiom witness: flexibility identity $(a \cdot b) \cdot a = a \cdot (b \cdot a)$."""

    @property
    def is_flexible(self) -> Literal[True]:
        return True


@runtime_checkable
class LawMoufang(Protocol):
    r"""Equational axiom witness: left, right, and middle Moufang identities."""

    @property
    def is_moufang(self) -> Literal[True]:
        return True


@runtime_checkable
class LawCocommutative(Protocol):
    r"""Coalgebraic axiom witness: cocommutative coproduct ($\tau \circ \Delta = \Delta$)."""

    @property
    def is_cocommutative(self) -> Literal[True]:
        return True
```

### 2. Flat Layer-2 Protocols & `ActionAlgebra` Soundness (`_lattice.py`, `_action.py`, `_non_assoc.py`, `_hopf.py`)

- **Soundness Hardening (`_action.py`):** Add `LawAssociative` to `ActionAlgebra` (and ensure `RelationActionAlgebra` and concrete action algebras declare `is_associative = True`) so non-associative structures like $E_5$ cannot falsely satisfy `isinstance(x, ActionAlgebra)`.
- **New Flat Layer-2 Protocols:**
  - **Quantale lattice (two independent axes: unit × associativity).** `Quantale` is defined in the original Mulvey/Rosenthal sense: a complete lattice with a product that preserves arbitrary joins in each argument, *associative*, with *no unit required*. The unital and non-associative variants are separate flat protocols (EP-0005), so every combination is explicit:

    | | no unit | `HasOne` |
    |:--|:--|:--|
    | **associative** | `Quantale` | `UnitalQuantale` |
    | **non-associative** | `NonAssocQuantale` | `UnitalNonAssocQuantale` |

    - `Quantale[V]`: `(HasJoin[V], HasMeet[V], HasBounds[V], HasMul[V], HasResiduals[V], LawComplete, LawAssociative, Protocol)`
    - `UnitalQuantale[V]`: `(..., HasOne[V], LawAssociative, Protocol)`. This is the setting for the Kleene and Action variants: `HasStar[V]` and Pratt induction require the unit, and `ActionAlgebra` is compatible with `UnitalQuantale`, not with bare `Quantale`.
    - `NonAssocQuantale[V]`: `(HasJoin[V], HasMeet[V], HasBounds[V], HasMul[V], HasResiduals[V], LawComplete, Protocol)`, with no `LawAssociative`. Residuals exist without associativity because the product preserves joins.
    - `UnitalNonAssocQuantale[V]`: `NonAssocQuantale` plus `HasOne[V]`. The Jordan, Alternative, Flexible and Moufang quantale protocols below specialise this protocol by listing `HasJoin`, `HasMeet`, `HasBounds` and `LawComplete` explicitly (flat under `EP-0005`, per R8).
  - `JordanQuantale[V]`: `(HasZero[V], HasOne[V], HasAdd[V], HasMul[V], HasResiduals[V], HasStar[V], HasJoin[V], HasMeet[V], HasBounds[V], LawIdempotent, LawCommutative, LawJordan, LawComplete, Protocol)`
  - `AlternativeQuantale[V]`: `(HasZero[V], HasOne[V], HasAdd[V], HasMul[V], HasResiduals[V], HasJoin[V], HasMeet[V], HasBounds[V], LawIdempotent, LawAlternative, LawComplete, Protocol)`
  - `FlexibleAlternativeQuantale[V]`: `(..., HasJoin[V], HasMeet[V], HasBounds[V], LawIdempotent, LawAlternative, LawFlexible, LawComplete, Protocol)`
  - `MoufangQuantale[V]`: `(..., HasJoin[V], HasMeet[V], HasBounds[V], LawIdempotent, LawAlternative, LawFlexible, LawMoufang, LawComplete, Protocol)`
  - `Semibialgebra[V]`: `(HasZero[V], HasOne[V], HasAdd[V], HasMul[V], HasCoproduct[V], HasCounit[Any, V], LawIdempotent, Protocol)`
  - `KleeneHopfBialgebra[V]`: `(HasZero[V], HasOne[V], HasAdd[V], HasMul[V], HasCoproduct[V], HasCounit[Any, V], HasConvStar[V], LawIdempotent, Protocol)`

### 3. Concrete Quantales, Domains & `EXP-0012` Structures (`src/algebrax/lattice/_quantale.py`)

```python
class FiniteUnitalQuantale(Generic[T]):
    r"""Finite unital associative quantale $(Q, \bigvee, \cdot, \mathbf{1}, \backslash, /, ^*)$.

    Always associative: non-associative tables are rejected with ``ValueError`` and belong to
    ``FiniteUnitalNonAssocQuantale`` or the Jordan/Alternative classes (see review item R2).
    """

    def __init__(
        self,
        lattice: FiniteLattice[T],
        mul_table: Mapping[tuple[T, T], T],
        one: T,
    ) -> None: ...

    def join(self, a: T, b: T) -> T: ...
    def join_all(self, elements: Iterable[T]) -> T: ...
    def mul(self, a: T, b: T) -> T: ...
    def ldiv(self, a: T, b: T) -> T: ...
    def rdiv(self, a: T, b: T) -> T: ...
    def star(self, a: T) -> T: ...
    def is_special_jordan_compatible(self) -> bool:
        r"""Evaluate Pratt's pure induction specialness criterion $(a \multimap_\circ a)^2 \le a \multimap_\circ a$."""
        ...


class ScottDomain(Generic[T]):
    r"""Finite Scott domain (bounded-complete algebraic dcpo) with way-below relation $x \ll y$
    and Scott-continuity verification for monotone maps.
    """

    def __init__(self, poset: FinitePoset[T]) -> None: ...
    def way_below(self, x: T, y: T) -> bool: ...
    def compact_elements(self) -> tuple[T, ...]: ...
    def is_scott_continuous(self, fn: Callable[[T], T]) -> bool: ...
    def kleene_fixpoint(self, fn: Callable[[T], T]) -> T: ...


class TropicalMatrixJordanQuantale:
    r"""Special Jordan quantale of $n \times n$ matrices over an idempotent semiring under $A \circ B = AB \oplus BA$,
    with symmetric Jordan residual $A \multimap_\circ C = (A \backslash C) \wedge (C / A)$.
    """

    def __init__(self, dim: int, semiring: Semiring[V] | None = None) -> None: ...
    def mul(self, a: SparseMatrix[int, int, V], b: SparseMatrix[int, int, V]) -> SparseMatrix[int, int, V]: ...
    def jdiv(self, a: SparseMatrix[int, int, V], c: SparseMatrix[int, int, V]) -> SparseMatrix[int, int, V]: ...
```

Canonical `EXP-0012` constructors & falsification fixtures:
- `j4_jordan_quantale()` (minimal 4-element non-associative special Jordan quantale)
- `e5_exceptional_jordan_quantale()` (minimal 5-element provably exceptional Jordan quantale on $N_5$)
- `a5_alternative_non_flexible()` (Tier 1 Artin-alternative quantale)
- `f5_flexible_non_moufang()` (Tier 2 flexible-alternative quantale)
- `m7_moufang_quantale()` (Tier 3 Moufang / 2-gen associative quantale)
- `dk4_unital_drift_kleene()` (idempotent differential–Kleene semiring with $D(\mathbf{1}) > \mathbf{0}$)
- `ShuffleDeconcatBialgebra`, `ConcatUnshuffleBialgebra`, and `NonCommMatrixBialgebra` ($\mathcal{O}_{\mathrm{nc}}(M_n)$)

### 4. Verification Oracles (`src/algebrax/verification/`)

- `verify_quantale_laws(q, samples)`, `verify_unital_quantale_laws(q, samples)`, `verify_non_assoc_quantale_laws(q, samples)`, `verify_unital_non_assoc_quantale_laws(q, samples)`: one oracle per quantale protocol. All check complete-lattice laws, bilateral join preservation and residuation; the associative ones also check associativity; the unital ones also check the unit and Kleene star (left unfold and leastness, plus right unfold and induction when associative).
- `verify_jordan_quantale_laws(q, samples)` & `verify_jordan_specialness_criterion(q, samples)`: verifies Jordan identity, symmetric residuation, and Pratt's pure induction separator (passes $J_4$ & `TropicalMatrixJordanQuantale`, falsifies $E_5$).
- `verify_artin_moufang_tier(q, samples)`: classifies exact tier (`Alternative`, `Flexible`, `Moufang`, `Associative`).
- `verify_kleene_hopf_laws(b, samples)`: verifies convolution star unfold/induction laws and classifies the 2×2 lax/exact homomorphism quadrant.
- `verify_unital_drift_star_law(d, samples)`: verifies $D^*(a^*) = D^*(\mathbf{1}) \cdot (D^*(a))^*$.

---

## Backwards Compatibility

- **Intentional Soundness Hardening on `ActionAlgebra`:** Adding `LawAssociative` to `ActionAlgebra` requires concrete `ActionAlgebra` implementations to declare `is_associative = True`. All existing AlgebraX `ActionAlgebra` classes (`RelationActionAlgebra`, etc.) will be updated in lockstep so zero existing callers break.
- All new protocols and `algebrax.lattice._quantale` classes are strictly additive, with the exception of the review-driven renames below.
- **Review-driven renames (R2):** `Quantale` now denotes the original associative, non-unital notion. The previous unital definition becomes `UnitalQuantale`, and `FiniteQuantale` becomes `FiniteUnitalQuantale` without `require_associative`. Both were introduced by this EP and have no release history, so the rename is safe now. All in-repo users (verifiers, registry, docs, recipe, tests) move in the same change.

---

## How to Teach This / Documentation Plan

1. Add a **"Quantales, Scott Domains & Subtraction-Free Non-Associative Algebras"** section to `docs/guide/algebra/lattices_and_order.md` explaining the 3-tier Artin split ($A_5 \subsetneq F_5 \subsetneq M_7$), why $E_5$ is a 5-element subtraction-free Albert algebra, and how $\circledast$ generalizes Hopf antipodes to unbounded fork–join closures.
2. Add a Tier-4 recipe demonstrating tropical matrix Jordan quantales, $E_5$ specialness falsification, and path-language generation in $\mathcal{O}_{\mathrm{nc}}(M_2)$.

---

## Reference Implementation

- **Research Compendiums:**
  - [`references/explorations/EXP-0012-subtraction-free-idempotent-corners/README.md`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0012-subtraction-free-idempotent-corners/README.md)
  - [`references/explorations/EXP-0013-lattice-and-order-continent/README.md`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0013-lattice-and-order-continent/README.md)
- **Z3 Synthesis & Prototypes:**
  - [`references/explorations/EXP-0012-subtraction-free-idempotent-corners/sources/z3_corner_hunter.py`](https://github.com/erivlis/algebrax/blob/main/references/explorations/EXP-0012-subtraction-free-idempotent-corners/sources/z3_corner_hunter.py)
  - [`playground/idempotent_corners_prototype.py`](https://github.com/erivlis/algebrax/blob/main/playground/idempotent_corners_prototype.py)

---

## Post-Implementation Review (2026-12-05)

A code review of the delivered changes found the following issues. Items R1–R4 are defects (R1–R3 reproduced by running the code or tests; R4 reproduced by timeout); R5–R7 are hardening nits; R8–R10 come from the follow-up Council review (R8 is a protocol-consistency defect, R9 an unspecified semantics question, R10 documentation drift). A test run on 2026-12-05 gave `tests/algebrax/test_quantale.py`: 2 failed (R1, R3) and 26 passed; `tests/algebrax/test_registry_invariants.py`: 16 passed. The registry counts claimed in the change log (138 catalog entries, 72 protocols, 19 law witnesses) were confirmed. Each has a stated required resolution. No code has been changed yet; the checklist is tracked under [Open Questions](#open-questions).

### Defects

- **R1 — Non-monotone Kleene-fixpoint example** (`tests/algebrax/test_quantale.py::test_scott_domain_flat_domain_without_top_and_kleene_fixpoint`, `recipes/quantales_and_subtraction_free_algebras.py` §1, and its `.ipynb` copy).
  The `step` function maps `bot → 1` but `0 → 0`, although `bot ≤ 0`, so it is not monotone. `ScottDomain.kleene_fixpoint(step)` correctly raises *"requires a Scott-continuous (monotone) endofunction"*. The test fails and the recipe aborts in section 1, never reaching the Jordan, Moufang, or Kleene-Hopf sections.
  **Resolution:** replace `step` with a monotone map (e.g. constant `1`) in the test, the recipe, and the notebook.
- **R2 — `FiniteQuantale(require_associative=False)` still claims associativity** (`src/algebrax/lattice/_quantale.py`, `FiniteQuantale`).
  `FiniteQuantale` inherits `Quantale`, which includes `LawAssociative`, so the protocol's default `is_associative` returns `True` regardless of `_is_assoc_cache`. A non-associative table yields `is_associative_mul() == False` but `.is_associative == True`, and `isinstance(q, ActionAlgebra)` / `isinstance(q, LawAssociative)` both hold. This reopens the soundness hole that the `ActionAlgebra` hardening in §2 was meant to close, and the registry and law-witness verifiers then treat a non-associative structure as an Action Algebra.
  **Root cause:** the design conflates two axes, unit and associativity, in a single `Quantale` protocol and lets one class toggle associativity at runtime. Mathematically, a quantale in the original (Mulvey/Rosenthal) sense is associative and needs no unit; unital and non-associative quantales are separate notions. A runtime flag cannot change a class's protocol conformance.
  **Resolution (decided):** model the two axes as four flat protocols (see §2): `Quantale` (original: associative, no unit), `UnitalQuantale` (adds `HasOne`; the Kleene/Action setting), `NonAssocQuantale`, and `UnitalNonAssocQuantale`. Concretely:
  - Redefine `Quantale` without `HasOne`; add `UnitalQuantale`, `NonAssocQuantale`, `UnitalNonAssocQuantale`. The Jordan/Alternative/Flexible/Moufang protocols specialise `UnitalNonAssocQuantale`.
  - Rename `FiniteQuantale` → `FiniteUnitalQuantale` and remove `require_associative`; it always requires associativity and rejects other tables with `ValueError`. Add `FiniteUnitalNonAssocQuantale` (or route to the existing Jordan/Alternative classes) for non-associative tables; its `is_associative` is derived from the table, never inherited.
  - Update dependents: `verify_quantale_laws` (split into unital and non-unital variants, or make the unit optional), the registry entries and law-witness bridge, `ActionAlgebra` documentation (compatible with `UnitalQuantale`, not bare `Quantale`), the guide section, the recipe, and the tests.
  - Rejected alternatives: (a) overriding `is_associative` per instance (leaves one class conforming to a protocol it may violate), and (c) shipping only three protocols and skipping `NonAssocQuantale` (no current user, but it leaves the lattice incomplete; the protocol is tiny and costs almost nothing).
  - **Canon rationale ([EP-0005](EP-0005-universal-algebraic-protocol-architecture.md)):** the "Algebraic Isomer Dilemma" there establishes that structures sharing an operational signature but differing in equational theory must be distinct flat protocols distinguished by law witnesses (the `Ring` / `NonAssocRing` precedent). EP-0005 §4 has concrete classes nominally inherit their Layer-2 protocol and its default `is_associative -> Literal[True]`, so a single concrete class cannot be both associative and non-associative. This is why a runtime flag (`require_associative`) or a single class that derives associativity from its table is unsound here, and why the `PRINCIPLES.md` "Mode vs. Type" heuristic does not apply to distinct algebraic varieties.
- **R3 — Test regex does not match the error message** (`tests/algebrax/test_quantale.py::test_finite_quantale_rejects_non_associative_and_non_join_preserving_tables`).
  `pytest.raises(ValueError, match='associative')` does not match `"Multiplication violates associativity on (2, 2, 3)."`, since `associative` is not a substring of `associativity`.
  **Resolution:** use `match='associativity'` (or reword the message).
- **R4 — Exponential time in `conv_star` / `adams`** (`src/algebrax/algebra/_hopf.py`).
  Each `convolve` level recomputes `coproduct(x)` and re-evaluates the previous level on every basis pair, giving about `|Δ(x)|^depth` work. For `ConcatUnshuffleBialgebra`, `|Δ(w)| = 2^len(w)`. Nothing is memoised, including `_shuffle_words` and `_unshuffle_word`. `ShuffleDeconcatBialgebra().conv_star(frozenset({'abcdef'}))` did not finish within 200 s, so `verify_kleene_hopf_laws` (which also checks idempotence of `conv_star`) is effectively unusable beyond about 5-letter words.
  **Resolution:** exploit union-linearity: compute `conv_star` and `adams` per basis element, memoise the results (and the word-level coproduct helpers), or compute ψ_k iteratively on sets. Add a regression test with a bounded-time 6-letter word.

### Hardening Nits

- **R5 — `TropicalMatrixJordanQuantale.leq` does not normalise `b`** (`_quantale.py`). `leq(a, b)` is `add(a, b) == b`, but `add` drops explicit zero (`+inf`) entries and `b` is compared as given, so `leq({0:{1:1.0}}, {0:{1:1.0, 0:inf}})` returns `False` for equal matrices. **Resolution:** normalise `b` (via `_clean`) before comparing, and range-check both arguments.
- **R6 — Inconsistent index validation in `TropicalMatrixJordanQuantale`** (`_quantale.py`). `assoc_mul` checks only row indices; `add` silently drops rows with index ≥ `dim`; `star` raises `IndexError`; column indices are unchecked. **Resolution:** one shared validation helper (rows and columns) called from `add`, `assoc_mul`, `star`, and `leq`.
- **R7 — `_lattice_from_join_table` trusts the supplied add table** (`_quantale.py`). The order is built from `add_table[i][j] == j` only, and `FiniteLattice` then computes its own joins, so a mistyped cell silently yields a different lattice; a short row raises an unhelpful `IndexError`. **Resolution:** check row lengths, and after construction assert `lattice.join(i, j) == add_table[i][j]` for all pairs, raising `ValueError` on mismatch.

- **R8 — Jordan/Alternative quantale protocols are not quantale protocols** (`src/algebrax/algebra/_non_assoc.py`, `src/algebrax/lattice/_quantale.py`).
  `JordanQuantale`, `AlternativeQuantale`, `FlexibleAlternativeQuantale` and `MoufangQuantale` have no `HasJoin`, `HasMeet`, `HasBounds` or `LawComplete` in their bases. The concrete classes (`FiniteJordanQuantale`, `FiniteAlternativeQuantale`) add these themselves, so the protocols do not witness completeness and a bare `JordanQuantale` is not structurally a quantale. This also contradicts the specialisation relationship stated in §2.
  **Resolution:** add `HasJoin`, `HasMeet`, `HasBounds` and `LawComplete` to the four protocols (or derive them from `UnitalNonAssocQuantale` by listing its bases explicitly, since protocols stay flat), remove the redundant bases from the concrete classes, and add a test that each is an instance of `UnitalNonAssocQuantale` and that none is an instance of `LawAssociative`.
- **R9 — Star on non-associative quantales is unspecified** (`Quantale` docstring, `_FiniteQuantaleBase` star computation).
  The docstring defines $a^* = \bigvee_{n \ge 0} a^n$, which depends on bracketing without associativity. The least fixed points of $x = \mathbf{1} \vee a \cdot x$ and $x = \mathbf{1} \vee x \cdot a$ can differ. The review did not determine which one the code computes for the Jordan and Alternative classes.
  **Resolution:** state in the EP and in the docstrings which fixpoint defines `star` on non-associative structures (and that `plus(a)` is $a \cdot a^*$ or $a^* \cdot a$ accordingly), keep $\bigvee a^n$ only for the associative case, and add a test (using $E_5$ or $A_5$) that pins the behaviour and shows the two fixpoints on a table where they differ, or documents that they coincide.
- **R10 — Stale docstrings after the quantale split** (`src/algebrax/algebra/_lattice.py`, `src/algebrax/lattice/_quantale.py`).
  The `Quantale` protocol docstring still says "Unital quantale", and the `FiniteQuantale` docstring and module docstring still advertise `require_associative`. The EP-0002 AMDS sections (`Algebraic Signature:`, `Carrier:`, `Operations:`, `Properties:`, `Applications:`) must describe the final four-protocol lattice.
  **Resolution:** update all docstrings in the same change as R2.

### Status Implication

The 2026-12-04 *Final* status and change-log claim of a complete, verified delivery were not accurate: one shipped test fails by construction, the shipped recipe fails in section 1, and the protocol hierarchy is inconsistent (R8). The status is therefore demoted to *Accepted* (EP-0000: design approved, implementation in progress) and `docs/eps.md` is updated to match. The EP returns to *Final* only when every item in the checklist below is cleared and the quantale tests, the registry tests, and the recipe all pass.

---

## Rejected Ideas

1. **Adding `LawAssociative` to the Base `Semiring` Protocol:**
   *Rejected*: Would break lightweight duck-typed third-party semirings that rely on `verify_semiring_laws` rather than explicit witness properties. Scoping `LawAssociative` to `ActionAlgebra` and `Quantale` closes the Pratt induction soundness hole without disrupting duck-typed semirings.
2. **Reusing `HasStar` (`star`) for Kleene–Hopf Convolution Star $\circledast$:**
   *Rejected*: A bialgebra can simultaneously possess a multiplicative Kleene star $a^*$ and a convolution star $\circledast(a)$. Introducing `HasConvStar` (`conv_star`) prevents method-name collision while staying flat under `EP-0005`.
3. **A Single `Quantale` Protocol / `FiniteQuantale` with an `require_associative` Mode Flag (post-review):**
   *Rejected*: Conflates the unit and associativity axes and lets one class toggle its equational theory at runtime, which `isinstance` and the law witnesses cannot see (review item R2; EP-0005 isomer dilemma). Replaced by four flat protocols and distinct concrete classes.
4. **Shipping `z3-solver` as a Runtime Dependency for Model Synthesis:**
   *Rejected*: Violates AlgebraX's zero-dependency core invariant. All Z3 finite-model proofs remain optional dev-time verification tests (`tests/verifications/`), while the synthesized minimal witnesses ($J_4, E_5, A_5, F_5, M_7, D_3, DK_4$) ship as pure-Python finite tables.

---

## Open Questions

- [x] Should `ShuffleDeconcatBialgebra` and `NonCommMatrixBialgebra` live in `algebrax.lattice._quantale` or in `algebrax.algebra._hopf` (co-located with `GroupHopfAlgebra` from `EP-0206` / `EP-0252`)?
      **Resolved:** Implemented `Semibialgebra`, `KleeneHopfBialgebra`, `ShuffleDeconcatBialgebra`, `ConcatUnshuffleBialgebra`, and `NonCommMatrixBialgebra` in `src/algebrax/algebra/_hopf.py` alongside `GroupHopfAlgebra` and `DividedPowerCoalgebra`, and re-exported them cleanly in `algebrax.algebra`, `algebrax.lattice._quantale`, and `algebrax.lattice`.
- [x] Should `dk4_unital_drift_kleene()` coordinate directly with Phase 11's `HasSkewDerivation` (`EP-0240`) so positive Leibniz derivations reuse `diff(a, var_index=0)` cleanly?
      **Resolved:** `FiniteDifferentialKleene` implements `HasDerivation[T]` with `def diff(self, a: T, var_index: int = 0) -> T`, preserving forward compatibility with Phase 11's `HasSkewDerivation` (`EP-0240`).

### Post-Implementation Review Follow-ups

- [x] **R1:** Make the Kleene-fixpoint `step` monotone in the test, the recipe, and the notebook. *(Done 2026-12-06: constant map.)*
- [x] **R2:** Implement the four-protocol quantale lattice (`Quantale`, `UnitalQuantale`, `NonAssocQuantale`, `UnitalNonAssocQuantale`); rename `FiniteQuantale` → `FiniteUnitalQuantale` and drop `require_associative`; add `FiniteUnitalNonAssocQuantale`; update the verifiers, registry, docs, recipe and tests. *(Done 2026-12-06. Verifiers: `verify_quantale_laws`, `verify_unital_quantale_laws`, `verify_non_assoc_quantale_laws`, `verify_unital_non_assoc_quantale_laws`. The registry's non-associative-carrier detection now also recognises `NonAssocQuantale` / `UnitalNonAssocQuantale`, otherwise a generic non-associative carrier was inferred to be a `Semiring` / `KleeneAlgebra`.)*
- [x] **R3:** Fix the `match='associative'` regex (the test is now `test_finite_unital_quantale_rejects_non_associative_and_non_join_preserving_tables`). *(Done.)*
- [x] **R4:** Memoise / per-basis compute `conv_star` and `adams` in `_hopf.py`; add a bounded-time 6-letter regression test. *(Done: per-basis memoisation inside `convolve`, bounded `lru_cache` on the word helpers. A 6-letter word that did not finish in 200 s now takes about 2 s for the two `conv_star` passes.)*
- [x] **R5:** Normalise `b` in `TropicalMatrixJordanQuantale.leq`. *(Done.)*
- [x] **R6:** Unify row/column index validation in `TropicalMatrixJordanQuantale`. *(Done: shared `_validate` in `add`, `assoc_mul`, `mat_ldiv`, `mat_rdiv`, `star`, `leq`, `meet`.)*
- [x] **R7:** Validate the add table against the induced join in `_lattice_from_join_table`. *(Done: row length, entry range and induced-join checks.)*
- [x] **R8:** Give the Jordan/Alternative/Flexible/Moufang quantale protocols `HasJoin`, `HasMeet`, `HasBounds` and `LawComplete`; remove the redundant bases from the concrete classes; add the `UnitalNonAssocQuantale` / not-`LawAssociative` test. *(Done. `TropicalMatrixJordanQuantale` gained `bot`, `top`, `join`, `meet`, `join_all`, `meet_all` so it genuinely conforms.)*
- [x] **R9:** Specify and test the star semantics on non-associative quantales (which fixpoint, and the matching `plus`). *(Done: left-nested least fixed point of $y \mapsto \mathbf{1} \vee a \cdot y$ with $a^+ = a \cdot a^*$; documented on the protocols, the finite classes and in the guide; pinned by `test_kleene_star_on_non_associative_quantales_is_the_left_nested_least_fixpoint`, including coincidence with the right-nested fixed point for the commutative $J_4$.)*
- [x] **R10:** Refresh the `Quantale`, `FiniteQuantale` and module docstrings to the four-protocol design (with R2). *(Done.)*
- [x] **R11:** `conv_star` was a *depth-truncated* sum $\bigoplus_{k=0}^{d} \psi_k$ (default `max_conv_depth=5`), not idempotent on words with 6 or more distinct letters. *(Done: for the word bialgebras the Boolean support of $\psi_k(w)$ is constant for $k \ge |w|$, so `conv_star` now uses $\max(d, \max_{w}|w|)$ and is exact; `NonCommMatrixBialgebra` keeps the cap as part of its definition. Pinned by `test_conv_star_is_exact_for_words_longer_than_the_default_depth`; the registry fixtures now use `max_conv_depth=1` with a 3-letter sample.)*
- [x] **Exit criteria:** `tests/algebrax/test_quantale.py`, `tests/algebrax/test_registry_invariants.py` and `recipes/quantales_and_subtraction_free_algebras.py` pass, then restore status to *Final*, update `docs/eps.md`, and correct the change log.

---

## Change Log

* **2026-12-06:**
    * Resolved R11 (exact `conv_star` for word bialgebras), refreshed the 139 / 75 counts in user docs, and restored status to *Final*.
    * Implemented review items R1–R10 (code, tests, recipe and notebook, user docs). Full suite: 1236 passed after updating one stale expectation in `test_type_safety.py` (`ActionAlgebra` now carries `is_associative`). Registry is now 139 catalog entries and 75 protocols (19 law witnesses unchanged); several user docs still quote 138 and 72. Added R11 (open): `conv_star` is depth-truncated and not idempotent on words of 6 or more distinct letters. Status stays *Accepted* until R11 is resolved.
* **2026-12-05:**
    * Demoted status from *Final* to *Accepted* (and updated `docs/eps.md`) pending the review follow-ups; added Council findings R8 (Jordan/Alternative protocols lack the complete-lattice bases), R9 (star semantics without associativity) and R10 (stale docstrings), and recorded the verified test and registry counts. Corrected the §2 claim that those protocols already specialise `UnitalNonAssocQuantale`.
    * Specified the four-protocol quantale lattice in §2 (`Quantale` in the original associative, non-unital sense; `UnitalQuantale`; `NonAssocQuantale`; `UnitalNonAssocQuantale`) and renamed `FiniteQuantale` → `FiniteUnitalQuantale` without `require_associative` in §3; recorded as the resolution of R2.
    * Added the **Post-Implementation Review** section recording findings R1–R7 (4 defects, 3 hardening nits) with required resolutions, and the matching follow-up checklist under Open Questions. Noted that the *Final* status is provisional until R1–R4 are resolved. No code changes in this entry.
* **2026-12-04:**
    * Promoted to **Final**: delivered Layer-1 mixins (`HasConvStar`, `LawFlexible`, `LawMoufang`, `LawCocommutative`), `ActionAlgebra` associativity hardening (`LawAssociative`), 7 flat Layer-2 protocols (`Quantale`, `JordanQuantale`, `AlternativeQuantale`, `FlexibleAlternativeQuantale`, `MoufangQuantale`, `Semibialgebra`, `KleeneHopfBialgebra`), concrete structures & factories (`FiniteQuantale`, `ScottDomain`, `TropicalMatrixJordanQuantale`, `FiniteJordanQuantale`, `FiniteAlternativeQuantale`, `FiniteFlexibleAlternativeQuantale`, `FiniteMoufangQuantale`, `FiniteDifferentialKleene`, `ShuffleDeconcatBialgebra`, `ConcatUnshuffleBialgebra`, `NonCommMatrixBialgebra`, plus $J_4, E_5, A_5, F_5, M_7, D_3, DK_4$), 11 verification oracles (`src/algebrax/verification/_quantale.py`), full registry & verification-bridge integration (138 catalog entries, 72 protocols, 19 law witnesses, 48 protocol verifiers), unit/property test suite (`tests/algebrax/test_quantale.py`), user guide section (`docs/guide/algebra/lattices_and_order.md`), and Tier-4 recipe (`recipes/quantales_and_subtraction_free_algebras.py`).
* **2026-11-28:**
    * Initial Draft authored from `EXP-0012` & `EXP-0013` as Phase 12 Wave 5.
