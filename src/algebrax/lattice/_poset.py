r"""
Immutable bitmask-backed finite partially ordered sets, Hasse diagrams, order ideals,
and Rota incidence algebra Zeta/Möbius transforms.

Algebraic Signatures:
    Finite Poset:     $\langle P, \le \rangle$ (reflexive, antisymmetric, transitive)
    Order Ideals:     $\mathcal{O}(P) = \{ I \subseteq P \mid y \in I \land x \le y \implies x \in I \}$
    Incidence Ring:   $\zeta(x, y) = [x \le y], \quad \sum_{x \le z \le y} \zeta(x, z)\mu(z, y) = \delta_{x, y}$
"""

from __future__ import annotations

import html
from collections import deque
from collections.abc import Callable, Hashable, Iterable, Iterator, Sequence
from typing import TYPE_CHECKING, Any, Generic, TypeVar

from algebrax.algebra._ring import Ring
from algebrax.typing import SparseVector

if TYPE_CHECKING:
    from algebrax.lattice._finite import FiniteLattice

T = TypeVar('T', bound=Hashable)
V = TypeVar('V')


def _validate_elements(elements: Sequence[T]) -> tuple[T, ...]:
    """Validate non-empty distinct elements and return an immutable tuple."""
    elems = tuple(elements)
    if not elems:
        raise ValueError('FinitePoset requires at least one element.')
    seen: set[T] = set()
    for elem in elems:
        if elem in seen:
            raise ValueError(f'FinitePoset elements must be distinct; duplicate element {elem!r}.')
        seen.add(elem)
    return elems


def _compute_down_masks(up_masks: Sequence[int]) -> tuple[int, ...]:
    """Transpose upper-set bitmasks into lower-set bitmasks."""
    n = len(up_masks)
    down = [0] * n
    for i, mask in enumerate(up_masks):
        bit_i = 1 << i
        rem = mask
        while rem:
            lsb = rem & -rem
            j = lsb.bit_length() - 1
            down[j] |= bit_i
            rem ^= lsb
    return tuple(down)


def _transitive_closure_and_check_dag(up_masks: list[int], elements: tuple[T, ...]) -> tuple[int, ...]:
    """Compute Warshall bitmask transitive closure and reject antisymmetry cycles."""
    n = len(up_masks)
    for k in range(n):
        bit_k = 1 << k
        mask_k = up_masks[k]
        for i in range(n):
            if up_masks[i] & bit_k:
                up_masks[i] |= mask_k

    for i in range(n):
        strict_up = up_masks[i] & ~(1 << i)
        rem = strict_up
        while rem:
            lsb = rem & -rem
            j = lsb.bit_length() - 1
            if (up_masks[j] >> i) & 1:
                raise ValueError(
                    f'Order relation violates antisymmetry: cycle detected between {elements[i]!r} and {elements[j]!r}.'
                )
            rem ^= lsb

    return tuple(up_masks)


def _ring_int_scale(ring: Ring[V], value: V, factor: int) -> V:
    """Multiply a ring element by an integer scalar using repeated doubling."""
    if factor == 0:
        return ring.zero
    if factor < 0:
        value = ring.neg(value)
        factor = -factor
    acc = ring.zero
    base = value
    while factor > 0:
        if factor & 1:
            acc = ring.add(acc, base)
        factor >>= 1
        if factor > 0:
            base = ring.add(base, base)
    return acc


def _is_ring_zero(ring: Ring[V], value: V) -> bool:
    """Test whether value equals zero in a Ring."""
    is_zero_fn = getattr(ring, 'is_zero', None)
    if callable(is_zero_fn):
        return bool(is_zero_fn(value))
    return bool(value == ring.zero)


class FinitePoset(Generic[T]):
    r"""Immutable bitmask-backed finite partially ordered set $(P, \le)$.

    Algebraic Signature:
        $\langle P, \le \rangle$ with reflexivity, antisymmetry, and transitivity

    Carrier:
        Finite sequence of distinct hashable elements `T` indexed into $\{0, \dots, n - 1\}$
        with packed integer bitmasks for $O(1)$ order comparisons.

    Operations:
        - `leq(a, b)` / `lt(a, b)`: Constant-time bitmask order predicates.
        - `dual()`: Contravariant opposite poset $P^{\mathrm{op}}$.
        - `covers()` / `hasse_diagram()`: Transitive reduction (Hasse cover graph).
        - `order_ideals()` / `order_ideal_lattice()`: Distributive lattice $\mathcal{O}(P)$ of down-sets.
        - `zeta_matrix()` / `mobius_matrix()` / `mobius(a, b)`: Exact Rota incidence matrices.
        - `zeta_transform(signal, ring)` / `mobius_transform(spectrum, ring)`: Exact incidence transforms.

    Properties:
        Reflexive, Antisymmetric, Transitive.

    Applications:
        Hasse diagrams, Rota combinatorics, Birkhoff duality, Alexandroff topologies, incidence algebras.
    """

    __slots__ = (
        '_covers_cache',
        '_down_masks',
        '_elements',
        '_hash_cache',
        '_index',
        '_mobius_cache',
        '_mobius_out_cache',
        '_n',
        '_topo_cache',
        '_up_masks',
    )

    def __init__(self, elements: Sequence[T], relations: Iterable[tuple[T, T]] = ()) -> None:
        r"""Construct a FinitePoset from elements and order pairs via reflexive-transitive closure.

        Args:
            elements: Non-empty sequence of distinct hashable poset elements.
            relations: Iterable of `(a, b)` pairs specifying $a \le b$.

        Raises:
            ValueError: If `elements` is empty, has duplicates, references unknown elements,
                or contains an antisymmetry cycle.
        """
        elems = _validate_elements(elements)
        index = {e: i for i, e in enumerate(elems)}
        n = len(elems)
        up = [1 << i for i in range(n)]
        for u, v in relations:
            if u not in index:
                raise ValueError(f'Relation references unknown element {u!r}.')
            if v not in index:
                raise ValueError(f'Relation references unknown element {v!r}.')
            up[index[u]] |= 1 << index[v]

        up_tuple = _transitive_closure_and_check_dag(up, elems)
        down_tuple = _compute_down_masks(up_tuple)
        self._init_internal(elems, index, up_tuple, down_tuple)

    def _init_internal(
        self,
        elements: tuple[T, ...],
        index: dict[T, int],
        up_masks: tuple[int, ...],
        down_masks: tuple[int, ...],
    ) -> None:
        self._elements = elements
        self._index = index
        self._n = len(elements)
        self._up_masks = up_masks
        self._down_masks = down_masks
        self._covers_cache: tuple[tuple[T, T], ...] | None = None
        self._topo_cache: tuple[int, ...] | None = None
        self._mobius_cache: dict[tuple[int, int], int] | None = None
        self._mobius_out_cache: tuple[tuple[tuple[int, int], ...], ...] | None = None
        self._hash_cache: int | None = None

    @classmethod
    def _from_masks(
        cls,
        elements: tuple[T, ...],
        up_masks: tuple[int, ...],
        down_masks: tuple[int, ...] | None = None,
    ) -> FinitePoset[T]:
        obj = cls.__new__(cls)
        index = {e: i for i, e in enumerate(elements)}
        resolved_down = down_masks if down_masks is not None else _compute_down_masks(up_masks)
        obj._init_internal(elements, index, up_masks, resolved_down)
        return obj

    @classmethod
    def from_relations(cls, elements: Sequence[T], relations: Iterable[tuple[T, T]]) -> FinitePoset[T]:
        r"""Construct a FinitePoset by taking the reflexive-transitive closure of `relations`."""
        return cls(elements, relations)

    @classmethod
    def from_covers(cls, elements: Sequence[T], covers: Iterable[tuple[T, T]]) -> FinitePoset[T]:
        r"""Construct a FinitePoset from strict cover edges `(u, v)` ($u \lessdot v$).

        Raises:
            ValueError: If a self-loop `(u, u)` or directed cycle is encountered.
        """
        elems = _validate_elements(elements)
        index = {e: i for i, e in enumerate(elems)}
        n = len(elems)
        up = [1 << i for i in range(n)]
        for u, v in covers:
            if u not in index:
                raise ValueError(f'Cover edge references unknown element {u!r}.')
            if v not in index:
                raise ValueError(f'Cover edge references unknown element {v!r}.')
            if u == v:
                raise ValueError(f'Cover relation must be strict; self-loop ({u!r}, {v!r}) is invalid.')
            up[index[u]] |= 1 << index[v]

        up_tuple = _transitive_closure_and_check_dag(up, elems)
        down_tuple = _compute_down_masks(up_tuple)
        return cls._from_masks(elems, up_tuple, down_tuple)

    @classmethod
    def from_leq(cls, elements: Sequence[T], leq: Callable[[T, T], bool]) -> FinitePoset[T]:
        r"""Construct a FinitePoset directly from a partial-order predicate `leq(a, b)`.

        Validates reflexivity, antisymmetry, and transitivity across all elements.
        """
        elems = _validate_elements(elements)
        n = len(elems)
        up = [0] * n
        for i in range(n):
            ei = elems[i]
            mask = 0
            for j in range(n):
                if leq(ei, elems[j]):
                    mask |= 1 << j
            if not ((mask >> i) & 1):
                raise ValueError(f'Order predicate violates reflexivity for element {ei!r}.')
            up[i] = mask

        for i in range(n):
            rem = up[i]
            while rem:
                lsb = rem & -rem
                j = lsb.bit_length() - 1
                if i != j and ((up[j] >> i) & 1):
                    raise ValueError(f'Order predicate violates antisymmetry between {elems[i]!r} and {elems[j]!r}.')
                if (up[i] & up[j]) != up[j]:
                    raise ValueError(f'Order predicate violates transitivity via {elems[i]!r} <= {elems[j]!r}.')
                rem ^= lsb

        up_tuple = tuple(up)
        down_tuple = _compute_down_masks(up_tuple)
        return cls._from_masks(elems, up_tuple, down_tuple)

    @property
    def elements(self) -> tuple[T, ...]:
        """Ordered tuple of all poset elements."""
        return self._elements

    def __len__(self) -> int:
        return self._n

    def __contains__(self, item: object) -> bool:
        try:
            return item in self._index
        except TypeError:
            return False

    def __iter__(self) -> Iterator[T]:
        return iter(self._elements)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FinitePoset):
            return NotImplemented
        if self._n != other._n or self._index.keys() != other._index.keys():
            return False
        return all(self.upper_set(x) == other.upper_set(x) for x in self._elements)

    def __hash__(self) -> int:
        if self._hash_cache is None:
            self._hash_cache = hash(frozenset((x, self.upper_set(x)) for x in self._elements))
        return self._hash_cache

    def __repr__(self) -> str:
        return f'FinitePoset(n={self._n}, covers={len(self.covers())})'

    def _require_index(self, element: T) -> int:
        idx = self._index.get(element)
        if idx is None:
            raise ValueError(f'Element {element!r} does not belong to this poset.')
        return idx

    def _mask_to_frozenset(self, mask: int) -> frozenset[T]:
        elems = self._elements
        out: list[T] = []
        rem = mask
        while rem:
            lsb = rem & -rem
            out.append(elems[lsb.bit_length() - 1])
            rem ^= lsb
        return frozenset(out)

    def leq(self, a: T, b: T) -> bool:
        r"""Return True iff $a \le b$ in this poset ($O(1)$ bitmask lookup)."""
        ia = self._require_index(a)
        ib = self._require_index(b)
        return bool((self._up_masks[ia] >> ib) & 1)

    def lt(self, a: T, b: T) -> bool:
        r"""Return True iff $a < b$ ($a \le b$ and $a \ne b$)."""
        ia = self._require_index(a)
        ib = self._require_index(b)
        return ia != ib and bool((self._up_masks[ia] >> ib) & 1)

    def dual(self) -> FinitePoset[T]:
        r"""Return the contravariant opposite poset $P^{\mathrm{op}}$ reversing $\le$ to $\ge$."""
        return FinitePoset._from_masks(self._elements, self._down_masks, self._up_masks)

    def upper_set(self, a: T) -> frozenset[T]:
        r"""Return the principal filter / up-set $\uparrow a = \{x \in P \mid a \le x\}$."""
        return self._mask_to_frozenset(self._up_masks[self._require_index(a)])

    def lower_set(self, a: T) -> frozenset[T]:
        r"""Return the principal ideal / down-set $\downarrow a = \{x \in P \mid x \le a\}$."""
        return self._mask_to_frozenset(self._down_masks[self._require_index(a)])

    def covers(self) -> tuple[tuple[T, T], ...]:
        r"""Return all Hasse diagram cover edges `(a, b)` where $a \lessdot b$."""
        if self._covers_cache is None:
            edges: list[tuple[T, T]] = []
            elems = self._elements
            up = self._up_masks
            down = self._down_masks
            for i in range(self._n):
                strict_up = up[i] & ~(1 << i)
                rem = strict_up
                while rem:
                    lsb = rem & -rem
                    j = lsb.bit_length() - 1
                    strict_down_j = down[j] & ~(1 << j)
                    if (strict_up & strict_down_j) == 0:
                        edges.append((elems[i], elems[j]))
                    rem ^= lsb
            self._covers_cache = tuple(edges)
        return self._covers_cache

    def hasse_diagram(self) -> dict[T, tuple[T, ...]]:
        r"""Return Hasse cover adjacency mapping each element $a$ to elements $b$ covering $a$."""
        adj: dict[T, list[T]] = {e: [] for e in self._elements}
        for u, v in self.covers():
            adj[u].append(v)
        return {k: tuple(vs) for k, vs in adj.items()}

    def minimal_elements(self) -> tuple[T, ...]:
        r"""Return all minimal elements $\{x \in P \mid \nexists y < x\}$."""
        return tuple(self._elements[i] for i in range(self._n) if self._down_masks[i] == (1 << i))

    def maximal_elements(self) -> tuple[T, ...]:
        r"""Return all maximal elements $\{x \in P \mid \nexists y > x\}$."""
        return tuple(self._elements[i] for i in range(self._n) if self._up_masks[i] == (1 << i))

    def _topological_indices(self) -> tuple[int, ...]:
        if self._topo_cache is None:
            indeg = [0] * self._n
            adj: list[list[int]] = [[] for _ in range(self._n)]
            for i in range(self._n):
                strict_up = self._up_masks[i] & ~(1 << i)
                rem = strict_up
                while rem:
                    lsb = rem & -rem
                    j = lsb.bit_length() - 1
                    adj[i].append(j)
                    indeg[j] += 1
                    rem ^= lsb

            queue: deque[int] = deque(i for i in range(self._n) if indeg[i] == 0)
            order: list[int] = []
            while queue:
                u = queue.popleft()
                order.append(u)
                for v in adj[u]:
                    indeg[v] -= 1
                    if indeg[v] == 0:
                        queue.append(v)
            self._topo_cache = tuple(order)
        return self._topo_cache

    def topological_order(self) -> tuple[T, ...]:
        r"""Return a linear extension $(x_0, \dots, x_{n-1})$ compatible with $\le$."""
        return tuple(self._elements[i] for i in self._topological_indices())

    def _order_ideal_masks(self, max_elements: int) -> tuple[int, ...]:
        if isinstance(max_elements, bool) or not isinstance(max_elements, int) or max_elements < 1:
            raise ValueError(f'max_elements must be a positive integer >= 1, got {max_elements!r}.')
        strict_downs = tuple(self._down_masks[i] & ~(1 << i) for i in range(self._n))
        ideals_masks: set[int] = {0}
        queue: deque[int] = deque([0])
        while queue:
            cur = queue.popleft()
            for i in range(self._n):
                bit_i = 1 << i
                if not (cur & bit_i) and (strict_downs[i] & cur) == strict_downs[i]:
                    nxt = cur | bit_i
                    if nxt not in ideals_masks:
                        ideals_masks.add(nxt)
                        if len(ideals_masks) > max_elements:
                            raise ValueError(
                                f'Order ideal enumeration exceeds max_elements={max_elements}. '
                                'Pass a larger max_elements to override.'
                            )
                        queue.append(nxt)
        return tuple(sorted(ideals_masks, key=lambda m: (m.bit_count(), m)))

    def order_ideals(self, *, max_elements: int = 10_000) -> tuple[frozenset[T], ...]:
        r"""Enumerate all down-sets (order ideals) $\mathcal{O}(P)$ of the poset.

        Args:
            max_elements: Guardrail cap on $|\mathcal{O}(P)|$ (default `10_000`).

        Raises:
            ValueError: If $|\mathcal{O}(P)|$ exceeds `max_elements`.
        """
        ordered = self._order_ideal_masks(max_elements)
        return tuple(self._mask_to_frozenset(m) for m in ordered)

    def order_ideal_lattice(self, *, max_elements: int = 1000) -> FiniteLattice[frozenset[T]]:
        r"""Return the distributive lattice $(\mathcal{O}(P), \cup, \cap, \emptyset, P)$ of order ideals.

        Args:
            max_elements: Guardrail cap on $|\mathcal{O}(P)|$ (default `1000`).

        Raises:
            ValueError: If $|\mathcal{O}(P)|$ exceeds `max_elements`.
        """
        from algebrax.lattice._finite import FiniteLattice

        ordered_masks = self._order_ideal_masks(max_elements)
        ideals = tuple(self._mask_to_frozenset(m) for m in ordered_masks)
        k = len(ordered_masks)
        up_list = [0] * k
        for i, mi in enumerate(ordered_masks):
            mask = 0
            for j, mj in enumerate(ordered_masks):
                if (mi & mj) == mi:
                    mask |= 1 << j
            up_list[i] = mask
        up_tuple = tuple(up_list)
        down_tuple = _compute_down_masks(up_tuple)
        ideal_poset = FinitePoset._from_masks(ideals, up_tuple, down_tuple)
        return FiniteLattice.from_poset(ideal_poset)

    def zeta_matrix(self) -> dict[T, dict[T, int]]:
        r"""Return the sparse Rota Zeta incidence matrix $\zeta(x, y) = 1 \iff x \le y$."""
        elems = self._elements
        result: dict[T, dict[T, int]] = {}
        for i, x in enumerate(elems):
            row: dict[T, int] = {}
            rem = self._up_masks[i]
            while rem:
                lsb = rem & -rem
                j = lsb.bit_length() - 1
                row[elems[j]] = 1
                rem ^= lsb
            result[x] = row
        return result

    def _mobius_index_table(self) -> dict[tuple[int, int], int]:
        if self._mobius_cache is None:
            topo = self._topological_indices()
            up = self._up_masks
            down = self._down_masks
            mu: dict[tuple[int, int], int] = {}
            for pos_i, i in enumerate(topo):
                mu[(i, i)] = 1
                up_i = up[i]
                for j in topo[pos_i + 1 :]:
                    if (up_i >> j) & 1:
                        interval_mask = up_i & down[j] & ~(1 << j)
                        total = 0
                        rem = interval_mask
                        while rem:
                            lsb = rem & -rem
                            k = lsb.bit_length() - 1
                            total += mu.get((i, k), 0)
                            rem ^= lsb
                        val = -total
                        if val != 0:
                            mu[(i, j)] = val
            self._mobius_cache = mu
        return self._mobius_cache

    def _mobius_outgoing(self) -> tuple[tuple[tuple[int, int], ...], ...]:
        if self._mobius_out_cache is None:
            rows: list[list[tuple[int, int]]] = [[] for _ in range(self._n)]
            for (i, j), coeff in self._mobius_index_table().items():
                rows[i].append((j, coeff))
            self._mobius_out_cache = tuple(tuple(row) for row in rows)
        return self._mobius_out_cache

    def mobius_matrix(self) -> dict[T, dict[T, int]]:
        r"""Return the sparse Rota Möbius matrix $\mu = \zeta^{-1}$ in the incidence algebra."""
        elems = self._elements
        mu = self._mobius_index_table()
        result: dict[T, dict[T, int]] = {}
        for (i, j), val in mu.items():
            x = elems[i]
            row = result.get(x)
            if row is None:
                row = {}
                result[x] = row
            row[elems[j]] = val
        return result

    def mobius(self, a: T, b: T) -> int:
        r"""Return the exact integer Rota Möbius function value $\mu(a, b)$."""
        ia = self._require_index(a)
        ib = self._require_index(b)
        return self._mobius_index_table().get((ia, ib), 0)

    def zeta_transform(
        self,
        signal: SparseVector[T, V],
        ring: Ring[V] | None = None,
    ) -> dict[T, V]:
        r"""Compute the downward Rota Zeta transform $F(y) = \sum_{x \le y} f(x)$.

        Uses sparse push-forward over the support of `signal`.

        Args:
            signal: Sparse mapping $f: P \to V$ over elements of this poset.
            ring: Optional `Ring[V]` providing algebraic addition and zero; defaults to Python arithmetic.

        Returns:
            Sparse dictionary mapping $y \in P$ to non-zero $F(y)$.
        """
        entries = [(self._require_index(x), val) for x, val in signal.items()]
        elems = self._elements
        up = self._up_masks

        if ring is None:
            acc_map: dict[int, Any] = {}
            for i, val in entries:
                if val == 0:
                    continue
                rem = up[i]
                while rem:
                    lsb = rem & -rem
                    j = lsb.bit_length() - 1
                    acc_map[j] = val if j not in acc_map else acc_map[j] + val
                    rem ^= lsb
            return {elems[j]: acc_map[j] for j in sorted(acc_map) if acc_map[j] != 0}

        acc_ring: dict[int, V] = {}
        add_fn = ring.add
        zero = ring.zero
        for i, val in entries:
            canon = add_fn(zero, val)
            if _is_ring_zero(ring, canon):
                continue
            rem = up[i]
            while rem:
                lsb = rem & -rem
                j = lsb.bit_length() - 1
                acc_ring[j] = canon if j not in acc_ring else add_fn(acc_ring[j], canon)
                rem ^= lsb
        return {elems[j]: acc_ring[j] for j in sorted(acc_ring) if not _is_ring_zero(ring, acc_ring[j])}

    def mobius_transform(
        self,
        spectrum: SparseVector[T, V],
        ring: Ring[V] | None = None,
    ) -> dict[T, V]:
        r"""Compute exact Rota Möbius inversion $f(y) = \sum_{x \le y} \mu(x, y)\, F(x)$.

        Uses sparse push-forward over the support of `spectrum` with cached outgoing $\mu$ rows.

        Args:
            spectrum: Sparse mapping $F: P \to V$ over elements of this poset.
            ring: Optional `Ring[V]` providing algebraic addition, negation, and zero.

        Returns:
            Sparse dictionary recovering non-zero $f(y)$.
        """
        entries = [(self._require_index(x), val) for x, val in spectrum.items()]
        if not entries:
            return {}
        elems = self._elements
        outgoing = self._mobius_outgoing()

        if ring is None:
            acc_map: dict[int, Any] = {}
            for i, val in entries:
                if val == 0:
                    continue
                val_any: Any = val
                for j, coeff in outgoing[i]:
                    if coeff == 1:
                        term = val_any
                    elif coeff == -1:
                        term = -val_any
                    else:
                        term = coeff * val_any
                    acc_map[j] = term if j not in acc_map else acc_map[j] + term
            return {elems[j]: acc_map[j] for j in sorted(acc_map) if acc_map[j] != 0}

        acc_ring: dict[int, V] = {}
        add_fn = ring.add
        zero = ring.zero
        for i, val in entries:
            canon = add_fn(zero, val)
            if _is_ring_zero(ring, canon):
                continue
            for j, coeff in outgoing[i]:
                term_r = _ring_int_scale(ring, canon, coeff)
                acc_ring[j] = term_r if j not in acc_ring else add_fn(acc_ring[j], term_r)
        return {elems[j]: acc_ring[j] for j in sorted(acc_ring) if not _is_ring_zero(ring, acc_ring[j])}

    def _repr_latex_(self) -> str:
        """Return LaTeX summary of the finite poset for Jupyter rich display."""
        return (
            f'$$\\langle P, \\le \\rangle, \\quad |P| = {self._n}, '
            f'\\quad |E_{{\\text{{Hasse}}}}| = {len(self.covers())}$$'
        )

    def _repr_html_(self) -> str:
        """Return HTML-escaped Hasse summary card for Jupyter rich display."""
        covers = self.covers()
        mins = ', '.join(html.escape(str(e)) for e in self.minimal_elements()[:8])
        maxs = ', '.join(html.escape(str(e)) for e in self.maximal_elements()[:8])
        cover_preview = ', '.join(f'{html.escape(str(u))} &lt; {html.escape(str(v))}' for u, v in covers[:12])
        if len(covers) > 12:
            cover_preview += f', &hellip; (+{len(covers) - 12} more)'
        if not cover_preview:
            cover_preview = '<i>antichain (no cover edges)</i>'
        return (
            "<div style='border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px; "
            'font-family: system-ui, -apple-system, sans-serif; max-width: 560px; '
            "background-color: #f8fafc;'>"
            "<div style='font-size: 15px; font-weight: bold; color: #0f172a;'>FinitePoset</div>"
            "<table style='width: 100%; border-collapse: collapse; font-family: monospace; "
            "font-size: 12px; margin-top: 6px;'>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Elements:</td><td><b>{self._n}</b></td></tr>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Hasse covers:</td><td><b>{len(covers)}</b></td></tr>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Minimal:</td><td><code>{mins}</code></td></tr>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Maximal:</td><td><code>{maxs}</code></td></tr>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Covers:</td><td>{cover_preview}</td></tr>"
            '</table></div>'
        )
