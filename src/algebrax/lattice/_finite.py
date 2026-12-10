r"""
Immutable finite complete lattices, constructive Birkhoff $M_3$/$N_5$ witness finders,
Birkhoff representation duality, and Dedekind-MacNeille completion.

Algebraic Signatures:
    Finite Lattice:         $\langle L, \vee, \wedge, \bot, \top, \bigvee, \bigwedge \rangle$
    Birkhoff Duality:       $L \cong \mathcal{O}(J(L))$ for every finite distributive lattice $L$
    Dedekind-MacNeille:     $\mathrm{DM}(P) = \{ A \subseteq P \mid (A^u)^l = A \}$
"""

from __future__ import annotations

import html
from collections import deque
from collections.abc import Callable, Hashable, Iterable, Iterator, Sequence
from typing import Any, Generic, TypeVar

from algebrax.algebra._lattice import CompleteLattice
from algebrax.algebra._ring import Ring
from algebrax.converters import make_zero_predicate
from algebrax.lattice._poset import FinitePoset, _compute_down_masks
from algebrax.typing import SparseVector

T = TypeVar('T', bound=Hashable)
V = TypeVar('V')


class FiniteLattice(CompleteLattice[T], Generic[T]):
    r"""Immutable finite complete lattice $(L, \vee, \wedge, \bot, \top)$ satisfying `CompleteLattice`.

    Algebraic Signature:
        $\langle L, \vee, \wedge, \bot, \top, \bigvee, \bigwedge \rangle$

    Carrier:
        Finite sequence of distinct hashable elements `T` backed by a `FinitePoset[T]`
        with $O(1)$ precomputed join and meet lookup tables.

    Operations:
        - `join(a, b)` / `meet(a, b)`: Binary least upper bound $\vee$ and greatest lower bound $\wedge$.
        - `join_all(elements)` / `meet_all(elements)`: Arbitrary supremum $\bigvee S$ and infimum $\bigwedge S$.
        - `bot` / `top`: Global least ($\bot$) and greatest ($\top$) bounds.
        - `dual()`: Order-reversing dual lattice $L^{\mathrm{op}}$.
        - `find_n5_witness()` / `find_m3_witness()`: Constructive Birkhoff forbidden sublattice finders.
        - `birkhoff_dual()`: Join-irreducible poset $J(L)$ for Birkhoff representation duality.

    Properties:
        Complete Lattice, Bounded Lattice; dynamically inspectable for modularity,
        distributivity, complementedness, atomicity, upper semimodularity, and geometricity.

    Applications:
        Subgroup lattices, partition lattices, projective subspace geometries, formal concept analysis,
        non-classical logics, and Rota Möbius combinatorics.
    """

    __slots__ = (
        '_bot_idx',
        '_join_idx',
        '_m3_cache',
        '_m3_computed',
        '_meet_idx',
        '_n5_cache',
        '_n5_computed',
        '_poset',
        '_ranks_cache',
        '_ranks_computed',
        '_top_idx',
    )

    def __init__(self, poset: FinitePoset[T]) -> None:
        """Construct a FiniteLattice from a validated FinitePoset.

        Verifies in $O(n^2)$ time via bitmask lookup tables that every pair of elements
        admits a unique least upper bound (join) and greatest lower bound (meet).

        Args:
            poset: A finite partially ordered set forming a lattice.

        Raises:
            TypeError: If `poset` is not a `FinitePoset`.
            ValueError: If any pair of elements lacks a unique join or meet.
        """
        if not isinstance(poset, FinitePoset):
            raise TypeError(f'Expected FinitePoset, got {type(poset).__name__}.')

        n = poset._n
        up = poset._up_masks
        down = poset._down_masks
        elems = poset._elements

        # For any pair (i, j), k = lub(i, j) iff up[k] == up[i] & up[j],
        # and k = glb(i, j) iff down[k] == down[i] & down[j].
        up_to_idx = {m: idx for idx, m in enumerate(up)}
        down_to_idx = {m: idx for idx, m in enumerate(down)}

        join_idx = [[0] * n for _ in range(n)]
        meet_idx = [[0] * n for _ in range(n)]

        for i in range(n):
            join_idx[i][i] = i
            meet_idx[i][i] = i
            up_i = up[i]
            down_i = down[i]
            for j in range(i + 1, n):
                lub = up_to_idx.get(up_i & up[j])
                if lub is None:
                    raise ValueError(
                        f'Poset is not a lattice: pair ({elems[i]!r}, {elems[j]!r}) has no least upper bound.'
                    )
                glb = down_to_idx.get(down_i & down[j])
                if glb is None:
                    raise ValueError(
                        f'Poset is not a lattice: pair ({elems[i]!r}, {elems[j]!r}) has no greatest lower bound.'
                    )
                join_idx[i][j] = lub
                join_idx[j][i] = lub
                meet_idx[i][j] = glb
                meet_idx[j][i] = glb

        all_mask = (1 << n) - 1
        bot_idx = up_to_idx.get(all_mask)
        top_idx = down_to_idx.get(all_mask)
        if bot_idx is None or top_idx is None:
            raise ValueError('Finite lattice must have unique bot and top elements.')

        self._init_internal(
            poset,
            tuple(tuple(row) for row in join_idx),
            tuple(tuple(row) for row in meet_idx),
            bot_idx,
            top_idx,
        )

    def _init_internal(
        self,
        poset: FinitePoset[T],
        join_idx: tuple[tuple[int, ...], ...],
        meet_idx: tuple[tuple[int, ...], ...],
        bot_idx: int,
        top_idx: int,
    ) -> None:
        self._poset = poset
        self._join_idx = join_idx
        self._meet_idx = meet_idx
        self._bot_idx = bot_idx
        self._top_idx = top_idx
        self._n5_computed = False
        self._n5_cache: tuple[T, T, T, T, T] | None = None
        self._m3_computed = False
        self._m3_cache: tuple[T, T, T, T, T] | None = None
        self._ranks_computed = False
        self._ranks_cache: dict[T, int] | None = None

    @classmethod
    def from_poset(cls, poset: FinitePoset[T]) -> FiniteLattice[T]:
        """Construct a FiniteLattice from an existing FinitePoset."""
        return cls(poset)

    @classmethod
    def from_relations(cls, elements: Sequence[T], relations: Iterable[tuple[T, T]]) -> FiniteLattice[T]:
        """Construct a FiniteLattice from elements and order relations."""
        return cls(FinitePoset.from_relations(elements, relations))

    @classmethod
    def from_covers(cls, elements: Sequence[T], covers: Iterable[tuple[T, T]]) -> FiniteLattice[T]:
        """Construct a FiniteLattice from elements and strict Hasse cover edges."""
        return cls(FinitePoset.from_covers(elements, covers))

    @classmethod
    def from_leq(cls, elements: Sequence[T], leq: Callable[[T, T], bool]) -> FiniteLattice[T]:
        """Construct a FiniteLattice from elements and a partial-order predicate."""
        return cls(FinitePoset.from_leq(elements, leq))

    @property
    def poset(self) -> FinitePoset[T]:
        """Underlying `FinitePoset[T]` of this lattice."""
        return self._poset

    @property
    def elements(self) -> tuple[T, ...]:
        """Ordered tuple of all lattice elements."""
        return self._poset._elements

    @property
    def bot(self) -> T:
        r"""Global bottom element $\bot$."""
        return self._poset._elements[self._bot_idx]

    @property
    def top(self) -> T:
        r"""Global top element $\top$."""
        return self._poset._elements[self._top_idx]

    def __len__(self) -> int:
        return self._poset._n

    def __contains__(self, item: object) -> bool:
        return item in self._poset

    def __iter__(self) -> Iterator[T]:
        return iter(self._poset._elements)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FiniteLattice):
            return NotImplemented
        return self._poset == other._poset

    def __hash__(self) -> int:
        return hash(self._poset)

    def __repr__(self) -> str:
        return f'FiniteLattice(n={len(self)}, bot={self.bot!r}, top={self.top!r})'

    def join(self, a: T, b: T) -> T:
        r"""Return the least upper bound $a \vee b$."""
        ia = self._poset._require_index(a)
        ib = self._poset._require_index(b)
        return self._poset._elements[self._join_idx[ia][ib]]

    def meet(self, a: T, b: T) -> T:
        r"""Return the greatest lower bound $a \wedge b$."""
        ia = self._poset._require_index(a)
        ib = self._poset._require_index(b)
        return self._poset._elements[self._meet_idx[ia][ib]]

    def join_all(self, elements: Iterable[T]) -> T:
        r"""Return the supremum $\bigvee S$ (equals $\bot$ when $S$ is empty)."""
        acc = self._bot_idx
        jm = self._join_idx
        req = self._poset._require_index
        for elem in elements:
            acc = jm[acc][req(elem)]
        return self._poset._elements[acc]

    def meet_all(self, elements: Iterable[T]) -> T:
        r"""Return the infimum $\bigwedge S$ (equals $\top$ when $S$ is empty)."""
        acc = self._top_idx
        mm = self._meet_idx
        req = self._poset._require_index
        for elem in elements:
            acc = mm[acc][req(elem)]
        return self._poset._elements[acc]

    def leq(self, a: T, b: T) -> bool:
        r"""Return True iff $a \le b$."""
        return self._poset.leq(a, b)

    def lt(self, a: T, b: T) -> bool:
        r"""Return True iff $a < b$."""
        return self._poset.lt(a, b)

    def dual(self) -> FiniteLattice[T]:
        r"""Return the order-reversing dual lattice $L^{\mathrm{op}}$.

        Swaps $\vee \leftrightarrow \wedge$ and $\bot \leftrightarrow \top$.
        """
        obj = FiniteLattice.__new__(FiniteLattice)
        obj._init_internal(
            self._poset.dual(),
            self._meet_idx,
            self._join_idx,
            self._top_idx,
            self._bot_idx,
        )
        return obj

    def covers(self) -> tuple[tuple[T, T], ...]:
        """Return Hasse diagram cover edges of the underlying poset."""
        return self._poset.covers()

    def hasse_diagram(self) -> dict[T, tuple[T, ...]]:
        """Return Hasse cover adjacency dictionary of the underlying poset."""
        return self._poset.hasse_diagram()

    def upper_set(self, a: T) -> frozenset[T]:
        r"""Return the principal filter $\uparrow a$."""
        return self._poset.upper_set(a)

    def lower_set(self, a: T) -> frozenset[T]:
        r"""Return the principal ideal $\downarrow a$."""
        return self._poset.lower_set(a)

    def order_ideals(self, *, max_elements: int = 10_000) -> tuple[frozenset[T], ...]:
        r"""Return all down-sets $\mathcal{O}(L)$ of the underlying poset."""
        return self._poset.order_ideals(max_elements=max_elements)

    def zeta_matrix(self) -> dict[T, dict[T, int]]:
        """Return the sparse Rota Zeta matrix of the underlying poset."""
        return self._poset.zeta_matrix()

    def mobius_matrix(self) -> dict[T, dict[T, int]]:
        """Return the sparse Rota Möbius matrix of the underlying poset."""
        return self._poset.mobius_matrix()

    def mobius(self, a: T, b: T) -> int:
        r"""Return the exact integer Rota Möbius value $\mu(a, b)$."""
        return self._poset.mobius(a, b)

    def zeta_transform(self, signal: SparseVector[T, V], ring: Ring[V] | None = None) -> dict[T, V]:
        """Compute the downward Rota Zeta transform over the underlying poset."""
        return self._poset.zeta_transform(signal, ring=ring)

    def mobius_transform(self, spectrum: SparseVector[T, V], ring: Ring[V] | None = None) -> dict[T, V]:
        """Compute exact Rota Möbius inversion over the underlying poset."""
        return self._poset.mobius_transform(spectrum, ring=ring)

    def _op_convolve(
        self,
        f: SparseVector[T, V],
        g: SparseVector[T, V],
        table: tuple[tuple[int, ...], ...],
        ring: Ring[V] | None,
    ) -> dict[T, V]:
        if ring is not None and not isinstance(ring, Ring):
            raise TypeError(f'ring must satisfy Ring protocol, got {type(ring).__name__}.')
        poset = self._poset
        elems = poset._elements

        if ring is None:
            f_entries: list[tuple[int, Any]] = []
            for x, vx in f.items():
                ix = poset._require_index(x)
                if isinstance(vx, bool):
                    raise TypeError(f'f[{x!r}] cannot be bool when ring is None.')
                if vx != 0:
                    f_entries.append((ix, vx))
            g_entries: list[tuple[int, Any]] = []
            for y, vy in g.items():
                iy = poset._require_index(y)
                if isinstance(vy, bool):
                    raise TypeError(f'g[{y!r}] cannot be bool when ring is None.')
                if vy != 0:
                    g_entries.append((iy, vy))
            if not f_entries or not g_entries:
                return {}
            acc: dict[int, Any] = {}
            for ix, vx in f_entries:
                row = table[ix]
                for iy, vy in g_entries:
                    iz = row[iy]
                    prod = vx * vy
                    acc[iz] = prod if iz not in acc else acc[iz] + prod
            return {elems[iz]: val for iz in sorted(acc) if (val := acc[iz]) != 0}

        is_zero = make_zero_predicate(ring)
        add_fn = ring.add
        mul_fn = ring.mul
        zero = ring.zero
        f_ring: list[tuple[int, V]] = []
        for x, vx in f.items():
            ix = poset._require_index(x)
            canon = add_fn(zero, vx)
            if not is_zero(canon):
                f_ring.append((ix, canon))
        g_ring: list[tuple[int, V]] = []
        for y, vy in g.items():
            iy = poset._require_index(y)
            canon = add_fn(zero, vy)
            if not is_zero(canon):
                g_ring.append((iy, canon))
        if not f_ring or not g_ring:
            return {}
        acc_r: dict[int, V] = {}
        for ix, vx in f_ring:
            row = table[ix]
            for iy, vy in g_ring:
                iz = row[iy]
                prod = mul_fn(vx, vy)
                if not is_zero(prod):
                    acc_r[iz] = prod if iz not in acc_r else add_fn(acc_r[iz], prod)
        return {elems[iz]: val for iz in sorted(acc_r) if not is_zero(val := acc_r[iz])}

    def join_convolve(
        self,
        f: SparseVector[T, V],
        g: SparseVector[T, V],
        ring: Ring[V] | None = None,
    ) -> dict[T, V]:
        r"""Compute exact lattice join convolution $(f *_\vee g)(z) = \sum_{x \vee y = z} f(x)\,g(y)$."""
        return self._op_convolve(f, g, self._join_idx, ring)

    def meet_convolve(
        self,
        f: SparseVector[T, V],
        g: SparseVector[T, V],
        ring: Ring[V] | None = None,
    ) -> dict[T, V]:
        r"""Compute exact lattice meet convolution $(f *_\wedge g)(z) = \sum_{x \wedge y = z} f(x)\,g(y)$."""
        return self._op_convolve(f, g, self._meet_idx, ring)

    def atoms(self) -> tuple[T, ...]:
        r"""Return all atoms (elements directly covering $\bot$)."""
        bot = self.bot
        return tuple(v for u, v in self._poset.covers() if u == bot)

    def coatoms(self) -> tuple[T, ...]:
        r"""Return all coatoms (elements directly covered by $\top$)."""
        top = self.top
        return tuple(u for u, v in self._poset.covers() if v == top)

    def join_irreducibles(self) -> tuple[T, ...]:
        r"""Return $J(L)$: elements covering exactly one element in the Hasse diagram."""
        n = self._poset._n
        idx = self._poset._index
        lower_counts = [0] * n
        for _, v in self._poset.covers():
            lower_counts[idx[v]] += 1
        return tuple(self._poset._elements[i] for i in range(n) if lower_counts[i] == 1)

    def meet_irreducibles(self) -> tuple[T, ...]:
        r"""Return $M(L)$: elements covered by exactly one element in the Hasse diagram."""
        n = self._poset._n
        idx = self._poset._index
        upper_counts = [0] * n
        for u, _ in self._poset.covers():
            upper_counts[idx[u]] += 1
        return tuple(self._poset._elements[i] for i in range(n) if upper_counts[i] == 1)

    def complements(self, a: T) -> tuple[T, ...]:
        r"""Return all elements $b \in L$ satisfying $a \vee b = \top$ and $a \wedge b = \bot$."""
        ia = self._poset._require_index(a)
        jm_a = self._join_idx[ia]
        mm_a = self._meet_idx[ia]
        top_idx = self._top_idx
        bot_idx = self._bot_idx
        elems = self._poset._elements
        return tuple(elems[j] for j in range(self._poset._n) if jm_a[j] == top_idx and mm_a[j] == bot_idx)

    def find_n5_witness(self) -> tuple[T, T, T, T, T] | None:
        r"""Constructively search for a Birkhoff pentagon sublattice $N_5$.

        Returns:
            A 5-tuple `(o, a, b, c, i)` forming an exact $N_5$ sublattice with
            $o < a < c < i$, $o < b < i$, $a \vee b = c \vee b = i$, $a \wedge b = c \wedge b = o$,
            and $a \vee (b \wedge c) = a \ne c = (a \vee b) \wedge c$, or `None` if modular.
        """
        if self._n5_computed:
            return self._n5_cache

        n = self._poset._n
        up = self._poset._up_masks
        down = self._poset._down_masks
        jm = self._join_idx
        mm = self._meet_idx
        elems = self._poset._elements
        all_mask = (1 << n) - 1

        witness: tuple[T, T, T, T, T] | None = None
        for a in range(n):
            strict_up_a = up[a] & ~(1 << a)
            comp_a = up[a] | down[a]
            rem_c = strict_up_a
            while rem_c:
                lsb_c = rem_c & -rem_c
                c = lsb_c.bit_length() - 1
                rem_c ^= lsb_c

                # b must be incomparable to both a and c for modularity to fail
                rem_b = all_mask & ~(comp_a | up[c] | down[c])
                while rem_b:
                    lsb_b = rem_b & -rem_b
                    b = lsb_b.bit_length() - 1
                    rem_b ^= lsb_b

                    lhs = jm[a][mm[b][c]]
                    rhs = mm[jm[a][b]][c]
                    if lhs != rhs:
                        o = mm[b][c]
                        i = jm[a][b]
                        witness = (elems[o], elems[lhs], elems[b], elems[rhs], elems[i])
                        break
                if witness is not None:
                    break
            if witness is not None:
                break

        self._n5_cache = witness
        self._n5_computed = True
        return witness

    def find_m3_witness(self) -> tuple[T, T, T, T, T] | None:
        r"""Constructively search for a Birkhoff diamond sublattice $M_3$.

        Returns:
            A 5-tuple `(o, a, b, c, i)` of 5 distinct elements where $\{a, b, c\}$ is an
            antichain with pairwise join $i$ and pairwise meet $o$, or `None` if no $M_3$ exists.
        """
        if self._m3_computed:
            return self._m3_cache

        n = self._poset._n
        up = self._poset._up_masks
        down = self._poset._down_masks
        jm = self._join_idx
        mm = self._meet_idx
        elems = self._poset._elements

        witness: tuple[T, T, T, T, T] | None = None
        for x in range(n):
            comp_x = up[x] | down[x]
            for y in range(x + 1, n):
                if (comp_x >> y) & 1:
                    continue
                i = jm[x][y]
                o = mm[x][y]
                # Any valid z > y must lie strictly in (o, i) and be incomparable to x and y
                z_mask = (up[o] & down[i]) & ~(comp_x | up[y] | down[y])
                z_mask &= ~((1 << (y + 1)) - 1)
                while z_mask:
                    lsb_z = z_mask & -z_mask
                    z = lsb_z.bit_length() - 1
                    z_mask ^= lsb_z
                    if jm[x][z] == i and jm[y][z] == i and mm[x][z] == o and mm[y][z] == o:
                        witness = (elems[o], elems[x], elems[y], elems[z], elems[i])
                        break
                if witness is not None:
                    break
            if witness is not None:
                break

        self._m3_cache = witness
        self._m3_computed = True
        return witness

    def is_modular(self) -> bool:
        r"""Return True iff the lattice is modular (contains no $N_5$ pentagon sublattice)."""
        return self.find_n5_witness() is None

    def is_distributive(self) -> bool:
        r"""Return True iff the lattice is distributive (contains neither $N_5$ nor $M_3$)."""
        return self.find_n5_witness() is None and self.find_m3_witness() is None

    def is_complemented(self) -> bool:
        r"""Return True iff every element $x \in L$ has at least one complement."""
        n = self._poset._n
        jm = self._join_idx
        mm = self._meet_idx
        top_idx = self._top_idx
        bot_idx = self._bot_idx
        for i in range(n):
            jm_i = jm[i]
            mm_i = mm[i]
            if not any(jm_i[j] == top_idx and mm_i[j] == bot_idx for j in range(n)):
                return False
        return True

    def is_atomistic(self) -> bool:
        r"""Return True iff every element is the join of the atoms below it."""
        atom_indices = [self._poset._index[a] for a in self.atoms()]
        up = self._poset._up_masks
        jm = self._join_idx
        bot_idx = self._bot_idx
        for i in range(self._poset._n):
            acc = bot_idx
            for a_idx in atom_indices:
                if (up[a_idx] >> i) & 1:
                    acc = jm[acc][a_idx]
            if acc != i:
                return False
        return True

    def ranks(self) -> dict[T, int] | None:
        r"""Return the rank function $r: L \to \mathbb{Z}_{\ge 0}$ if graded, else `None`."""
        if self._ranks_computed:
            return dict(self._ranks_cache) if self._ranks_cache is not None else None

        adj = self._poset.hasse_diagram()
        r: dict[T, int] = {self.bot: 0}
        queue: deque[T] = deque([self.bot])
        graded = True
        while queue and graded:
            u = queue.popleft()
            next_rank = r[u] + 1
            for v in adj[u]:
                if v in r:
                    if r[v] != next_rank:
                        graded = False
                        break
                else:
                    r[v] = next_rank
                    queue.append(v)

        self._ranks_cache = r if (graded and len(r) == self._poset._n) else None
        self._ranks_computed = True
        return dict(self._ranks_cache) if self._ranks_cache is not None else None

    def is_upper_semimodular(self) -> bool:
        r"""Return True iff graded and rank-submodular: $r(x) + r(y) \ge r(x \vee y) + r(x \wedge y)$."""
        rank_map = self.ranks()
        if rank_map is None:
            return False
        n = self._poset._n
        r = [rank_map[e] for e in self._poset._elements]
        jm = self._join_idx
        mm = self._meet_idx
        for i in range(n):
            ri = r[i]
            jm_i = jm[i]
            mm_i = mm[i]
            for j in range(i + 1, n):
                if ri + r[j] < r[jm_i[j]] + r[mm_i[j]]:
                    return False
        return True

    def is_geometric(self) -> bool:
        r"""Return True iff the finite lattice is geometric (atomistic and upper semimodular)."""
        return self.is_atomistic() and self.is_upper_semimodular()

    def birkhoff_dual(self) -> FinitePoset[T]:
        r"""Return the Birkhoff dual poset $(J(L), \le)$ of join-irreducible elements.

        By Birkhoff's Representation Theorem, $L \cong \mathcal{O}(J(L))$ for every finite
        distributive lattice $L$ with $|L| \ge 2$.

        Raises:
            ValueError: If the lattice is not distributive or has fewer than 2 elements.
        """
        if not self.is_distributive():
            raise ValueError('Birkhoff dual is defined only for distributive lattices.')
        j_elems = self.join_irreducibles()
        if not j_elems:
            raise ValueError('Trivial 1-element lattice has an empty set of join-irreducibles.')
        return FinitePoset.from_leq(j_elems, self.leq)

    def _repr_latex_(self) -> str:
        """Return LaTeX summary of the finite lattice for Jupyter rich display."""
        return (
            f'$$\\langle L, \\vee, \\wedge, \\bot, \\top \\rangle, \\quad |L| = {len(self)}, '
            f'\\quad |E_{{\\text{{Hasse}}}}| = {len(self.covers())}$$'
        )

    def _repr_html_(self) -> str:
        """Return HTML-escaped Hasse summary card for Jupyter rich display."""
        n = len(self)
        covers = self.covers()
        badges: list[str] = [
            "<span style='display:inline-block;padding:1px 7px;margin:2px 4px 2px 0;"
            "border-radius:999px;font-size:11px;font-weight:600;background:#dcfce7;color:#166534;'>"
            'CompleteLattice</span>'
        ]
        if (n <= 64 or self._n5_computed) and self.is_modular():
            badges.append(
                "<span style='display:inline-block;padding:1px 7px;margin:2px 4px 2px 0;"
                "border-radius:999px;font-size:11px;font-weight:600;background:#dbeafe;color:#1e40af;'>"
                'Modular</span>'
            )
        if (n <= 64 or (self._n5_computed and self._m3_computed)) and self.is_distributive():
            badges.append(
                "<span style='display:inline-block;padding:1px 7px;margin:2px 4px 2px 0;"
                "border-radius:999px;font-size:11px;font-weight:600;background:#fef3c7;color:#92400e;'>"
                'Distributive</span>'
            )

        cover_preview = ', '.join(f'{html.escape(str(u))} &lt; {html.escape(str(v))}' for u, v in covers[:12])
        if len(covers) > 12:
            cover_preview += f', &hellip; (+{len(covers) - 12} more)'
        if not cover_preview:
            cover_preview = '<i>trivial 1-element lattice</i>'

        return (
            "<div style='border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px; "
            'font-family: system-ui, -apple-system, sans-serif; max-width: 560px; '
            "background-color: #f8fafc;'>"
            "<div style='font-size: 15px; font-weight: bold; color: #0f172a;'>FiniteLattice</div>"
            f"<div style='margin-top:4px;'>{''.join(badges)}</div>"
            "<table style='width: 100%; border-collapse: collapse; font-family: monospace; "
            "font-size: 12px; margin-top: 6px;'>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Elements:</td><td><b>{n}</b></td></tr>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Bottom (&perp;):</td>"
            f'<td><code>{html.escape(str(self.bot))}</code></td></tr>'
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Top (&top;):</td>"
            f'<td><code>{html.escape(str(self.top))}</code></td></tr>'
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Hasse covers:</td><td><b>{len(covers)}</b></td></tr>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Covers:</td><td>{cover_preview}</td></tr>"
            '</table></div>'
        )


def dedekind_macneille(poset: FinitePoset[T], *, max_elements: int = 1000) -> FiniteLattice[frozenset[T]]:
    r"""Compute the minimal complete lattice completion $\mathrm{DM}(P)$ of any finite poset $P$.

    Enumerates all normal cuts $A = (A^u)^l$ (fixed points of the upper/lower-bounds Galois
    closure operator) via Ganter's lectic NextClosure algorithm and orders them by inclusion.

    Args:
        poset: Arbitrary finite partially ordered set $(P, \le)$.
        max_elements: Guardrail cap on normal cut count $|\mathrm{DM}(P)|$ (default `1000`).

    Returns:
        `FiniteLattice[frozenset[T]]` into which $P$ embeds via $x \mapsto \downarrow x$
        preserving all existing joins and meets.

    Raises:
        TypeError: If `poset` is not a `FinitePoset`.
        ValueError: If `max_elements < 1` or $|\mathrm{DM}(P)|$ exceeds `max_elements`.
    """
    if not isinstance(poset, FinitePoset):
        raise TypeError(f'Expected FinitePoset, got {type(poset).__name__}.')
    if isinstance(max_elements, bool) or not isinstance(max_elements, int) or max_elements < 1:
        raise ValueError(f'max_elements must be a positive integer >= 1, got {max_elements!r}.')

    n = poset._n
    all_mask = (1 << n) - 1
    up = poset._up_masks
    down = poset._down_masks

    def close(mask: int) -> int:
        # Upper bounds A^u
        ub = all_mask
        rem = mask
        while rem:
            lsb = rem & -rem
            ub &= up[lsb.bit_length() - 1]
            rem ^= lsb
        # Lower bounds (A^u)^l
        lb = all_mask
        rem = ub
        while rem:
            lsb = rem & -rem
            lb &= down[lsb.bit_length() - 1]
            rem ^= lsb
        return lb

    # Ganter's NextClosure enumerates every normal cut exactly once
    cur = close(0)
    closed_masks: list[int] = [cur]
    while True:
        nxt: int | None = None
        for i in range(n - 1, -1, -1):
            bit_i = 1 << i
            if not (cur & bit_i):
                prefix = bit_i - 1
                cand = close((cur & prefix) | bit_i)
                if (cand & prefix) == (cur & prefix):
                    nxt = cand
                    break
        if nxt is None:
            break
        closed_masks.append(nxt)
        if len(closed_masks) > max_elements:
            raise ValueError(
                f'Dedekind-MacNeille completion exceeds max_elements={max_elements}. '
                'Pass a larger max_elements to override.'
            )
        cur = nxt

    ordered_masks = tuple(sorted(closed_masks, key=lambda m: (m.bit_count(), m)))
    cuts = tuple(poset._mask_to_frozenset(m) for m in ordered_masks)
    k = len(ordered_masks)
    cut_up = [0] * k
    for i, mi in enumerate(ordered_masks):
        mask = 0
        for j, mj in enumerate(ordered_masks):
            if (mi & mj) == mi:
                mask |= 1 << j
        cut_up[i] = mask
    up_tuple = tuple(cut_up)
    down_tuple = _compute_down_masks(up_tuple)
    return FiniteLattice.from_poset(FinitePoset._from_masks(cuts, up_tuple, down_tuple))
