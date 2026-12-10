"""Executable empirical probe for EXP-0020: Algebraic Hierarchy Rigor & Structural Completeness.

Reproduces key protocol, subtyping, constructor-guard, law-witness, and carrier-closure
irregularities across `algebrax.algebra` and its direct domain consumers.
"""

from __future__ import annotations

from algebrax.algebra import (
    Algebra,
    CommMonoid,
    CommMonoidAlgebra,
    CommRing,
    Field,
    HasOne,
    Ideal,
    IntegerModuloIdeal,
    LawCommutative,
    LieIdeal,
    MonoidAlgebra,
    PAdicField,
    PolynomialAlgebra,
    QuotientAlgebra,
    Ring,
    RingHom,
    Semiring,
    StandardField,
    SubspaceLieIdeal,
)
from algebrax.clifford import CliffordAlgebra
from algebrax.lie import so_n
from algebrax.semiring import ModularSemiring, StandardSemiring, TropicalSemiring


def main() -> None:
    print('=== EXP-0020 Empirical Hierarchy Audit Probe ===\n')

    # 1. Lying constructor: StandardField(int) violates carrier closure & fieldhood
    sf_int = StandardField(int)
    inv2 = sf_int.inv(2)
    print(f'[1] StandardField(int) isinstance Field: {isinstance(sf_int, Field)}')
    print(f'    StandardField(int).inv(2) = {inv2!r} (type={type(inv2).__name__}, expected int!)')

    # 2. MonoidAlgebra / PolynomialAlgebra accepting bare Semiring while claiming Ring + Algebra
    ma_mod5 = MonoidAlgebra(ModularSemiring(5))  # type: ignore[arg-type]
    print(f'[2] MonoidAlgebra(ModularSemiring(5)) isinstance Ring/Algebra: '
          f'{isinstance(ma_mod5, Ring)} / {isinstance(ma_mod5, Algebra)}')
    print(f'    neg({{0: 2}}) = {ma_mod5.neg({0: 2})!r} (raw -2 instead of 3 mod 5!)')

    pa_trop = PolynomialAlgebra(TropicalSemiring())
    print(f'    PolynomialAlgebra(TropicalSemiring()) isinstance Ring: {isinstance(pa_trop, Ring)}')
    try:
        pa_trop.neg({0: 2.0})
        print('    PolynomialAlgebra(TropicalSemiring()).neg({0: 2.0}) SUCCEEDED silently!')
    except Exception as exc:
        print(f'    PolynomialAlgebra(TropicalSemiring()).neg failed lazily: {type(exc).__name__}: {exc}')

    # 3. MonoidRing vs MonoidAlgebra (non-commutative scalar ring breaks R-bilinearity)
    cl2 = CliffordAlgebra(2, 0)  # non-commutative: e1*e2 = -e2*e1
    cl_poly = MonoidAlgebra(cl2)  # type: ignore[arg-type]
    e1 = {(1,): 1.0}
    e2 = {(2,): 1.0}
    a = {0: e2}
    b = {1: cl2.one}
    lhs = cl_poly.smul(e1, cl_poly.mul(a, b))  # e1 * (e2 * x) = (e1*e2) x
    rhs = cl_poly.mul(a, cl_poly.smul(e1, b))  # e2 * (e1 * x) = (e2*e1) x = -(e1*e2) x
    print(f'[3] MonoidAlgebra(Cl(2,0)) isinstance Algebra: {isinstance(cl_poly, Algebra)}')
    print(f'    r*(a*b) = {lhs}  vs  a*(r*b) = {rhs}  (equal? {lhs == rhs})')

    # 4. CommMonoid missing LawCommutative -> rejected by CommMonoidAlgebra!
    class _AddNat(CommMonoid[int]):
        @property
        def one(self) -> int:
            return 0

        def mul(self, a: int, b: int) -> int:
            return a + b

    cm = _AddNat()
    print(f'[4] _AddNat isinstance CommMonoid: {isinstance(cm, CommMonoid)}, '
          f'isinstance LawCommutative: {isinstance(cm, LawCommutative)}')
    try:
        CommMonoidAlgebra(StandardField(float), monoid=cm)
        print('    CommMonoidAlgebra accepted CommMonoid!')
    except TypeError as exc:
        print(f'    CommMonoidAlgebra REJECTED CommMonoid: {exc}')

    # 5. Ideal & Homomorphism isomer collisions
    z5_ideal = IntegerModuloIdeal(5)
    print(f'[5] IntegerModuloIdeal(5) isinstance LieIdeal: {isinstance(z5_ideal, LieIdeal)}')
    print(f'    (lambda x: x + 1) isinstance RingHom: {isinstance(lambda x: x + 1, RingHom)}')

    # 6. QuotientAlgebra over non-unital Lie algebra falsely claiming HasOne
    g = so_n(3)
    qa_lie = QuotientAlgebra(g, SubspaceLieIdeal(set()))  # type: ignore[arg-type]
    print(f'[6] QuotientAlgebra(so(3), I) isinstance HasOne: {isinstance(qa_lie, HasOne)}')
    try:
        _ = qa_lie.one
    except AttributeError as exc:
        print(f'    qa_lie.one raised lazily: AttributeError: {exc}')

    # 7. PAdicField bool/float constructor guard gap
    qp_float = PAdicField(p=2.0, precision=2.5)  # type: ignore[arg-type]
    print(f'[7] PAdicField(p=2.0, precision=2.5) accepted: p={qp_float.p!r}, precision={qp_float.precision!r}')

    # 8. Runtime Law* witness checks attribute existence, not True value
    class _FakeComm:
        is_commutative = False

    print(f'[8] _FakeComm(is_commutative=False) isinstance LawCommutative: '
          f'{isinstance(_FakeComm(), LawCommutative)}')

    # 9. Semiring protocol monkey-patch vs Ring/Field/CommRing
    print(f'[9] Semiring.__protocol_attrs__ = {sorted(Semiring.__protocol_attrs__)}')  # type: ignore[attr-defined]
    print(f'    CommRing subclass of Semiring? {issubclass(CommRing, Semiring)} '
          f'(runtime __subclasshook__ vs static typing mismatch!)')
    print(f'    CliffordAlgebra(2,0).coeff_semiring type: {type(cl2.coeff_semiring).__name__} '
          f'(isinstance Ring? {isinstance(cl2.coeff_semiring, Ring)}, '
          f'isinstance StandardSemiring? {isinstance(cl2.coeff_semiring, StandardSemiring)})')
    print(f'    IntegerModuloIdeal(5) isinstance Ideal: {isinstance(z5_ideal, Ideal)}')


if __name__ == '__main__':
    main()
