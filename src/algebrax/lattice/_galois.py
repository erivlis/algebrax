r"""
Monotone and antitone Galois connections, Moore closure and interior operators,
and Knaster-Tarski complete fixed-point lattices over finite posets and lattices.

Algebraic Signatures:
    Galois Connection:  $f \dashv g : P \rightleftarrows Q$ with $f(a) \le_Q b \iff a \le_P g(b)$
    Closure Operator:   $c : P \to P$ (extensive, monotone, idempotent)
    Interior Operator:  $k : P \to P$ (contractive, monotone, idempotent)
    Knaster-Tarski:     $\operatorname{Fix}(f) = \{ x \in L \mid f(x) = x \}$ complete lattice
"""

from __future__ import annotations

import html
from collections.abc import Callable, Hashable, Sequence
from typing import Generic, TypeVar

from algebrax.lattice._finite import FiniteLattice
from algebrax.lattice._poset import FinitePoset, _compute_down_masks

T = TypeVar('T', bound=Hashable)
A = TypeVar('A', bound=Hashable)
B = TypeVar('B', bound=Hashable)
C = TypeVar('C', bound=Hashable)


def _as_poset(obj: FinitePoset[T] | FiniteLattice[T], name: str = 'poset') -> FinitePoset[T]:
    """Unwrap a FiniteLattice to its underlying FinitePoset, or validate a FinitePoset."""
    if isinstance(obj, FiniteLattice):
        return obj.poset
    if isinstance(obj, FinitePoset):
        return obj
    raise TypeError(f'Expected FinitePoset or FiniteLattice for {name}, got {type(obj).__name__}.')


def _subposet_from_indices(poset: FinitePoset[T], indices: Sequence[int]) -> FinitePoset[T]:
    """Build the induced subposet on a non-empty sequence of distinct element indices."""
    if not indices:
        raise ValueError('Induced subposet must be non-empty.')
    elems = tuple(poset._elements[idx] for idx in indices)
    k = len(indices)
    up_src = poset._up_masks
    up_list = [0] * k
    for i, src_i in enumerate(indices):
        mask = 0
        up_i = up_src[src_i]
        for j, src_j in enumerate(indices):
            if (up_i >> src_j) & 1:
                mask |= 1 << j
        up_list[i] = mask
    up_tuple = tuple(up_list)
    down_tuple = _compute_down_masks(up_tuple)
    return FinitePoset._from_masks(elems, up_tuple, down_tuple)


def _tabulate_map(
    source: FinitePoset[A],
    target: FinitePoset[B],
    fn: Callable[[A], B],
    label: str,
) -> tuple[int, ...]:
    """Evaluate a callable across every element of source and validate target membership."""
    out: list[int] = []
    for elem in source._elements:
        val = fn(elem)
        idx = target._index.get(val)
        if idx is None:
            raise ValueError(f'{label}({elem!r}) = {val!r} is not an element of the target poset.')
        out.append(idx)
    return tuple(out)


def _first_monotonicity_violation(
    source: FinitePoset[A],
    target: FinitePoset[B],
    map_idx: tuple[int, ...],
) -> tuple[A, A] | None:
    """Return a Hasse cover pair (u, v) with u < v where f(u) </= f(v), else None."""
    s_idx = source._index
    t_up = target._up_masks
    for u, v in source.covers():
        fu = map_idx[s_idx[u]]
        fv = map_idx[s_idx[v]]
        if not ((t_up[fu] >> fv) & 1):
            return (u, v)
    return None


def _validate_monotone_endo(lattice: FiniteLattice[T], f: Callable[[T], T]) -> tuple[int, ...]:
    """Validate that f is a monotone endomorphism on lattice and return its index table."""
    if not isinstance(lattice, FiniteLattice):
        raise TypeError(f'Expected FiniteLattice, got {type(lattice).__name__}.')
    poset = lattice.poset
    f_idx = _tabulate_map(poset, poset, f, 'f')
    violation = _first_monotonicity_violation(poset, poset, f_idx)
    if violation is not None:
        u, v = violation
        elems = poset._elements
        fu = elems[f_idx[poset._index[u]]]
        fv = elems[f_idx[poset._index[v]]]
        raise ValueError(f'Endomorphism is not monotone: {u!r} <= {v!r} but f({u!r})={fu!r} </= f({v!r})={fv!r}.')
    return f_idx


class ClosureOperator(Generic[T]):
    r"""Moore closure operator $c: P \to P$ (extensive, monotone, idempotent) on a finite poset.

    Algebraic Signature:
        $\langle P, \le, c \rangle$ with $x \le c(x)$, $x \le y \implies c(x) \le c(y)$, $c(c(x)) = c(x)$

    Carrier:
        Underlying `FinitePoset[T]` with precomputed $O(1)$ closure lookup table.

    Operations:
        - `op(x)`: Apply closure $c(x)$.
        - `closed_elements()` / `closed_lattice()`: Enumerate $\operatorname{Fix}(c)$ and its Moore lattice.
        - `dual()`: Dual `InteriorOperator[T]` on $P^{\mathrm{op}}$.

    Properties:
        Extensive, Monotone, Idempotent; closed elements form a Moore lattice whenever $P$ is a lattice.

    Applications:
        Formal Concept Analysis intent closure, Dedekind-MacNeille cuts, abstract interpretation,
        subgroup/subspace span generation, and modal necessity operators.
    """

    __slots__ = ('_hash_cache', '_map_idx', '_poset')

    def __init__(
        self,
        poset: FinitePoset[T] | FiniteLattice[T],
        fn: Callable[[T], T],
        *,
        validate: bool = True,
    ) -> None:
        r"""Construct a ClosureOperator on a finite poset or lattice.

        Args:
            poset: Underlying `FinitePoset[T]` or `FiniteLattice[T]`.
            fn: Candidate closure map $c: P \to P$.
            validate: If True (default), verify extensivity, monotonicity, and idempotence.

        Raises:
            TypeError: If `poset` is neither a `FinitePoset` nor a `FiniteLattice`.
            ValueError: If `fn` maps outside `poset` or violates a closure axiom when `validate=True`.
        """
        p = _as_poset(poset, 'poset')
        map_idx = _tabulate_map(p, p, fn, 'c')
        self._poset = p
        self._map_idx = map_idx
        self._hash_cache: int | None = None
        if validate:
            self._validate_or_raise()

    @classmethod
    def _from_idx(cls, poset: FinitePoset[T], map_idx: tuple[int, ...]) -> ClosureOperator[T]:
        obj = cls.__new__(cls)
        obj._poset = poset
        obj._map_idx = map_idx
        obj._hash_cache = None
        return obj

    def _validate_or_raise(self) -> None:
        p = self._poset
        elems = p._elements
        up = p._up_masks
        m = self._map_idx
        for i, ci in enumerate(m):
            if not ((up[i] >> ci) & 1):
                raise ValueError(
                    f'Closure operator violates extensivity: {elems[i]!r} </= c({elems[i]!r})={elems[ci]!r}.'
                )
            if m[ci] != ci:
                raise ValueError(
                    f'Closure operator violates idempotence: c(c({elems[i]!r}))={elems[m[ci]]!r} != {elems[ci]!r}.'
                )
        violation = _first_monotonicity_violation(p, p, m)
        if violation is not None:
            u, v = violation
            cu = elems[m[p._index[u]]]
            cv = elems[m[p._index[v]]]
            raise ValueError(f'Closure operator violates monotonicity: {u!r} <= {v!r} but c({u!r})={cu!r} </= {cv!r}.')

    @property
    def poset(self) -> FinitePoset[T]:
        """Underlying `FinitePoset[T]`."""
        return self._poset

    def __call__(self, x: T) -> T:
        """Apply the closure operator $c(x)$."""
        idx = self._poset._require_index(x)
        return self._poset._elements[self._map_idx[idx]]

    def is_valid(self) -> bool:
        """Return True iff extensivity, monotonicity, and idempotence all hold."""
        up = self._poset._up_masks
        m = self._map_idx
        for i, ci in enumerate(m):
            if not ((up[i] >> ci) & 1) or m[ci] != ci:
                return False
        return _first_monotonicity_violation(self._poset, self._poset, m) is None

    def is_closed(self, x: T) -> bool:
        """Return True iff $c(x) = x$."""
        idx = self._poset._require_index(x)
        return self._map_idx[idx] == idx

    def closed_elements(self) -> tuple[T, ...]:
        r"""Return all closed fixed points $\operatorname{Fix}(c) = \{x \in P \mid c(x) = x\}$."""
        elems = self._poset._elements
        return tuple(elems[i] for i, ci in enumerate(self._map_idx) if ci == i)

    def closed_poset(self) -> FinitePoset[T]:
        r"""Return the induced subposet $(\operatorname{Fix}(c), \le)$."""
        indices = [i for i, ci in enumerate(self._map_idx) if ci == i]
        return _subposet_from_indices(self._poset, indices)

    def closed_lattice(self) -> FiniteLattice[T]:
        r"""Return the induced Moore lattice $(\operatorname{Fix}(c), \vee_c, \wedge)$."""
        if not self.is_valid():
            raise ValueError('Cannot construct Moore closed lattice from an invalid ClosureOperator.')
        return FiniteLattice.from_poset(self.closed_poset())

    def dual(self) -> InteriorOperator[T]:
        r"""Return the dual `InteriorOperator[T]` acting on $P^{\mathrm{op}}$."""
        return InteriorOperator._from_idx(self._poset.dual(), self._map_idx)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ClosureOperator):
            return NotImplemented
        if self._poset != other._poset:
            return False
        elems = self._poset._elements
        return all(elems[ci] == other(elems[i]) for i, ci in enumerate(self._map_idx))

    def __hash__(self) -> int:
        if self._hash_cache is None:
            elems = self._poset._elements
            self._hash_cache = hash(
                (self._poset, frozenset((elems[i], elems[ci]) for i, ci in enumerate(self._map_idx)))
            )
        return self._hash_cache

    def __repr__(self) -> str:
        n_closed = sum(1 for i, ci in enumerate(self._map_idx) if ci == i)
        return f'ClosureOperator(n={len(self._poset)}, closed={n_closed})'

    def _repr_latex_(self) -> str:
        n_closed = sum(1 for i, ci in enumerate(self._map_idx) if ci == i)
        return f'$$c : P \\to P, \\quad |P| = {len(self._poset)}, \\quad |\\operatorname{{Fix}}(c)| = {n_closed}$$'

    def _repr_html_(self) -> str:
        closed = self.closed_elements()
        preview = ', '.join(html.escape(str(e)) for e in closed[:12])
        if len(closed) > 12:
            preview += f', &hellip; (+{len(closed) - 12} more)'
        return (
            "<div style='border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px; "
            'font-family: system-ui, -apple-system, sans-serif; max-width: 560px; '
            "background-color: #f8fafc;'>"
            "<div style='font-size: 15px; font-weight: bold; color: #0f172a;'>ClosureOperator</div>"
            "<table style='width: 100%; border-collapse: collapse; font-family: monospace; "
            "font-size: 12px; margin-top: 6px;'>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Carrier |P|:</td>"
            f'<td><b>{len(self._poset)}</b></td></tr>'
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Closed |Fix(c)|:</td>"
            f'<td><b>{len(closed)}</b></td></tr>'
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Closed elements:</td><td>{preview}</td></tr>"
            '</table></div>'
        )


class InteriorOperator(Generic[T]):
    r"""Dual kernel/interior operator $k: P \to P$ (contractive, monotone, idempotent) on a finite poset.

    Algebraic Signature:
        $\langle P, \le, k \rangle$ with $k(x) \le x$, $x \le y \implies k(x) \le k(y)$, $k(k(x)) = k(x)$

    Carrier:
        Underlying `FinitePoset[T]` with precomputed $O(1)$ interior lookup table.

    Operations:
        - `op(x)`: Apply interior $k(x)$.
        - `open_elements()` / `open_lattice()`: Enumerate $\operatorname{Fix}(k)$ and its induced lattice.
        - `dual()`: Dual `ClosureOperator[T]` on $P^{\mathrm{op}}$.

    Properties:
        Contractive, Monotone, Idempotent; dual to `ClosureOperator` under $P \leftrightarrow P^{\mathrm{op}}$.

    Applications:
        Topological interior, Galois connection counits $f \circ g$, and modal possibility kernels.
    """

    __slots__ = ('_hash_cache', '_map_idx', '_poset')

    def __init__(
        self,
        poset: FinitePoset[T] | FiniteLattice[T],
        fn: Callable[[T], T],
        *,
        validate: bool = True,
    ) -> None:
        r"""Construct an InteriorOperator on a finite poset or lattice.

        Args:
            poset: Underlying `FinitePoset[T]` or `FiniteLattice[T]`.
            fn: Candidate interior map $k: P \to P$.
            validate: If True (default), verify contractivity, monotonicity, and idempotence.

        Raises:
            TypeError: If `poset` is neither a `FinitePoset` nor a `FiniteLattice`.
            ValueError: If `fn` maps outside `poset` or violates an interior axiom when `validate=True`.
        """
        p = _as_poset(poset, 'poset')
        map_idx = _tabulate_map(p, p, fn, 'k')
        self._poset = p
        self._map_idx = map_idx
        self._hash_cache: int | None = None
        if validate:
            self._validate_or_raise()

    @classmethod
    def _from_idx(cls, poset: FinitePoset[T], map_idx: tuple[int, ...]) -> InteriorOperator[T]:
        obj = cls.__new__(cls)
        obj._poset = poset
        obj._map_idx = map_idx
        obj._hash_cache = None
        return obj

    def _validate_or_raise(self) -> None:
        p = self._poset
        elems = p._elements
        down = p._down_masks
        m = self._map_idx
        for i, ki in enumerate(m):
            if not ((down[i] >> ki) & 1):
                raise ValueError(
                    f'Interior operator violates contractivity: k({elems[i]!r})={elems[ki]!r} </= {elems[i]!r}.'
                )
            if m[ki] != ki:
                raise ValueError(
                    f'Interior operator violates idempotence: k(k({elems[i]!r}))={elems[m[ki]]!r} != {elems[ki]!r}.'
                )
        violation = _first_monotonicity_violation(p, p, m)
        if violation is not None:
            u, v = violation
            ku = elems[m[p._index[u]]]
            kv = elems[m[p._index[v]]]
            raise ValueError(f'Interior operator violates monotonicity: {u!r} <= {v!r} but k({u!r})={ku!r} </= {kv!r}.')

    @property
    def poset(self) -> FinitePoset[T]:
        """Underlying `FinitePoset[T]`."""
        return self._poset

    def __call__(self, x: T) -> T:
        """Apply the interior operator $k(x)$."""
        idx = self._poset._require_index(x)
        return self._poset._elements[self._map_idx[idx]]

    def is_valid(self) -> bool:
        """Return True iff contractivity, monotonicity, and idempotence all hold."""
        down = self._poset._down_masks
        m = self._map_idx
        for i, ki in enumerate(m):
            if not ((down[i] >> ki) & 1) or m[ki] != ki:
                return False
        return _first_monotonicity_violation(self._poset, self._poset, m) is None

    def is_open(self, x: T) -> bool:
        """Return True iff $k(x) = x$."""
        idx = self._poset._require_index(x)
        return self._map_idx[idx] == idx

    def open_elements(self) -> tuple[T, ...]:
        r"""Return all open fixed points $\operatorname{Fix}(k) = \{x \in P \mid k(x) = x\}$."""
        elems = self._poset._elements
        return tuple(elems[i] for i, ki in enumerate(self._map_idx) if ki == i)

    def open_poset(self) -> FinitePoset[T]:
        r"""Return the induced subposet $(\operatorname{Fix}(k), \le)$."""
        indices = [i for i, ki in enumerate(self._map_idx) if ki == i]
        return _subposet_from_indices(self._poset, indices)

    def open_lattice(self) -> FiniteLattice[T]:
        r"""Return the induced complete lattice $(\operatorname{Fix}(k), \vee, \wedge_k)$."""
        if not self.is_valid():
            raise ValueError('Cannot construct open lattice from an invalid InteriorOperator.')
        return FiniteLattice.from_poset(self.open_poset())

    def dual(self) -> ClosureOperator[T]:
        r"""Return the dual `ClosureOperator[T]` acting on $P^{\mathrm{op}}$."""
        return ClosureOperator._from_idx(self._poset.dual(), self._map_idx)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, InteriorOperator):
            return NotImplemented
        if self._poset != other._poset:
            return False
        elems = self._poset._elements
        return all(elems[ki] == other(elems[i]) for i, ki in enumerate(self._map_idx))

    def __hash__(self) -> int:
        if self._hash_cache is None:
            elems = self._poset._elements
            self._hash_cache = hash(
                (self._poset, frozenset((elems[i], elems[ki]) for i, ki in enumerate(self._map_idx)))
            )
        return self._hash_cache

    def __repr__(self) -> str:
        n_open = sum(1 for i, ki in enumerate(self._map_idx) if ki == i)
        return f'InteriorOperator(n={len(self._poset)}, open={n_open})'

    def _repr_latex_(self) -> str:
        n_open = sum(1 for i, ki in enumerate(self._map_idx) if ki == i)
        return f'$$k : P \\to P, \\quad |P| = {len(self._poset)}, \\quad |\\operatorname{{Fix}}(k)| = {n_open}$$'

    def _repr_html_(self) -> str:
        opens = self.open_elements()
        preview = ', '.join(html.escape(str(e)) for e in opens[:12])
        if len(opens) > 12:
            preview += f', &hellip; (+{len(opens) - 12} more)'
        return (
            "<div style='border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px; "
            'font-family: system-ui, -apple-system, sans-serif; max-width: 560px; '
            "background-color: #f8fafc;'>"
            "<div style='font-size: 15px; font-weight: bold; color: #0f172a;'>InteriorOperator</div>"
            "<table style='width: 100%; border-collapse: collapse; font-family: monospace; "
            "font-size: 12px; margin-top: 6px;'>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Carrier |P|:</td>"
            f'<td><b>{len(self._poset)}</b></td></tr>'
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Open |Fix(k)|:</td><td><b>{len(opens)}</b></td></tr>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Open elements:</td><td>{preview}</td></tr>"
            '</table></div>'
        )


class GaloisConnection(Generic[A, B]):
    r"""Monotone Galois connection (order-theoretic adjunction) $f \dashv g : P \rightleftarrows Q$.

    Algebraic Signature:
        $\langle P, Q, f, g \rangle$ satisfying $f(a) \le_Q b \iff a \le_P g(b)$ for all $a \in P, b \in Q$

    Carrier:
        Source `FinitePoset[A]`, target `FinitePoset[B]`, and precomputed $O(1)$ lookup tables
        for the lower (left) adjoint $f$ and upper (right) adjoint $g$.

    Operations:
        - `lower(a)` / `upper(b)`: Apply left adjoint $f$ and right adjoint $g$.
        - `dual()`: Dual adjunction $g^{\mathrm{op}} \dashv f^{\mathrm{op}}$ on opposite posets.
        - `compose(other)`: Categorical adjunction composition $(f_2 \circ f_1) \dashv (g_1 \circ g_2)$.
        - `find_adjunction_witness()`: Constructive counterexample $(a, b)$ violating adjunction, or `None`.
        - `closure_operator()` / `interior_operator()`: Induced $g \circ f$ on $P$ and $f \circ g$ on $Q$.

    Properties:
        Order-preserving adjunction; preserves all existing joins (left adjoint) and meets (right adjoint).

    Applications:
        Abstract interpretation, Formal Concept Analysis polarities, algebraic geometry ideal/variety duality,
        and Galois theory.
    """

    __slots__ = (
        '_hash_cache',
        '_lower_idx',
        '_source',
        '_target',
        '_upper_idx',
        '_witness_cache',
        '_witness_computed',
    )

    def __init__(
        self,
        source: FinitePoset[A] | FiniteLattice[A],
        target: FinitePoset[B] | FiniteLattice[B],
        lower: Callable[[A], B],
        upper: Callable[[B], A],
        *,
        validate: bool = True,
    ) -> None:
        r"""Construct a monotone Galois connection $f \dashv g$ between two finite posets.

        Args:
            source: Source `FinitePoset[A]` or `FiniteLattice[A]` ($P$).
            target: Target `FinitePoset[B]` or `FiniteLattice[B]` ($Q$).
            lower: Lower (left) adjoint $f: P \to Q$.
            upper: Upper (right) adjoint $g: Q \to P$.
            validate: If True (default), verify adjunction and raise `ValueError` with counterexample on failure.

        Raises:
            TypeError: If `source` or `target` is not a `FinitePoset` or `FiniteLattice`.
            ValueError: If `lower`/`upper` map outside codomain or adjunction fails when `validate=True`.
        """
        src = _as_poset(source, 'source')
        tgt = _as_poset(target, 'target')
        lower_idx = _tabulate_map(src, tgt, lower, 'lower')
        upper_idx = _tabulate_map(tgt, src, upper, 'upper')
        self._init_internal(src, tgt, lower_idx, upper_idx)
        if validate:
            witness = self.find_adjunction_witness()
            if witness is not None:
                a, b = witness
                raise ValueError(
                    f'Not a valid monotone Galois connection: adjunction fails at ({a!r}, {b!r}) '
                    f'with lower({a!r})={self.lower(a)!r} and upper({b!r})={self.upper(b)!r}.'
                )

    def _init_internal(
        self,
        source: FinitePoset[A],
        target: FinitePoset[B],
        lower_idx: tuple[int, ...],
        upper_idx: tuple[int, ...],
    ) -> None:
        self._source = source
        self._target = target
        self._lower_idx = lower_idx
        self._upper_idx = upper_idx
        self._witness_computed = False
        self._witness_cache: tuple[A, B] | None = None
        self._hash_cache: int | None = None

    @classmethod
    def antitone(
        cls,
        source: FinitePoset[A] | FiniteLattice[A],
        target: FinitePoset[B] | FiniteLattice[B],
        left: Callable[[A], B],
        right: Callable[[B], A],
        *,
        validate: bool = True,
    ) -> GaloisConnection[A, B]:
        r"""Construct an antitone polarity ($a \le_P r(b) \iff b \le_Q l(a)$) on $P$ and $Q^{\mathrm{op}}$."""
        src = _as_poset(source, 'source')
        tgt = _as_poset(target, 'target')
        return cls(src, tgt.dual(), left, right, validate=validate)

    @property
    def source(self) -> FinitePoset[A]:
        """Source poset $P$."""
        return self._source

    @property
    def target(self) -> FinitePoset[B]:
        """Target poset $Q$."""
        return self._target

    def lower(self, a: A) -> B:
        """Evaluate the lower (left) adjoint $f(a)$."""
        ia = self._source._require_index(a)
        return self._target._elements[self._lower_idx[ia]]

    def upper(self, b: B) -> A:
        """Evaluate the upper (right) adjoint $g(b)$."""
        ib = self._target._require_index(b)
        return self._source._elements[self._upper_idx[ib]]

    def find_adjunction_witness(self) -> tuple[A, B] | None:
        r"""Find a pair $(a, b) \in P \times Q$ violating $f(a) \le_Q b \iff a \le_P g(b)$, or `None`.

        Uses the exact characterization *(unit, counit, monotone $f$, monotone $g$)* to check
        in $O(|P| + |Q| + |E_P| + |E_Q|)$ and synthesize an exact counterexample in $O(1)$ on failure.
        """
        if self._witness_computed:
            return self._witness_cache

        s_up = self._source._up_masks
        t_up = self._target._up_masks
        s_elems = self._source._elements
        t_elems = self._target._elements
        l_idx = self._lower_idx
        u_idx = self._upper_idx

        witness: tuple[A, B] | None = None

        # 1. Unit a <= g(f(a)): if violated, (a, f(a)) fails since f(a) <= f(a) is True
        for i, fi in enumerate(l_idx):
            if not ((s_up[i] >> u_idx[fi]) & 1):
                witness = (s_elems[i], t_elems[fi])
                break

        # 2. Counit f(g(b)) <= b: if violated, (g(b), b) fails since g(b) <= g(b) is True
        if witness is None:
            for j, gj in enumerate(u_idx):
                if not ((t_up[l_idx[gj]] >> j) & 1):
                    witness = (s_elems[gj], t_elems[j])
                    break

        # 3. Monotonicity of f over Hasse covers: with unit holding, u <= v <= g(f(v)) gives witness (u, f(v))
        if witness is None:
            mono_f = _first_monotonicity_violation(self._source, self._target, l_idx)
            if mono_f is not None:
                u, v = mono_f
                witness = (u, t_elems[l_idx[self._source._index[v]]])

        # 4. Monotonicity of g over Hasse covers: with counit holding, f(g(x)) <= x <= y gives witness (g(x), y)
        if witness is None:
            mono_g = _first_monotonicity_violation(self._target, self._source, u_idx)
            if mono_g is not None:
                x, y = mono_g
                witness = (s_elems[u_idx[self._target._index[x]]], y)

        self._witness_cache = witness
        self._witness_computed = True
        return witness

    def is_valid(self) -> bool:
        """Return True iff the adjunction equivalence holds for all pairs $(a, b)$."""
        return self.find_adjunction_witness() is None

    def is_galois_insertion(self) -> bool:
        r"""Return True iff valid and $f \circ g = \mathrm{id}_Q$ (surjective lower / injective upper adjoint)."""
        if not self.is_valid():
            return False
        l_idx = self._lower_idx
        return all(l_idx[u_j] == j for j, u_j in enumerate(self._upper_idx))

    def is_galois_coinsertion(self) -> bool:
        r"""Return True iff valid and $g \circ f = \mathrm{id}_P$ (injective lower / surjective upper adjoint)."""
        if not self.is_valid():
            return False
        u_idx = self._upper_idx
        return all(u_idx[l_i] == i for i, l_i in enumerate(self._lower_idx))

    def compose(self, other: GaloisConnection[C, A]) -> GaloisConnection[C, B]:
        r"""Compose Galois connections $(\mathrm{self} \circ \mathrm{other})$: $(f_2 \circ f_1) \dashv (g_1 \circ g_2)$.

        For `other` ($f_1 \dashv g_1 : P \rightleftarrows Q$) and `self` ($f_2 \dashv g_2 : Q \rightleftarrows R$),
        returns the composite adjunction $P \rightleftarrows R$.

        Raises:
            TypeError: If `other` is not a `GaloisConnection`.
            ValueError: If `other.target != self.source`.
        """
        if not isinstance(other, GaloisConnection):
            raise TypeError(f'Expected GaloisConnection, got {type(other).__name__}.')
        if other._target != self._source:
            raise ValueError('Cannot compose GaloisConnections: other.target must equal self.source.')

        s_index = self._source._index
        o_t_elems = other._target._elements
        composed_lower = tuple(self._lower_idx[s_index[o_t_elems[fi]]] for fi in other._lower_idx)

        o_t_index = other._target._index
        s_elems = self._source._elements
        composed_upper = tuple(other._upper_idx[o_t_index[s_elems[gk]]] for gk in self._upper_idx)

        obj = GaloisConnection.__new__(GaloisConnection)
        obj._init_internal(other._source, self._target, composed_lower, composed_upper)
        return obj

    def dual(self) -> GaloisConnection[B, A]:
        r"""Return the dual Galois connection $g^{\mathrm{op}} \dashv f^{\mathrm{op}}$ on opposite posets."""
        obj = GaloisConnection.__new__(GaloisConnection)
        obj._init_internal(
            self._target.dual(),
            self._source.dual(),
            self._upper_idx,
            self._lower_idx,
        )
        return obj

    def closure_operator(self) -> ClosureOperator[A]:
        r"""Return the induced Moore closure operator $c = g \circ f$ on $P$."""
        if not self.is_valid():
            raise ValueError('Cannot derive ClosureOperator from an invalid GaloisConnection.')
        u_idx = self._upper_idx
        c_idx = tuple(u_idx[fi] for fi in self._lower_idx)
        return ClosureOperator._from_idx(self._source, c_idx)

    def interior_operator(self) -> InteriorOperator[B]:
        r"""Return the induced kernel/interior operator $k = f \circ g$ on $Q$."""
        if not self.is_valid():
            raise ValueError('Cannot derive InteriorOperator from an invalid GaloisConnection.')
        l_idx = self._lower_idx
        k_idx = tuple(l_idx[gj] for gj in self._upper_idx)
        return InteriorOperator._from_idx(self._target, k_idx)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, GaloisConnection):
            return NotImplemented
        if self._source != other._source or self._target != other._target:
            return False
        s_elems = self._source._elements
        t_elems = self._target._elements
        return all(t_elems[fi] == other.lower(s_elems[i]) for i, fi in enumerate(self._lower_idx)) and all(
            s_elems[gj] == other.upper(t_elems[j]) for j, gj in enumerate(self._upper_idx)
        )

    def __hash__(self) -> int:
        if self._hash_cache is None:
            s_elems = self._source._elements
            t_elems = self._target._elements
            self._hash_cache = hash(
                (
                    self._source,
                    self._target,
                    frozenset((s_elems[i], t_elems[fi]) for i, fi in enumerate(self._lower_idx)),
                    frozenset((t_elems[j], s_elems[gj]) for j, gj in enumerate(self._upper_idx)),
                )
            )
        return self._hash_cache

    def __repr__(self) -> str:
        return f'GaloisConnection(|P|={len(self._source)}, |Q|={len(self._target)}, valid={self.is_valid()})'

    def _repr_latex_(self) -> str:
        return (
            f'$$f \\dashv g : P \\rightleftarrows Q, \\quad '
            f'|P| = {len(self._source)}, \\quad |Q| = {len(self._target)}$$'
        )

    def _repr_html_(self) -> str:
        valid = self.is_valid()
        insertion = self.is_galois_insertion() if valid else False
        coinsertion = self.is_galois_coinsertion() if valid else False
        badge_bg, badge_fg, badge_txt = (
            ('#dcfce7', '#166534', 'Valid Adjunction') if valid else ('#fee2e2', '#991b1b', 'Invalid')
        )
        badges = [
            f"<span style='display:inline-block;padding:1px 7px;margin:2px 4px 2px 0;"
            f"border-radius:999px;font-size:11px;font-weight:600;background:{badge_bg};color:{badge_fg};'>"
            f'{badge_txt}</span>'
        ]
        if insertion:
            badges.append(
                "<span style='display:inline-block;padding:1px 7px;margin:2px 4px 2px 0;"
                "border-radius:999px;font-size:11px;font-weight:600;background:#dbeafe;color:#1e40af;'>"
                'Galois Insertion</span>'
            )
        if coinsertion:
            badges.append(
                "<span style='display:inline-block;padding:1px 7px;margin:2px 4px 2px 0;"
                "border-radius:999px;font-size:11px;font-weight:600;background:#f3e8ff;color:#6b21a8;'>"
                'Galois Coinsertion</span>'
            )
        return (
            "<div style='border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px; "
            'font-family: system-ui, -apple-system, sans-serif; max-width: 560px; '
            "background-color: #f8fafc;'>"
            "<div style='font-size: 15px; font-weight: bold; color: #0f172a;'>GaloisConnection</div>"
            f"<div style='margin-top:4px;'>{''.join(badges)}</div>"
            "<table style='width: 100%; border-collapse: collapse; font-family: monospace; "
            "font-size: 12px; margin-top: 6px;'>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Source |P|:</td>"
            f'<td><b>{len(self._source)}</b></td></tr>'
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Target |Q|:</td>"
            f'<td><b>{len(self._target)}</b></td></tr>'
            '</table></div>'
        )


def tarski_fixpoints(lattice: FiniteLattice[T], f: Callable[[T], T]) -> FiniteLattice[T]:
    r"""Compute the Knaster-Tarski complete lattice of fixed points $\{x \in L \mid f(x) = x\}$.

    By the Knaster-Tarski Fixed-Point Theorem (1955), the fixed points of any monotone
    endomorphism $f: L \to L$ on a complete lattice form a non-empty complete lattice
    under the inherited order $\le_L$.

    Args:
        lattice: Finite complete lattice $L$.
        f: Monotone endomorphism $f: L \to L$.

    Returns:
        `FiniteLattice[T]` consisting of all fixed points of $f$ ordered by $\le_L$.

    Raises:
        TypeError: If `lattice` is not a `FiniteLattice`.
        ValueError: If `f` maps outside `lattice` or is not monotone.
    """
    f_idx = _validate_monotone_endo(lattice, f)
    fixed_indices = [i for i, fi in enumerate(f_idx) if fi == i]
    return FiniteLattice.from_poset(_subposet_from_indices(lattice.poset, fixed_indices))


def least_fixpoint(lattice: FiniteLattice[T], f: Callable[[T], T]) -> T:
    r"""Return the least fixed point $\mu f = \bigwedge \{x \in L \mid f(x) \le x\}$ via Kleene iteration."""
    f_idx = _validate_monotone_endo(lattice, f)
    cur = lattice._bot_idx
    while f_idx[cur] != cur:
        cur = f_idx[cur]
    return lattice._poset._elements[cur]


def greatest_fixpoint(lattice: FiniteLattice[T], f: Callable[[T], T]) -> T:
    r"""Return the greatest fixed point $\nu f = \bigvee \{x \in L \mid x \le f(x)\}$ via dual Kleene iteration."""
    f_idx = _validate_monotone_endo(lattice, f)
    cur = lattice._top_idx
    while f_idx[cur] != cur:
        cur = f_idx[cur]
    return lattice._poset._elements[cur]
