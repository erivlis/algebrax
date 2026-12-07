r"""
Quantales, Scott domains, and subtraction-free non-associative & differential quantales.

Bridges complete lattices (`FiniteLattice`) with residuated Kleene closure (`UnitalQuantale`,
`ActionAlgebra`), domain-theoretic fixed-point semantics (`ScottDomain`), and
subtraction-free idempotent algebraic structures:
- Associative unital quantales (`FiniteUnitalQuantale`, an `ActionAlgebra`) and their non-associative
  counterpart (`FiniteUnitalNonAssocQuantale`, never an `ActionAlgebra`)
- Special & exceptional Jordan quantales (`TropicalMatrixJordanQuantale`, `FiniteJordanQuantale`,
  `j4_jordan_quantale`, `e5_exceptional_jordan_quantale`)
- 3-tier Artin-Moufang alternative quantales (`FiniteAlternativeQuantale`,
  `FiniteFlexibleAlternativeQuantale`, `FiniteMoufangQuantale`, `a5_alternative_non_flexible`,
  `f5_flexible_non_moufang`, `m7_moufang_quantale`)
- Unital-drift differential Kleene algebras (`FiniteDifferentialKleene`, `d3_non_inner_drift`,
  `dk4_unital_drift_kleene`)
- Re-exported subtraction-free Kleene-Hopf bialgebras (`ShuffleDeconcatBialgebra`,
  `ConcatUnshuffleBialgebra`, `NonCommMatrixBialgebra`)
"""

from __future__ import annotations

import html
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping, Sequence
from typing import Any, Generic, TypeVar

from algebrax.algebra._hopf import (
    ConcatUnshuffleBialgebra,
    NonCommMatrixBialgebra,
    ShuffleDeconcatBialgebra,
)
from algebrax.algebra._lattice import UnitalNonAssocQuantale, UnitalQuantale
from algebrax.algebra._mixins import (
    HasAdd,
    HasDerivation,
    HasPlus,
    HasStar,
    HasZero,
    LawAddAssociative,
    LawAddCommutative,
    LawAssociative,
    LawFlexible,
    LawIdempotent,
    LawMoufang,
)
from algebrax.algebra._non_assoc import (
    AlternativeQuantale,
    JordanQuantale,
)
from algebrax.algebra._semiring import KleeneAlgebra, Semiring
from algebrax.lattice._finite import FiniteLattice
from algebrax.lattice._galois import GaloisConnection
from algebrax.lattice._poset import FinitePoset
from algebrax.typing import SparseMatrix

T = TypeVar('T', bound=Hashable)
V = TypeVar('V')

_INF = float('inf')
_NEG_INF = float('-inf')


def _lattice_from_join_table(add_table: Sequence[Sequence[int]]) -> FiniteLattice[int]:
    """Build a FiniteLattice[int] from an n x n join table add_table[a][b] = a v b."""
    n = len(add_table)
    if n == 0:
        raise ValueError('Join table must be non-empty.')
    for i, row in enumerate(add_table):
        if len(row) != n:
            raise ValueError(f'Join table row {i} has length {len(row)}, expected {n}.')
        for j, val in enumerate(row):
            if not (0 <= val < n):
                raise ValueError(f'Join table entry [{i}][{j}] = {val!r} is not an element index in range({n}).')
    elems = tuple(range(n))
    relations = [(i, j) for i in range(n) for j in range(n) if add_table[i][j] == j]
    lattice = FiniteLattice(FinitePoset(elems, relations))
    # The order is derived from the table, but FiniteLattice computes its own joins: reject tables that
    # are not exactly the join of the order they induce (e.g. a mistyped cell).
    for i in range(n):
        for j in range(n):
            if lattice.join(i, j) != add_table[i][j]:
                raise ValueError(
                    f'Join table is not the join of its induced order: add_table[{i}][{j}] = {add_table[i][j]!r}, '
                    f'but the induced join is {lattice.join(i, j)!r}.'
                )
    return lattice


def _mul_dict_from_table(mul_table: Sequence[Sequence[int]]) -> dict[tuple[int, int], int]:
    """Convert an n x n index multiplication table into a pair mapping."""
    n = len(mul_table)
    return {(i, j): mul_table[i][j] for i in range(n) for j in range(n)}


# =============================================================================
# 1. Shared Finite Unital Quantale Table Engine
# =============================================================================


class _FiniteQuantaleBase(Generic[T]):
    """Shared bitmask-backed finite unital quantale implementation over `FiniteLattice[T]`."""

    __slots__ = (
        '_hash_cache',
        '_is_assoc_cache',
        '_is_comm_cache',
        '_lattice',
        '_ldiv_idx',
        '_mul_idx',
        '_one_idx',
        '_rdiv_idx',
        '_star_idx',
    )

    def __init__(
            self,
            lattice: FiniteLattice[T],
            mul_table: Mapping[tuple[T, T], T],
            one: T,
            *,
            require_associative: bool,
    ) -> None:
        if not isinstance(lattice, FiniteLattice):
            raise TypeError(f'Expected FiniteLattice, got {type(lattice).__name__}.')
        if not isinstance(mul_table, Mapping):
            raise TypeError(f'mul_table must be a Mapping, got {type(mul_table).__name__}.')

        elems = lattice.elements
        n = len(elems)
        idx_of = lattice._poset._index

        if one not in idx_of:
            raise ValueError(f'Unit element one={one!r} is not in lattice.')
        one_idx = idx_of[one]

        if len(mul_table) != n * n:
            raise ValueError(f'mul_table must define all {n * n} pairs over lattice elements, got {len(mul_table)}.')

        mul_rows: list[tuple[int, ...]] = []
        for a in elems:
            row: list[int] = []
            for b in elems:
                pair = (a, b)
                if pair not in mul_table:
                    raise ValueError(f'mul_table is missing pair {pair!r}.')
                prod = mul_table[pair]
                if prod not in idx_of:
                    raise ValueError(f'mul_table value {prod!r} for pair {pair!r} is not in lattice.')
                row.append(idx_of[prod])
            mul_rows.append(tuple(row))

        mul_idx = tuple(mul_rows)
        is_assoc = self._validate_quantale_mul(
            lattice,
            mul_idx,
            one_idx,
            require_associative=require_associative,
        )
        ldiv_idx, rdiv_idx = self._compute_residuals(lattice, mul_idx)
        star_idx = self._compute_star(lattice, mul_idx, one_idx)

        self._lattice = lattice
        self._mul_idx = mul_idx
        self._one_idx = one_idx
        self._ldiv_idx = ldiv_idx
        self._rdiv_idx = rdiv_idx
        self._star_idx = star_idx
        self._is_assoc_cache = is_assoc
        self._is_comm_cache = all(mul_idx[i][j] == mul_idx[j][i] for i in range(n) for j in range(i + 1, n))
        self._hash_cache: int | None = None

    @staticmethod
    def _validate_quantale_mul(
            lattice: FiniteLattice[T],
            mul_idx: tuple[tuple[int, ...], ...],
            one_idx: int,
            *,
            require_associative: bool,
    ) -> bool:
        """Validate unit, bottom annihilation, bilateral join-preservation, and optional associativity."""
        elems = lattice.elements
        n = len(elems)
        jm = lattice._join_idx
        bot_idx = lattice._bot_idx
        one = elems[one_idx]

        for i in range(n):
            if mul_idx[one_idx][i] != i or mul_idx[i][one_idx] != i:
                raise ValueError(
                    f'Element one={one!r} is not a two-sided identity for {elems[i]!r}: '
                    f'one*x={elems[mul_idx[one_idx][i]]!r}, x*one={elems[mul_idx[i][one_idx]]!r}.'
                )
            if mul_idx[bot_idx][i] != bot_idx or mul_idx[i][bot_idx] != bot_idx:
                raise ValueError(
                    f'Quantale multiplication must annihilate bot={elems[bot_idx]!r} '
                    f'(empty-join preservation failed for {elems[i]!r}).'
                )

        is_assoc = True
        for i in range(n):
            mul_i = mul_idx[i]
            for j in range(n):
                ij = mul_i[j]
                mul_ij = mul_idx[ij]
                mul_j = mul_idx[j]
                jm_ij = jm[i][j]
                for k in range(n):
                    if mul_ij[k] != mul_i[mul_j[k]]:
                        is_assoc = False
                        if require_associative:
                            raise ValueError(
                                f'Multiplication violates associativity on ({elems[i]!r}, {elems[j]!r}, {elems[k]!r}).'
                            )
                    if mul_i[jm[j][k]] != jm[ij][mul_i[k]]:
                        raise ValueError(
                            f'Multiplication does not preserve joins on the right for '
                            f'({elems[i]!r}, {elems[j]!r}, {elems[k]!r}).'
                        )
                    if mul_idx[jm_ij][k] != jm[mul_i[k]][mul_j[k]]:
                        raise ValueError(
                            f'Multiplication does not preserve joins on the left for '
                            f'({elems[i]!r}, {elems[j]!r}, {elems[k]!r}).'
                        )
        return is_assoc

    @staticmethod
    def _compute_residuals(
            lattice: FiniteLattice[T],
            mul_idx: tuple[tuple[int, ...], ...],
    ) -> tuple[tuple[tuple[int, ...], ...], tuple[tuple[int, ...], ...]]:
        """Auto-derive exact left and right Galois residuals over a finite lattice."""
        n = len(lattice.elements)
        down = lattice._poset._down_masks
        down_to_idx = {m: idx for idx, m in enumerate(down)}

        ldiv_rows: list[tuple[int, ...]] = []
        rdiv_rows: list[tuple[int, ...]] = []
        for ia in range(n):
            mul_a = mul_idx[ia]
            down_a = down[ia]
            l_row: list[int] = []
            r_row: list[int] = []
            for ib in range(n):
                down_b = down[ib]
                l_mask = 0
                r_mask = 0
                for ix in range(n):
                    if (down_b >> mul_a[ix]) & 1:
                        l_mask |= 1 << ix
                    if (down_a >> mul_idx[ix][ib]) & 1:
                        r_mask |= 1 << ix
                l_row.append(down_to_idx[l_mask])
                r_row.append(down_to_idx[r_mask])
            ldiv_rows.append(tuple(l_row))
            rdiv_rows.append(tuple(r_row))
        return tuple(ldiv_rows), tuple(rdiv_rows)

    @staticmethod
    def _compute_star(
            lattice: FiniteLattice[T],
            mul_idx: tuple[tuple[int, ...], ...],
            one_idx: int,
    ) -> tuple[int, ...]:
        """Compute least fixed-point Kleene closure a* = lfp(y -> 1 v (a * y))."""
        n = len(lattice.elements)
        jm = lattice._join_idx
        stars: list[int] = []
        for ia in range(n):
            mul_a = mul_idx[ia]
            cur = one_idx
            while True:
                nxt = jm[one_idx][mul_a[cur]]
                if nxt == cur:
                    stars.append(cur)
                    break
                cur = nxt
        return tuple(stars)

    @property
    def lattice(self) -> FiniteLattice[T]:
        """Underlying complete finite lattice."""
        return self._lattice

    @property
    def poset(self) -> FinitePoset[T]:
        """Underlying finite partial order."""
        return self._lattice.poset

    @property
    def elements(self) -> tuple[T, ...]:
        """Ordered tuple of all elements in the carrier."""
        return self._lattice.elements

    @property
    def bot(self) -> T:
        r"""Lattice bottom element $\bot$."""
        return self._lattice.bot

    @property
    def top(self) -> T:
        r"""Lattice top element $\top$."""
        return self._lattice.top

    @property
    def zero(self) -> T:
        r"""Additive zero element $\mathbf{0} = \bot$."""
        return self._lattice.bot

    @property
    def one(self) -> T:
        r"""Multiplicative unit element $\mathbf{1}$."""
        return self._lattice._poset._elements[self._one_idx]

    def __len__(self) -> int:
        return len(self._lattice)

    def __contains__(self, item: object) -> bool:
        return item in self._lattice

    def __iter__(self) -> Iterator[T]:
        return iter(self._lattice)

    def leq(self, a: T, b: T) -> bool:
        r"""Return `True` iff $a \le b$."""
        return self._lattice.leq(a, b)

    def join(self, a: T, b: T) -> T:
        r"""Return binary lattice join $a \vee b$."""
        return self._lattice.join(a, b)

    def meet(self, a: T, b: T) -> T:
        r"""Return binary lattice meet $a \wedge b$."""
        return self._lattice.meet(a, b)

    def join_all(self, elements: Iterable[T]) -> T:
        r"""Return arbitrary supremum $\bigvee S$."""
        return self._lattice.join_all(elements)

    def meet_all(self, elements: Iterable[T]) -> T:
        r"""Return arbitrary infimum $\bigwedge S$."""
        return self._lattice.meet_all(elements)

    def add(self, a: T, b: T) -> T:
        r"""Return idempotent semiring addition $a \oplus b = a \vee b$."""
        return self._lattice.join(a, b)

    def mul(self, a: T, b: T) -> T:
        r"""Return quantale product $a \cdot b$."""
        ia = self._lattice._poset._require_index(a)
        ib = self._lattice._poset._require_index(b)
        return self._lattice._poset._elements[self._mul_idx[ia][ib]]

    def ldiv(self, a: T, b: T) -> T:
        r"""Return exact left residual $a \backslash b = \bigvee \{ x \mid a \cdot x \le b \}$."""
        ia = self._lattice._poset._require_index(a)
        ib = self._lattice._poset._require_index(b)
        return self._lattice._poset._elements[self._ldiv_idx[ia][ib]]

    def rdiv(self, a: T, b: T) -> T:
        r"""Return exact right residual $a / b = \bigvee \{ x \mid x \cdot b \le a \}$."""
        ia = self._lattice._poset._require_index(a)
        ib = self._lattice._poset._require_index(b)
        return self._lattice._poset._elements[self._rdiv_idx[ia][ib]]

    def jdiv(self, a: T, c: T) -> T:
        r"""Return symmetric residual $a \multimap_\circ c = (a \backslash c) \wedge (c / a)$."""
        ia = self._lattice._poset._require_index(a)
        ic = self._lattice._poset._require_index(c)
        meet_idx = self._lattice._meet_idx[self._ldiv_idx[ia][ic]][self._rdiv_idx[ic][ia]]
        return self._lattice._poset._elements[meet_idx]

    def star(self, a: T) -> T:
        r"""Return least fixed-point Kleene closure $a^* = \mathrm{lfp}(y \mapsto \mathbf{1} \vee a \cdot y)$."""
        ia = self._lattice._poset._require_index(a)
        return self._lattice._poset._elements[self._star_idx[ia]]

    def plus(self, a: T) -> T:
        r"""Return strict positive closure $a^+ = a \cdot a^*$."""
        return self.mul(a, self.star(a))

    def is_integral(self) -> bool:
        r"""Return `True` iff the multiplicative identity equals the lattice top ($\mathbf{1} = \top$)."""
        return self._one_idx == self._lattice._top_idx

    def is_commutative_mul(self) -> bool:
        r"""Return `True` iff multiplication is commutative ($a \cdot b = b \cdot a$)."""
        return self._is_comm_cache

    def is_associative_mul(self) -> bool:
        r"""Return `True` iff multiplication is associative ($(a \cdot b) \cdot c = a \cdot (b \cdot c)$)."""
        return self._is_assoc_cache

    def endomorphism_square_violations(self) -> tuple[tuple[T, T, T], ...]:
        r"""Return all witnesses `(a, e, e * e)` where $e = a \multimap_\circ a$ fails $e^2 \le e$.

        By the Endomorphism-Square Specialness Theorem, every special Jordan quantale embedding
        into $Q^+$ satisfies $(a \multimap_\circ a)^2 \le a \multimap_\circ a$ identically; any
        witness returned here certifies exceptionality (non-specialness).
        """
        elems = self._lattice._poset._elements
        n = len(elems)
        mm = self._lattice._meet_idx
        up = self._lattice._poset._up_masks
        violations: list[tuple[T, T, T]] = []
        for ia in range(n):
            ie = mm[self._ldiv_idx[ia][ia]][self._rdiv_idx[ia][ia]]
            ie2 = self._mul_idx[ie][ie]
            if not ((up[ie2] >> ie) & 1):
                violations.append((elems[ia], elems[ie], elems[ie2]))
        return tuple(violations)

    def is_special_jordan_compatible(self) -> bool:
        r"""Evaluate Pratt's pure induction specialness criterion $(a \multimap_\circ a)^2 \le a \multimap_\circ a$."""
        return len(self.endomorphism_square_violations()) == 0

    def left_residuation_connection(self, a: T) -> GaloisConnection[T, T]:
        r"""Return the left Galois adjunction $(a \cdot -) \dashv (a \backslash -) : Q \rightleftarrows Q$."""
        ia = self._lattice._poset._require_index(a)
        poset = self._lattice.poset
        conn: GaloisConnection[T, T] = GaloisConnection.__new__(GaloisConnection)
        conn._init_internal(poset, poset, self._mul_idx[ia], self._ldiv_idx[ia])
        return conn

    def right_residuation_connection(self, b: T) -> GaloisConnection[T, T]:
        r"""Return the right Galois adjunction $(- \cdot b) \dashv (- / b) : Q \rightleftarrows Q$."""
        ib = self._lattice._poset._require_index(b)
        n = len(self._lattice)
        lower_idx = tuple(self._mul_idx[ix][ib] for ix in range(n))
        upper_idx = tuple(self._rdiv_idx[ia][ib] for ia in range(n))
        poset = self._lattice.poset
        conn: GaloisConnection[T, T] = GaloisConnection.__new__(GaloisConnection)
        conn._init_internal(poset, poset, lower_idx, upper_idx)
        return conn

    def __eq__(self, other: object) -> bool:
        if type(self) is not type(other):
            return NotImplemented
        assert isinstance(other, _FiniteQuantaleBase)
        if self._lattice != other._lattice or self.one != other.one:
            return False
        elems = self.elements
        return all(self.mul(a, b) == other.mul(a, b) for a in elems for b in elems)

    def __hash__(self) -> int:
        if self._hash_cache is None:
            elems = self.elements
            table_set = frozenset(((a, b), self.mul(a, b)) for a in elems for b in elems)
            self._hash_cache = hash((type(self), self._lattice, self.one, table_set))
        return self._hash_cache


# =============================================================================
# 2. Finite Unital Quantales (Associative: Action Algebra; Non-Associative: Unital Non-Assoc Quantale)
# =============================================================================


class FiniteUnitalQuantale(
    _FiniteQuantaleBase[T],
    UnitalQuantale[T],
    HasZero[T],
    HasAdd[T],
    HasStar[T],
    HasPlus[T],
    LawAddAssociative,
    LawAddCommutative,
    LawIdempotent,
):
    r"""Finite associative unital quantale $(Q, \bigvee, \cdot, \mathbf{1}, \backslash, /, ^*)$ and action algebra.

    Algebraic Signature:
        $\langle Q, \vee, \wedge, \bot, \top, \bigvee, \bigwedge, \cdot, \mathbf{1}, \backslash, /, ^* \rangle$

    Carrier:
        Finite `FiniteLattice[T]` equipped with an associative join-preserving unital product `mul`,
        auto-derived Galois residuals `ldiv` / `rdiv`, and least fixed-point Kleene closure `star` / `plus`.

    Operations:
        - `join(a, b)` / `meet(a, b)` / `join_all` / `meet_all`: Complete lattice operations.
        - `add(a, b)` / `zero`: Idempotent addition ($a \oplus b = a \vee b$, $\mathbf{0} = \bot$).
        - `mul(a, b)` / `one`: Associative join-preserving product $\cdot$ and identity $\mathbf{1}$.
        - `ldiv(a, b)` / `rdiv(a, b)` / `jdiv(a, c)`: Exact Galois residuals.
        - `star(a)` / `plus(a)`: $a^* = \bigvee_{n \ge 0} a^n = \mathrm{lfp}(y \mapsto \mathbf{1} \vee a \cdot y)$ and
          $a^+ = a \cdot a^*$.

    Properties:
        `UnitalQuantale`, `ActionAlgebra`, `ResiduatedLattice`, `CompleteLattice`, `KleeneAlgebra`.
        Associativity is always required and validated at construction: a non-associative table raises
        ``ValueError`` (use `FiniteUnitalNonAssocQuantale`, `FiniteJordanQuantale` or
        `FiniteAlternativeQuantale` for those). A single concrete class cannot be both associative and
        non-associative, because the `LawAssociative` witness is part of its protocol.

    Applications:
        Action-algebra semantics, relational path calculus, linear logic phase quantales, and
        finite substructural residuation verification.
    """

    __slots__ = ()

    def __init__(
            self,
            lattice: FiniteLattice[T],
            mul_table: Mapping[tuple[T, T], T],
            one: T,
    ) -> None:
        super().__init__(lattice, mul_table, one, require_associative=True)

    def __reduce__(
            self,
    ) -> tuple[type[FiniteUnitalQuantale[T]], tuple[FiniteLattice[T], dict[tuple[T, T], T], T]]:
        elems = self.elements
        mul_dict = {(a, b): self.mul(a, b) for a in elems for b in elems}
        return (FiniteUnitalQuantale, (self._lattice, mul_dict, self.one))

    def __repr__(self) -> str:
        return f'FiniteUnitalQuantale(n={len(self)}, one={self.one!r}, integral={self.is_integral()})'

    def _repr_html_(self) -> str:
        one_s = html.escape(repr(self.one))
        flags = ['Associative']
        if self.is_integral():
            flags.append('Integral')
        if self.is_commutative_mul():
            flags.append('Commutative')
        tag = ', '.join(flags)
        return (
            '<div class="algebrax-card">'
            f'<strong>FiniteUnitalQuantale</strong> ({tag}, |Q| = {len(self)})'
            f'<br/>1 = <code>{one_s}</code>'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return rf'$$\langle Q, \bigvee, \cdot, \mathbf{{1}}, \backslash, /, ^* \rangle \quad (|Q| = {len(self)})$$'


class FiniteUnitalNonAssocQuantale(
    _FiniteQuantaleBase[T],
    UnitalNonAssocQuantale[T],
    HasZero[T],
    HasAdd[T],
    HasStar[T],
    HasPlus[T],
    LawAddAssociative,
    LawAddCommutative,
    LawIdempotent,
):
    r"""Finite unital quantale whose product need not be associative.

    Algebraic Signature:
        $\langle Q, \vee, \wedge, \bot, \top, \bigvee, \bigwedge, \cdot, \mathbf{1}, \backslash, /, ^* \rangle$
        without the associativity law.

    Carrier:
        Finite `FiniteLattice[T]` equipped with a join-preserving unital product `mul` (validated: two-sided
        unit, bottom annihilation, bilateral join preservation), auto-derived residuals `ldiv` / `rdiv`, and
        Kleene closure `star` / `plus`.

    Operations:
        - Complete lattice, addition, product, residuals as in `FiniteUnitalQuantale`.
        - `star(a)`: Least fixed point of $y \mapsto \mathbf{1} \vee a \cdot y$ (left-nested). Without
          associativity this is *not* $\bigvee_n a^n$ and may differ from the right-nested fixed point of
          $y \mapsto \mathbf{1} \vee y \cdot a$.
        - `plus(a)`: $a \cdot a^*$.
        - `is_associative_mul()`: Reports whether the supplied table happens to be associative.

    Properties:
        `UnitalNonAssocQuantale`, `CompleteLattice`. Deliberately no `LawAssociative` witness: instances are
        never `ActionAlgebra` or `UnitalQuantale`, even when the supplied table is associative. Use
        `FiniteUnitalQuantale` for associative tables.

    Applications:
        Generic carrier for finite non-associative join-preserving products; the Jordan, alternative,
        flexible-alternative and Moufang classes add their own identity validation on top of the same engine.
    """

    __slots__ = ()

    def __init__(
            self,
            lattice: FiniteLattice[T],
            mul_table: Mapping[tuple[T, T], T],
            one: T,
    ) -> None:
        super().__init__(lattice, mul_table, one, require_associative=False)

    def __reduce__(
            self,
    ) -> tuple[type[FiniteUnitalNonAssocQuantale[T]], tuple[FiniteLattice[T], dict[tuple[T, T], T], T]]:
        elems = self.elements
        mul_dict = {(a, b): self.mul(a, b) for a in elems for b in elems}
        return (FiniteUnitalNonAssocQuantale, (self._lattice, mul_dict, self.one))

    def __repr__(self) -> str:
        return (
            f'FiniteUnitalNonAssocQuantale(n={len(self)}, one={self.one!r}, '
            f'associative_table={self.is_associative_mul()}, integral={self.is_integral()})'
        )

    def _repr_html_(self) -> str:
        one_s = html.escape(repr(self.one))
        flags = ['Associative table' if self.is_associative_mul() else 'Non-Associative']
        if self.is_integral():
            flags.append('Integral')
        if self.is_commutative_mul():
            flags.append('Commutative')
        tag = ', '.join(flags)
        return (
            '<div class="algebrax-card">'
            f'<strong>FiniteUnitalNonAssocQuantale</strong> ({tag}, |Q| = {len(self)})'
            f'<br/>1 = <code>{one_s}</code>'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return rf'$$\langle Q, \bigvee, \cdot, \mathbf{{1}}, \backslash, /, ^* \rangle \quad (|Q| = {len(self)})$$'


# =============================================================================
# 3. Finite Scott Domain (Bounded-Complete Algebraic DCPO)
# =============================================================================


class ScottDomain(Generic[T]):
    r"""Finite Scott domain (bounded-complete algebraic dcpo) with way-below and Kleene fixed points.

    Algebraic Signature:
        $\langle D, \le, \bot, \ll, \bigsqcup^{\uparrow} \rangle$

    Carrier:
        A `FinitePoset[T]` possessing a least element $\bot$ such that every pair of elements
        sharing an upper bound has a least upper bound (bounded completeness).

    Operations:
        - `way_below(x, y)`: Way-below approximation relation $x \ll y$ (coincides with $x \le y$
          on finite dcpos because every directed subset contains its supremum).
        - `compact_elements()`: All compact elements $k \ll k$ (every element in a finite domain).
        - `is_consistent(subset)`: Returns `True` iff `subset` admits an upper bound in $D$.
        - `join_if_bounded(a, b)`: Returns $a \vee b$ if consistent, else `None`.
        - `is_directed(subset)` / `directed_sup(subset)`: Directed-set check and supremum.
        - `is_scott_continuous(fn)`: Decides Scott continuity (monotonicity + directed-supremum
          preservation) for any endofunction $f: D \to D$.
        - `kleene_fixpoint(fn)`: Computes the least fixed point $\bigsqcup_{n \ge 0} f^n(\bot)$
          via Kleene ascending-chain iteration.

    Properties:
        Bounded-complete algebraic dcpo; need not possess a top element $\top$ (e.g., flat domains
        $\mathbb{Z}_\bot$ are Scott domains without being lattices).

    Applications:
        Denotational semantics of recursion, Kleene fixed-point theorem, abstract interpretation,
        and Scott-open topology on finite information orders.
    """

    __slots__ = ('_bot_idx', '_hash_cache', '_lub_idx', '_poset')

    def __init__(self, poset: FinitePoset[T]) -> None:
        """Construct and validate a finite Scott domain from a `FinitePoset[T]`.

        Raises:
            TypeError: If `poset` is not a `FinitePoset`.
            ValueError: If `poset` lacks a unique bottom element or fails bounded completeness.
        """
        if not isinstance(poset, FinitePoset):
            raise TypeError(f'Expected FinitePoset, got {type(poset).__name__}.')

        elems = poset.elements
        n = len(elems)
        up = poset._up_masks
        all_mask = (1 << n) - 1

        bot_idx = -1
        for i in range(n):
            if up[i] == all_mask:
                bot_idx = i
                break
        if bot_idx < 0:
            raise ValueError('ScottDomain requires a unique bottom element (least element).')

        lub_rows: list[list[int]] = [[-1] * n for _ in range(n)]
        for i in range(n):
            lub_rows[i][i] = i
            for j in range(i + 1, n):
                common = up[i] & up[j]
                if common == 0:
                    continue
                lub = -1
                rem = common
                while rem:
                    lsb = rem & -rem
                    k = lsb.bit_length() - 1
                    if (up[k] & common) == common:
                        lub = k
                        break
                    rem ^= lsb
                if lub < 0:
                    raise ValueError(
                        f'Poset is not bounded-complete: bounded pair ({elems[i]!r}, {elems[j]!r}) '
                        'has no least upper bound.'
                    )
                lub_rows[i][j] = lub
                lub_rows[j][i] = lub

        self._poset = poset
        self._bot_idx = bot_idx
        self._lub_idx = tuple(tuple(r) for r in lub_rows)
        self._hash_cache: int | None = None

    @classmethod
    def from_lattice(cls, lattice: FiniteLattice[T]) -> ScottDomain[T]:
        """Construct a ScottDomain from any `FiniteLattice[T]`."""
        if not isinstance(lattice, FiniteLattice):
            raise TypeError(f'Expected FiniteLattice, got {type(lattice).__name__}.')
        return cls(lattice.poset)

    @property
    def poset(self) -> FinitePoset[T]:
        """Underlying finite partial order."""
        return self._poset

    @property
    def elements(self) -> tuple[T, ...]:
        """Ordered tuple of all domain elements."""
        return self._poset.elements

    @property
    def bot(self) -> T:
        r"""Bottom information element $\bot$."""
        return self._poset._elements[self._bot_idx]

    def __len__(self) -> int:
        return len(self._poset)

    def __contains__(self, item: object) -> bool:
        return item in self._poset

    def __iter__(self) -> Iterator[T]:
        return iter(self._poset)

    def leq(self, x: T, y: T) -> bool:
        r"""Return `True` iff $x \le y$ in the information order."""
        return self._poset.leq(x, y)

    def lt(self, x: T, y: T) -> bool:
        r"""Return `True` iff $x < y$ strictly."""
        return self._poset.lt(x, y)

    def is_consistent(self, subset: Iterable[T]) -> bool:
        r"""Return `True` iff `subset` has a common upper bound in the domain."""
        up = self._poset._up_masks
        mask = (1 << len(self._poset)) - 1
        for elem in subset:
            mask &= up[self._poset._require_index(elem)]
            if mask == 0:
                return False
        return True

    def join_if_bounded(self, a: T, b: T) -> T | None:
        r"""Return the least upper bound $a \vee b$ if $\{a, b\}$ is bounded above, else `None`."""
        ia = self._poset._require_index(a)
        ib = self._poset._require_index(b)
        lub = self._lub_idx[ia][ib]
        return None if lub < 0 else self._poset._elements[lub]

    def is_directed(self, subset: Iterable[T]) -> bool:
        r"""Return `True` iff `subset` is non-empty and every pair has an upper bound inside `subset`."""
        idxs = tuple(dict.fromkeys(self._poset._require_index(x) for x in subset))
        if not idxs:
            return False
        sub_mask = 0
        for idx in idxs:
            sub_mask |= 1 << idx
        up = self._poset._up_masks
        for i in idxs:
            for j in idxs:
                if (up[i] & up[j] & sub_mask) == 0:
                    return False
        return True

    def directed_sup(self, subset: Iterable[T]) -> T:
        r"""Return the supremum $\bigsqcup^{\uparrow} D$ of a directed subset $D$.

        Raises:
            ValueError: If `subset` is empty or not directed.
        """
        idxs = tuple(dict.fromkeys(self._poset._require_index(x) for x in subset))
        if not idxs:
            raise ValueError('Directed subset must be non-empty.')
        if not self.is_directed(self._poset._elements[i] for i in idxs):
            raise ValueError('Subset is not directed.')
        cur = idxs[0]
        for idx in idxs[1:]:
            cur = self._lub_idx[cur][idx]
        return self._poset._elements[cur]

    def way_below(self, x: T, y: T) -> bool:
        r"""Return `True` iff $x \ll y$ ($x$ approximates $y$).

        In any finite dcpo, every directed set contains its own supremum, so $x \ll y \iff x \le y$.
        """
        return self._poset.leq(x, y)

    def compact_elements(self) -> tuple[T, ...]:
        r"""Return all compact (finite) elements $\{k \in D \mid k \ll k\}$.

        Every element of a finite Scott domain is compact, making the domain trivially algebraic.
        """
        return self._poset.elements

    def is_scott_continuous(self, fn: Callable[[T], T]) -> bool:
        r"""Decide whether `fn` is Scott-continuous ($D \to D$).

        On a finite dcpo, an endofunction is Scott-continuous iff it maps $D$ into $D$ and is
        monotone ($u \le v \implies f(u) \le f(v)$), since every directed set has a maximum.
        """
        elems = self._poset._elements
        idx_of = self._poset._index
        images: list[int] = []
        for elem in elems:
            img = fn(elem)
            if img not in idx_of:
                return False
            images.append(idx_of[img])

        up = self._poset._up_masks
        for u, v in self._poset.covers():
            fu = images[idx_of[u]]
            fv = images[idx_of[v]]
            if not ((up[fu] >> fv) & 1):
                return False
        return True

    def kleene_fixpoint(self, fn: Callable[[T], T]) -> T:
        r"""Compute the least fixed point $\mathrm{lfp}(f) = \bigsqcup_{n \ge 0} f^n(\bot)$.

        Raises:
            ValueError: If `fn` is not Scott-continuous on this domain.
        """
        if not self.is_scott_continuous(fn):
            raise ValueError('kleene_fixpoint requires a Scott-continuous (monotone) endofunction on the domain.')
        cur = self.bot
        while True:
            nxt = fn(cur)
            if nxt == cur:
                return cur
            cur = nxt

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ScottDomain):
            return NotImplemented
        return self._poset == other._poset

    def __hash__(self) -> int:
        if self._hash_cache is None:
            self._hash_cache = hash((ScottDomain, self._poset))
        return self._hash_cache

    def __reduce__(self) -> tuple[type[ScottDomain[T]], tuple[FinitePoset[T]]]:
        return ScottDomain, (self._poset,)

    def __repr__(self) -> str:
        return f'ScottDomain(n={len(self)}, bot={self.bot!r})'

    def _repr_html_(self) -> str:
        bot_s = html.escape(repr(self.bot))
        return (
            '<div class="algebrax-card">'
            f'<strong>ScottDomain</strong> (|D| = {len(self)}, algebraic &amp; bounded-complete)'
            f'<br/>&perp; = <code>{bot_s}</code>'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return rf'$$\langle D, \le, \bot, \ll \rangle \quad (|D| = {len(self)})$$'


# =============================================================================
# 4. Subtraction-Free Jordan Quantales (Tropical Matrices, J_4, Exceptional E_5)
# =============================================================================


class TropicalMatrixJordanQuantale(JordanQuantale[SparseMatrix[int, V]], Generic[V]):
    r"""Special Jordan quantale of $n \times n$ sparse matrices over an idempotent semiring.

    Algebraic Signature:
        $\langle M_n(S)^+, \mathbf{0}, \oplus, I_n, \circ, ^*, \multimap_\circ \rangle, \quad A \circ B = AB \oplus BA$

    Carrier:
        `SparseMatrix[int, V]` (`dict[int, dict[int, V]]`) with indices in $\{0, \dots, n - 1\}$
        and implicit additive-zero entries omitted.

    Operations:
        - `zero` / `one`: Empty sparse matrix $\mathbf{0}$ and identity matrix $I_n$.
        - `add(a, b)`: Entrywise semiring join $A \oplus B$.
        - `mul(a, b)`: Commutative Jordan anticommutator $A \circ B = AB \oplus BA$.
        - `assoc_mul(a, b)`: Underlying associative matrix product $AB$.
        - `mat_ldiv(a, c)` / `mat_rdiv(c, a)`: Associative matrix Galois residuals $A \backslash C$ and $C / A$.
        - `jdiv(a, c)` / `ldiv(a, c)` / `rdiv(c, a)`: Symmetric Jordan residual
          $A \multimap_\circ C = (A \backslash C) \wedge (C / A)$.
        - `star(a)` / `plus(a)`: Exact Kleene matrix closure
          $A^* = \bigoplus_{k \ge 0} A^{\circ k} = \bigoplus_{k \ge 0} A^k$.

    Properties:
        Idempotent, Commutative, Non-Associative (for $n \ge 2$), Jordan, Residuated. Always
        special: satisfies Pratt's pure induction $(A \multimap_\circ A)^2 \le A \multimap_\circ A$
        for every matrix $A$, contrasting with the exceptional 5-element quantale $E_5$.

    Applications:
        Tropical path-algebra symmetrization, special-vs-exceptional Jordan quantale benchmarks,
        and matrix residuation over min-plus, max-plus, and Boolean semirings.
    """

    __slots__ = ('_dim', '_kind', '_semiring')

    def __init__(self, dim: int = 2, semiring: Semiring[V] | None = None) -> None:
        if isinstance(dim, bool) or not isinstance(dim, int) or dim < 1:
            raise ValueError(f'dim must be a positive integer >= 1, got {dim!r}.')

        if semiring is None:
            from algebrax.semiring.optimization import TropicalSemiring

            resolved: Any = TropicalSemiring()
        else:
            resolved = semiring

        self._dim = dim
        self._semiring: Any = resolved
        self._kind = self._detect_semiring_kind(resolved)

    @staticmethod
    def _detect_semiring_kind(sr: Any) -> str:
        from algebrax.semiring.logic import BooleanSemiring
        from algebrax.semiring.optimization import ArcticSemiring, TropicalSemiring

        if isinstance(sr, TropicalSemiring):
            return 'tropical'
        if isinstance(sr, ArcticSemiring):
            return 'arctic'
        if isinstance(sr, BooleanSemiring):
            return 'boolean'
        if (
                callable(getattr(sr, 'ldiv', None))
                and callable(getattr(sr, 'rdiv', None))
                and callable(getattr(sr, 'meet', None))
                and hasattr(sr, 'top')
        ):
            return 'quantale'
        raise TypeError(
            f'TropicalMatrixJordanQuantale requires TropicalSemiring, ArcticSemiring, BooleanSemiring, '
            f'or a residuated quantale with ldiv/rdiv/meet/top, got {type(sr).__name__}.'
        )

    @property
    def dim(self) -> int:
        """Matrix dimension $n$."""
        return self._dim

    @property
    def semiring(self) -> Semiring[V]:
        """Underlying idempotent scalar semiring."""
        return self._semiring

    @property
    def zero(self) -> SparseMatrix[int, V]:
        return {}

    @property
    def one(self) -> SparseMatrix[int, V]:
        o = self._semiring.one
        return {i: {i: o} for i in range(self._dim)}

    def _get(self, mat: SparseMatrix[int, V], i: int, j: int) -> Any:
        row = mat.get(i)
        if row is None:
            return self._semiring.zero
        return row.get(j, self._semiring.zero)

    def _scalar_meet(self, a: Any, b: Any) -> Any:
        if self._kind == 'tropical':
            return max(a, b)
        if self._kind == 'arctic':
            return min(a, b)
        if self._kind == 'boolean':
            return bool(a and b)
        return self._semiring.meet(a, b)

    def _scalar_top(self) -> Any:
        if self._kind == 'tropical':
            return _NEG_INF
        if self._kind == 'arctic':
            return _INF
        if self._kind == 'boolean':
            return True
        return self._semiring.top

    def _scalar_ldiv(self, a: Any, c: Any) -> Any:
        """Compute scalar left residual a \\ c (greatest x in <=_add with a * x <=_add c)."""
        if self._kind == 'tropical':
            # add = min, so x <=_add y iff y <=_R x; top = -inf, bot = +inf
            if a == _INF:
                return _NEG_INF
            if c == _INF:
                return _INF
            if a == _NEG_INF:
                return _NEG_INF if c == _NEG_INF else _INF
            if c == _NEG_INF:
                return _NEG_INF
            return float(c) - float(a)
        if self._kind == 'arctic':
            # add = max, so x <=_add y iff x <=_R y; top = +inf, bot = -inf
            if a == _NEG_INF:
                return _INF
            if c == _NEG_INF:
                return _NEG_INF
            if a == _INF:
                return _INF if c == _INF else _NEG_INF
            if c == _INF:
                return _INF
            return float(c) - float(a)
        if self._kind == 'boolean':
            return (not bool(a)) or bool(c)
        return self._semiring.ldiv(a, c)

    def _scalar_rdiv(self, c: Any, a: Any) -> Any:
        """Compute scalar right residual c / a (greatest x in <=_add with x * a <=_add c)."""
        if self._kind in ('tropical', 'arctic', 'boolean'):
            return self._scalar_ldiv(a, c)
        return self._semiring.rdiv(c, a)

    def _validate(self, mat: SparseMatrix[int, V], name: str = 'matrix') -> None:
        """Raise ``ValueError`` if any row or column index of `mat` lies outside ``range(dim)``."""
        n = self._dim
        for i, row in mat.items():
            if not (0 <= i < n):
                raise ValueError(f'Row index {i} out of range for dim={n} in {name}.')
            for j in row:
                if not (0 <= j < n):
                    raise ValueError(f'Column index {j} out of range for dim={n} in {name}.')

    def _clean(self, rows: dict[int, dict[int, Any]]) -> dict[int, dict[int, V]]:
        z = self._semiring.zero
        out: dict[int, dict[int, V]] = {}
        for i, row in rows.items():
            cleaned = {j: val for j, val in row.items() if val != z}
            if cleaned:
                out[i] = cleaned
        return out

    def add(self, a: SparseMatrix[int, V], b: SparseMatrix[int, V]) -> SparseMatrix[int, V]:
        r"""Entrywise idempotent matrix join $A \oplus B$."""
        self._validate(a, 'a')
        self._validate(b, 'b')
        add_fn = self._semiring.add
        z = self._semiring.zero
        out: dict[int, dict[int, Any]] = {}
        for i in range(self._dim):
            ra = a.get(i)
            rb = b.get(i)
            if not ra and not rb:
                continue
            row: dict[int, Any] = {}
            cols = set(ra.keys() if ra else ()) | set(rb.keys() if rb else ())
            for j in cols:
                va = ra.get(j, z) if ra else z
                vb = rb.get(j, z) if rb else z
                val = add_fn(va, vb)
                if val != z:
                    row[j] = val
            if row:
                out[i] = row
        return out

    def assoc_mul(self, a: SparseMatrix[int, V], b: SparseMatrix[int, V]) -> SparseMatrix[int, V]:
        r"""Underlying associative semiring matrix product $A \cdot B$."""
        self._validate(a, 'a')
        self._validate(b, 'b')
        add_fn = self._semiring.add
        mul_fn = self._semiring.mul
        z = self._semiring.zero
        out: dict[int, dict[int, Any]] = {}
        for i, row_a in a.items():
            acc: dict[int, Any] = {}
            for k, aik in row_a.items():
                row_b = b.get(k)
                if not row_b:
                    continue
                for j, bkj in row_b.items():
                    prod = mul_fn(aik, bkj)
                    if prod == z:
                        continue
                    acc[j] = add_fn(acc[j], prod) if j in acc else prod
            cleaned = {j: v for j, v in acc.items() if v != z}
            if cleaned:
                out[i] = cleaned
        return out

    def mul(self, a: SparseMatrix[int, V], b: SparseMatrix[int, V]) -> SparseMatrix[int, V]:
        r"""Symmetric Jordan anticommutator product $A \circ B = AB \oplus BA$."""
        return self.add(self.assoc_mul(a, b), self.assoc_mul(b, a))

    def mat_ldiv(self, a: SparseMatrix[int, V], c: SparseMatrix[int, V]) -> SparseMatrix[int, V]:
        r"""Associative left matrix residual $(A \backslash C)_{kj} = \bigwedge_i (A_{ik} \backslash C_{ij})$."""
        self._validate(a, 'a')
        self._validate(c, 'c')
        n = self._dim
        top = self._scalar_top()
        rows: dict[int, dict[int, Any]] = {}
        for k in range(n):
            row: dict[int, Any] = {}
            for j in range(n):
                acc = top
                for i in range(n):
                    aik = self._get(a, i, k)
                    cij = self._get(c, i, j)
                    acc = self._scalar_meet(acc, self._scalar_ldiv(aik, cij))
                row[j] = acc
            rows[k] = row
        return self._clean(rows)

    def mat_rdiv(self, c: SparseMatrix[int, V], a: SparseMatrix[int, V]) -> SparseMatrix[int, V]:
        r"""Associative right matrix residual $(C / A)_{ik} = \bigwedge_j (C_{ij} / A_{kj})$."""
        self._validate(c, 'c')
        self._validate(a, 'a')
        n = self._dim
        top = self._scalar_top()
        rows: dict[int, dict[int, Any]] = {}
        for i in range(n):
            row: dict[int, Any] = {}
            for k in range(n):
                acc = top
                for j in range(n):
                    cij = self._get(c, i, j)
                    akj = self._get(a, k, j)
                    acc = self._scalar_meet(acc, self._scalar_rdiv(cij, akj))
                row[k] = acc
            rows[i] = row
        return self._clean(rows)

    def jdiv(self, a: SparseMatrix[int, V], c: SparseMatrix[int, V]) -> SparseMatrix[int, V]:
        r"""Symmetric Jordan residual $A \multimap_\circ C = (A \backslash C) \wedge (C / A)$."""
        left = self.mat_ldiv(a, c)
        right = self.mat_rdiv(c, a)
        n = self._dim
        rows: dict[int, dict[int, Any]] = {}
        for i in range(n):
            row: dict[int, Any] = {}
            for j in range(n):
                row[j] = self._scalar_meet(self._get(left, i, j), self._get(right, i, j))
            rows[i] = row
        return self._clean(rows)

    def ldiv(self, a: SparseMatrix[int, V], b: SparseMatrix[int, V]) -> SparseMatrix[int, V]:
        r"""Left Jordan residual $a \backslash b = a \multimap_\circ b$."""
        return self.jdiv(a, b)

    def rdiv(self, a: SparseMatrix[int, V], b: SparseMatrix[int, V]) -> SparseMatrix[int, V]:
        r"""Right Jordan residual $a / b = b \multimap_\circ a$."""
        return self.jdiv(b, a)

    def star(self, a: SparseMatrix[int, V]) -> SparseMatrix[int, V]:
        r"""Kleene closure $A^* = \bigoplus_{k \ge 0} A^{\circ k} = \bigoplus_{k \ge 0} A^k$ via Floyd-Warshall."""
        self._validate(a, 'a')
        n = self._dim
        sr = self._semiring
        z = sr.zero
        o = sr.one
        grid = [[o if i == j else z for j in range(n)] for i in range(n)]
        for i, row in a.items():
            for j, val in row.items():
                grid[i][j] = sr.add(grid[i][j], val)

        star_fn = sr.star
        add_fn = sr.add
        mul_fn = sr.mul
        for k in range(n):
            dkk_star = star_fn(grid[k][k])
            for i in range(n):
                dik = grid[i][k]
                if dik == z:
                    continue
                dik_star = mul_fn(dik, dkk_star)
                for j in range(n):
                    dkj = grid[k][j]
                    if dkj == z:
                        continue
                    grid[i][j] = add_fn(grid[i][j], mul_fn(dik_star, dkj))

        out: dict[int, dict[int, V]] = {}
        for i in range(n):
            row_out = {j: grid[i][j] for j in range(n) if grid[i][j] != z}
            if row_out:
                out[i] = row_out
        return out

    def plus(self, a: SparseMatrix[int, V]) -> SparseMatrix[int, V]:
        r"""Strict positive closure $A^+ = A \circ A^*$."""
        return self.mul(a, self.star(a))

    def leq(self, a: SparseMatrix[int, V], b: SparseMatrix[int, V]) -> bool:
        r"""Return `True` iff $A \le_\oplus B$ ($A \oplus B = B$).

        Both operands are validated and `b` is normalised (explicit zero entries dropped) before comparison, so
        matrices that differ only by stored zeros compare as equal.
        """
        self._validate(b, 'b')
        return self.add(a, b) == self._clean(b)

    @property
    def bot(self) -> SparseMatrix[int, V]:
        r"""Least element $\bot$: the all-zero (empty) matrix."""
        return {}

    @property
    def top(self) -> SparseMatrix[int, V]:
        r"""Greatest element $\top$: the matrix whose every entry is the scalar top."""
        t = self._scalar_top()
        return {i: dict.fromkeys(range(self._dim), t) for i in range(self._dim)}

    def join(self, a: SparseMatrix[int, V], b: SparseMatrix[int, V]) -> SparseMatrix[int, V]:
        r"""Binary join $A \vee B = A \oplus B$."""
        return self.add(a, b)

    def meet(self, a: SparseMatrix[int, V], b: SparseMatrix[int, V]) -> SparseMatrix[int, V]:
        r"""Entrywise binary meet $A \wedge B$ (absent entries are the scalar zero)."""
        self._validate(a, 'a')
        self._validate(b, 'b')
        n = self._dim
        rows = {
            i: {j: self._scalar_meet(self._get(a, i, j), self._get(b, i, j)) for j in range(n)} for i in range(n)
        }
        return self._clean(rows)

    def join_all(self, elements: Iterable[SparseMatrix[int, V]]) -> SparseMatrix[int, V]:
        r"""Arbitrary supremum $\bigvee S$ (the empty join is $\bot$)."""
        acc: SparseMatrix[int, V] = self.bot
        for m in elements:
            acc = self.add(acc, m)
        return acc

    def meet_all(self, elements: Iterable[SparseMatrix[int, V]]) -> SparseMatrix[int, V]:
        r"""Arbitrary infimum $\bigwedge S$ (the empty meet is $\top$)."""
        acc: SparseMatrix[int, V] = self.top
        for m in elements:
            acc = self.meet(acc, m)
        return acc

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, TropicalMatrixJordanQuantale):
            return NotImplemented
        return self._dim == other._dim and type(self._semiring) is type(other._semiring)

    def __hash__(self) -> int:
        return hash((TropicalMatrixJordanQuantale, self._dim, type(self._semiring)))

    def __repr__(self) -> str:
        return f'TropicalMatrixJordanQuantale(dim={self._dim}, semiring={self._semiring!r})'

    def _repr_html_(self) -> str:
        sr_name = html.escape(type(self._semiring).__name__)
        return (
            '<div class="algebrax-card">'
            f'<strong>TropicalMatrixJordanQuantale</strong> M<sub>{self._dim}</sub>({sr_name})<sup>+</sup>'
            '<br/>Product: A &circ; B = AB &oplus; BA'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return rf'$$\langle M_{{{self._dim}}}(S)^+, \oplus, \circ, ^*, \multimap_\circ \rangle$$'


class FiniteJordanQuantale(
    _FiniteQuantaleBase[T],
    JordanQuantale[T],
):
    r"""Finite subtraction-free commutative Jordan quantale with Kleene closure and symmetric residual.

    Algebraic Signature:
        $\langle Q, \mathbf{0}, \oplus, \mathbf{1}, \circ, ^*, \multimap_\circ \rangle$

    Carrier:
        Finite `FiniteLattice[T]` equipped with a validated commutative, join-preserving,
        Jordan-identity product `mul`, exact symmetric residual `jdiv`, and Kleene closure `star`.

    Operations:
        - `join` / `meet` / `join_all` / `meet_all` / `add` / `zero` / `one`: Complete join-semilattice.
        - `mul(a, b)`: Commutative Jordan product satisfying $(a \circ b) \circ a^2 = a \circ (b \circ a^2)$.
        - `jdiv(a, c)` / `ldiv(a, c)` / `rdiv(c, a)`: Exact symmetric Galois residual.
        - `star(a)` / `plus(a)`: Least fixed-point Kleene closure.
        - `is_special_jordan_compatible()` / `endomorphism_square_violations()`: Pratt pure-induction
          specialness separator distinguishing special ($J_4$) from exceptional ($E_5$) Jordan quantales.

    Properties:
        JordanQuantale (hence also `UnitalNonAssocQuantale` and `CompleteLattice`), Commutative, Idempotent;
        deliberately omits `LawAssociative` so non-associative models never falsely satisfy `ActionAlgebra`,
        `UnitalQuantale` or `Quantale`. The commutative product makes the left- and right-nested Kleene
        fixed points coincide.

    Applications:
        Minimal subtraction-free Jordan benchmarks ($J_4$, exceptional $E_5$ on $N_5$) and
        special-vs-exceptional residuation falsification.
    """

    __slots__ = ()

    def __init__(
            self,
            lattice: FiniteLattice[T],
            mul_table: Mapping[tuple[T, T], T],
            one: T,
    ) -> None:
        super().__init__(lattice, mul_table, one, require_associative=False)
        elems = lattice.elements
        n = len(elems)
        m = self._mul_idx
        if not self._is_comm_cache:
            raise ValueError('FiniteJordanQuantale multiplication must be commutative.')
        for x in range(n):
            x2 = m[x][x]
            for y in range(n):
                if m[m[x][y]][x2] != m[x][m[y][x2]]:
                    raise ValueError(
                        f'Multiplication violates Jordan identity on ({elems[x]!r}, {elems[y]!r}).'
                    )

    @classmethod
    def from_tables(
            cls,
            add_table: Sequence[Sequence[int]],
            mul_table: Sequence[Sequence[int]],
            *,
            one: int = 1,
    ) -> FiniteJordanQuantale[int]:
        """Construct a `FiniteJordanQuantale[int]` directly from index join and product tables."""
        return cls(_lattice_from_join_table(add_table), _mul_dict_from_table(mul_table), one)

    def __reduce__(
            self,
    ) -> tuple[type[FiniteJordanQuantale[T]], tuple[FiniteLattice[T], dict[tuple[T, T], T], T]]:
        elems = self.elements
        mul_dict = {(a, b): self.mul(a, b) for a in elems for b in elems}
        return (FiniteJordanQuantale, (self._lattice, mul_dict, self.one))

    def __repr__(self) -> str:
        return (
            f'FiniteJordanQuantale(n={len(self)}, one={self.one!r}, '
            f'special_compatible={self.is_special_jordan_compatible()})'
        )

    def _repr_html_(self) -> str:
        kind = 'Special-Compatible' if self.is_special_jordan_compatible() else 'Exceptional'
        return (
            '<div class="algebrax-card">'
            f'<strong>FiniteJordanQuantale</strong> ({kind}, |Q| = {len(self)})'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return (
            rf'$$\langle Q, \mathbf{{0}}, \oplus, \mathbf{{1}}, \circ, ^*, '
            rf'\multimap_\circ \rangle \quad (|Q| = {len(self)})$$'
        )


def j4_jordan_quantale() -> FiniteJordanQuantale[int]:
    r"""Construct $J_4$: minimal 4-element non-associative special-compatible Jordan quantale.

    Algebraic Signature:
        $\langle J_4, 0, \oplus, 1, \circ, ^*, \multimap_\circ \rangle, \quad |J_4| = 4$

    Carrier:
        Chain-ordered integers $\{0 < 2 < 1 < 3\}$ with $\mathbf{0} = 0$, $\mathbf{1} = 1$, $\top = 3$.

    Operations:
        Commutative Jordan product with $(2 \circ 3) \circ 3 = 3 \ne 1 = 2 \circ (3 \circ 3)$,
        auto-derived symmetric residual `jdiv`, and Kleene star `star`.

    Properties:
        Strictly non-associative (`not isinstance(J_4, ActionAlgebra)`), satisfies the Jordan
        identity and Pratt's pure induction $(a \multimap_\circ a)^2 \le a \multimap_\circ a$.

    Applications:
        Minimal non-associative Jordan quantale benchmark (size 3 is proven unsatisfiable).
    """
    add_table = (
        (0, 1, 2, 3),
        (1, 1, 1, 3),
        (2, 1, 2, 3),
        (3, 3, 3, 3),
    )
    mul_table = (
        (0, 0, 0, 0),
        (0, 1, 2, 3),
        (0, 2, 0, 1),
        (0, 3, 1, 3),
    )
    return FiniteJordanQuantale.from_tables(add_table, mul_table, one=1)


def e5_exceptional_jordan_quantale() -> FiniteJordanQuantale[int]:
    r"""Construct $E_5$: minimal 5-element provably exceptional Jordan quantale on $N_5$.

    Algebraic Signature:
        $\langle E_5, 0, \oplus, 1, \circ, ^*, \multimap_\circ \rangle, \quad |E_5| = 5$

    Carrier:
        Pentagon $N_5$ lattice on $\{0, 1, 2, 3, 4\}$ with $0 < 1 < 4 < 3$ and $0 < 2 < 3$,
        $\mathbf{0} = 0$, $\mathbf{1} = 1$, and $\top = 3$.

    Operations:
        Commutative Jordan product with $(2 \circ 4) \circ 4 = 2 \ne 3 = 2 \circ (4 \circ 4)$,
        exact symmetric residual `jdiv`, and Kleene closure `star`.

    Properties:
        Provably exceptional (non-special): $e = 2 \multimap_\circ 2 = 4$ satisfies
        $e \circ e = 3 \not\le 4 = e$, violating Pratt's pure induction
        $(a \multimap_\circ a)^2 \le a \multimap_\circ a$.
        Acts as a 5-element subtraction-free Albert algebra and negative control proving that
        non-associative residuated structures must not satisfy `ActionAlgebra`.

    Applications:
        Special-vs-exceptional Jordan quantale separation and `ActionAlgebra` soundness falsification.
    """
    add_table = (
        (0, 1, 2, 3, 4),
        (1, 1, 3, 3, 4),
        (2, 3, 2, 3, 3),
        (3, 3, 3, 3, 3),
        (4, 4, 3, 3, 4),
    )
    mul_table = (
        (0, 0, 0, 0, 0),
        (0, 1, 2, 3, 4),
        (0, 2, 3, 3, 2),
        (0, 3, 3, 3, 3),
        (0, 4, 2, 3, 3),
    )
    return FiniteJordanQuantale.from_tables(add_table, mul_table, one=1)


# =============================================================================
# 5. Subtraction-Free Alternative, Flexible & Moufang Quantales (A_5, F_5, M_7)
# =============================================================================


class FiniteAlternativeQuantale(
    _FiniteQuantaleBase[T],
    AlternativeQuantale[T],
):
    r"""Finite subtraction-free left- and right-alternative quantale (Tier 1 of the Artin split).

    Algebraic Signature:
        $\langle Q, \mathbf{0}, \oplus, \mathbf{1}, \cdot, \backslash, / \rangle$

    Carrier:
        Finite `FiniteLattice[T]` with a join-preserving unital product satisfying left and right
        alternativity ($x(xy) = (xx)y$ and $(yx)x = y(xx)$).

    Operations:
        - `join` / `meet` / `join_all` / `meet_all` / `add` / `zero` / `one`: Complete lattice ops.
        - `mul(a, b)` / `ldiv(a, b)` / `rdiv(a, b)` / `star(a)` / `plus(a)`: Quantale operations.
        - `classify_tier()`: Returns exact boolean profile for alternativity, flexibility,
          Moufang identities, and associativity.

    Properties:
        AlternativeQuantale (hence also `UnitalNonAssocQuantale` and `CompleteLattice`), Idempotent; does NOT
        declare `LawFlexible`, `LawMoufang`, or `LawAssociative` because dropping additive inverses
        strictly separates alternativity from flexibility ($A_5$). `star` is the left-nested fixed point
        $\mathrm{lfp}(y \mapsto \mathbf{1} \vee a \cdot y)$; for a non-commutative product it can differ from
        the right-nested one.

    Applications:
        Tier-1 Artin-split benchmarks and subtraction-free non-associative residuation analysis.
    """

    __slots__ = ()

    def __init__(
            self,
            lattice: FiniteLattice[T],
            mul_table: Mapping[tuple[T, T], T],
            one: T,
    ) -> None:
        super().__init__(lattice, mul_table, one, require_associative=False)
        elems = lattice.elements
        n = len(elems)
        m = self._mul_idx
        for x in range(n):
            xx = m[x][x]
            for y in range(n):
                if m[x][m[x][y]] != m[xx][y]:
                    raise ValueError(
                        f'Multiplication violates left alternativity on ({elems[x]!r}, {elems[y]!r}).'
                    )
                if m[m[y][x]][x] != m[y][xx]:
                    raise ValueError(
                        f'Multiplication violates right alternativity on ({elems[y]!r}, {elems[x]!r}).'
                    )

    @classmethod
    def from_tables(
            cls,
            add_table: Sequence[Sequence[int]],
            mul_table: Sequence[Sequence[int]],
            *,
            one: int = 1,
    ) -> FiniteAlternativeQuantale[int]:
        """Construct a finite alternative quantale directly from index join and product tables."""
        return cls(_lattice_from_join_table(add_table), _mul_dict_from_table(mul_table), one)

    def classify_tier(self) -> dict[str, bool]:
        """Classify exact Artin-Moufang tier across all elements of the quantale."""
        n = len(self._lattice)
        m = self._mul_idx
        l_alt = all(m[x][m[x][y]] == m[m[x][x]][y] for x in range(n) for y in range(n))
        r_alt = all(m[m[y][x]][x] == m[y][m[x][x]] for x in range(n) for y in range(n))
        flex = all(m[m[x][y]][x] == m[x][m[y][x]] for x in range(n) for y in range(n))
        moufang = all(
            m[x][m[y][m[x][z]]] == m[m[m[x][y]][x]][z]
            and m[z][m[x][m[y][x]]] == m[m[m[z][x]][y]][x]
            and m[m[x][y]][m[z][x]] == m[x][m[m[y][z]][x]]
            for x in range(n)
            for y in range(n)
            for z in range(n)
        )
        return {
            'alternative': l_alt and r_alt,
            'flexible': flex,
            'moufang': moufang,
            'associative': self._is_assoc_cache,
        }

    def __reduce__(
            self,
    ) -> tuple[type[FiniteAlternativeQuantale[T]], tuple[FiniteLattice[T], dict[tuple[T, T], T], T]]:
        elems = self.elements
        mul_dict = {(a, b): self.mul(a, b) for a in elems for b in elems}
        return (type(self), (self._lattice, mul_dict, self.one))

    def __repr__(self) -> str:
        return f'{type(self).__name__}(n={len(self)}, one={self.one!r})'

    def _repr_html_(self) -> str:
        tier = self.classify_tier()
        label = 'Moufang' if tier['moufang'] else ('Flexible' if tier['flexible'] else 'Alternative')
        return (
            '<div class="algebrax-card">'
            f'<strong>{type(self).__name__}</strong> ({label}, |Q| = {len(self)})'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return (
            rf'$$\langle Q, \mathbf{{0}}, \oplus, \mathbf{{1}}, \cdot, '
            rf'\backslash, / \rangle \quad (|Q| = {len(self)})$$'
        )


class FiniteFlexibleAlternativeQuantale(FiniteAlternativeQuantale[T], LawFlexible):
    r"""Finite subtraction-free flexible alternative quantale (Tier 2 of the Artin split).

    Algebraic Signature:
        $\langle Q, \mathbf{0}, \oplus, \mathbf{1}, \cdot, \backslash, / \rangle$ with $(xy)x = x(yx)$

    Carrier:
        Finite `FiniteLattice[T]` with a validated alternative and flexible join-preserving product.

    Operations:
        Inherits complete lattice, product, Galois residuals, Kleene star, and `classify_tier()`.

    Properties:
        FlexibleAlternativeQuantale, AlternativeQuantale, CompleteLattice, Idempotent; declares
        `LawAlternative` and `LawFlexible` without `LawMoufang` or `LawAssociative` ($F_5$).

    Applications:
        Tier-2 Artin-split benchmarks separating flexibility from the Moufang identities.
    """

    __slots__ = ()

    def __init__(
            self,
            lattice: FiniteLattice[T],
            mul_table: Mapping[tuple[T, T], T],
            one: T,
    ) -> None:
        super().__init__(lattice, mul_table, one)
        elems = lattice.elements
        n = len(elems)
        m = self._mul_idx
        for x in range(n):
            for y in range(n):
                if m[m[x][y]][x] != m[x][m[y][x]]:
                    raise ValueError(
                        f'Multiplication violates flexibility on ({elems[x]!r}, {elems[y]!r}).'
                    )

    @classmethod
    def from_tables(
            cls,
            add_table: Sequence[Sequence[int]],
            mul_table: Sequence[Sequence[int]],
            *,
            one: int = 1,
    ) -> FiniteFlexibleAlternativeQuantale[int]:
        """Construct a `FiniteFlexibleAlternativeQuantale[int]` from index tables."""
        return cls(_lattice_from_join_table(add_table), _mul_dict_from_table(mul_table), one)


class FiniteMoufangQuantale(FiniteFlexibleAlternativeQuantale[T], LawMoufang):
    r"""Finite subtraction-free Moufang quantale (Tier 3 of the Artin split).

    Algebraic Signature:
        $\langle Q, \mathbf{0}, \oplus, \mathbf{1}, \cdot, \backslash, / \rangle$ with Moufang identities

    Carrier:
        Finite `FiniteLattice[T]` with a validated alternative, flexible, and Moufang product.

    Operations:
        Inherits complete lattice, product, Galois residuals, Kleene star, and `classify_tier()`.

    Properties:
        MoufangQuantale, FlexibleAlternativeQuantale, AlternativeQuantale, CompleteLattice,
        Idempotent; declares `LawAlternative`, `LawFlexible`, and `LawMoufang` without requiring
        `LawAssociative` ($M_7$).

    Applications:
        Tier-3 Artin-split benchmarks (subtraction-free tropical octonion analogue $M_7$).
    """

    __slots__ = ()

    def __init__(
            self,
            lattice: FiniteLattice[T],
            mul_table: Mapping[tuple[T, T], T],
            one: T,
    ) -> None:
        super().__init__(lattice, mul_table, one)
        elems = lattice.elements
        n = len(elems)
        m = self._mul_idx
        for x in range(n):
            for y in range(n):
                for z in range(n):
                    if m[x][m[y][m[x][z]]] != m[m[m[x][y]][x]][z]:
                        raise ValueError(
                            f'Multiplication violates left Moufang identity on '
                            f'({elems[x]!r}, {elems[y]!r}, {elems[z]!r}).'
                        )
                    if m[z][m[x][m[y][x]]] != m[m[m[z][x]][y]][x]:
                        raise ValueError(
                            f'Multiplication violates right Moufang identity on '
                            f'({elems[x]!r}, {elems[y]!r}, {elems[z]!r}).'
                        )
                    if m[m[x][y]][m[z][x]] != m[x][m[m[y][z]][x]]:
                        raise ValueError(
                            f'Multiplication violates middle Moufang identity on '
                            f'({elems[x]!r}, {elems[y]!r}, {elems[z]!r}).'
                        )

    @classmethod
    def from_tables(
            cls,
            add_table: Sequence[Sequence[int]],
            mul_table: Sequence[Sequence[int]],
            *,
            one: int = 1,
    ) -> FiniteMoufangQuantale[int]:
        """Construct a `FiniteMoufangQuantale[int]` from index tables."""
        return cls(_lattice_from_join_table(add_table), _mul_dict_from_table(mul_table), one)


def a5_alternative_non_flexible() -> FiniteAlternativeQuantale[int]:
    r"""Construct $A_5$: minimal 5-element alternative quantale violating flexibility (Tier 1).

    Algebraic Signature:
        $\langle A_5, 0, \oplus, 1, \cdot, \backslash, / \rangle, \quad |A_5| = 5$

    Carrier:
        Chain-ordered integers $\{0 < 2 < 4 < 1 < 3\}$ with $\mathbf{0} = 0$, $\mathbf{1} = 1$, $\top = 3$.

    Operations:
        Left- and right-alternative join-preserving product with $(4 \cdot 3) \cdot 4 = 4 \ne 2 = 4 \cdot (3 \cdot 4)$.

    Properties:
        Satisfies `AlternativeQuantale` (`LawAlternative`), falsifies `LawFlexible`, `LawMoufang`,
        and `LawAssociative`. Proves Artin's theorem splits without additive inverses (size 4 is UNSAT).

    Applications:
        Tier-1 falsification benchmark separating `LawAlternative` from `LawFlexible`.
    """
    add_table = (
        (0, 1, 2, 3, 4),
        (1, 1, 1, 3, 1),
        (2, 1, 2, 3, 4),
        (3, 3, 3, 3, 3),
        (4, 1, 4, 3, 4),
    )
    mul_table = (
        (0, 0, 0, 0, 0),
        (0, 1, 2, 3, 4),
        (0, 2, 2, 3, 2),
        (0, 3, 2, 3, 4),
        (0, 4, 2, 3, 2),
    )
    return FiniteAlternativeQuantale.from_tables(add_table, mul_table, one=1)


def f5_flexible_non_moufang() -> FiniteFlexibleAlternativeQuantale[int]:
    r"""Construct $F_5$: minimal 5-element flexible alternative quantale violating Moufang (Tier 2).

    Algebraic Signature:
        $\langle F_5, 0, \oplus, 1, \cdot, \backslash, / \rangle, \quad |F_5| = 5$

    Carrier:
        Chain-ordered integers $\{0 < 2 < 4 < 1 < 3\}$ with $\mathbf{0} = 0$, $\mathbf{1} = 1$, $\top = 3$.

    Operations:
        Alternative and flexible join-preserving product violating Moufang on $(4, 3, 2)$:
        $4 \cdot (3 \cdot (4 \cdot 2)) = 0 \ne 2 = ((4 \cdot 3) \cdot 4) \cdot 2$.

    Properties:
        Satisfies `FlexibleAlternativeQuantale` (`LawAlternative`, `LawFlexible`), falsifies
        `LawMoufang` and `LawAssociative` (size 4 is UNSAT).

    Applications:
        Tier-2 falsification benchmark separating `LawFlexible` from `LawMoufang`.
    """
    add_table = (
        (0, 1, 2, 3, 4),
        (1, 1, 1, 3, 1),
        (2, 1, 2, 3, 4),
        (3, 3, 3, 3, 3),
        (4, 1, 4, 3, 4),
    )
    mul_table = (
        (0, 0, 0, 0, 0),
        (0, 1, 2, 3, 4),
        (0, 2, 0, 2, 0),
        (0, 3, 2, 3, 3),
        (0, 4, 0, 3, 4),
    )
    return FiniteFlexibleAlternativeQuantale.from_tables(add_table, mul_table, one=1)


def m7_moufang_quantale() -> FiniteMoufangQuantale[int]:
    r"""Construct $M_7$: minimal chain-ordered 7-element non-associative Moufang quantale (Tier 3).

    Algebraic Signature:
        $\langle M_7, 0, \oplus, 6, \cdot, \backslash, / \rangle, \quad |M_7| = 7$

    Carrier:
        Integral 7-element chain $\{0 < 1 < 2 < 3 < 4 < 5 < 6\}$ with $\mathbf{0} = 0$ and $\mathbf{1} = \top = 6$.

    Operations:
        Join-preserving Moufang product with $(5 \cdot 4) \cdot 2 = 0 \ne 1 = 5 \cdot (4 \cdot 2)$.

    Properties:
        Satisfies `MoufangQuantale` (`LawAlternative`, `LawFlexible`, `LawMoufang`), falsifies
        `LawAssociative`. Minimal chain-ordered non-associative Moufang quantale (sizes $\le 6$ UNSAT).

    Applications:
        Tier-3 falsification benchmark (subtraction-free tropical octonion analogue) separating
        `LawMoufang` from `LawAssociative`.
    """
    chain_add = tuple(tuple(max(i, j) for j in range(7)) for i in range(7))
    mul_table = (
        (0, 0, 0, 0, 0, 0, 0),
        (0, 0, 0, 0, 0, 0, 1),
        (0, 0, 0, 0, 0, 0, 2),
        (0, 0, 0, 3, 3, 3, 3),
        (0, 0, 1, 3, 3, 3, 4),
        (0, 1, 1, 3, 3, 5, 5),
        (0, 1, 2, 3, 4, 5, 6),
    )
    return FiniteMoufangQuantale.from_tables(chain_add, mul_table, one=6)


# =============================================================================
# 6. Unital-Drift Idempotent Differential-Kleene Algebras (D_3, DK_4)
# =============================================================================


class FiniteDifferentialKleene(
    KleeneAlgebra[T],
    HasDerivation[T],
    LawAssociative,
    Generic[T],
):
    r"""Finite associative idempotent Kleene algebra equipped with a positive Leibniz derivation $\partial$.

    Algebraic Signature:
        $\langle K, \mathbf{0}, \oplus, \mathbf{1}, \cdot, ^*, \partial \rangle$

    Carrier:
        Finite `FiniteLattice[T]` with an associative join-preserving multiplication and a
        validated additive positive Leibniz derivation $\partial(ab) = \partial(a)b \oplus a\partial(b)$.

    Operations:
        - `zero` / `one` / `add` / `mul` / `star` / `plus`: Associative Kleene algebra operations.
        - `diff(a, var_index=0)`: Positive Leibniz derivation $\partial(a)$ (`HasDerivation[T]`).
        - `diff_star(a)`: Derivation Kleene closure $\partial^*(a) = \bigoplus_{n \ge 0} \partial^n(a)$.
        - `has_unital_drift()`: Returns `True` iff $\partial(\mathbf{1}) \ne \mathbf{0}$.
        - `satisfies_naive_star_commutation()`: Tests $\partial^*(a^*) = (\partial^*(a))^*$.
        - `satisfies_unital_drift_star_law()`: Tests $\partial^*(a^*) = \partial^*(\mathbf{1}) \cdot (\partial^*(a))^*$.

    Properties:
        KleeneAlgebra, StarSemiring, Semiring, Associative, Idempotent, Differential. Without
        additive inverses, $\partial(\mathbf{1}) = \partial(\mathbf{1}) \oplus \partial(\mathbf{1})$
        no longer forces $\partial(\mathbf{1}) = \mathbf{0}$, yielding the exact unital-drift law
        $\partial^*(a^*) = \partial^*(\mathbf{1}) \cdot (\partial^*(a))^*$.

    Applications:
        Monotone rewrite-closure semantics, non-inner positive derivations ($D_3$), and
        unital-drift differential-Kleene conservation verification ($DK_4$).
    """

    __slots__ = (
        '_diff_idx',
        '_diff_star_idx',
        '_hash_cache',
        '_lattice',
        '_mul_idx',
        '_one_idx',
        '_star_idx',
    )

    @staticmethod
    def _parse_mul_table(
        lattice: FiniteLattice[T],
        mul_table: Mapping[tuple[T, T], T],
    ) -> tuple[tuple[int, ...], ...]:
        elems = lattice.elements
        n = len(elems)
        idx_of = lattice._poset._index
        if len(mul_table) != n * n:
            raise ValueError(f'mul_table must define all {n * n} pairs, got {len(mul_table)}.')
        mul_rows: list[tuple[int, ...]] = []
        for a in elems:
            row: list[int] = []
            for b in elems:
                pair = (a, b)
                if pair not in mul_table:
                    raise ValueError(f'mul_table is missing pair {pair!r}.')
                prod = mul_table[pair]
                if prod not in idx_of:
                    raise ValueError(f'mul_table value {prod!r} for pair {pair!r} is not in lattice.')
                row.append(idx_of[prod])
            mul_rows.append(tuple(row))
        return tuple(mul_rows)

    @staticmethod
    def _parse_diff_map(lattice: FiniteLattice[T], diff_map: Mapping[T, T]) -> tuple[int, ...]:
        elems = lattice.elements
        idx_of = lattice._poset._index
        if set(diff_map.keys()) != set(elems):
            raise ValueError('diff_map keys must exactly match lattice elements.')
        diff_list: list[int] = []
        for a in elems:
            img = diff_map[a]
            if img not in idx_of:
                raise ValueError(f'diff_map image {img!r} for {a!r} is not in lattice.')
            diff_list.append(idx_of[img])
        return tuple(diff_list)

    @staticmethod
    def _validate_derivation(
        lattice: FiniteLattice[T],
        mul_idx: tuple[tuple[int, ...], ...],
        diff_idx: tuple[int, ...],
    ) -> None:
        elems = lattice.elements
        n = len(elems)
        jm = lattice._join_idx
        bot_idx = lattice._bot_idx
        if diff_idx[bot_idx] != bot_idx:
            raise ValueError(f'Derivation must preserve zero: diff({elems[bot_idx]!r}) != {elems[bot_idx]!r}.')
        for i in range(n):
            for j in range(n):
                if diff_idx[jm[i][j]] != jm[diff_idx[i]][diff_idx[j]]:
                    raise ValueError(
                        f'Derivation violates additivity on ({elems[i]!r}, {elems[j]!r}).'
                    )
                lhs = diff_idx[mul_idx[i][j]]
                rhs = jm[mul_idx[diff_idx[i]][j]][mul_idx[i][diff_idx[j]]]
                if lhs != rhs:
                    raise ValueError(
                        f'Derivation violates Leibniz rule on ({elems[i]!r}, {elems[j]!r}).'
                    )

    @staticmethod
    def _compute_diff_star(lattice: FiniteLattice[T], diff_idx: tuple[int, ...]) -> tuple[int, ...]:
        jm = lattice._join_idx
        diff_star_list: list[int] = []
        for ia in range(len(lattice.elements)):
            cur = ia
            while True:
                nxt = jm[cur][diff_idx[cur]]
                if nxt == cur:
                    diff_star_list.append(cur)
                    break
                cur = nxt
        return tuple(diff_star_list)

    def __init__(
            self,
            lattice: FiniteLattice[T],
            mul_table: Mapping[tuple[T, T], T],
            one: T,
            diff_map: Mapping[T, T],
    ) -> None:
        if not isinstance(lattice, FiniteLattice):
            raise TypeError(f'Expected FiniteLattice, got {type(lattice).__name__}.')
        if not isinstance(mul_table, Mapping):
            raise TypeError(f'mul_table must be a Mapping, got {type(mul_table).__name__}.')
        if not isinstance(diff_map, Mapping):
            raise TypeError(f'diff_map must be a Mapping, got {type(diff_map).__name__}.')

        idx_of = lattice._poset._index
        if one not in idx_of:
            raise ValueError(f'Unit element one={one!r} is not in lattice.')
        one_idx = idx_of[one]

        mul_idx = self._parse_mul_table(lattice, mul_table)
        _FiniteQuantaleBase._validate_quantale_mul(lattice, mul_idx, one_idx, require_associative=True)
        diff_idx = self._parse_diff_map(lattice, diff_map)
        self._validate_derivation(lattice, mul_idx, diff_idx)

        self._lattice = lattice
        self._mul_idx = mul_idx
        self._one_idx = one_idx
        self._diff_idx = diff_idx
        self._star_idx = _FiniteQuantaleBase._compute_star(lattice, mul_idx, one_idx)
        self._diff_star_idx = self._compute_diff_star(lattice, diff_idx)
        self._hash_cache: int | None = None

    @classmethod
    def from_tables(
            cls,
            add_table: Sequence[Sequence[int]],
            mul_table: Sequence[Sequence[int]],
            diff_table: Sequence[int],
            *,
            one: int = 1,
    ) -> FiniteDifferentialKleene[int]:
        """Construct a `FiniteDifferentialKleene[int]` directly from index tables."""
        n = len(add_table)
        if len(diff_table) != n:
            raise ValueError(f'diff_table length {len(diff_table)} does not match size {n}.')
        return cls(
            _lattice_from_join_table(add_table),
            _mul_dict_from_table(mul_table),
            one,
            {i: diff_table[i] for i in range(n)},
        )

    @property
    def elements(self) -> tuple[T, ...]:
        """Ordered tuple of all elements in the carrier."""
        return self._lattice.elements

    @property
    def zero(self) -> T:
        return self._lattice.bot

    @property
    def one(self) -> T:
        return self._lattice._poset._elements[self._one_idx]

    def __len__(self) -> int:
        return len(self._lattice)

    def __contains__(self, item: object) -> bool:
        return item in self._lattice

    def __iter__(self) -> Iterator[T]:
        return iter(self._lattice)

    def leq(self, a: T, b: T) -> bool:
        r"""Return `True` iff $a \le b$."""
        return self._lattice.leq(a, b)

    def add(self, a: T, b: T) -> T:
        return self._lattice.join(a, b)

    def mul(self, a: T, b: T) -> T:
        ia = self._lattice._poset._require_index(a)
        ib = self._lattice._poset._require_index(b)
        return self._lattice._poset._elements[self._mul_idx[ia][ib]]

    def star(self, a: T) -> T:
        ia = self._lattice._poset._require_index(a)
        return self._lattice._poset._elements[self._star_idx[ia]]

    def plus(self, a: T) -> T:
        return self.mul(a, self.star(a))

    def diff(self, a: T, var_index: int = 0) -> T:
        r"""Evaluate the positive Leibniz derivation $\partial(a)$."""
        if var_index != 0:
            raise IndexError(f'FiniteDifferentialKleene has 1 derivation (var_index=0), got {var_index}.')
        ia = self._lattice._poset._require_index(a)
        return self._lattice._poset._elements[self._diff_idx[ia]]

    def diff_star(self, a: T) -> T:
        r"""Evaluate the derivation Kleene closure $\partial^*(a) = \bigoplus_{n \ge 0} \partial^n(a)$."""
        ia = self._lattice._poset._require_index(a)
        return self._lattice._poset._elements[self._diff_star_idx[ia]]

    def has_unital_drift(self) -> bool:
        r"""Return `True` iff $\partial(\mathbf{1}) \ne \mathbf{0}$."""
        return self._diff_idx[self._one_idx] != self._lattice._bot_idx

    def satisfies_naive_star_commutation(self) -> bool:
        r"""Return `True` iff $\partial^*(a^*) = (\partial^*(a))^*$ holds for all $a$."""
        n = len(self._lattice)
        return all(
            self._diff_star_idx[self._star_idx[i]] == self._star_idx[self._diff_star_idx[i]] for i in range(n)
        )

    def satisfies_unital_drift_star_law(self) -> bool:
        r"""Return `True` iff $\partial^*(a^*) = \partial^*(\mathbf{1}) \cdot (\partial^*(a))^*$ holds for all $a$."""
        n = len(self._lattice)
        dstar_one = self._diff_star_idx[self._one_idx]
        return all(
            self._diff_star_idx[self._star_idx[i]] == self._mul_idx[dstar_one][self._star_idx[self._diff_star_idx[i]]]
            for i in range(n)
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FiniteDifferentialKleene):
            return NotImplemented
        if self._lattice != other._lattice or self.one != other.one:
            return False
        elems = self.elements
        return all(self.diff(a) == other.diff(a) for a in elems) and all(
            self.mul(a, b) == other.mul(a, b) for a in elems for b in elems
        )

    def __hash__(self) -> int:
        if self._hash_cache is None:
            elems = self.elements
            mul_set = frozenset(((a, b), self.mul(a, b)) for a in elems for b in elems)
            diff_set = frozenset((a, self.diff(a)) for a in elems)
            self._hash_cache = hash((FiniteDifferentialKleene, self._lattice, self.one, mul_set, diff_set))
        return self._hash_cache

    def __reduce__(
            self,
    ) -> tuple[
        type[FiniteDifferentialKleene[T]],
        tuple[FiniteLattice[T], dict[tuple[T, T], T], T, dict[T, T]],
    ]:
        elems = self.elements
        mul_dict = {(a, b): self.mul(a, b) for a in elems for b in elems}
        diff_dict = {a: self.diff(a) for a in elems}
        return FiniteDifferentialKleene, (self._lattice, mul_dict, self.one, diff_dict)

    def __repr__(self) -> str:
        return (
            f'FiniteDifferentialKleene(n={len(self)}, one={self.one!r}, '
            f'unital_drift={self.has_unital_drift()})'
        )

    def _repr_html_(self) -> str:
        drift = 'Unital Drift' if self.has_unital_drift() else 'Zero-Drift'
        return (
            '<div class="algebrax-card">'
            f'<strong>FiniteDifferentialKleene</strong> ({drift}, |K| = {len(self)})'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return (
            rf'$$\langle K, \mathbf{{0}}, \oplus, \mathbf{{1}}, \cdot, ^*, '
            rf'\partial \rangle \quad (|K| = {len(self)})$$'
        )


def d3_non_inner_drift() -> FiniteDifferentialKleene[int]:
    r"""Construct $D_3$: 3-element idempotent dual-number Kleene algebra with non-inner unital drift.

    Algebraic Signature:
        $\langle D_3, 0, \oplus, 1, \cdot, ^*, \partial \rangle, \quad |D_3| = 3, \quad \partial(1) = 2 > 0$

    Carrier:
        Chain-ordered integers $\{0 < 2 < 1\}$ with nilpotent infinitesimal $2^2 = 0$ and $\mathbf{1} = 1$.

    Operations:
        Commutative associative idempotent dual-number multiplication with positive Leibniz
        derivation $\partial(0) = 0, \partial(1) = \partial(2) = 2$.

    Properties:
        Exhibits non-zero unital drift $\partial(\mathbf{1}) = 2 > 0$ (impossible in rings) while
        satisfying $\partial^*(a \cdot b) = \partial^*(a) \cdot \partial^*(b)$ and the unital-drift star law.

    Applications:
        Minimal witness of non-inner positive Leibniz derivations on idempotent semirings.
    """
    add_table = (
        (0, 1, 2),
        (1, 1, 1),
        (2, 1, 2),
    )
    mul_table = (
        (0, 0, 0),
        (0, 1, 2),
        (0, 2, 0),
    )
    diff_table = (0, 2, 2)
    return FiniteDifferentialKleene.from_tables(add_table, mul_table, diff_table, one=1)


def dk4_unital_drift_kleene() -> FiniteDifferentialKleene[int]:
    r"""Construct $DK_4$: minimal 4-element differential-Kleene algebra separating naive vs. unital-drift star laws.

    Algebraic Signature:
        $\langle DK_4, 0, \oplus, 1, \cdot, ^*, \partial \rangle, \quad |DK_4| = 4, \quad \partial(1) = 3 > 1$

    Carrier:
        Chain-ordered integers $\{0 < 2 < 1 < 3\}$ with $\mathbf{0} = 0$, $\mathbf{1} = 1$, $\top = 3$.

    Operations:
        Associative commutative Kleene algebra with positive Leibniz derivation
        $\partial(0) = 0$ and $\partial(1) = \partial(2) = \partial(3) = 3$.

    Properties:
        Falsifies naive commutation $\partial^*(0^*) = 3 \ne 1 = (\partial^*(0))^*$, while obeying
        the exact unital-drift conservation law $\partial^*(a^*) = \partial^*(\mathbf{1}) \cdot (\partial^*(a))^*$
        for every element $a \in DK_4$.

    Applications:
        Differential-Kleene star-law benchmark and monotone rewrite-closure verification.
    """
    add_table = (
        (0, 1, 2, 3),
        (1, 1, 1, 3),
        (2, 1, 2, 3),
        (3, 3, 3, 3),
    )
    mul_table = (
        (0, 0, 0, 0),
        (0, 1, 2, 3),
        (0, 2, 2, 3),
        (0, 3, 3, 3),
    )
    diff_table = (0, 3, 3, 3)
    return FiniteDifferentialKleene.from_tables(add_table, mul_table, diff_table, one=1)


__all__ = [
    'ConcatUnshuffleBialgebra',
    'FiniteAlternativeQuantale',
    'FiniteDifferentialKleene',
    'FiniteFlexibleAlternativeQuantale',
    'FiniteJordanQuantale',
    'FiniteMoufangQuantale',
    'FiniteUnitalNonAssocQuantale',
    'FiniteUnitalQuantale',
    'NonCommMatrixBialgebra',
    'ScottDomain',
    'ShuffleDeconcatBialgebra',
    'TropicalMatrixJordanQuantale',
    'a5_alternative_non_flexible',
    'd3_non_inner_drift',
    'dk4_unital_drift_kleene',
    'e5_exceptional_jordan_quantale',
    'f5_flexible_non_moufang',
    'j4_jordan_quantale',
    'm7_moufang_quantale',
]
