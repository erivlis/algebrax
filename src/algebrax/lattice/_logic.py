r"""
Non-classical, substructural, and quantum logic algebraic structures.

Provides zero-dependency exact implementations of:
- `FiniteHeytingAlgebra` & `alexandroff_locale`: Intuitionistic Heyting algebras and finite locales
  $\mathcal{O}(P)$ with $O(1)$ precomputed relative pseudo-complements and Glivenko Boolean skeletons.
- `LukasiewiczMVAlgebra`: Chang MV-algebras over continuous $[0, 1]$ (`float`), exact rationals
  (`Fraction`), or finite chains $\text{Ł}_n$, bridging `algebrax.semiring.logic.LukasiewiczSemiring`.
- `FiniteOrtholattice` & `FiniteOrthomodularLattice`: Birkhoff-von Neumann ortholattices with
  constructive Benzene $O_6$ failure witnesses, Foulis-Holland quantum compatibility, Sasaki
  projections/hooks, and spin-1/2 $MO_k$ quantum logic lattices.
- `FiniteResiduatedLattice`: Associative finite lattice-ordered monoids with exact auto-derived
  left and right Galois residuals, including the minimal non-distributive integral commutative
  witness $RL_6 = N_5 \oplus 1$.
"""

from __future__ import annotations

import html
import math
from collections.abc import Hashable, Iterable, Iterator, Mapping, Sequence
from fractions import Fraction
from typing import Any, Generic, TypeVar

from algebrax.algebra._lattice import (
    HeytingAlgebra,
    MVAlgebra,
    Ortholattice,
    ResiduatedLattice,
)
from algebrax.algebra._mixins import LawComplete, LawOrthomodular
from algebrax.lattice._families import chain_lattice
from algebrax.lattice._finite import FiniteLattice
from algebrax.lattice._galois import ClosureOperator, GaloisConnection, tarski_fixpoints
from algebrax.lattice._poset import FinitePoset
from algebrax.semiring.logic import LukasiewiczSemiring

T = TypeVar('T', bound=Hashable)
V = TypeVar('V')

__all__ = [
    'FiniteHeytingAlgebra',
    'FiniteOrtholattice',
    'FiniteOrthomodularLattice',
    'FiniteResiduatedLattice',
    'LukasiewiczMVAlgebra',
    'alexandroff_locale',
    'benzene_o6',
    'chinese_lantern_mo',
    'heyting_chain',
    'rl6_n5_plus_1',
]


def _reconstruct_lukasiewicz_mv(exact: bool, steps: int | None) -> LukasiewiczMVAlgebra[Any]:
    """Top-level pickle helper for LukasiewiczMVAlgebra."""
    return LukasiewiczMVAlgebra(exact=exact, steps=steps)


# =============================================================================
# 1. Intuitionistic Logic & Pointless Topology: Heyting Algebras & Locales
# =============================================================================


class FiniteHeytingAlgebra(HeytingAlgebra[T], LawComplete, Generic[T]):
    r"""Finite Heyting algebra / Locale derived canonically from a finite distributive lattice.

    Algebraic Signature:
        $\langle H, \vee, \wedge, \bot, \top, \to \rangle, \quad a \wedge x \le b \iff x \le a \to b$

    Carrier:
        Finite distributive `FiniteLattice[T]` with precomputed $O(1)$ implication and
        pseudo-complement lookup tables.

    Operations:
        - `join(a, b)` / `meet(a, b)`: Disjunction $\vee$ and conjunction $\wedge$.
        - `join_all(elements)` / `meet_all(elements)`: Arbitrary finite suprema and infima.
        - `bot` / `top`: Global least ($\bot$) and greatest ($\top$) bounds.
        - `implies(a, b)`: Relative pseudo-complement $a \to b = \bigvee \{ x \mid a \wedge x \le b \}$.
        - `pseudo_complement(a)`: Intuitionistic negation $\neg a = a \to \bot$.
        - `double_negation(a)`: Lawvere-Tierney double-negation closure $\neg\neg a$.
        - `is_boolean()`: Decides whether excluded middle ($a \vee \neg a = \top$) holds identically.
        - `boolean_skeleton()`: Regular elements $\{ a \mid \neg\neg a = a \}$ via Knaster-Tarski fixpoints.
        - `double_negation_closure()`: Moore `ClosureOperator[T]` for $a \mapsto \neg\neg a$.
        - `residuation_connection(a)`: Monotone `GaloisConnection[T, T]` for $(a \wedge -) \dashv (a \to -)$.

    Properties:
        HeytingAlgebra, CompleteLattice, DistributiveLattice, ModularLattice, BoundedLattice.
        Satisfies Galois residuation $\wedge \dashv \to$ and Glivenko's double-negation nucleus.

    Applications:
        Intuitionistic propositional logic, Alexandroff open-set locales, pointless topology,
        constructive type theory, and topos subobject classifiers.
    """

    __slots__ = (
        '_hash_cache',
        '_imp_idx',
        '_is_boolean_cache',
        '_lattice',
        '_neg_idx',
    )

    def __init__(self, lattice: FiniteLattice[T]) -> None:
        """Construct a FiniteHeytingAlgebra from a finite distributive lattice.

        Args:
            lattice: A finite distributive `FiniteLattice[T]`.

        Raises:
            TypeError: If `lattice` is not a `FiniteLattice`.
            ValueError: If `lattice` is not distributive (cannot admit Heyting implication).
        """
        if not isinstance(lattice, FiniteLattice):
            raise TypeError(f'Expected FiniteLattice, got {type(lattice).__name__}.')

        n5 = lattice.find_n5_witness()
        if n5 is not None:
            raise ValueError(
                f'FiniteHeytingAlgebra requires a distributive lattice; found non-modular N5 witness {n5!r}.'
            )
        m3 = lattice.find_m3_witness()
        if m3 is not None:
            raise ValueError(
                f'FiniteHeytingAlgebra requires a distributive lattice; found non-distributive M3 witness {m3!r}.'
            )

        n = len(lattice)
        down = lattice._poset._down_masks
        down_to_idx = {m: idx for idx, m in enumerate(down)}
        jm = lattice._join_idx
        mm = lattice._meet_idx
        bot_idx = lattice._bot_idx
        top_idx = lattice._top_idx

        imp_rows: list[tuple[int, ...]] = []
        for ia in range(n):
            row: list[int] = []
            mm_a = mm[ia]
            for ib in range(n):
                down_b = down[ib]
                mask = 0
                for ix in range(n):
                    if (down_b >> mm_a[ix]) & 1:
                        mask |= 1 << ix
                row.append(down_to_idx[mask])
            imp_rows.append(tuple(row))

        imp_idx = tuple(imp_rows)
        neg_idx = tuple(imp_idx[ia][bot_idx] for ia in range(n))

        self._lattice = lattice
        self._imp_idx = imp_idx
        self._neg_idx = neg_idx
        self._is_boolean_cache = all(jm[ia][neg_idx[ia]] == top_idx for ia in range(n))
        self._hash_cache: int | None = None

    @property
    def lattice(self) -> FiniteLattice[T]:
        """Underlying finite distributive lattice."""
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
        r"""Falsum / global bottom element $\bot$."""
        return self._lattice.bot

    @property
    def top(self) -> T:
        r"""Verum / global top element $\top$."""
        return self._lattice.top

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
        r"""Return intuitionistic disjunction $a \vee b$."""
        return self._lattice.join(a, b)

    def meet(self, a: T, b: T) -> T:
        r"""Return intuitionistic conjunction $a \wedge b$."""
        return self._lattice.meet(a, b)

    def join_all(self, elements: Iterable[T]) -> T:
        r"""Return arbitrary supremum $\bigvee S$ (equals $\bot$ when $S$ is empty)."""
        return self._lattice.join_all(elements)

    def meet_all(self, elements: Iterable[T]) -> T:
        r"""Return arbitrary infimum $\bigwedge S$ (equals $\top$ when $S$ is empty)."""
        return self._lattice.meet_all(elements)

    def implies(self, a: T, b: T) -> T:
        r"""Return relative pseudo-complement $a \to b = \bigvee \{ x \mid a \wedge x \le b \}$."""
        ia = self._lattice._poset._require_index(a)
        ib = self._lattice._poset._require_index(b)
        return self._lattice._poset._elements[self._imp_idx[ia][ib]]

    def pseudo_complement(self, a: T) -> T:
        r"""Return intuitionistic negation $\neg a = a \to \bot$."""
        ia = self._lattice._poset._require_index(a)
        return self._lattice._poset._elements[self._neg_idx[ia]]

    def double_negation(self, a: T) -> T:
        r"""Return double-negation closure $\neg\neg a = (a \to \bot) \to \bot$."""
        ia = self._lattice._poset._require_index(a)
        return self._lattice._poset._elements[self._neg_idx[self._neg_idx[ia]]]

    def is_boolean(self) -> bool:
        r"""Return `True` iff excluded middle ($a \vee \neg a = \top$) holds for every element."""
        return self._is_boolean_cache

    def boolean_skeleton(self) -> FiniteLattice[T]:
        r"""Return the Boolean skeleton $\{ a \in H \mid \neg\neg a = a \}$ via Tarski fixpoints.

        By Glivenko's theorem, the fixed points of the monotone closure operator $\neg\neg$
        form a complete Boolean sub-order with meet inherited from $H$, join
        $a \vee_{\neg\neg} b = \neg\neg(a \vee b)$, and complement $\neg a$.
        """
        return tarski_fixpoints(self._lattice, self.double_negation)

    def double_negation_closure(self) -> ClosureOperator[T]:
        r"""Return the Glivenko double-negation map $a \mapsto \neg\neg a$ as a `ClosureOperator[T]`."""
        dn_idx = tuple(self._neg_idx[self._neg_idx[ia]] for ia in range(len(self._neg_idx)))
        return ClosureOperator._from_idx(self._lattice.poset, dn_idx)

    def residuation_connection(self, a: T) -> GaloisConnection[T, T]:
        r"""Return the Heyting Galois adjunction $(a \wedge -) \dashv (a \to -) : H \rightleftarrows H$."""
        ia = self._lattice._poset._require_index(a)
        poset = self._lattice.poset
        conn: GaloisConnection[T, T] = GaloisConnection.__new__(GaloisConnection)
        conn._init_internal(poset, poset, self._lattice._meet_idx[ia], self._imp_idx[ia])
        return conn

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FiniteHeytingAlgebra):
            return NotImplemented
        return self._lattice == other._lattice

    def __hash__(self) -> int:
        if self._hash_cache is None:
            self._hash_cache = hash((FiniteHeytingAlgebra, self._lattice))
        return self._hash_cache

    def __reduce__(self) -> tuple[type[FiniteHeytingAlgebra[T]], tuple[FiniteLattice[T]]]:
        return (FiniteHeytingAlgebra, (self._lattice,))

    def __repr__(self) -> str:
        return f'FiniteHeytingAlgebra(n={len(self)}, bot={self.bot!r}, top={self.top!r}, boolean={self.is_boolean()})'

    def _repr_html_(self) -> str:
        bot_s = html.escape(repr(self.bot))
        top_s = html.escape(repr(self.top))
        kind = 'Boolean' if self.is_boolean() else 'Non-Boolean Intuitionistic'
        return (
            '<div class="algebrax-card">'
            f'<strong>FiniteHeytingAlgebra</strong> ({kind}, |H| = {len(self)})'
            f'<br/>&bot; = <code>{bot_s}</code>, &top; = <code>{top_s}</code>'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return rf'$$\langle H, \vee, \wedge, \bot, \top, \to \rangle \quad (|H| = {len(self)})$$'


def alexandroff_locale(poset: FinitePoset[T]) -> FiniteHeytingAlgebra[frozenset[T]]:
    r"""Construct the Alexandroff open-set locale $\mathcal{O}(P)$ of order ideals of a finite poset.

    Algebraic Signature:
        $\langle \mathcal{O}(P), \cup, \cap, \emptyset, P, \to \rangle$

    Carrier:
        All down-sets (order ideals) of `poset` ordered by set inclusion $\subseteq$, forming
        the finite Alexandroff open-set topology on $P^{\mathrm{op}}$.

    Operations:
        - `join` / `meet`: Set union $\cup$ and set intersection $\cap$.
        - `implies(U, V)`: Interior of $(P \setminus U) \cup V$ in the Alexandroff topology.
        - `pseudo_complement(U)`: Interior of $P \setminus U$.

    Properties:
        Finite complete distributive Heyting algebra (finite spatial locale); satisfies
        Birkhoff representation duality $L \cong \mathcal{O}(J(L))$.

    Applications:
        Pointless topology, Kripke intuitionistic semantics, specialization preorders,
        and Scott domains.
    """
    if not isinstance(poset, FinitePoset):
        raise TypeError(f'Expected FinitePoset, got {type(poset).__name__}.')
    return FiniteHeytingAlgebra(poset.order_ideal_lattice())


def heyting_chain(n: int) -> FiniteHeytingAlgebra[int]:
    r"""Construct the $n$-element linear Heyting chain $H_n = (\{0, \dots, n-1\}, \le)$.

    Algebraic Signature:
        $\langle H_n, \max, \min, 0, n-1, \to \rangle$

    Carrier:
        Integers $\{0, 1, \dots, n - 1\}$ with $a \to b = n - 1$ if $a \le b$ else $b$.

    Operations:
        - `join(a, b)` = $\max(a, b)$, `meet(a, b)` = $\min(a, b)$.
        - `implies(a, b)` = $n - 1$ if $a \le b$ else $b$.
        - `pseudo_complement(a)` = $n - 1$ if $a = 0$ else $0$.

    Properties:
        Boolean iff $n \le 2$; $H_3$ is the unique minimal non-Boolean Heyting algebra
        (Goedel-Dummett 3-valued intuitionistic logic).

    Applications:
        Goedel-Dummett logics, minimal intuitionistic separation benchmarks, and Glivenko
        skeleton demonstrations.
    """
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f'heyting_chain requires an integer n >= 1, got {n!r}.')
    return FiniteHeytingAlgebra(chain_lattice(n))


# =============================================================================
# 2. Many-Valued Logic: Chang / Lukasiewicz MV-Algebras
# =============================================================================


class LukasiewiczMVAlgebra(MVAlgebra[V], Generic[V]):
    r"""Chang MV-algebra for Lukasiewicz logic over $[0, 1]$, exact rationals, or finite chains $\text{Ł}_n$.

    Algebraic Signature:
        $\langle V, \max, \min, 0, 1, \odot, 1, \to, \neg \rangle$

    Carrier:
        - Continuous float mode (`exact=False, steps=None`): $[0.0, 1.0] \subset \mathbb{R}$.
        - Exact rational mode (`exact=True, steps=None`): $[0, 1] \cap \mathbb{Q}$ (`Fraction`).
        - Discrete finite-chain mode (`steps=n`): $\text{Ł}_n = \{ k / n \mid 0 \le k \le n \}$ (`Fraction`).

    Operations:
        - `join(a, b)` = $\max(a, b)$, `meet(a, b)` = $\min(a, b)$.
        - `mul(a, b)` = $\max(0, a + b - 1)$ (strong conjunction / Lukasiewicz t-norm $\odot$).
        - `oplus(a, b)` = $\min(1, a + b)$ (strong disjunction / Lukasiewicz t-conorm $\oplus$).
        - `implies(a, b)` = $\min(1, 1 - a + b)$ (residuated implication $\to$).
        - `complement(a)` = $1 - a$ (involutive negation $\neg$).
        - `from_semiring(semiring)` / `to_semiring()`: Explicit bridge to `LukasiewiczSemiring`.

    Properties:
        MVAlgebra, DistributiveLattice, ModularLattice, BoundedLattice, Commutative Monoid.
        Satisfies Chang's axioms, Wajsberg's $(a \to b) \to b = (b \to a) \to a = a \vee b$,
        and exact residuation $a \odot x \le b \iff x \le a \to b$.

    Applications:
        Lukasiewicz many-valued logic, exact rational fuzzy reasoning, discrete $\text{Ł}_n$ chains,
        and Mundici categorical equivalence with Abelian $\ell$-groups.
    """

    __slots__ = ('_bot', '_elements', '_exact', '_steps', '_top')

    def __init__(self, *, exact: bool = False, steps: int | None = None) -> None:
        r"""Initialize a Lukasiewicz MV-algebra.

        Args:
            exact: If `True`, operate on exact `fractions.Fraction` values in $[0, 1]$.
            steps: Optional positive integer $n \ge 1$ restricting the carrier to the exact
                discrete finite chain $\text{Ł}_n = \{ k / n \mid 0 \le k \le n \}$ (always uses
                exact `Fraction` values to eliminate floating-point grid drift).

        Raises:
            TypeError: If `steps` is not an `int` (or is a `bool`).
            ValueError: If `steps` is less than 1.
        """
        if steps is not None:
            if isinstance(steps, bool) or not isinstance(steps, int):
                raise TypeError(f'steps must be a positive integer or None, got {type(steps).__name__}.')
            if steps < 1:
                raise ValueError(f'steps must be >= 1, got {steps}.')
            self._exact = True
            self._steps: int | None = steps
            self._bot: Any = Fraction(0)
            self._top: Any = Fraction(1)
            self._elements: tuple[Any, ...] | None = tuple(Fraction(k, steps) for k in range(steps + 1))
        elif exact:
            self._exact = True
            self._steps = None
            self._bot = Fraction(0)
            self._top = Fraction(1)
            self._elements = None
        else:
            self._exact = False
            self._steps = None
            self._bot = 0.0
            self._top = 1.0
            self._elements = None

    @classmethod
    def from_semiring(
        cls,
        semiring: LukasiewiczSemiring | None = None,
        *,
        exact: bool = False,
        steps: int | None = None,
    ) -> LukasiewiczMVAlgebra[Any]:
        r"""Construct a `LukasiewiczMVAlgebra` bridged from `LukasiewiczSemiring`.

        Args:
            semiring: Optional `LukasiewiczSemiring` instance (validated if provided).
            exact: Use exact `Fraction` arithmetic over $[0, 1]$.
            steps: Optional discrete chain resolution $n \ge 1$ for $\text{Ł}_n$.

        Raises:
            TypeError: If `semiring` is provided and is not a `LukasiewiczSemiring`.
        """
        if semiring is not None and not isinstance(semiring, LukasiewiczSemiring):
            raise TypeError(f'Expected LukasiewiczSemiring or None, got {type(semiring).__name__}.')
        return cls(exact=exact, steps=steps)

    def to_semiring(self) -> LukasiewiczSemiring:
        """Return the companion `LukasiewiczSemiring` over $[0, 1]$."""
        return LukasiewiczSemiring()

    @property
    def exact(self) -> bool:
        """`True` iff arithmetic uses exact `Fraction` values."""
        return self._exact

    @property
    def steps(self) -> int | None:
        r"""Discrete chain denominator $n$ for $\text{Ł}_n$, or `None` for continuous $[0, 1]$."""
        return self._steps

    @property
    def elements(self) -> tuple[V, ...]:
        r"""Finite carrier tuple for discrete $\text{Ł}_n$ chains.

        Raises:
            AttributeError: On continuous $[0, 1]$ algebras with infinitely many elements.
        """
        if self._elements is None:
            raise AttributeError('Continuous LukasiewiczMVAlgebra has infinitely many elements.')
        return self._elements

    @property
    def bot(self) -> V:
        r"""Global bottom truth value $\bot = 0$."""
        return self._bot

    @property
    def top(self) -> V:
        r"""Global top truth value $\top = 1$."""
        return self._top

    @property
    def one(self) -> V:
        r"""Multiplicative identity $\mathbf{1} = \top = 1$ for strong conjunction $\odot$."""
        return self._top

    def __bool__(self) -> bool:
        return True

    def __len__(self) -> int:
        if self._elements is None:
            raise TypeError('Continuous LukasiewiczMVAlgebra has infinitely many elements.')
        return len(self._elements)

    def __contains__(self, item: object) -> bool:
        try:
            self._validate(item)
        except (TypeError, ValueError):
            return False
        return True

    def __iter__(self) -> Iterator[V]:
        if self._elements is None:
            raise TypeError('Continuous LukasiewiczMVAlgebra cannot be iterated; carrier is infinite.')
        return iter(self._elements)

    def _validate(self, value: Any) -> Any:
        """Validate and normalize a carrier value into the active domain."""
        if isinstance(value, bool):
            raise TypeError(f'Boolean {value!r} is not a valid LukasiewiczMVAlgebra carrier element.')

        if self._exact:
            if isinstance(value, Fraction):
                val = value
            elif isinstance(value, int):
                val = Fraction(value)
            else:
                raise TypeError(
                    f'Exact LukasiewiczMVAlgebra requires Fraction or int values, got {type(value).__name__}.'
                )
            if val < 0 or val > 1:
                raise ValueError(f'MV-algebra truth value must lie in [0, 1], got {val}.')
            if self._steps is not None and (val * self._steps).denominator != 1:
                raise ValueError(
                    f'Value {val} does not belong to discrete chain L_{self._steps} '
                    f'({{k/{self._steps} : 0 <= k <= {self._steps}}}).'
                )
            return val

        if not isinstance(value, (int, float)):
            raise TypeError(
                f'Continuous LukasiewiczMVAlgebra requires float or int values, got {type(value).__name__}.'
            )
        fval = float(value)
        if not math.isfinite(fval):
            raise ValueError(f'MV-algebra truth value must be finite in [0.0, 1.0], got {value!r}.')
        if fval < 0.0 or fval > 1.0:
            raise ValueError(f'MV-algebra truth value must lie in [0.0, 1.0], got {fval}.')
        return 0.0 if fval == 0.0 else fval

    def leq(self, a: V, b: V) -> bool:
        r"""Return `True` iff $a \le b$."""
        va = self._validate(a)
        vb = self._validate(b)
        return bool(va <= vb)

    def join(self, a: V, b: V) -> V:
        r"""Return lattice disjunction $a \vee b = \max(a, b)$."""
        va = self._validate(a)
        vb = self._validate(b)
        return va if va >= vb else vb

    def meet(self, a: V, b: V) -> V:
        r"""Return lattice conjunction $a \wedge b = \min(a, b)$."""
        va = self._validate(a)
        vb = self._validate(b)
        return va if va <= vb else vb

    def mul(self, a: V, b: V) -> V:
        r"""Return strong conjunction $a \odot b = \max(0, a + b - 1)$."""
        va = self._validate(a)
        vb = self._validate(b)
        res = va + vb - self._top
        if res <= self._bot:
            return self._bot
        if res >= self._top:
            return self._top
        return res

    def oplus(self, a: V, b: V) -> V:
        r"""Return strong disjunction $a \oplus b = \min(1, a + b)$."""
        va = self._validate(a)
        vb = self._validate(b)
        res = va + vb
        if res >= self._top:
            return self._top
        return res

    def implies(self, a: V, b: V) -> V:
        r"""Return residuated Lukasiewicz implication $a \to b = \min(1, 1 - a + b)$."""
        va = self._validate(a)
        vb = self._validate(b)
        res = self._top - va + vb
        if res >= self._top:
            return self._top
        if res <= self._bot:
            return self._bot
        return res

    def complement(self, a: V) -> V:
        r"""Return involutive Lukasiewicz negation $\neg a = 1 - a$."""
        va = self._validate(a)
        res = self._top - va
        if res <= self._bot:
            return self._bot
        if res >= self._top:
            return self._top
        return res

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, LukasiewiczMVAlgebra):
            return NotImplemented
        return self._exact == other._exact and self._steps == other._steps

    def __hash__(self) -> int:
        return hash((LukasiewiczMVAlgebra, self._exact, self._steps))

    def __reduce__(self) -> tuple[Any, tuple[bool, int | None]]:
        return (_reconstruct_lukasiewicz_mv, (self._exact, self._steps))

    def __repr__(self) -> str:
        if self._steps is not None:
            return f'LukasiewiczMVAlgebra(steps={self._steps})'
        return f'LukasiewiczMVAlgebra(exact={self._exact})'

    def _repr_html_(self) -> str:
        if self._steps is not None:
            carrier = f'L<sub>{self._steps}</sub> (exact Fraction, {self._steps + 1} values)'
        elif self._exact:
            carrier = '[0, 1] &cap; &#x211A; (exact Fraction)'
        else:
            carrier = '[0.0, 1.0] (float)'
        return f'<div class="algebrax-card"><strong>LukasiewiczMVAlgebra</strong><br/>Carrier: {carrier}</div>'

    def _repr_latex_(self) -> str:
        if self._steps is not None:
            return (
                rf'$$\text{{Ł}}_{{{self._steps}}} = '
                rf'\langle \{{k/{self._steps}\}}, \max, \min, 0, 1, \odot, \to, \neg \rangle$$'
            )
        if self._exact:
            return r'$$\langle [0, 1] \cap \mathbb{Q}, \max, \min, 0, 1, \odot, \to, \neg \rangle$$'
        return r'$$\langle [0, 1], \max, \min, 0, 1, \odot, \to, \neg \rangle$$'


# =============================================================================
# 3. Quantum Logic: Ortholattices & Birkhoff-von Neumann Orthomodular Lattices
# =============================================================================


class FiniteOrtholattice(Ortholattice[T], LawComplete, Generic[T]):
    r"""Finite orthocomplemented lattice with constructive Benzene $O_6$ orthomodularity witness.

    Algebraic Signature:
        $\langle L, \vee, \wedge, \bot, \top, ^\perp \rangle$

    Carrier:
        Finite `FiniteLattice[T]` paired with a validated involutive antitone orthocomplement
        $a \mapsto a^\perp$.

    Operations:
        - `join(a, b)` / `meet(a, b)` / `join_all` / `meet_all`: Complete lattice operations.
        - `ortho(a)`: Involutive antitone orthocomplement $a^\perp$.
        - `find_o6_witness()`: Returns `(a, b, a v (a^perp ^ b))` witnessing failure of
          orthomodularity ($a \le b$ with $a \vee (a^\perp \wedge b) \ne b$), or `None`.
        - `is_orthomodular()`: Decides Birkhoff-von Neumann orthomodularity.
        - `as_orthomodular()`: Certifies and returns a `FiniteOrthomodularLattice[T]` declaring
          `LawOrthomodular`, or raises `ValueError` with the constructive witness.
        - `commutes(a, b)`: Quantum compatibility $a \mathbin{C} b \iff a = (a \wedge b) \vee (a \wedge b^\perp)$.
        - `sasaki_hook(a, b)`: Quantum Sasaki implication $a \to_S b = a^\perp \vee (a \wedge b)$.
        - `sasaki_projection(a, b)`: Quantum Sasaki projection $\varphi_a(b) = a \wedge (a^\perp \vee b)$.

    Properties:
        Ortholattice, CompleteLattice, BoundedLattice; satisfies involution, complementation,
        antitonicity, and De Morgan laws. Does not declare `LawOrthomodular` until certified via
        `FiniteOrthomodularLattice`.

    Applications:
        Orthologic, quantum proposition separation ($O_6$ vs. $MO_k$), and non-distributive
        complementation analysis.
    """

    __slots__ = (
        '_hash_cache',
        '_lattice',
        '_o6_cache',
        '_o6_computed',
        '_ortho_idx',
    )

    def __init__(self, lattice: FiniteLattice[T], ortho_map: Mapping[T, T]) -> None:
        r"""Construct a FiniteOrtholattice from a finite lattice and orthocomplement mapping.

        Validates involution ($(a^\perp)^\perp = a$), complementation ($a \vee a^\perp = \top$,
        $a \wedge a^\perp = \bot$), and antitonicity ($a \le b \implies b^\perp \le a^\perp$).

        Args:
            lattice: Underlying `FiniteLattice[T]`.
            ortho_map: Total mapping assigning each lattice element $a$ to $a^\perp$.

        Raises:
            TypeError: If `lattice` is not a `FiniteLattice` or `ortho_map` is not a `Mapping`.
            ValueError: If `ortho_map` is incomplete, contains unknown elements, or violates
                any orthocomplementation axiom.
        """
        if not isinstance(lattice, FiniteLattice):
            raise TypeError(f'Expected FiniteLattice, got {type(lattice).__name__}.')
        if not isinstance(ortho_map, Mapping):
            raise TypeError(f'ortho_map must be a Mapping, got {type(ortho_map).__name__}.')

        elems = lattice.elements
        n = len(elems)
        elem_set = set(elems)
        key_set = set(ortho_map.keys())
        missing = elem_set - key_set
        extra = key_set - elem_set
        if missing or extra:
            raise ValueError(
                f'ortho_map keys must exactly match lattice elements (missing={len(missing)}, unknown={len(extra)}).'
            )

        idx_of = lattice._poset._index
        ortho_list: list[int] = []
        for elem in elems:
            img = ortho_map[elem]
            if img not in idx_of:
                raise ValueError(f'ortho_map image {img!r} for element {elem!r} is not in lattice.')
            ortho_list.append(idx_of[img])

        ortho_idx = tuple(ortho_list)
        jm = lattice._join_idx
        mm = lattice._meet_idx
        up = lattice._poset._up_masks
        bot_idx = lattice._bot_idx
        top_idx = lattice._top_idx

        # Validate involution and complementation
        for i in range(n):
            oi = ortho_idx[i]
            if ortho_idx[oi] != i:
                raise ValueError(
                    f'Orthocomplement violates involution for {elems[i]!r}: '
                    f'ortho(ortho({elems[i]!r})) == {elems[ortho_idx[oi]]!r}.'
                )
            if jm[i][oi] != top_idx or mm[i][oi] != bot_idx:
                raise ValueError(
                    f'Orthocomplement violates complementation for {elems[i]!r}: '
                    f'join={elems[jm[i][oi]]!r}, meet={elems[mm[i][oi]]!r}.'
                )

        # Validate order-reversing antitonicity over Hasse covers (equivalent by transitivity)
        for u, v in lattice.covers():
            iu = idx_of[u]
            iv = idx_of[v]
            ou = ortho_idx[iu]
            ov = ortho_idx[iv]
            if not ((up[ov] >> ou) & 1):
                raise ValueError(
                    f'Orthocomplement violates antitonicity for {u!r} <= {v!r}: '
                    f'ortho({v!r})={elems[ov]!r} is not <= ortho({u!r})={elems[ou]!r}.'
                )

        self._lattice = lattice
        self._ortho_idx = ortho_idx
        self._o6_computed = False
        self._o6_cache: tuple[T, T, T] | None = None
        self._hash_cache: int | None = None

    @property
    def lattice(self) -> FiniteLattice[T]:
        """Underlying finite bounded lattice."""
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
        r"""Impossible proposition / bottom element $\bot$."""
        return self._lattice.bot

    @property
    def top(self) -> T:
        r"""Certain proposition / top element $\top$."""
        return self._lattice.top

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
        r"""Return lattice join $a \vee b$."""
        return self._lattice.join(a, b)

    def meet(self, a: T, b: T) -> T:
        r"""Return lattice meet $a \wedge b$."""
        return self._lattice.meet(a, b)

    def join_all(self, elements: Iterable[T]) -> T:
        r"""Return arbitrary supremum $\bigvee S$."""
        return self._lattice.join_all(elements)

    def meet_all(self, elements: Iterable[T]) -> T:
        r"""Return arbitrary infimum $\bigwedge S$."""
        return self._lattice.meet_all(elements)

    def ortho(self, a: T) -> T:
        r"""Return orthocomplement $a^\perp$."""
        ia = self._lattice._poset._require_index(a)
        return self._lattice._poset._elements[self._ortho_idx[ia]]

    def find_o6_witness(self) -> tuple[T, T, T] | None:
        r"""Return a constructive witness `(a, b, a v (a^perp ^ b))` violating orthomodularity, or `None`.

        Searches for elements $a < b$ such that $a \vee (a^\perp \wedge b) \ne b$, which
        by Foulis-Holland / Kalmbach's theorem exists iff this ortholattice contains a
        Benzene $O_6$ sub-ortholattice.
        """
        if self._o6_computed:
            return self._o6_cache

        n = len(self._lattice)
        elems = self._lattice._poset._elements
        up = self._lattice._poset._up_masks
        jm = self._lattice._join_idx
        mm = self._lattice._meet_idx
        oi = self._ortho_idx

        witness: tuple[T, T, T] | None = None
        for ia in range(n):
            rem = up[ia] & ~(1 << ia)
            if rem == 0:
                continue
            oa = oi[ia]
            jm_a = jm[ia]
            mm_oa = mm[oa]
            while rem:
                lsb = rem & -rem
                ib = lsb.bit_length() - 1
                rhs = jm_a[mm_oa[ib]]
                if rhs != ib:
                    witness = (elems[ia], elems[ib], elems[rhs])
                    break
                rem ^= lsb
            if witness is not None:
                break

        self._o6_cache = witness
        self._o6_computed = True
        return witness

    def is_orthomodular(self) -> bool:
        r"""Return `True` iff the Birkhoff-von Neumann orthomodular law holds identically."""
        return self.find_o6_witness() is None

    def as_orthomodular(self) -> FiniteOrthomodularLattice[T]:
        """Return a certified `FiniteOrthomodularLattice[T]` declaring `LawOrthomodular`.

        Raises:
            ValueError: If this ortholattice violates orthomodularity (includes the $O_6$ witness).
        """
        if isinstance(self, FiniteOrthomodularLattice):
            return self
        return FiniteOrthomodularLattice._from_validated(
            self._lattice,
            self._ortho_idx,
            o6_computed=self._o6_computed,
            o6_cache=self._o6_cache,
        )

    def commutes(self, a: T, b: T) -> bool:
        r"""Quantum compatibility relation $a \mathbin{C} b \iff a = (a \wedge b) \vee (a \wedge b^\perp)$."""
        ia = self._lattice._poset._require_index(a)
        ib = self._lattice._poset._require_index(b)
        mm = self._lattice._meet_idx
        jm = self._lattice._join_idx
        ob = self._ortho_idx[ib]
        return jm[mm[ia][ib]][mm[ia][ob]] == ia

    def sasaki_hook(self, a: T, b: T) -> T:
        r"""Quantum Sasaki implication $a \to_S b = a^\perp \vee (a \wedge b)$."""
        ia = self._lattice._poset._require_index(a)
        ib = self._lattice._poset._require_index(b)
        oa = self._ortho_idx[ia]
        res = self._lattice._join_idx[oa][self._lattice._meet_idx[ia][ib]]
        return self._lattice._poset._elements[res]

    def sasaki_projection(self, a: T, b: T) -> T:
        r"""Quantum Sasaki projection $\varphi_a(b) = a \wedge (a^\perp \vee b)$."""
        ia = self._lattice._poset._require_index(a)
        ib = self._lattice._poset._require_index(b)
        oa = self._ortho_idx[ia]
        res = self._lattice._meet_idx[ia][self._lattice._join_idx[oa][ib]]
        return self._lattice._poset._elements[res]

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FiniteOrtholattice):
            return NotImplemented
        if self._lattice != other._lattice:
            return False
        return all(self.ortho(e) == other.ortho(e) for e in self.elements)

    def __hash__(self) -> int:
        if self._hash_cache is None:
            pairs = frozenset((e, self.ortho(e)) for e in self.elements)
            self._hash_cache = hash((FiniteOrtholattice, self._lattice, pairs))
        return self._hash_cache

    def __reduce__(self) -> tuple[type[FiniteOrtholattice[T]], tuple[FiniteLattice[T], dict[T, T]]]:
        return (type(self), (self._lattice, {e: self.ortho(e) for e in self.elements}))

    def __repr__(self) -> str:
        return (
            f'{type(self).__name__}(n={len(self)}, bot={self.bot!r}, top={self.top!r}, '
            f'orthomodular={self.is_orthomodular()})'
        )

    def _repr_html_(self) -> str:
        bot_s = html.escape(repr(self.bot))
        top_s = html.escape(repr(self.top))
        status = 'Orthomodular' if self.is_orthomodular() else 'Non-Orthomodular'
        return (
            '<div class="algebrax-card">'
            f'<strong>{html.escape(type(self).__name__)}</strong> ({status}, |L| = {len(self)})'
            f'<br/>&bot; = <code>{bot_s}</code>, &top; = <code>{top_s}</code>'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return rf'$$\langle L, \vee, \wedge, \bot, \top, ^\perp \rangle \quad (|L| = {len(self)})$$'


class FiniteOrthomodularLattice(FiniteOrtholattice[T], LawOrthomodular, Generic[T]):
    r"""Certified finite Birkhoff-von Neumann orthomodular lattice satisfying `OrthomodularLattice`.

    Algebraic Signature:
        $\langle L, \vee, \wedge, \bot, \top, ^\perp \rangle, \quad a \le b \implies b = a \vee (a^\perp \wedge b)$

    Carrier:
        Finite `FiniteLattice[T]` paired with a validated orthocomplement verified to contain
        no Benzene $O_6$ failure witness.

    Operations:
        Inherits all complete lattice, orthocomplement, quantum compatibility (`commutes`),
        Sasaki implication (`sasaki_hook`), and Sasaki projection (`sasaki_projection`) operations
        from `FiniteOrtholattice[T]`, exposes `sasaki_connection(a)` ($\varphi_a \dashv (a \to_S -)$),
        and declares `LawOrthomodular`.

    Properties:
        OrthomodularLattice, Ortholattice, CompleteLattice, BoundedLattice; satisfies symmetric
        Foulis-Holland compatibility and the Galois adjunction $\varphi_a \dashv (a \to_S -)$.

    Applications:
        Quantum propositional logic, spin-1/2 measurement lattices ($MO_k$), Sasaki projection
        algebras, and Hilbert-space event structures.
    """

    __slots__ = ()

    def __init__(self, lattice: FiniteLattice[T], ortho_map: Mapping[T, T]) -> None:
        """Construct and certify a FiniteOrthomodularLattice.

        Raises:
            TypeError: If `lattice` is not a `FiniteLattice` or `ortho_map` is not a `Mapping`.
            ValueError: If `ortho_map` violates orthocomplementation or orthomodularity.
        """
        super().__init__(lattice, ortho_map)
        witness = self.find_o6_witness()
        if witness is not None:
            a, b, rhs = witness
            raise ValueError(
                f'Ortholattice is not orthomodular: for {a!r} <= {b!r}, '
                f'a v (a^perp ^ b) = {rhs!r} != {b!r} (O6 witness {witness!r}).'
            )

    @classmethod
    def _from_validated(
        cls,
        lattice: FiniteLattice[T],
        ortho_idx: tuple[int, ...],
        *,
        o6_computed: bool = False,
        o6_cache: tuple[T, T, T] | None = None,
    ) -> FiniteOrthomodularLattice[T]:
        """Construct a certified FiniteOrthomodularLattice from a pre-validated ortholattice."""
        obj = cls.__new__(cls)
        obj._lattice = lattice
        obj._ortho_idx = ortho_idx
        obj._o6_computed = o6_computed
        obj._o6_cache = o6_cache
        obj._hash_cache = None
        witness = obj.find_o6_witness()
        if witness is not None:
            a, b, rhs = witness
            raise ValueError(
                f'Ortholattice is not orthomodular: for {a!r} <= {b!r}, '
                f'a v (a^perp ^ b) = {rhs!r} != {b!r} (O6 witness {witness!r}).'
            )
        return obj

    def sasaki_connection(self, a: T) -> GaloisConnection[T, T]:
        r"""Return the Sasaki Galois adjunction $\varphi_a \dashv (a \to_S -) : L \rightleftarrows L$."""
        ia = self._lattice._poset._require_index(a)
        oa = self._ortho_idx[ia]
        n = len(self._lattice)
        mm_a = self._lattice._meet_idx[ia]
        jm_oa = self._lattice._join_idx[oa]
        mm = self._lattice._meet_idx
        jm = self._lattice._join_idx
        lower_idx = tuple(mm_a[jm_oa[ix]] for ix in range(n))
        upper_idx = tuple(jm[oa][mm[ia][ix]] for ix in range(n))
        poset = self._lattice.poset
        conn: GaloisConnection[T, T] = GaloisConnection.__new__(GaloisConnection)
        conn._init_internal(poset, poset, lower_idx, upper_idx)
        return conn


def benzene_o6() -> FiniteOrtholattice[str]:
    r"""Construct the 6-element Benzene hexagon $O_6$: minimal non-orthomodular ortholattice.

    Algebraic Signature:
        $\langle O_6, \vee, \wedge, 0, 1, ^\perp \rangle, \quad |O_6| = 6$

    Carrier:
        Elements `('0', 'a', 'b', 'c', 'd', '1')` with chains `0 < a < b < 1`, `0 < c < d < 1`,
        and orthocomplements `0 <-> 1`, `a <-> d`, `b <-> c`.

    Operations:
        Complete lattice operations plus orthocomplement `ortho`, `find_o6_witness()`,
        `commutes`, `sasaki_hook`, and `sasaki_projection`.

    Properties:
        Valid `Ortholattice`, NOT an `OrthomodularLattice`: `a < b` yet
        $a \vee (a^\perp \wedge b) = a \vee (d \wedge b) = a \vee 0 = a \ne b$.

    Applications:
        Constructive falsification benchmark for quantum logic, demonstrating that orthocomplemented
        lattices strictly generalize Birkhoff-von Neumann orthomodular lattices.
    """
    lat = FiniteLattice.from_covers(
        ('0', 'a', 'b', 'c', 'd', '1'),
        (('0', 'a'), ('a', 'b'), ('b', '1'), ('0', 'c'), ('c', 'd'), ('d', '1')),
    )
    return FiniteOrtholattice(
        lat,
        {'0': '1', '1': '0', 'a': 'd', 'd': 'a', 'b': 'c', 'c': 'b'},
    )


def chinese_lantern_mo(
    k: int,
    *,
    axis_names: Sequence[str] | None = None,
) -> FiniteOrthomodularLattice[str]:
    r"""Construct the modular orthomodular quantum lattice $MO_k$ (Chinese lantern, $k \ge 2$).

    Algebraic Signature:
        $\langle MO_k, \vee, \wedge, 0, 1, ^\perp \rangle, \quad |MO_k| = 2k + 2$

    Carrier:
        Bottom `'0'`, top `'1'`, and $k$ mutually incompatible complementary spin-axis pairs
        `(a1+, a1-), ..., (ak+, ak-)` (or custom `axis_names` such as `('x', 'z')`).

    Operations:
        Complete lattice operations, involutive orthocomplement swapping `axis+ <-> axis-`,
        quantum compatibility (`commutes`), Sasaki implication, and Sasaki projection.

    Properties:
        Certified `OrthomodularLattice` (and modular, non-distributive for all $k \ge 2$).
        Models $k$ incompatible projective measurements on a spin-1/2 qubit ($MO_2$ has 6 elements).

    Applications:
        Birkhoff-von Neumann quantum logic, spin-1/2 complementarity, non-Boolean measurement
        contexts, and Sasaki adjunction verification.
    """
    if isinstance(k, bool) or not isinstance(k, int) or k < 2:
        raise ValueError(f'chinese_lantern_mo requires an integer k >= 2, got {k!r}.')

    if axis_names is None:
        axes = tuple(f'a{i}' for i in range(1, k + 1))
    else:
        axes = tuple(axis_names)
        if len(axes) != k:
            raise ValueError(f'axis_names must have length k={k}, got {len(axes)}.')
        if any(not isinstance(ax, str) or not ax for ax in axes):
            raise ValueError('Every axis name must be a non-empty string.')
        if len(set(axes)) != k:
            raise ValueError('axis_names must be distinct.')

    elements: list[str] = ['0']
    covers: list[tuple[str, str]] = []
    ortho_map: dict[str, str] = {'0': '1', '1': '0'}
    for ax in axes:
        pos = f'{ax}+'
        neg = f'{ax}-'
        if pos in ortho_map or neg in ortho_map:
            raise ValueError(f'Axis labels ({pos!r}, {neg!r}) collide with existing elements.')
        elements.extend((pos, neg))
        covers.extend((('0', pos), ('0', neg), (pos, '1'), (neg, '1')))
        ortho_map[pos] = neg
        ortho_map[neg] = pos
    elements.append('1')

    lat = FiniteLattice.from_covers(tuple(elements), tuple(covers))
    return FiniteOrthomodularLattice(lat, ortho_map)


# =============================================================================
# 4. Substructural Logic: Finite Residuated Lattices
# =============================================================================


class FiniteResiduatedLattice(ResiduatedLattice[T], LawComplete, Generic[T]):
    r"""Finite associative lattice-ordered monoid with auto-derived exact Galois residuals.

    Algebraic Signature:
        $\langle L, \vee, \wedge, \bot, \top, \cdot, \mathbf{1}, \backslash, / \rangle$

    Carrier:
        Finite `FiniteLattice[T]` equipped with a validated associative join-preserving monoid
        multiplication `mul` with unit `one`.

    Operations:
        - `join(a, b)` / `meet(a, b)` / `join_all` / `meet_all`: Complete lattice operations.
        - `mul(a, b)` / `one`: Associative monoid product $\cdot$ and identity $\mathbf{1}$.
        - `ldiv(a, b)`: Exact left residual $a \backslash b = \bigvee \{ x \mid a \cdot x \le b \}$.
        - `rdiv(a, b)`: Exact right residual $a / b = \bigvee \{ x \mid x \cdot b \le a \}$.
        - `is_integral()`: Returns `True` iff $\mathbf{1} = \top$.
        - `is_commutative_monoid()`: Returns `True` iff $a \cdot b = b \cdot a$ identically.
        - `left_residuation_connection(a)` / `right_residuation_connection(b)`:
          Monotone `GaloisConnection[T, T]` witnesses for $(a \cdot -) \dashv (a \backslash -)$
          and $(- \cdot b) \dashv (- / b)$.

    Properties:
        ResiduatedLattice, CompleteLattice, BoundedLattice, Associative Monoid.
        Satisfies exact bilateral residuation
        $a \cdot x \le b \iff x \le a \backslash b$ and $x \cdot b \le a \iff x \le a / b$.

    Applications:
        Substructural logics (Lambek calculus, linear/relevance logic), non-distributive
        residuated varieties ($RL_6 = N_5 \oplus 1$), and finite quantale bridges.
    """

    __slots__ = (
        '_hash_cache',
        '_is_commutative_cache',
        '_lattice',
        '_ldiv_idx',
        '_mul_idx',
        '_one_idx',
        '_rdiv_idx',
    )

    def __init__(
        self,
        lattice: FiniteLattice[T],
        mul_table: Mapping[tuple[T, T], T],
        one: T,
    ) -> None:
        """Construct a FiniteResiduatedLattice and auto-derive its exact Galois residuals.

        Validates totality, monoid identity, associativity, and finite join-preservation
        (which is necessary and sufficient for exact left and right residuals to exist on a
        finite lattice).

        Args:
            lattice: Underlying `FiniteLattice[T]`.
            mul_table: Total mapping `(a, b) -> a * b` over `lattice.elements`.
            one: Monoid identity element belonging to `lattice`.

        Raises:
            TypeError: If `lattice` is not a `FiniteLattice` or `mul_table` is not a `Mapping`.
            ValueError: If `one` is not in `lattice`, `mul_table` is incomplete/invalid, or
                monoid/join-preservation axioms fail.
        """
        if not isinstance(lattice, FiniteLattice):
            raise TypeError(f'Expected FiniteLattice, got {type(lattice).__name__}.')
        if not isinstance(mul_table, Mapping):
            raise TypeError(f'mul_table must be a Mapping, got {type(mul_table).__name__}.')

        elems = lattice.elements
        n = len(elems)
        idx_of = lattice._poset._index

        if one not in idx_of:
            raise ValueError(f'Monoid identity one={one!r} is not in lattice.')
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
        self._validate_residuated_mul(lattice, mul_idx, one_idx)
        ldiv_idx, rdiv_idx = self._compute_residuals(lattice, mul_idx)

        self._lattice = lattice
        self._mul_idx = mul_idx
        self._one_idx = one_idx
        self._ldiv_idx = ldiv_idx
        self._rdiv_idx = rdiv_idx
        self._is_commutative_cache = all(mul_idx[i][j] == mul_idx[j][i] for i in range(n) for j in range(i + 1, n))
        self._hash_cache: int | None = None

    @staticmethod
    def _validate_residuated_mul(
        lattice: FiniteLattice[T],
        mul_idx: tuple[tuple[int, ...], ...],
        one_idx: int,
    ) -> None:
        """Validate monoid unit, bottom annihilation, associativity, and bilateral join-preservation."""
        elems = lattice.elements
        n = len(elems)
        jm = lattice._join_idx
        bot_idx = lattice._bot_idx
        one = elems[one_idx]

        # 1. Monoid unit & empty-join preservation (bottom annihilation)
        for i in range(n):
            if mul_idx[one_idx][i] != i or mul_idx[i][one_idx] != i:
                raise ValueError(
                    f'Element one={one!r} is not a two-sided identity for {elems[i]!r}: '
                    f'one*x={elems[mul_idx[one_idx][i]]!r}, x*one={elems[mul_idx[i][one_idx]]!r}.'
                )
            if mul_idx[bot_idx][i] != bot_idx or mul_idx[i][bot_idx] != bot_idx:
                raise ValueError(
                    f'Residuated multiplication must annihilate bot={elems[bot_idx]!r} '
                    f'(empty-join preservation failed for {elems[i]!r}).'
                )

        # 2. Associativity and bilateral binary join preservation
        for i in range(n):
            mul_i = mul_idx[i]
            for j in range(n):
                ij = mul_i[j]
                mul_ij = mul_idx[ij]
                mul_j = mul_idx[j]
                jm_ij = jm[i][j]
                for k in range(n):
                    if mul_ij[k] != mul_i[mul_j[k]]:
                        raise ValueError(
                            f'Multiplication violates associativity on ({elems[i]!r}, {elems[j]!r}, {elems[k]!r}).'
                        )
                    # Left distributivity over join: i * (j v k) == (i * j) v (i * k)
                    if mul_i[jm[j][k]] != jm[ij][mul_i[k]]:
                        raise ValueError(
                            f'Multiplication does not preserve joins on the right for '
                            f'({elems[i]!r}, {elems[j]!r}, {elems[k]!r}); left residual does not exist.'
                        )
                    # Right distributivity over join: (i v j) * k == (i * k) v (j * k)
                    if mul_idx[jm_ij][k] != jm[mul_i[k]][mul_j[k]]:
                        raise ValueError(
                            f'Multiplication does not preserve joins on the left for '
                            f'({elems[i]!r}, {elems[j]!r}, {elems[k]!r}); right residual does not exist.'
                        )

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

    @property
    def lattice(self) -> FiniteLattice[T]:
        """Underlying finite bounded lattice."""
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
    def one(self) -> T:
        r"""Monoid multiplicative identity $\mathbf{1}$."""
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
        r"""Return lattice join $a \vee b$."""
        return self._lattice.join(a, b)

    def meet(self, a: T, b: T) -> T:
        r"""Return lattice meet $a \wedge b$."""
        return self._lattice.meet(a, b)

    def join_all(self, elements: Iterable[T]) -> T:
        r"""Return arbitrary supremum $\bigvee S$."""
        return self._lattice.join_all(elements)

    def meet_all(self, elements: Iterable[T]) -> T:
        r"""Return arbitrary infimum $\bigwedge S$."""
        return self._lattice.meet_all(elements)

    def mul(self, a: T, b: T) -> T:
        r"""Return monoid product $a \cdot b$."""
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

    def is_integral(self) -> bool:
        r"""Return `True` iff the monoid identity coincides with the lattice top ($\mathbf{1} = \top$)."""
        return self._one_idx == self._lattice._top_idx

    def is_commutative_monoid(self) -> bool:
        r"""Return `True` iff monoid multiplication is commutative ($a \cdot b = b \cdot a$)."""
        return self._is_commutative_cache

    def left_residuation_connection(self, a: T) -> GaloisConnection[T, T]:
        r"""Return the left Galois adjunction $(a \cdot -) \dashv (a \backslash -) : L \rightleftarrows L$."""
        ia = self._lattice._poset._require_index(a)
        poset = self._lattice.poset
        conn: GaloisConnection[T, T] = GaloisConnection.__new__(GaloisConnection)
        conn._init_internal(poset, poset, self._mul_idx[ia], self._ldiv_idx[ia])
        return conn

    def right_residuation_connection(self, b: T) -> GaloisConnection[T, T]:
        r"""Return the right Galois adjunction $(- \cdot b) \dashv (- / b) : L \rightleftarrows L$."""
        ib = self._lattice._poset._require_index(b)
        n = len(self._lattice)
        lower_idx = tuple(self._mul_idx[ix][ib] for ix in range(n))
        upper_idx = tuple(self._rdiv_idx[ia][ib] for ia in range(n))
        poset = self._lattice.poset
        conn: GaloisConnection[T, T] = GaloisConnection.__new__(GaloisConnection)
        conn._init_internal(poset, poset, lower_idx, upper_idx)
        return conn

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FiniteResiduatedLattice):
            return NotImplemented
        if self._lattice != other._lattice or self.one != other.one:
            return False
        elems = self.elements
        return all(self.mul(a, b) == other.mul(a, b) for a in elems for b in elems)

    def __hash__(self) -> int:
        if self._hash_cache is None:
            elems = self.elements
            table_set = frozenset(((a, b), self.mul(a, b)) for a in elems for b in elems)
            self._hash_cache = hash((FiniteResiduatedLattice, self._lattice, self.one, table_set))
        return self._hash_cache

    def __reduce__(
        self,
    ) -> tuple[type[FiniteResiduatedLattice[T]], tuple[FiniteLattice[T], dict[tuple[T, T], T], T]]:
        elems = self.elements
        mul_dict = {(a, b): self.mul(a, b) for a in elems for b in elems}
        return (FiniteResiduatedLattice, (self._lattice, mul_dict, self.one))

    def __repr__(self) -> str:
        return (
            f'FiniteResiduatedLattice(n={len(self)}, one={self.one!r}, '
            f'integral={self.is_integral()}, commutative={self.is_commutative_monoid()})'
        )

    def _repr_html_(self) -> str:
        one_s = html.escape(repr(self.one))
        flags = []
        if self.is_integral():
            flags.append('Integral')
        if self.is_commutative_monoid():
            flags.append('Commutative')
        tag = ', '.join(flags) if flags else 'General'
        return (
            '<div class="algebrax-card">'
            f'<strong>FiniteResiduatedLattice</strong> ({tag}, |L| = {len(self)})'
            f'<br/>1 = <code>{one_s}</code>'
            '</div>'
        )

    def _repr_latex_(self) -> str:
        return (
            rf'$$\langle L, \vee, \wedge, \bot, \top, \cdot, \mathbf{{1}}, \backslash, / \rangle '
            rf'\quad (|L| = {len(self)})$$'
        )


def rl6_n5_plus_1() -> FiniteResiduatedLattice[str]:
    r"""Construct $RL_6 = N_5 \oplus 1$: minimal non-distributive integral commutative residuated lattice.

    Algebraic Signature:
        $\langle N_5 \oplus 1, \vee, \wedge, 0, 1, \cdot, 1, \backslash, / \rangle, \quad |RL_6| = 6$

    Carrier:
        Elements `('0', 'a', 'b', 'c', 'm', '1')` where `('0', 'a', 'b', 'c', 'm')` forms the
        non-modular pentagon $N_5$ (`0 < a < b < m`, `0 < c < m`) and `'1'` is the lifted
        join-irreducible top/unit strictly above `'m'`.

    Operations:
        Monoid product `'1' * x = x * '1' = x` and `x * y = '0'` for all `x, y != '1'`, with
        auto-derived exact Galois residuals `ldiv` and `rdiv`.

    Properties:
        Integral ($\mathbf{1} = \top$), commutative, associative, and residuated, yet strictly
        non-modular (and non-distributive). Proves that integral residuation on a non-distributive
        lattice requires size at least 6 because $\mathbf{1} = \top$ must be join-irreducible.

    Applications:
        Substructural variety separation, residuated-lattice vs. Heyting-algebra contrast,
        and non-distributive quantale benchmarks.
    """
    elems = ('0', 'a', 'b', 'c', 'm', '1')
    lat = FiniteLattice.from_covers(
        elems,
        (('0', 'a'), ('a', 'b'), ('b', 'm'), ('0', 'c'), ('c', 'm'), ('m', '1')),
    )
    mul_table: dict[tuple[str, str], str] = {}
    for x in elems:
        for y in elems:
            if x == '1':
                mul_table[(x, y)] = y
            elif y == '1':
                mul_table[(x, y)] = x
            else:
                mul_table[(x, y)] = '0'
    return FiniteResiduatedLattice(lat, mul_table, one='1')
