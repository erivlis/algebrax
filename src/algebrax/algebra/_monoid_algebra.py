"""
Monoid algebra semirings S[M], monoid algebras R[M], and their quotients S[M]/I and R[M]/I.
"""

from __future__ import annotations

import operator
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any, TypeVar, cast

from algebrax.algebra._mixins import LawCommutative
from algebrax.algebra._module import Algebra, Semimodule
from algebrax.algebra._ring import CommRing, Ring
from algebrax.algebra._semiring import Semiring
from algebrax.converters import make_zero_predicate
from algebrax.typing import K, SparseVector

if TYPE_CHECKING:
    from algebrax.algebra._ideals import Ideal

T = TypeVar('T')


class MonoidAlgebraSemiring(Semiring[SparseVector[K, T]], Semimodule[T, SparseVector[K, T]]):
    r"""The Monoid Algebra Semiring $S[M]$ over coefficient semiring $S$ and monoid $M$.

    Algebraic Signature:
        $\langle S, S[M], \cdot_s, \emptyset, +, \{e_M: 1_S\}, \ast \rangle$

    Carrier:
        `dict[K, T]` (Sparse mapping from monoid elements $m \in M$ to non-zero coefficients $a_m \in S$).

    Operations:
        - Addition ($+$): Elementwise coefficient addition in $S$.
        - Multiplication ($\ast$): Algebraic convolution $(a \ast b)_m = \sum_{u \cdot v = m} a_u b_v$.
        - Scalar Multiplication ($r \cdot_s m$): Scaling coefficients by scalar $r \in S$.
        - Zero Element ($\mathbb{0}$): `{}` (empty mapping).
        - One Element ($\mathbb{1}$): `{e_M: 1_S}` (monoid identity mapped to coefficient one).

    Properties:
        Satisfies `Semiring` and `Semimodule`. Valid for any coefficient semiring $S$
        (including idempotent/tropical/Boolean semirings without additive inverses).
    """

    def __init__(
        self,
        coeff_semiring: Semiring[T],
        key_op: Callable[[K, K], K] = operator.add,
        zero_key: K = 0,  # type: ignore[assignment]
    ):
        self._coeff_semiring: Semiring[T] = coeff_semiring
        self.key_op = key_op
        self.zero_key = zero_key

    @property
    def coeff_semiring(self) -> Semiring[T]:
        """Return the underlying coefficient semiring (read-only)."""
        return self._coeff_semiring

    @property
    def zero(self) -> SparseVector[K, T]:
        return {}

    @property
    def one(self) -> SparseVector[K, T]:
        one_val = self.coeff_semiring.one
        if make_zero_predicate(self.coeff_semiring)(one_val):
            return {}
        return {self.zero_key: one_val}

    def add(self, a: SparseVector[K, T], b: SparseVector[K, T]) -> SparseVector[K, T]:
        coeff_add = self.coeff_semiring.add
        zero = self.coeff_semiring.zero
        is_zero = make_zero_predicate(self.coeff_semiring)
        result: dict[K, T] = {}
        for exp, coeff in a.items():
            canon = coeff_add(zero, coeff)
            if not is_zero(canon):
                result[exp] = canon
        for exp, coeff in b.items():
            new_coeff = coeff_add(result.get(exp, zero), coeff)
            if is_zero(new_coeff):
                result.pop(exp, None)
            else:
                result[exp] = new_coeff
        return result

    def smul(self, r: T, m: SparseVector[K, T]) -> SparseVector[K, T]:
        """Scale monoid algebra element by scalar r in S."""
        mul_fn = self.coeff_semiring.mul
        is_zero = make_zero_predicate(self.coeff_semiring)
        if is_zero(r):
            return {}
        return {k: prod for k, c in m.items() if not is_zero(prod := mul_fn(r, c))}

    def mul(self, a: SparseVector[K, T], b: SparseVector[K, T]) -> SparseVector[K, T]:
        if not a or not b:
            return {}

        result: dict[K, T] = {}
        key_op = self.key_op
        coeff_mul = self.coeff_semiring.mul
        coeff_add = self.coeff_semiring.add
        zero = self.coeff_semiring.zero
        is_zero = make_zero_predicate(self.coeff_semiring)

        for e1, c1 in a.items():
            for e2, c2 in b.items():
                new_key = key_op(e1, e2)
                new_coeff = coeff_mul(c1, c2)

                current_coeff = result.get(new_key, zero)
                sum_coeff = coeff_add(current_coeff, new_coeff)

                if is_zero(sum_coeff):
                    result.pop(new_key, None)
                else:
                    result[new_key] = sum_coeff
        return result

    def nsum(self, a: SparseVector[K, T], n: int) -> SparseVector[K, T]:
        if n == 0:
            return {}
        result = {}
        coeff_nsum = getattr(self.coeff_semiring, 'nsum', None)
        if coeff_nsum is None:
            from algebrax.algebra._helpers import nsum as _nsum

            def coeff_nsum(coeff: T, count: int) -> T:
                return _nsum(self.coeff_semiring, coeff, count)
        is_zero = make_zero_predicate(self.coeff_semiring)
        for exp, coeff in a.items():
            scaled = coeff_nsum(coeff, n)
            if not is_zero(scaled):
                result[exp] = scaled
        return result


class MonoidAlgebra(MonoidAlgebraSemiring[K, T], Algebra[T, SparseVector[K, T]], Ring[SparseVector[K, T]]):
    r"""The Monoid Algebra (and Monoid Ring) $R[M]$ over coefficient ring $R$ and monoid $M$.

    Algebraic Signature:
        $\langle R, R[M], \cdot_s, \emptyset, +, -, \{e_M: 1_R\}, \ast \rangle$

    Carrier:
        `dict[K, T]` (Sparse mapping from monoid elements $m \in M$ to non-zero coefficients $a_m \in R$).

    Operations:
        - Addition ($+$), Multiplication ($\ast$), Scalar Action ($\cdot_s$): Inherited from `MonoidAlgebraSemiring`.
        - Negation ($-a$): Coefficient-wise additive inverse in $R$.
        - Subtraction ($a - b$): Direct sparse difference $a + (-b)$.

    Properties:
        Satisfies `Algebra`, `Module`, `Ring`, and `Semiring`.
        For provably commutative monoid algebras witnessing `CommRing`, use `CommMonoidAlgebra`.
    """

    def neg(self, a: SparseVector[K, T]) -> SparseVector[K, T]:
        """Negate coefficients, delegating to coefficient ring if available."""
        neg_fn = getattr(self.coeff_semiring, 'neg', None)
        is_zero = make_zero_predicate(self.coeff_semiring)
        if neg_fn is not None:
            return {k: neg_c for k, c in a.items() if not is_zero(neg_c := neg_fn(c))}
        return {k: neg_c for k, c in a.items() if not is_zero(neg_c := -c)}  # type: ignore[operator]

    def sub(self, a: SparseVector[K, T], b: SparseVector[K, T]) -> SparseVector[K, T]:
        """Direct sparse difference: a - b."""
        return self.add(a, self.neg(b))


class CommMonoidAlgebra(MonoidAlgebra[K, T], CommRing[SparseVector[K, T]]):
    r"""A provably commutative Monoid Algebra $R[M]$ over a commutative ring $R$ and commutative monoid $M$.

    Algebraic Signature:
        $\langle R, R[M], \cdot_s, \emptyset, +, -, \{e_M: 1_R\}, \ast \rangle$ with $a \ast b = b \ast a$

    Carrier:
        `dict[K, T]` (Sparse mapping from commutative monoid elements $m \in M$ to non-zero coefficients $a_m \in R$).

    Properties:
        Validates that `coeff_ring` satisfies `CommRing` (and, if `monoid` is supplied, that it
        witnesses `LawCommutative`), nominally satisfying `CommRing`, `Ring`, `Algebra`, and `Semiring`.
    """

    def __init__(
        self,
        coeff_ring: CommRing[T],
        key_op: Callable[[K, K], K] = cast(Any, operator.add),
        zero_key: K = cast(Any, 0),
        *,
        monoid: Any = None,
        commutative_monoid: bool = True,
    ) -> None:
        if not isinstance(coeff_ring, CommRing):
            raise TypeError(
                f'{type(self).__name__} requires a CommRing coefficient ring, got {type(coeff_ring).__name__}.'
            )
        if not commutative_monoid:
            raise ValueError(f'{type(self).__name__} requires a commutative monoid.')
        if monoid is not None:
            if not isinstance(monoid, LawCommutative):
                raise TypeError(
                    f'CommMonoidAlgebra requires a commutative monoid witnessing LawCommutative, '
                    f'got {type(monoid).__name__}.'
                )
            if hasattr(monoid, 'mul') and hasattr(monoid, 'one'):
                key_op = monoid.mul
                zero_key = monoid.one
            elif hasattr(monoid, 'add') and hasattr(monoid, 'zero'):
                key_op = monoid.add
                zero_key = monoid.zero
            elif hasattr(monoid, 'op') and hasattr(monoid, 'identity'):
                key_op = monoid.op
                zero_key = monoid.identity
            else:
                raise TypeError(
                    f'Monoid {type(monoid).__name__} must expose (mul, one), (add, zero), or (op, identity).'
                )
        self._coeff_ring: CommRing[T] = coeff_ring
        super().__init__(cast(Semiring[T], coeff_ring), key_op=key_op, zero_key=zero_key)

    @property
    def coeff_ring(self) -> CommRing[T]:
        """Return the underlying commutative coefficient ring (read-only)."""
        return self._coeff_ring


class QuotientMonoidAlgebraSemiring(MonoidAlgebraSemiring[K, T]):
    r"""The Quotient Monoid Algebra Semiring $S[M] / I$.

    Algebraic Signature:
        $\langle S, S[M]/I, \cdot_s, \emptyset, +, \{e_M: 1_S\}, \ast_{\mathrm{quot}} \rangle$

    Carrier:
        `dict[K, T]` (Sparse mapping reduced to canonical basis representatives modulo $I$).

    Two-Level Quotient Mechanics:
        1. **In-Loop Basis-Pair Rewriting (`quotient_fn`)**: During convolution $a \ast b$, each raw
           basis product $(k_1 \cdot k_2, c_1 c_2)$ is expanded into canonical terms via
           `quotient_fn(raw_key, raw_coeff) -> Iterable[tuple[K, T]]`.
        2. **Whole-Element Ideal Reduction (`ideal`)**: Optional `Ideal[SparseVector[K, T]]` applied
           via `ideal.reduce(...)` to maintain canonical normal form across `add`, `smul`, and `mul`.
    """

    def __init__(
        self,
        coeff_semiring: Semiring[T],
        key_op: Callable[[K, K], K] = operator.add,
        zero_key: K = 0,  # type: ignore[assignment]
        quotient_fn: Callable[[K, T], Iterable[tuple[K, T]]] | None = None,
        ideal: Ideal[SparseVector[K, T]] | None = None,
    ):
        super().__init__(coeff_semiring, key_op, zero_key)
        self.quotient_fn = quotient_fn
        self.ideal = ideal

    def add(self, a: SparseVector[K, T], b: SparseVector[K, T]) -> SparseVector[K, T]:
        res = super().add(a, b)
        return self.ideal.reduce(res) if self.ideal is not None else res

    def smul(self, r: T, m: SparseVector[K, T]) -> SparseVector[K, T]:
        res = super().smul(r, m)
        return self.ideal.reduce(res) if self.ideal is not None else res

    def mul(self, a: SparseVector[K, T], b: SparseVector[K, T]) -> SparseVector[K, T]:
        if not a or not b:
            return {}

        if self.quotient_fn is None:
            res = super().mul(a, b)
            return self.ideal.reduce(res) if self.ideal is not None else res

        result: dict[K, T] = {}
        key_op = self.key_op
        coeff_mul = self.coeff_semiring.mul
        coeff_add = self.coeff_semiring.add
        zero = self.coeff_semiring.zero
        quotient_fn = self.quotient_fn

        for e1, c1 in a.items():
            for e2, c2 in b.items():
                raw_key = key_op(e1, e2)
                raw_coeff = coeff_mul(c1, c2)

                for red_key, red_coeff in quotient_fn(raw_key, raw_coeff):
                    current_coeff = result.get(red_key, zero)
                    sum_coeff = coeff_add(current_coeff, red_coeff)

                    if sum_coeff == zero:
                        result.pop(red_key, None)
                    else:
                        result[red_key] = sum_coeff
        return self.ideal.reduce(result) if self.ideal is not None else result


class QuotientMonoidAlgebra(QuotientMonoidAlgebraSemiring[K, T], MonoidAlgebra[K, T]):
    r"""The Quotient Monoid Algebra (and Quotient Monoid Ring) $R[M] / I$ over coefficient ring $R$.

    Algebraic Signature:
        $\langle R, R[M]/I, \cdot_s, \emptyset, +, -, \{e_M: 1_R\}, \ast_{\mathrm{quot}} \rangle$

    Inherits quotient convolution (`quotient_fn` and `ideal`) from `QuotientMonoidAlgebraSemiring`
    and additive inverses (`neg`, `sub`) from `MonoidAlgebra`.
    """

    def neg(self, a: SparseVector[K, T]) -> SparseVector[K, T]:
        res = super().neg(a)
        return self.ideal.reduce(res) if self.ideal is not None else res

    def sub(self, a: SparseVector[K, T], b: SparseVector[K, T]) -> SparseVector[K, T]:
        res = super().sub(a, b)
        return self.ideal.reduce(res) if self.ideal is not None else res


__all__ = [
    'CommMonoidAlgebra',
    'MonoidAlgebra',
    'MonoidAlgebraSemiring',
    'QuotientMonoidAlgebra',
    'QuotientMonoidAlgebraSemiring',
]
