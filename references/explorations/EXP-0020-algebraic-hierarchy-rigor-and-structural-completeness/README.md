# EXP-0020: Algebraic Hierarchy Rigor, Structural Completeness & Foundational Guard Heuristics

| Field           | Value                                                                                                                                                                                                                                   |
|:----------------|:----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **EXP**         | 0020                                                                                                                                                                                                                                    |
| **Title**       | Algebraic Hierarchy Rigor, Structural Completeness & Foundational Guard Heuristics                                                                                                                                                      |
| **Author**      | Eran Rivlis & The Grand Council (Russell, Noether, Golem, Shannon, Popper & Feynman)                                                                                                                                                    |
| **Status**      | Active                                                                                                                                                                                                                                  |
| **Type**        | Architectural & Research Exploration                                                                                                                                                                                                    |
| **Created**     | 2026-12-10                                                                                                                                                                                                                              |
| **Updated**     | 2026-12-10                                                                                                                                                                                                                              |
| **Related EPs** | [EP-0001](../../../docs/proposals/EP-0001-mathematical-manifesto-core-invariants-and-foundational-canon.md), [EP-0002](../../../docs/proposals/EP-0002-mathematical-docstring-standards-and-algebraic-signatures.md), [EP-0003](../../../docs/proposals/EP-0003-axiomatic-verification-and-property-based-testing.md), [EP-0004](../../../docs/proposals/EP-0004-unboxed-storage-and-sparse-carrier-invariance.md), [EP-0005](../../../docs/proposals/EP-0005-universal-algebraic-protocol-architecture.md), [EP-0006](../../../docs/proposals/EP-0006-algebraic-morphisms-and-structural-mappings.md), [EP-0099](../../../docs/proposals/EP-0099-expansion-roadmap.md), [EP-0231](../../../docs/proposals/EP-0231-algebraic-signal-processing-ntt-and-mobius-transforms.md), [EP-0255](../../../docs/proposals/EP-0255-unified-algebraic-structure-registry-and-cli.md) |

---

## 1. Abstract & Context

During the Phase 10 Wave 2 (`EP-0231`) Grand Council hardening pass and `ty check src` static analysis, four seemingly localized design questions exposed a deep, systemic class of architectural irregularities across `algebrax.algebra` and its domain consumers:

1. **The Minimal-Data & Coefficient-Ring Question**: `PolynomialModulusIdeal` originally accepted a full `CommPolynomialAlgebra[V]` (`ring`) solely to extract `ring.coeff_ring`, leaving `self.ring` unused while confusing callers about whether `ring` meant $R$ or $R[x]$. Because the univariate ring $R[x]$ is uniquely determined by $R$ alone (one generator, one admissible monomial order), the minimal defining data is strictly `(coeff_ring: CommRing[V], modulus)`.
2. **The `MonoidRing` vs. `MonoidAlgebra` Gap**: `algebrax` has `MonoidAlgebraSemiring`, `MonoidAlgebra`, and `CommMonoidAlgebra`, but no `MonoidRing`. Because `MonoidAlgebra` does not guard its coefficient structure, passing a non-commutative ring (e.g., `CliffordAlgebra(2, 0)`) produces a valid **monoid ring** $R[M]$ that **violates $R$-algebra bilinearity** ($r \cdot (a \cdot b) \neq a \cdot (r \cdot b)$), while passing a subtraction-free `Semiring` (e.g., `ModularSemiring(5)`, `TropicalSemiring()`, `StandardSemiring`) silently claims `Ring` + `Algebra` and falls back to raw Python unary `-c`.
3. **Symptom-Masking Type Unions (`Semiring[V] | Ring[V]`)**: In `src/algebrax/harmonic/_mobius.py`, `_load_semiring_buffer` and `fast_zeta_transform` were widened to `Semiring[V] | Ring[V]` solely to appease `ty` — even though every `Ring` is mathematically a `Semiring`. This was *not* a limitation of flat protocol composition, but a direct side effect of `Semiring` protocol pollution (`_repr_html_`, `catalog`, `normalize`, `__protocol_attrs__`), demonstrating why APIs must never paper over protocol impurities with redundant union types.
4. **Alternative Algebraic Aspects Beyond Inheritance**: Many structures admit genuinely distinct derived algebraic views on the same carrier (e.g., an associative `Ring`/`Algebra` viewed as its commutator `LieAlgebra`, special `JordanAlgebra`, opposite ring $A^{\mathrm{op}}$, or additive vs. multiplicative `Monoid`; an idempotent `Semiring` viewed via its natural order `Poset`; a `BooleanAlgebra` viewed as a Boolean `Ring`), which cannot be modeled by simple inheritance without method collisions or protocol bloat.

To avoid fixing such irregularities piecemeal, this exploration conducts a **full empirical audit** of the entire algebraic hierarchy (`src/algebrax/algebra/`, domain subclasses, `registry.py`, `verification/_registry_bridge.py`, and `EP-0001`–`EP-0006`) with two explicit aims:

- **Aim (a) — Complete Irregularity & Structural Completeness Map**: Catalog missing algebraic tiers, broken protocol/subtyping contracts, constructor-guard gaps, mutable-invariant hazards, unsafe fallbacks, and multi-aspect view patterns across the codebase with concrete structural corrections.
- **Aim (b) — Foundational Heuristics & Automated Governance**: Distill a concise, actionable set of architectural heuristics (**H1–H9**) and CI meta-tests to amend into the Single-Digit Foundational Canon (`EP-0001` through `EP-0006`) so these defect classes are prevented structurally in future phases.

All empirical claims are backed by three line-numbered audit tracks bundled in [`raw/audit_evidence.md`](./raw/audit_evidence.md), a baseline `ty check src` scan (**496 diagnostics**), and the executable reproduction probe [`prototypes/hierarchy_audit_probe.py`](./prototypes/hierarchy_audit_probe.py).

---

## 2. Exploration & Options Analysis

### 2.1 Live Reproducible Evidence (`prototypes/hierarchy_audit_probe.py`)

Running `.venv\Scripts\python.exe references/explorations/EXP-0020-algebraic-hierarchy-rigor-and-structural-completeness/prototypes/hierarchy_audit_probe.py` against the live codebase confirms **9 distinct structural failure modes**:

| # | Live Probe | Observed Behavior | Root Irregularity |
|:-:|:---|:---|:---|
| 1 | `StandardField(int).inv(2)` | `isinstance(..., Field) == True`, returns `0.5` (`float`) | **Lying constructor & carrier-closure violation** (no `StandardRing` for $\mathbb{Z}$) |
| 2 | `MonoidAlgebra(ModularSemiring(5)).neg({0: 2})` | Claims `Ring` + `Algebra`, returns `{0: -2}` (not `3 mod 5`); `PolynomialAlgebra(TropicalSemiring()).neg({0: 2.0})` succeeds silently | **Semiring/Ring/Algebra conflation** + unsafe raw `-c` duck-fallback |
| 3 | `MonoidAlgebra(CliffordAlgebra(2, 0))` | Claims `Algebra`, yet `r*(a*b) = {1: {(1,2): 1.0}}` $\neq$ `a*(r*b) = {1: {(1,2): -1.0}}` | **Missing `MonoidRing` tier** + missing `CommRing` guard on `Algebra` scalars |
| 4 | `CommMonoidAlgebra(F, monoid=_AddNat(CommMonoid))` | **Raises `TypeError`** (`isinstance(cm, LawCommutative) == False`) | **Active runtime bug**: `_monoid.py` `CommMonoid` omits `LawCommutative` |
| 5 | `isinstance(IntegerModuloIdeal(5), LieIdeal)` & `isinstance(lambda x: x+1, RingHom)` | Both evaluate to **`True`** | **Unresolved ideal & morphism isomers** (`EP-0005`/`EP-0006` gap) |
| 6 | `QuotientAlgebra(so_n(3), SubspaceLieIdeal(set()))` | `isinstance(..., HasOne) == True`, then `.one` raises `AttributeError` | **Unital `QuotientSemiring` inheritance** on non-unital `NonAssocAlgebra` |
| 7 | `PAdicField(p=2.0, precision=2.5)` | Accepted silently (`p=2.0`, `precision=2.5`) | **Missing `int`/non-`bool` constructor guard** (`2.0 in (2, 3)` is `True`) |
| 8 | `isinstance(_FakeComm(is_commutative=False), LawCommutative)` | Evaluates to **`True`** | Runtime `@runtime_checkable` checks `hasattr`, not `True` witness value |
| 9 | `Semiring.__protocol_attrs__` & `CliffordAlgebra(2,0).coeff_semiring` | Static `ty` rejects `Ring`/`Field`/`CommRing` as `Semiring` (496 diagnostics); `CliffordAlgebra` passes `StandardSemiring` (`Ring=False`) into `QuotientMonoidAlgebra` | **Protocol pollution** (`_repr_html_`/`catalog`/`normalize` on `Semiring`) + base-ring gap |

---

### 2.2 Six-Category Map of Codebase Irregularities

#### Category 1 — Protocol Purity & Static Subtyping Fracture (Root of `ty check src` Diagnostics)
- **`Semiring` Protocol Pollution (`src/algebrax/algebra/_semiring.py:50–184`)**: `Semiring` mixes pure capability (`zero, one, add, mul`) with concrete utilities (`nsum`, `power`), Jupyter display hooks (`_repr_latex_`, `_repr_html_` lazily importing `algebrax.display`), and registry/factory classmethods (`registry`, `catalog`, `default`, `normalize`, `create`). To keep runtime `isinstance()` working, L170–183 override `__subclasshook__` and monkey-patch `Semiring.__protocol_attrs__ = frozenset({'zero', 'one', 'add', 'mul'})`. Static type checkers (`ty`) ignore runtime `__protocol_attrs__`, so `Ring`, `CommRing`, `Field`, `StarSemiring`, `KleeneAlgebra`, and `ActionAlgebra` are **not statically assignable to `Semiring[V]`**, forcing `# type: ignore[arg-type]` / `cast` across `_monoid_algebra.py:220`, `_polynomial.py:358`, `_field.py:502`, `_quotient.py:84,126`, `matrix/core.py`, and `verification/`.
- **Missing PEP 544 Positional-Only Parameters (`/`)**: Zero Layer-1 `Has*` mixins (`_mixins.py:51–428`, `category/_mixins.py:26–170`) or homomorphism protocols (`_homomorphisms.py:25–95`) mark operational parameters positional-only (`/`). Concrete implementations using natural local names (`poly` vs `element` in `NilpotentIdeal`/`PolynomialTruncationIdeal`; `x` vs `v`/`c`/`h` in `PAdicField`/`GroupHopfAlgebra`; `a` vs `m` in `DividedPowerCoalgebra`) fail static protocol assignability.
- **Carrier Type Invariance (`dict` vs `Mapping`/`SparseVector`)**: `SparseVector[K, V]` is `Mapping[K, V]` (`typing.py:63`), while `SparseMPoly[V]` is `dict[Monomial, V]` (`_polynomial.py:28`) and `GaloisField` inherits `Field[dict[int, int]]` alongside `QuotientMonoidAlgebraSemiring[int, int]` (`Mapping[int, int]`). Both `MultivariatePolynomialAlgebra` (`_polynomial.py:302–438`) and `GaloisField` (`_field.py:453,527–553`) trigger `invalid-generic-class` and `incompatible-method-override` LSP violations; `NilpotentIdeal`, `PolynomialTruncationIdeal`, and `SubspaceLieIdeal` parameterize over `dict[...]` instead of `Mapping[...]`, making them statically incompatible with `QuotientMonoidAlgebraSemiring(ideal: Ideal[Mapping[K, T]])`.

#### Category 2 — Broken, Missing, or Collapsed Law Witnesses & Isomers
- **`_magma.py` & `_monoid.py` omit all `Law*` witnesses**: `Magma == Semigroup == Band`, `Monoid == CommMonoid`, `AddMonoid == AddCommMonoid`, `OpMonoid == OpCommMonoid`. This causes an **active runtime bug** where `CommMonoidAlgebra.__init__` (`_monoid_algebra.py:201`) checks `isinstance(monoid, LawCommutative)` and rejects valid `CommMonoid` classes.
- **Unresolved Isomers**:
  - `Module` == `VectorSpace` (`_module.py:57,78`).
  - `Ideal` == `LeftIdeal` == `RightIdeal` == `LieIdeal` (`_ideals.py:44,65,76,109`).
  - `Homomorphism` == `GroupHom` == `RingHom` == `LinearMap` == `LieAlgebraHom` (`_homomorphisms.py:26–95`).
  - `ConwaySemiring = StarSemiring` (`_semiring.py:254–255`) aliases a strictly stronger variety.
- **Omitted `Law*` on Concrete / Layer-2 Types**: `Semibialgebra` and `KleeneHopfBialgebra` omit `LawAssociative` (`_hopf.py:245,280`); `GroupHopfAlgebra` omits `LawCocommutative` (`_hopf.py:130`); `Ortholattice` omits `LawComplemented` (`_lattice.py:240`); `DualNumberAlgebra` omits `CommRing` (`_dual.py:12`); `KnotSemiring` and `ProvenanceSemiring` omit `CommSemiring`/`LawCommutative` (`semiring/algebraic.py:16,58`).
- **Dynamic Instance-Level Law Mutation**: `MultivariatePolynomialAlgebra` sets `self.is_lie = True` dynamically only for even `n_vars` (`_polynomial.py:356–357`) while defining `bracket()` unconditionally on the class (so `isinstance(R_odd, HasBracket)` is `True` even though `bracket()` raises `ValueError`).
- **Incompatible Quantale vs. ActionAlgebra Split**: `UnitalQuantale` (`_lattice.py:513`) uses `join/meet/bot/top` (no `zero/add/star`), `ActionAlgebra` (`_action.py:37`) uses `zero/add/star/plus` (no `join/meet`), while `JordanQuantale`..`MoufangQuantale` (`_non_assoc.py:212–397`) mix both (and include `HasStar` without `HasPlus`).

#### Category 3 — Lying Constructors & Missing Type/Domain Guards
- **Base Fields & Rings**:
  - `StandardField(int)` (`_field.py:86–138`): claims `Field[int]` yet `inv(2) -> 0.5: float`; `StandardField(bool)` accepted; `tol=nan/-1` unchecked.
  - `PAdicField(p=2.0, precision=2.5)` (`_padic.py:37–58`): accepts `float`/`bool`; duplicates $O(\sqrt{n})$ primality instead of `_number_theory.is_probable_prime`; `norm()` underflows to `0.0` for large positive $v$.
  - `GaloisField` (`_field.py:484–506`): `validate_irreducible=False` permits constructing a nominal `Field` with zero divisors; `int(c) % p` coerces `bool`/`float`/`str`; inherited `mul` allows negative degrees while `add` rejects them.
  - `ModularField` (`_field.py:180–208`): arithmetic ops do not reject `bool`/`float` (unlike `multiplicative_order`/`nth_root_of_unity`).
- **Constructions & Domain Subclasses**:
  - `MonoidAlgebra`, `PolynomialAlgebra`, `QuotientMonoidAlgebra`, `CliffordAlgebra`, `GeneralizedCliffordAlgebra`, `QuantumCliffordAlgebra`, and `PathAlgebra` accept or pass bare `Semiring` (`StandardSemiring`) while nominally witnessing `Ring` + `Algebra`.
  - `GroupHopfAlgebra` (`_hopf.py:142–153`) checks `Ring` (allowing non-commutative scalars) and performs **zero** validation on `group` (falling back to `getattr(..., None)`).
  - `QuotientSemiring`, `QuotientRing`, `QuotientAlgebra`, `CommQuotientRing` (`_quotient.py:34–127`): none check `isinstance(ideal, Ideal)`, and only `CommQuotientRing` checks its base ring.
  - `GrothendieckGroup`, `GrothendieckRing` (`_grothendieck.py:42–149`): no `isinstance` checks on `monoid`/`semiring` or callables.
  - `CliffordAlgebra(p,q,r)`, `GeneralizedCliffordAlgebra`, `QuantumCliffordAlgebra` (`clifford.py:111–354`): zero bounds/type checks on signature parameters (`n_order <= 0` or mismatched `len(signatures)` crash lazily).
  - `LieAlgebra(dim, structure_constants, ...)` (`lie/core.py:219–233`): never checks `dim == structure_constants.dim` or basis lengths.
  - `SymmetricMatrixJordanAlgebra` (`_non_assoc.py:407–454`): accepts `TropicalSemiring()` while hardcoding `-1.0` and `0.5`.
  - `IntegerModuloIdeal`, `NilpotentIdeal`, `PolynomialTruncationIdeal`, `MultivariatePolynomialAlgebra(n_vars=True)`: accept `bool` as `int`.
  - `DualNumberAlgebra.star(a)` (`_dual.py:64–70`): checks `p >= 1.0` instead of `abs(p) >= 1.0`; negative-`n` `nsum`/`power` semantics contradict each other across 7 classes.

#### Category 4 — Minimal-Data Violations & Inconsistent Parameter Naming
- **Redundant Inputs**: `LieAlgebra(dim, structure_constants)` (`dim` duplicates `structure_constants.dim`); `AlgebraicSignalModel(ring, modulus)` (only needs `coeff_ring` to define $R[x]/\langle P(x)\rangle$, though keeping `ring: CommPolynomialAlgebra` is reasonable only if explicitly acting on an existing ambient ring); `CommMonoidAlgebra(key_op, zero_key, monoid=..., commutative_monoid=True)` (`monoid` silently overrides `key_op`/`zero_key` and `commutative_monoid` is a dead flag); `QuotientMonoidAlgebraSemiring(quotient_fn=..., ideal=...)` (asymmetrically applies `quotient_fn` only in `mul` and `ideal` in `add`/`smul`).
- **9 Different Names for Coefficient/Base Structures**: `coeff_semiring`, `coeff_ring`, `field`, `ring`, `base_semiring`, `base_ring`, `base_algebra`, `cod_ring`, `semiring` — including `GroupHopfAlgebra(coeff_semiring: Ring[T])` and `KernelIdeal(cod_ring: HasZero[Cod])` where the name contradicts the type!

#### Category 5 — Mutable Public Invariants & Unsafe Duck-Typing Fallbacks
- **Desync-Prone Mutable Attributes**: `GaloisField.{p, irreduc_poly}`, `MultivariatePolynomialAlgebra.{field, n_vars, order, key_fn, is_lie}`, `MonoidAlgebraSemiring.{key_op, zero_key}`, `Quotient*.{base_semiring, base_ring, base_algebra, ideal}`, `PathAlgebra.{quiver, max_path_length}` (captured by closures!), `LieAlgebra.{dim, basis_names, matrix_basis}` (desyncs `_name_to_idx` and `_gram_inv`), `CliffordAlgebra.{p,q,r}`, `GroupHopfAlgebra.group`, `ModularSemiring.p`, `RelationActionAlgebra.domain`, `OctonionAlgebra.tol`, `AlgebraicSignalModel.{ring, ideal, filter_algebra}`, `AffineVariety.ring`.
- **Unsafe Fallbacks**: `MonoidAlgebra.neg` raw `-c` (`_monoid_algebra.py:160–164`), `QuotientMonoidAlgebraSemiring.mul` raw `== zero` instead of `make_zero_predicate` (`L289`), `NilpotentIdeal`/`PolynomialTruncationIdeal` `type(self.zero_coeff)(1)` (`_ideals.py:163,198`), `QuotientAlgebra.one` lazy `AttributeError` (`_quotient.py:130–134`), `PathAlgebra` dummy `zero_key` (`rep/quiver.py:248`), `KernelIdeal._elements_equal` bypassing `cod_ring.is_zero` (`_ideals.py:33–40`).

#### Category 6 — Verification & Registry Governance Blind Spots
- **Sample vs. Fixture Divergence**: `registry.py` examples (`PolynomialAlgebra(StandardSemiring(float))`, `StandardField(float)`) differ from `_registry_bridge.py` fixtures (`PolynomialAlgebra(StandardField(int))`, `StandardField(Fraction)`), allowing `StandardField(int)` to be used in 6 places without ever hitting `verify_field_laws()`.
- **Silent Skips**: 24 of 75 canonical protocols have no `PROTOCOL_VERIFIERS` entry (`_registry_bridge.py:1530–1531`); `_verify_single_law_witness` silently returns `None` on unhandled laws; only 2 of 19 `Law*` witnesses have Popper negative-control tests.
- **Partial Meta-Tests**: Flat composition and `(R, M)` ordering are checked on only 2 classes each instead of all 75 protocols; AST import-isolation scans only top-level imports against 5 prefixes (missing lazy `_semiring.py` imports); no `inspect.signature` assignability check exists.

---

### 2.3 Structural Completeness Map — Needed Tiers vs. Unnecessary Bloat

```mermaid
flowchart TD
    subgraph Scalars["Base Scalar & Domain Hierarchy"]
        SR["Semiring[V] (Pure Protocol)"] --> CSR["CommSemiring[V]"]
        SR --> R["Ring[V] (StandardRing / ModularRing)"]
        R --> CR["CommRing[V] (StandardCommRing)"]
        R --> IR["InvolutiveRing[V] (HasInvolution)"]
        CR --> ID["IntegralDomain[V]"]
        ID --> ED["EuclideanDomain[V]"]
        ED --> F["Field[V] (StandardField: float/complex/Fraction)"]
        F --> FF["FiniteField[V] (ModularField / GaloisField)"]
    end

    subgraph MonoidPoly["Monoid & Polynomial Constructions"]
        MAS["MonoidAlgebraSemiring[K,T] (Semiring S)"] --> CMAS["CommMonoidAlgebraSemiring[K,T] (CommSemiring + CommMonoid)"]
        MAS --> MR["MonoidRing[K,T] (Ring R, any M; Ring + Module, NOT Algebra)"]
        MR --> MA["MonoidAlgebra[K,T] (CommRing R, any M; Algebra + Ring)"]
        MA --> CMA["CommMonoidAlgebra[K,T] (CommRing R + CommMonoid M; CommAlgebra + CommRing)"]
        MAS --> PS["PolynomialSemiring[T] (S[x])"]
        MR --> PR["PolynomialRing[T] (R[x])"]
        CMA --> CPA["CommPolynomialAlgebra[V] (R[x])"]
    end

    subgraph Quotients["Quotient Constructions"]
        QS["QuotientSemiring[V]"] --> CQS["CommQuotientSemiring[V]"]
        QS --> QR["QuotientRing[V]"]
        QR --> CQR["CommQuotientRing[V]"]
        QNA["NonAssocQuotientAlgebra[R,V] (NO HasOne!)"] --> QLA["QuotientLieAlgebra[R,V]"]
        QNA --> QAA["AssocQuotientAlgebra[R,V] (HasOne + Algebra)"]
        QAA --> CQA["CommQuotientAlgebra[R,V] (CommAlgebra + CommRing)"]
    end
```

#### Decision Table: Which Missing Tiers Belong in Core vs. Out of Scope

| Candidate Tier | Mathematical Justification | Active Codebase Demand | Verdict |
|:---|:---|:---|:---:|
| **`StandardRing[V]` / `StandardCommRing[V]`** (`int`, `Fraction`, `float`, `complex`) + **`ModularRing(n)`** | Eliminates the `StandardField(int)` lie and `StandardSemiring`/`ModularSemiring` pretending to be rings | `registry.py`, `_registry_bridge.py`, `CliffordAlgebra`, `PathAlgebra`, `test_protocol_integrity.py` | **ADD (High Priority)** |
| **`MonoidRing[K, T]`** & **`QuotientMonoidRing[K, T]`** | $R[M]$ over non-commutative `Ring` $R$ is a ring + left $R$-module, **not** a bilinear $R$-algebra | Sound base between `MonoidAlgebraSemiring` and `MonoidAlgebra`; unblocks `CliffordAlgebra`/matrix-ring polynomials | **ADD (High Priority)** |
| **`CommMonoidAlgebraSemiring[K, T]`** & **`PolynomialSemiring[T]`** | Subtraction-free $S[M]$ / $S[x]$ over `Semiring`/`CommSemiring` without lying about `Ring` | `KnotSemiring`, `ProvenanceSemiring`, `PolynomialAlgebra(TropicalSemiring())` callers | **ADD (High Priority)** |
| **`CommAlgebra[R, M]`** protocol | Commutative associative $R$-algebra ($R$ commutative, $A$ commutative) | `CommMonoidAlgebra`, `CommPolynomialAlgebra`, `MultivariatePolynomialAlgebra`, `DualNumberAlgebra` | **ADD (High Priority)** |
| **`AssocQuotientAlgebra` / `CommQuotientAlgebra` / `QuotientLieAlgebra`** + non-unital `QuotientAlgebra` fix | Fixes `QuotientAlgebra(so(3), I)` falsely witnessing `HasOne`, and preserves `smul` on $R[x]/\langle P\rangle$ and $k[V]$ | `AlgebraicSignalModel.filter_algebra`, `AffineVariety.coordinate_ring`, `LieAlgebra` quotients | **ADD (High Priority)** |
| **`IntegralDomain`**, **`EuclideanDomain`**, **`FiniteField`** protocols | Bridges `CommRing` $\to$ `Field`; unifies `ModularField` & `GaloisField` (`characteristic`, `order`, `frobenius`) | `PolynomialModulusIdeal`, `_polynomial.py`, `_number_theory.py`, `algebrax.galois` | **ADD (Medium Priority)** |
| **`InvolutiveRing` (`HasInvolution`)** & **`LieAlgebra` protocol in `algebra/`** | Clean adjoint/conjugation capability; completes `HasBracket`/`LawLie`/`LieIdeal`/`LieAlgebraHom` | `OctonionAlgebra`, `InnerProductSpace`, `CliffordAlgebra`, `algebrax.lie` | **ADD (Medium Priority)** |
| **`NonUnitalRing` (`Rng`)** & **`ValuedField`** | Associative non-unital rings (ideals, compact ops); ultrametric valuation protocol | `PAdicField`, ideal subrings | **DEFER (Optional)** |
| **`PID`, `UFD`, `Loop`, `NearRing`, `CancelMonoid`, `Bimodule`, `Semifield`** | Non-constructive axioms or zero active dispatching algorithms in `algebrax` | None today | **EXCLUDE (Bloat)** |

---

### 2.4 Key Trade-Offs & Backwards-Compatibility Strategy

| Fork | Option 1 (Strict Break) | Option 2 (Clean Stratification + Migration) | Verdict |
|:---|:---|:---|:---|
| **`Semiring` Protocol Purity** | Strip `_repr_html_`, `nsum`, `power`, `catalog`, `normalize` from `Semiring` immediately | Split pure `@runtime_checkable class Semiring(HasZero, HasOne, HasAdd, HasMul, Protocol)` from concrete mixin `SemiringMixin` (or `BaseSemiring`) providing `nsum`/`power`/`_repr_*`, and keep `Semiring.catalog`/`normalize` as module-level helpers or via a clean metaclass/base without breaking `isinstance` or static `ty` | **Option 2** (0 `ty` errors, 100% API compat) |
| **`PolynomialAlgebra(StandardSemiring)`** | Reject bare `Semiring` immediately in `PolynomialAlgebra` | Introduce `PolynomialSemiring(Semiring)`, migrate `CliffordAlgebra` / `GeneralizedCliffordAlgebra` / `QuantumCliffordAlgebra` / `PathAlgebra` / `registry.py` onto `StandardField` / `StandardCommRing`, then require `CommRing` in `MonoidAlgebra`/`PolynomialAlgebra` (with `MonoidRing`/`PolynomialRing` for non-commutative `Ring`s) | **Option 2** (sound + safe migration) |
| **`StandardField(int)`** | Keep `StandardField(int)` with a warning | Introduce `StandardCommRing(int)` (alias `StandardRing`), migrate all 6 internal call sites, and raise `TypeError` in `StandardField(int)` / `StandardField(bool)` because $\mathbb{Z}$ is mathematically not a field and `inv(2) -> float` violates carrier closure | **Option 2 (Hard reject after internal migration)** |
| **Runtime `Law*` Truthiness** | Leave `@runtime_checkable` `hasattr` behavior | Add `__subclasshook__` (or helper `witnesses_law(obj, Law)`) checking `getattr(obj, attr, False) is True` on `Law*` mixins so `is_commutative = False` is rejected at runtime | **Check `is True` in `Law*` / verification dispatch** |

---

### 2.5 Alternative Algebraic Aspects & Functorial Views (Beyond Subtype Inheritance)

Not every relationship between algebraic structures is simple sub-signature inclusion (like `Ring` $\subset$ `Semiring` or `CliffordAlgebra` simultaneously satisfying `Algebra`, `Ring`, and `AddCommGroup` under pure flat protocols). Many mathematical structures induce **distinct derived algebraic aspects on the exact same carrier**, where method names or laws collide if forced into a single class hierarchy:

| Source Structure | Induced Algebraic Aspect | Derived Operations on Same Carrier |
|:---|:---|:---|
| Associative `Ring` / `Algebra` $A$ | **Commutator `LieAlgebra`** $A^-$ | $[a, b] = ab - ba$ |
| Associative `Algebra` $A$ ($\operatorname{char} \neq 2$) | **Special `JordanAlgebra`** $A^+$ | $a \circ b = \tfrac{1}{2}(ab + ba)$ |
| Associative `Ring` $A$ | **Opposite `Ring`** $A^{\mathrm{op}}$ | $a \cdot_{\mathrm{op}} b = b \cdot a$ |
| Any `Semiring` / `Ring` $R$ | **Additive `AddCommMonoid`/`CommMonoid`** $(R, 0, +)$ vs. **Multiplicative `Monoid`** $(R, 1, \cdot)$ | Explicitly selects which monoid operation feeds `MonoidAlgebra` / `CommMonoidAlgebra` |
| Idempotent `Semiring` $S$ (Tropical, Boolean, Kleene) | **Natural-Order `JoinSemilattice` / `Poset`** | $a \le b \iff a \oplus b = b$, $a \vee b = a \oplus b$ |
| `BooleanAlgebra` $B$ | **Boolean `Ring`** (Stone correspondence) | $a + b = a \triangle b$, $a \cdot b = a \wedge b$ |
| `Monoid` $M$ | **Delooping 1-Object `Category`** $\mathbf{B}M$ | Morphisms $= M$, composition $= \cdot$, $\mathrm{id}_\star = 1_M$ |

#### Comparative Evaluation of Aspect Manifestation Mechanisms

| Option | Mechanism | Pros | Cons | Verdict |
|:---|:---|:---|:---|:---:|
| **Option 1: Docstring & Registry Metadata Only** | Optional AMDS `Induced Aspects:` section (`EP-0002`) + `StructureEntry` metadata | Zero runtime surface; strong Freshman-Test discoverability | Non-executable; cannot pass a ring's commutator Lie structure to `verify_lie_laws` or its additive monoid to `CommMonoidAlgebra` | **Adopt as companion docs** |
| **Option 2: Stateless Functorial Views (Free Functions + Thin Read-Only Adapters)** | Free functor constructors (`as_lie_algebra(ring)`, `as_jordan_algebra(alg)`, `opposite_ring(ring)`, `additive_monoid(sr)`, `multiplicative_monoid(sr)`, `natural_order(idempotent_sr)`, `as_boolean_ring(ba)`) | **Zero element boxing** (`EP-0004` compliant — 1 stateless view per structure, native unboxed elements); mirrors Mathlib (`Additive`, `Multiplicative`, `MulOpposite`, `LieRing.ofAssociativeRing`) & existing `OppositeCategory`/`FinitePoset.dual()`; keeps protocols 100% pure & acyclic; eliminates `CommMonoidAlgebra`'s `hasattr` ladder and `MultivariatePolynomialAlgebra`'s dynamic `self.is_lie = True` hack | Requires a small, cohesive module (`algebrax.algebra._views`) kept strictly to canonical mathematical functors | **PRIMARY MECHANISM (Recommended)** |
| **Option 3: Conversion Methods Directly on Protocols** | `ring.as_lie()`, `ring.opposite()`, `semiring.as_poset()` on Layer-2 protocols | Tab-completion discoverability | **Violates H6 (Protocol Purity)** and creates circular imports across `_ring.py`, `_non_assoc.py`, `_lattice.py`, and `category/` | **REJECT** |
| **Option 4: Polymorphic `view_as(struct, Protocol)` Dispatch** | Thin dispatch table on top of Option 2 (`view_as(cl3, LieAlgebra)`) | Enables unified discovery and automatic Jupyter/CLI card *"Also viewable as: ..."* rows | Slightly magical if used as sole API | **OPTIONAL sugar on top of Option 2** |

---

## 3. Architectural Synthesis & Constraint Alignment

### 3.1 Aim (b) — The Nine Algebraic Architecture Heuristics (H1–H9)

To prevent this entire class of defects from recurring across Phases 10–13, we distill **nine enforceable design heuristics** and map each to its permanent home in the Single-Digit Foundational Canon (`EP-0001`–`EP-0006`):

| ID | Heuristic | Formal Rule | Canon Home |
|:-:|:---|:---|:---:|
| **H1** | **Constructive Honesty** *(No Lying Constructors)* | Every concrete Layer-3 class inheriting a Layer-2 protocol $P$ **MUST** enforce $P$'s mathematical preconditions in `__init__` (`isinstance`, `not isinstance(..., bool)`, finiteness, domain bounds). A constructor MUST NEVER succeed and yield an instance that passes `isinstance(x, P)` while violating $P$'s domain axioms (e.g., `StandardField(int)`, `PolynomialAlgebra(TropicalSemiring())`, `PAdicField(2.0, 2.5)`). | **`EP-0001`** & **`EP-0005`** |
| **H2** | **Minimal Defining Data** | Every algebraic constructor accepts **only the minimal independent mathematical data** required to determine the object (e.g., `IntegerModuloIdeal(n)` takes 0 rings, `PolynomialModulusIdeal(coeff_ring, modulus)` takes 1 ring $R$ because $R[x]$ is uniquely determined by $R$, `GroebnerIdeal(mpoly_ring, gens)` takes `MultivariatePolynomialAlgebra` because $(k, n, \prec)$ has 3 parameters). Never take a wrapper solely to unwrap a sub-object, and never duplicate an already-contained parameter (e.g., `dim` alongside `structure_constants.dim`). | **`EP-0001`** & **`EP-0005`** |
| **H3** | **Read-Only Invariant Encapsulation** | Extending `EP-0004`'s pure-carrier rule to structure instances: all constructor-validated mathematical invariants (`p`, `irreduc_poly`, `n_vars`, `order`, `coeff_ring`, `base_ring`, `ideal`, `group`, `key_op`, `zero_key`, `quiver`, `basis_names`) **MUST** be stored privately and exposed via read-only `@property` accessors (returning immutable views `tuple`/`frozenset`/`MappingProxyType`). Post-init mutation must never desynchronize cached closures or protocol invariants. | **`EP-0004`** |
| **H4** | **Strict Carrier Closure & Contravariant Inputs** | Every algebraic operation on carrier $V$ MUST return type $V$ (banning silent type widening like `int -> float` in `inv()`). Generic parameter types MUST accept covariant read-only abstractions (`Mapping[K, V]` / `SparseVector[K, V]`) on inputs and return concrete mutable `dict[K, V]` on outputs, eliminating `dict` vs `Mapping` LSP conflicts across `GaloisField`, `MultivariatePolynomialAlgebra`, and `Ideal`. | **`EP-0004`** |
| **H5** | **Scalar Centrality & Strict Semiring/Ring/Algebra Stratification** | Never conflate subtraction-free semirings, non-commutative rings, and bilinear algebras: `*Semiring` takes `Semiring`, `*Ring` takes `Ring`, and `Algebra[R, M]` / `NonAssocAlgebra[R, M]` / `MonoidAlgebra` **MUST** require commutative scalars (`CommRing[R]`) so $r \cdot (a \cdot b) = (r \cdot a) \cdot b = a \cdot (r \cdot b)$ holds. Non-unital quotients MUST NOT inherit `HasOne`. | **`EP-0005`** & **`EP-0003`** |
| **H6** | **Protocol Purity, Positional-Only Parameters (`/`) & No Type-Checker Appeasement Unions** | Layer-1 (`Has*`) and Layer-2 (`Semiring`, `Ring`, `Field`, `Homomorphism`, ...) protocols MUST contain **only** pure algebraic capabilities, `Law*` witnesses, and Pillar-3 mathematical derived operations — never `_repr_html_`, `_repr_latex_`, registry/factory classmethods, or lazy imports of `display`/Layer-3 (eliminating `__protocol_attrs__` monkey-patches). All operational protocol parameters MUST be positional-only (`/`) per PEP 544. Never paper over protocol pollution with mathematically redundant union types (e.g., `Semiring[V] \| Ring[V]` in `harmonic/_mobius.py` — every `Ring` is already a `Semiring` once `Semiring` is pure). | **`EP-0005`** & **`EP-0006`** |
| **H7** | **Complete Isomer Disambiguation & Zero Silent Duck-Fallbacks** | Every distinct mathematical variety (`CommMonoid`, `Ideal` vs `LieIdeal`, `RingHom` vs `GroupHom` vs `LieAlgebraHom`) MUST be distinguishable via `Law*` witnesses or structural capability mixins. Concrete implementations MUST NOT silently fall back to Python `-c`, raw `== zero` (bypassing `make_zero_predicate`), `type(zero)(1)`, or `getattr(..., None)`. Standardize parameter names across constructors (`coeff_semiring` for `Semiring`, `coeff_ring` for `Ring`/`CommRing`, `field` for `Field`, `ambient_ring`/`base_ring` for quotients/ideals). | **`EP-0005`** & **`EP-0006`** |
| **H8** | **Fixture–Sample Parity & Complete Law Falsification** | Registry `entry.sample_instance()` MUST satisfy the same constructor & protocol contracts verified by `_registry_bridge.py` (`verify_structure`). Every `Law*` in `_mixins.py` MUST have an executable verifier AND a Popper negative-control counterexample; every protocol in `reg.protocols()` MUST map to `PROTOCOL_VERIFIERS` or an explicit audited exclusion set (zero silent skips). | **`EP-0003`** & **`EP-0001`** |
| **H9** | **Functorial Views Over Inheritance Bloat** | When a single carrier admits multiple *derived* algebraic structures with distinct operations (e.g., associative `Ring` $\to$ commutator `LieAlgebra` / special `JordanAlgebra` / opposite `Ring` / additive vs. multiplicative `Monoid`; idempotent `Semiring` $\to$ natural-order `Poset`; `BooleanAlgebra` $\to$ Boolean `Ring`), manifest them via **stateless, zero-element-boxing functorial view constructors** (`as_lie_algebra`, `opposite_ring`, `additive_monoid`, ...) and document canonical aspects in AMDS (`Induced Aspects:`) — **never** by polluting protocols with conversion methods or mutating dynamic instance flags (`self.is_lie = True`). | **`EP-0005`**, **`EP-0006`** & **`EP-0002`** |

---

### 3.2 Eight Automated Governance Meta-Tests (Preventing Regressions in CI)

Heuristics written only in prose eventually drift. To make **H1–H9** self-enforcing in `tests/algebrax/test_protocol_integrity.py` and `tests/algebrax/test_registry_invariants.py`, we recommend adding **8 automated meta-tests**:

1. **`test_all_layer2_protocols_flat_composition`**: Assert every protocol $P \in \text{reg.protocols()}$ inherits *only* from `Has*`, `Law*`, `Protocol`, or `Generic` (expanding today's 2-class spot check to 100% of all 75+ protocols).
2. **`test_all_multisorted_protocols_parameter_ordering`**: Assert every two-sorted protocol with `HasScale` puts `HasScale` first and yields `__parameters__ == (R, M/V/C)`.
3. **`test_protocol_method_signature_assignability_and_positional_only`**: Use `inspect.signature` to assert (a) all Layer-1 `Has*` and `Homomorphism` methods use `/` positional-only operational parameters, and (b) every registered structure's methods match arity/defaults of every protocol in `entry.protocols`.
4. **`test_layer2_protocol_purity_and_full_ast_import_dag`**: Full-AST (not top-level-only) check banning upward imports from `algebra/` into `display`, `semiring`, `registry`, `verification`, or Layer-3 domains, and banning `_repr_html_`/`_repr_latex_`/`__protocol_attrs__` monkey-patches on `@runtime_checkable` protocols.
5. **`test_algebra_fixtures_have_commutative_scalar_rings`**: For every registered structure implementing `Algebra` or `NonAssocAlgebra`, assert `isinstance(fixture.scalars, CommRing)` and `all(verify_comm_ring_laws(fixture.scalars, fixture.scalar_samples).values())`.
6. **`test_law_witness_completeness_and_negative_controls`**: Assert 100% of `reg.laws()` are handled by `_verify_single_law_witness` AND each has a Popper falsification counterexample; assert 100% of `reg.protocols()` are in `PROTOCOL_VERIFIERS` or an explicit `NON_VERIFIABLE_PROTOCOLS` audit set.
7. **`test_registry_sample_fixture_parity_and_negative_constructor_guards`**: Verify `entry.sample_instance()` directly against its declared protocols and verify a parameterized negative-guard matrix (`StandardField(int)`, `StandardField(bool)`, `PolynomialAlgebra(TropicalSemiring())`, `MonoidAlgebra(CliffordAlgebra(2,0))`, `PAdicField(2.0, 2.5)`, `QuotientRing(TropicalSemiring(), ...)`, etc.).
8. **`test_structure_invariant_attributes_are_read_only`**: Assert constructor-validated invariant attributes on registered core structures cannot be mutated post-init (`AttributeError`).

### 3.3 Constraint Alignment (Council Check)
- **⚡ Shannon (Zero Boxing & Performance)**: Pure protocols + private-slot `@property` accessors + stateless functorial view adapters + `__init__` validation add **zero per-operation runtime overhead** (all checks happen once at construction time; carriers remain 100% unboxed native Python objects).
- **🧩 Russell (Deductive Soundness)**: Eliminating `Semiring.__protocol_attrs__`, adding `MonoidRing` + `StandardCommRing` + positional-only `/`, removing appeasement unions like `Semiring[V] | Ring[V]`, and fixing `CommMonoid` → `LawCommutative` directly resolves the majority of the **496 `ty check src` diagnostics** and restores static/runtime type soundness.
- **⚖️ Noether (Symmetry)**: Uniformly stratifies `Semiring` / `Ring` / `CommRing` / `Field` across scalars, monoid constructions, polynomials, and quotients; reconciles `UnitalQuantale` / `ActionAlgebra` / `JordanQuantale`; and makes dual/induced algebraic structures explicit functors.
- **🔬 Popper (Falsifiability)**: Closes every silent skip in `_registry_bridge.py` and turns H1–H9 into executable CI falsifiers.
- **🛡️ Golem (Contract Hardening)**: Eliminates lying constructors, mutable desync attributes, `bool`-as-`int` leaks, and silent `-c` fallbacks.
- **💡 Feynman (Educational Clarity)**: Optional AMDS `Induced Aspects:` annotations + explicit functorial views (`as_lie_algebra(ring)`, `opposite_ring(ring)`) make deep algebraic correspondences immediately legible and runnable.

---

## 4. The Verdict / Actionable Design

We recommend executing the remediation in **four clean, dependency-ordered waves** so that the Foundational Canon is updated first, zero existing users experience surprise breakage, and `ty check src` drops systematically toward zero:

### Wave A — Foundational Canon Amendments & Governance Harness *(Completed 2026-12-10, Non-Breaking)*
- [x] Amended `EP-0001`, `EP-0002`, `EP-0003`, `EP-0004`, `EP-0005`, and `EP-0006` with **Heuristics H1–H9**, synced `EP-0005` with all 19 live `Law*` mixins, and fixed `EP-0006`'s nonexistent `IntegerField()` reference.
- [x] Landed all **8 automated governance meta-tests** in `tests/algebrax/test_protocol_integrity.py` and `tests/algebrax/test_registry_invariants.py` with exact, shrinking Wave B–D debt allowlists.

### Wave B — Protocol Purity, Positional-Only Parameters & Law Completeness *(Standards-Track EP Candidate 1)*
- Decouple `Semiring` protocol purity from concrete utilities/display/registry (`SemiringMixin` / module helpers), removing `Semiring.__protocol_attrs__` and lazy `display`/`semiring` imports from `_semiring.py`.
- Remove symptom-masking type-checker appeasement unions and casts (`Semiring[V] | Ring[V]` in `src/algebrax/harmonic/_mobius.py`, `cast(Semiring[T], ...)` in `_monoid_algebra.py`, `# type: ignore[arg-type]` in `_quotient.py`/`_field.py`/`_polynomial.py`).
- Add PEP 544 positional-only `/` parameters across Layer-1 `Has*` (`_mixins.py`, `category/_mixins.py`) and `Homomorphism` protocols (`_homomorphisms.py`).
- Add missing `Law*` witnesses to `_magma.py`, `_monoid.py` (fixing the active `CommMonoid` → `CommMonoidAlgebra` bug!), `Semibialgebra`, `KleeneHopfBialgebra`, `GroupHopfAlgebra`, `Ortholattice`, `DualNumberAlgebra`, `KnotSemiring`, `ProvenanceSemiring`.
- Disambiguate `Ideal` vs `LieIdeal` and `Homomorphism` vs `GroupHom`/`RingHom`/`LinearMap`/`LieAlgebraHom`, and unify `Mapping` vs `dict` carriers across `GaloisField`, `MultivariatePolynomialAlgebra`, `NilpotentIdeal`, and `PolynomialTruncationIdeal`.

### Wave C — Structural Hierarchy Completion & Functorial Views *(Standards-Track EP Candidate 2)*
- Add **`StandardCommRing` / `StandardRing`** and **`ModularRing`**; migrate internal `StandardField(int)` call sites (`registry.py`, `_registry_bridge.py`, tests) and ban `int`/`bool` in `StandardField`.
- Add **`MonoidRing`**, **`QuotientMonoidRing`**, **`CommMonoidAlgebraSemiring`**, **`PolynomialSemiring`**, **`PolynomialRing`**, and **`CommAlgebra`**; migrate `CliffordAlgebra`, `GeneralizedCliffordAlgebra`, `QuantumCliffordAlgebra`, `PathAlgebra`, and `PolynomialAlgebra` onto sound `CommRing`/`Field`/`Semiring` bases, then enforce `isinstance(coeff_ring, CommRing)` in `MonoidAlgebra` and `isinstance(coeff_ring, Ring)` in `MonoidRing`.
- Add **`AssocQuotientAlgebra`**, **`CommQuotientAlgebra`** (upgrading `AlgebraicSignalModel.filter_algebra` and `AffineVariety.coordinate_ring` to preserve `smul`!), and **`QuotientLieAlgebra`**, and stop non-unital `QuotientAlgebra` from inheriting `HasOne`.
- Add **`IntegralDomain`**, **`EuclideanDomain`**, **`FiniteField`** (unifying `ModularField` & `GaloisField`), **`InvolutiveRing`** (`HasInvolution`), and **`LieAlgebra`** protocol in `algebra/`.
- Add a clean, stateless **`algebrax.algebra._views`** functorial-view layer (`as_lie_algebra`, `as_jordan_algebra`, `opposite_ring`, `additive_monoid`, `multiplicative_monoid`, `natural_order`, `as_boolean_ring`) + optional AMDS `Induced Aspects:` metadata, replacing ad-hoc duck-typed `hasattr` ladders and dynamic `self.is_lie` mutation.

### Wave D — Constructor Hardening, Read-Only Invariants & Cross-Layer Cleanup *(Standards-Track EP Candidate 3)*
- Enforce `isinstance` / non-`bool` / finiteness / bounds guards across all remaining constructors (`PAdicField`, `Quotient*`, `Grothendieck*`, `GroupHopfAlgebra`, `Clifford*`, `PathAlgebra`, `LieAlgebra`, `GroebnerIdeal`, `AffineVariety`, `KernelIdeal`, `SymmetricMatrixJordanAlgebra`, `IwahoriHeckeAlgebra`, `DualNumberAlgebra.star`, `NonCommMatrixBialgebra`).
- Convert mutable invariant attributes to read-only `@property` accessors across all core and domain structures.
- Remove unsafe raw `-c`, raw `== zero`, `type(zero_coeff)(1)`, and `getattr(..., None)` fallbacks; unify negative-`n` `nsum`/`power` semantics and reconcile `UnitalQuantale` / `ActionAlgebra` / `JordanQuantale`.
- Drain the Wave A meta-test allowlist to **0** and verify `ty check src` clean!

---

## 5. Related Enhancement Proposals & Artifacts

### Foundational EPs Amended in Wave A (Aim b — Option 1: Native Canon Codification)
Per the Architect's Option 1 decision, the heuristics derived in this exploration were codified natively into the existing single-digit Foundational Canon (`EP-0001`–`EP-0006`) without introducing `EP-0007` or exporting `H1`–`H9` exploration shorthand into canon prose (referencing `EXP-0020` solely in `## Change Log` provenance entries):

- [EP-0001: Mathematical Manifesto, Core Invariants & Foundational Canon](../../../docs/proposals/EP-0001-mathematical-manifesto-core-invariants-and-foundational-canon.md) — **Completed (Wave A)**: Added §4 Constructive Honesty, Minimal Defining Data, Constitutional Registry Invariants I-1–I-5, and the Unidirectional Import DAG.
- [EP-0002: Mathematical Docstring Standards & Algebraic Signatures](../../../docs/proposals/EP-0002-mathematical-docstring-standards-and-algebraic-signatures.md) — **Completed (Wave A)**: Added optional §2.5 AMDS `Induced Aspects:` section for documenting canonical derived algebraic views.
- [EP-0003: Axiomatic Verification, Falsification & Multi-Layered Testing](../../../docs/proposals/EP-0003-axiomatic-verification-and-property-based-testing.md) — **Completed (Wave A)**: Added §1.5 Fixture–Sample Parity, Scalar Centrality & Complete Law Coverage, and §2.2 Automated Architectural Governance Meta-Tests (all 8 CI meta-tests landed in `tests/algebrax/test_protocol_integrity.py` and `tests/algebrax/test_registry_invariants.py`).
- [EP-0004: Unboxed Storage & Sparse Carrier Invariance](../../../docs/proposals/EP-0004-unboxed-storage-and-sparse-carrier-invariance.md) — **Completed (Wave A)**: Added §2.1 Strict Carrier Closure & Contravariant Inputs / Concrete Outputs and §2.2 Read-Only Structure Invariant Encapsulation.
- [EP-0005: Universal Algebraic Protocol Architecture](../../../docs/proposals/EP-0005-universal-algebraic-protocol-architecture.md) — **Completed (Wave A)**: Synced all 31 live `Has*` mixins and 19 live `Law*` mixins, added PEP 544 positional-only `/` mandate, and added §6 Constitutional Protocol Governance Rules (Protocol Purity, Scalar Centrality & Stratification, Zero Appeasement Unions, Isomer Disambiguation, and Functorial Views Over Inheritance Bloat).
- [EP-0006: Morphisms, Homomorphisms & Structural Mappings](../../../docs/proposals/EP-0006-algebraic-morphisms-and-structural-mappings.md) — **Completed (Wave A)**: Codified PEP 544 positional-only `/`, Morphism Isomer Disambiguation, `CallableHomomorphism` variance alignment, flat `Category`/`Functor` composition & diagrammatic order, §2.1 Stateless Forgetful & Structural View Functors, and fixed §3 `verify_ring_homomorphism_laws` runnable example.

### Proposed Follow-Up Standards-Track EPs (Aim a)
- **Candidate EP-A (Wave B)**: *Protocol Purity, Positional-Only Signatures & Complete Law Witnesses (`ty`-Clean Core)*.
- **Candidate EP-B (Wave C)**: *Algebraic Hierarchy Completion & Functorial Views — `StandardCommRing`, `MonoidRing`, `PolynomialSemiring`, `CommQuotientAlgebra`, Domain/FiniteField Protocols & Stateless Aspect Views*.
- **Candidate EP-C (Wave D)**: *Constructor Contract Hardening, Read-Only Structure Invariants & Quantale/Power Normalization*.

### Bundled Provenance Artifacts in This Compendium
- [`raw/audit_evidence.md`](./raw/audit_evidence.md) — Full line-numbered empirical audit inventory across all three parallel audit tracks (Core Protocols, Constructions & Consumers, Foundational Canon & Governance).
- [`prototypes/hierarchy_audit_probe.py`](./prototypes/hierarchy_audit_probe.py) — Standalone executable Python script reproducing all 9 live hierarchy, subtyping, guard, and law-witness irregularities.
