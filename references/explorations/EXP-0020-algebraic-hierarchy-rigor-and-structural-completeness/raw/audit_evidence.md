# EXP-0020 Raw Empirical Audit Evidence

- **Date:** 2026-12-10
- **Repository Snapshot:** `algebrax` (post-Phase 10 Wave 2 `EP-0231` + Council Hardening + `PolynomialModulusIdeal(coeff_ring, modulus)` minimal-data refactor)
- **Methodology:** Three parallel static & structural audits across `src/algebrax/algebra/`, direct domain consumers (`clifford.py`, `rep/quiver.py`, `semiring/`, `lie/`, `harmonic/`, `variety/`), the Foundational Canon (`EP-0001`–`EP-0006`), `registry.py`, `verification/_registry_bridge.py`, and invariant test suites (`test_protocol_integrity.py`, `test_registry_invariants.py`), corroborated by `ty check src` (496 diagnostics baseline) and the executable probe `../prototypes/hierarchy_audit_probe.py`.

---

## Audit Track A — Core Protocols & Concrete Structures (`src/algebrax/algebra/`)

### A.1 Protocol & Subtyping Irregularities
1. **`Semiring` Protocol Bloat (`_semiring.py:50-184`)**:
   - Defines concrete methods (`nsum` L69, `power` L77), display hooks (`_repr_latex_` L84, `_repr_html_` L91 lazily importing `algebrax.display`), and registry/factory utilities (`registry` L99, `catalog` L108, `default` L119, `normalize` L126, `create` L168).
   - Mutates `Semiring.__protocol_attrs__ = frozenset({'zero', 'one', 'add', 'mul'})` (L183) and overrides `__subclasshook__` (L170–178). Static type checkers (`ty`) ignore this runtime hack, causing `Ring`, `CommRing`, `Field`, `StarSemiring`, `KleeneAlgebra`, and `ActionAlgebra` to fail static assignability to `Semiring[V]` (driving a large share of the 496 `ty check src` diagnostics and forcing `# type: ignore` / `cast` in `_monoid_algebra.py:220`, `_polynomial.py:358`, `_field.py:502`, `_quotient.py:84,126`).
   - `Semiring` omits `LawAddAssociative`, `LawAddCommutative`, `LawAssociative`, whereas `CommSemiring`, `StarSemiring`, `KleeneAlgebra`, `Ring`, and `Field` include them.
2. **Missing / Collapsed `Law*` Witnesses**:
   - `_magma.py:22,45,65,105,119,136,150`: `Magma == Semigroup == Band`, `AddMagma == AddSemigroup`, `OpMagma == OpSemigroup` (zero `Law*` witnesses).
   - `_monoid.py:21,47,66,81,99,114`: `Monoid == CommMonoid`, `AddMonoid == AddCommMonoid`, `OpMonoid == OpCommMonoid` (zero `Law*` witnesses). **Active runtime bug**: `CommMonoidAlgebra.__init__` (`_monoid_algebra.py:201`) checks `isinstance(monoid, LawCommutative)`, rejecting any pure `CommMonoid` implementation!
   - `_module.py:57,78`: `Module == VectorSpace` (identical bases).
   - `_hopf.py:245-256, 280-292`: `Semibialgebra` & `KleeneHopfBialgebra` omit `LawAssociative`; `GroupHopfAlgebra` (L130) omits `LawCocommutative`.
   - `_lattice.py:240-246`: `Ortholattice` omits `LawComplemented`.
   - `_dual.py:12-16`: `DualNumberAlgebra` omits `CommRing`.
   - `_mixins.py:436-607`: Runtime `isinstance(x, LawCommutative)` checks `hasattr`, not truthiness (`is_commutative = False` still passes!).
3. **Protocol Parameter-Name Mismatches (Missing PEP 544 Positional-Only `/`)**:
   - `HasNorm.norm(v)` (`_mixins.py:370`) vs `PAdicField.norm(x)` (`_padic.py:153`).
   - `NormedSpace.distance(u, v)` (`_normed.py:47`) vs `PAdicField.distance(x, y)` (`_padic.py:161`).
   - `HasCoproduct.coproduct(c)` / `HasCounit.counit(c)` / `HasAntipode.antipode(h)` (`_mixins.py:392,403,414`) vs `x` in `GroupHopfAlgebra` (`_hopf.py:155,160,168`).
   - `HasScale.smul(r, m)` (`_mixins.py:157`) vs `DividedPowerCoalgebra.smul(r, a)` (`_hopf.py:216`).
   - `HasContains.contains(element)` / `HasReduce.reduce(element)` (`_mixins.py:312,323`) vs `poly` in `NilpotentIdeal` (`_ideals.py:165,168`) and `PolynomialTruncationIdeal` (`_ideals.py:200,203`).
   - `HasMorInv.inv(morphism)` (`category/_mixins.py:77`) vs `path`/`f` in implementations.
4. **Carrier Type Mismatches (`dict` vs `Mapping`/`SparseVector`) & Dead Generics**:
   - `GaloisField` (`_field.py:453,523-553`): inherits `QuotientMonoidAlgebraSemiring[int, int]` (`Mapping[int, int]`) AND `Field[dict[int, int]]`; narrows `add`/`neg`/`sub`/`inv`/`div` to `dict[int, int]` while leaving `mul` on `Mapping[int, int]` (and `mul` silently allows negative exponents via `_gf_poly_mod` at L264 while `add` rejects them at L297).
   - `MultivariatePolynomialAlgebra` (`_polynomial.py:302-307,378-438`): inherits `MonoidAlgebra[Monomial, V]` (`Mapping`) AND `CommRing[SparseMPoly[V]]` (`dict`), causing `invalid-generic-class` and `incompatible-method-override` in `ty`.
   - `_BooleanKleeneHopfBase[V]` (`_hopf.py:319-449`): declares `Generic[V]` while hardcoding `frozenset[Any]`.
   - `Semibialgebra` / `KleeneHopfBialgebra` (`_hopf.py:251,286`): erase counit codomain to `Any`.
   - `HasCoproduct.coproduct` (`_mixins.py:392`): returns untyped mutable `dict[tuple[Any, Any], Any]`.
   - `ImaginaryOctonionMalcevAlgebra.mul` (`_non_assoc.py:626-628`): calls `.pop()` on `SparseVector` (`Mapping`).
5. **Cross-Layer Splits**:
   - `UnitalQuantale` (`_lattice.py:513`: `HasJoin`/`HasMeet`/`HasBounds`, no `HasZero`/`HasAdd`/`HasStar`) vs `ActionAlgebra` (`_action.py:37`: `HasZero`/`HasAdd`/`HasStar`/`HasPlus`, no `HasJoin`/`HasMeet`) vs `JordanQuantale`..`MoufangQuantale` (`_non_assoc.py:212-397`: both, with `HasStar` without `HasPlus`).
   - Negative-`n` semantics in `nsum`/`power` contradict each other across `_helpers.py`, `StandardSemiring`, `ModularSemiring`, `ModularField`, `DualNumberAlgebra`, `BooleanSemiring`, `LukasiewiczSemiring`.
   - `ConwaySemiring = StarSemiring` (`_semiring.py:254-255`) conflates a strictly stronger equational variety with `StarSemiring`.

---

## Audit Track B — Constructions, Ideals, Quotients & Domain Subclasses

### B.1 Missing Construction & Base Tiers
1. **Base Rings**: `StandardRing[V]` / `StandardCommRing[V]` (for `int`, `Fraction`, `float`, `complex`), `ModularRing` ($\mathbb{Z}/n\mathbb{Z}$ for composite $n$), `IntegralDomain`, `EuclideanDomain`, `FiniteField`, `InvolutiveRing` (`HasInvolution`), `NonUnitalRing` (`Rng`), `LieAlgebra` protocol in `algebra/`.
2. **Monoid Constructions (`_monoid_algebra.py`)**:
   - `MonoidRing[K, T]` (associative `Ring` coefficients, arbitrary monoid $M$; witnesses `Ring` + left `Module`, NOT bilinear `Algebra`).
   - `MonoidAlgebra[K, T]` (`CommRing` coefficients for central scalar action, arbitrary monoid $M$; witnesses `Algebra` + `Ring`).
   - `CommMonoidAlgebra[K, T]` (`CommRing` coefficients + commutative monoid $M$; witnesses `CommAlgebra` + `CommRing`).
   - `CommMonoidAlgebraSemiring[K, T]` (`CommSemiring` + commutative monoid; for `KnotSemiring`, `ProvenanceSemiring`).
   - `QuotientMonoidRing[K, T]` & `CommQuotientMonoidAlgebra[K, T]`.
3. **Polynomial Constructions (`_polynomial.py`)**:
   - `PolynomialSemiring[T]` (subtraction-free $S[x]$, inheriting `MonoidAlgebraSemiring`).
   - `PolynomialRing[T]` ($R[x]$ over possibly non-commutative `Ring` $R$).
   - `CommPolynomialAlgebra[V]` (already added in Phase 10 Wave 2 — over `CommRing` $R$).
   - `MultivariatePolynomialRing[V]` over `CommRing` (decoupling ring/derivation operations from Gröbner's `Field` requirement).
4. **Quotient Constructions (`_quotient.py`)**:
   - `CommQuotientSemiring[V]`, `AssocQuotientAlgebra[R, V]` / `CommQuotientAlgebra[R, V]` (preserving `smul` on `AlgebraicSignalModel.filter_algebra` and `AffineVariety.coordinate_ring`!), and `QuotientLieAlgebra` (eliminating `QuotientAlgebra` falsely inheriting `HasOne` from `QuotientSemiring` on non-unital Lie algebras!).

### B.2 Live `MonoidAlgebra`/`QuotientMonoidAlgebra` Subclasses Violating Ring/CommRing Assumptions
- `CliffordAlgebra` (`clifford.py:86,116`), `GeneralizedCliffordAlgebra` (`L227,260`), `QuantumCliffordAlgebra` (`L317,350`): pass `StandardSemiring[float/complex]()` into `QuotientMonoidAlgebra` (hitting `MonoidAlgebra.neg`'s raw `-c` fallback in Generalized/Quantum).
- `PathAlgebra` (`rep/quiver.py:198,221,225`): accepts bare `Semiring`, defaults to `StandardSemiring(float)`.
- `PolynomialAlgebra` (`_polynomial.py:237,263`): inherits `MonoidAlgebra` (`Ring` + `Algebra`) while accepting bare `Semiring`.
- `GroupHopfAlgebra` (`_hopf.py:130,145`): accepts any `Ring` (even non-commutative) while claiming `Algebra` + `HopfAlgebra`.

### B.3 Constructor Guards, Minimal-Data & Unsafe Fallback Inventory
- **Missing `isinstance`/range/`bool` guards**: `StandardField` (`dtype=int/bool`, `tol=nan/-1`), `PAdicField` (`p=2.0`, `precision=True/2.5`), `GroupHopfAlgebra` (`group` unchecked), `QuotientSemiring`/`QuotientRing`/`QuotientAlgebra`/`CommQuotientRing` (`ideal` unchecked; base unchecked except `CommQuotientRing`), `GrothendieckGroup`/`GrothendieckRing` (`monoid`/`semiring` unchecked), `MonoidAlgebraSemiring`/`QuotientMonoidAlgebraSemiring`/`PolynomialAlgebra`, `MultivariatePolynomialAlgebra` (`n_vars=True`), `IntegerModuloIdeal`/`NilpotentIdeal`/`PolynomialTruncationIdeal` (`bool` accepted), `KernelIdeal`, `GroebnerIdeal`, `AffineVariety`, `CliffordAlgebra` (`p,q,r` unchecked), `GeneralizedCliffordAlgebra` (`n_order<=0`, signature length), `QuantumCliffordAlgebra`, `PathAlgebra`, `LieAlgebra` (`dim != structure_constants.dim`), `SymmetricMatrixJordanAlgebra`, `IwahoriHeckeAlgebra`, `DualNumberAlgebra.star` (`p >= 1.0` instead of `abs(p) >= 1.0`), `NonCommMatrixBialgebra` (bounds check missing in `_eps_basis`/`_mul_basis`).
- **Mutable public invariants (desync hazards)**: `GaloisField.{p, irreduc_poly}`, `MultivariatePolynomialAlgebra.{field, n_vars, order, key_fn, is_lie}`, `MonoidAlgebraSemiring.{key_op, zero_key}`, `QuotientMonoidAlgebraSemiring.{quotient_fn, ideal}`, `Quotient*.{base_semiring, base_ring, base_algebra, ideal}`, `PathAlgebra.{quiver, max_path_length}`, `LieAlgebra.{dim, structure_constants, basis_names, matrix_basis}`, `CliffordAlgebra.{p,q,r}`, `GroupHopfAlgebra.group`, `ModularSemiring.p`, `RelationActionAlgebra.domain`, `OctonionAlgebra.tol`, `AlgebraicSignalModel.{ring, ideal, filter_algebra}`, `AffineVariety.ring`, `GroebnerIdeal.{ring, generators}`.
- **Unsafe fallbacks**: `MonoidAlgebra.neg` raw `-c` (`_monoid_algebra.py:160–164`), `QuotientMonoidAlgebraSemiring.mul` raw `== zero` (`L289`), `NilpotentIdeal`/`PolynomialTruncationIdeal` `type(self.zero_coeff)(1)` (`_ideals.py:163,198`), `QuotientAlgebra.one` lazy `AttributeError` (`_quotient.py:130–134`), `GroupHopfAlgebra` `getattr(..., None)` (`_hopf.py:149–150`), `PathAlgebra` fake `zero_key` (`rep/quiver.py:248`).

---

## Audit Track C — Foundational Canon (`EP-0001`–`EP-0006`) & Governance Tests

### C.1 Canon Blind Spots
- `EP-0001`: No *Constructive Honesty* (no lying constructors), no *Minimal-Data Principle*, and Registry Invariants I-1–I-5 + import DAG live only in test docstrings (`test_registry_invariants.py:4–12`), not in `EP-0001`.
- `EP-0003`: Registry `sample_instance()` diverges from `_registry_bridge.py` fixtures (e.g. `StandardField(float)` vs `StandardField(Fraction)` while `StandardField(int)` is unverified; `PolynomialAlgebra(StandardSemiring(float))` vs `StandardField(int)`); 24 of 75 canonical protocols have no `PROTOCOL_VERIFIERS` entry and are silently skipped; `_verify_single_law_witness` silently returns `None` for unhandled laws; only 2 of 19 `Law*` witnesses have Popper negative-control tests; `verify_algebra_laws` does not require/test commutative scalars.
- `EP-0004`: Forbids carrier mutation, but omits read-only invariant attributes on structure instances and strict carrier closure (`op: V -> V`, banning `int -> float` widening).
- `EP-0005`: Omits positional-only (`/`) rule on protocol methods, omits ban on display/registry pollution (`Semiring.__protocol_attrs__`), omits commutative-scalar requirement for `Algebra`, and has drifted from the 19 live `Law*` mixins.
- `EP-0006`: `Homomorphism`, `GroupHom`, `RingHom`, `LinearMap`, `LieAlgebraHom` are structurally indistinguishable isomers (`isinstance(lambda x: x+1, RingHom) == True`); `CallableHomomorphism` uses invariant `V, W`; `EP-0006:164` references a nonexistent `IntegerField()`.

### C.2 Meta-Test Gaps (`test_protocol_integrity.py`, `test_registry_invariants.py`)
- Flat composition checked on only 2 classes instead of all 75 `reg.protocols()`.
- Multi-sorted `(R, M)` `__parameters__` ordering checked on only 2 classes.
- No `inspect.signature` protocol-assignability check (runtime `isinstance` only checks attribute names).
- AST import-isolation check only scans top-level imports against 5 hardcoded prefixes (missing lazy imports in `_semiring.py:86–121` and missing Layer-3 domains).
- `AUDITED_DOMAIN_MODULES` is hardcoded (11 modules) rather than auto-discovered.
- No automated check that `Algebra` fixtures have `CommRing` scalars, no systematic negative constructor-guard matrix, and no read-only invariant attribute check.
