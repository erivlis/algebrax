r"""
Canonical finite lattice families: chains, power sets, divisor lattices, Birkhoff $M_3$/$N_5$,
set partition lattices $\Pi_n$, subgroup lattices $\operatorname{Sub}(G)$, and finite-field
projective subspace lattices $\operatorname{Subspace}(\mathbb{F}_p^n)$.
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Hashable, Iterable, Sequence
from typing import TypeVar

from algebrax.algebra._field import ModularField
from algebrax.group.finite import FiniteGroup
from algebrax.lattice._finite import FiniteLattice
from algebrax.lattice._poset import FinitePoset, _compute_down_masks

T = TypeVar('T', bound=Hashable)
G = TypeVar('G', bound=Hashable)


def _validate_positive_int(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f'{name} must be a positive integer >= 1, got {value!r}.')
    return value


def _validate_nonnegative_int(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f'{name} must be a non-negative integer >= 0, got {value!r}.')
    return value


def _bell_number(n: int) -> int:
    """Compute the exact Bell number B_n via Bell's triangle."""
    row = [1]
    for _ in range(n):
        nxt = [row[-1]]
        for val in row:
            nxt.append(nxt[-1] + val)
        row = nxt
    return row[0]


def _gaussian_subspace_count(dim: int, p: int) -> int:
    """Compute the total number of subspaces of F_p^dim via q-binomial coefficients."""
    total = 0
    for k in range(dim + 1):
        num = 1
        den = 1
        for i in range(k):
            num *= p ** (dim - i) - 1
            den *= p ** (i + 1) - 1
        total += num // den
    return total


def _inclusion_up_masks(ordered_masks: tuple[int, ...]) -> tuple[int, ...]:
    """Build upper-set bitmasks for distinct subset masks sorted by non-decreasing popcount."""
    k = len(ordered_masks)
    up_list = [0] * k
    for i, mi in enumerate(ordered_masks):
        mask = 1 << i
        for j in range(i + 1, k):
            if (mi & ordered_masks[j]) == mi:
                mask |= 1 << j
        up_list[i] = mask
    return tuple(up_list)


def _projective_line_reps(all_vecs: Sequence[tuple[int, ...]]) -> list[tuple[int, tuple[int, ...]]]:
    """Return (index, vector) pairs for projective line representatives (first nonzero entry == 1)."""
    reps: list[tuple[int, tuple[int, ...]]] = []
    for idx_v, vec in enumerate(all_vecs):
        for coord in vec:
            if coord != 0:
                if coord == 1:
                    reps.append((idx_v, vec))
                break
    return reps


def chain_lattice(n: int) -> FiniteLattice[int]:
    r"""Construct the totally ordered chain lattice $C_n = \{0 < 1 < \dots < n - 1\}$.

    Algebraic Signature:
        $\langle \{0, \dots, n - 1\}, \max, \min, 0, n - 1 \rangle$
    """
    _validate_positive_int(n, 'n')
    elems = tuple(range(n))
    all_mask = (1 << n) - 1
    up = tuple(all_mask & ~((1 << i) - 1) for i in range(n))
    down = tuple((1 << (i + 1)) - 1 for i in range(n))
    return FiniteLattice.from_poset(FinitePoset._from_masks(elems, up, down))


def power_set_lattice(ground: Sequence[T], *, max_elements: int = 1024) -> FiniteLattice[frozenset[T]]:
    r"""Construct the Boolean power-set lattice $(\mathcal{P}(S), \cup, \cap, \emptyset, S)$.

    Algebraic Signature:
        $\langle \mathcal{P}(S), \cup, \cap, \emptyset, S \rangle$
    """
    _validate_positive_int(max_elements, 'max_elements')
    items = tuple(ground)
    if len(set(items)) != len(items):
        raise ValueError('power_set_lattice ground elements must be distinct.')
    m = len(items)
    size = 1 << m
    if size > max_elements:
        raise ValueError(
            f'power_set_lattice on {m} elements produces {size} subsets, exceeding '
            f'max_elements={max_elements}. Pass a larger max_elements to override.'
        )

    masks = tuple(sorted(range(size), key=lambda x: (x.bit_count(), x)))
    subsets = tuple(frozenset(items[i] for i in range(m) if (mask >> i) & 1) for mask in masks)
    up_tuple = _inclusion_up_masks(masks)
    down_tuple = _compute_down_masks(up_tuple)
    return FiniteLattice.from_poset(FinitePoset._from_masks(subsets, up_tuple, down_tuple))


def divisor_lattice(n: int) -> FiniteLattice[int]:
    r"""Construct the distributive divisibility lattice $D_n = (\{d \mid n\}, \operatorname{lcm}, \gcd, 1, n)$.

    Algebraic Signature:
        $\langle D_n, \operatorname{lcm}, \gcd, 1, n \rangle$
    """
    _validate_positive_int(n, 'n')
    small: list[int] = []
    large: list[int] = []
    limit = math.isqrt(n)
    for d in range(1, limit + 1):
        if n % d == 0:
            small.append(d)
            if d * d != n:
                large.append(n // d)
    divs = tuple(small + large[::-1])
    k = len(divs)
    up_list = [0] * k
    for i, a in enumerate(divs):
        mask = 0
        for j, b in enumerate(divs):
            if b % a == 0:
                mask |= 1 << j
        up_list[i] = mask
    up_tuple = tuple(up_list)
    down_tuple = _compute_down_masks(up_tuple)
    return FiniteLattice.from_poset(FinitePoset._from_masks(divs, up_tuple, down_tuple))


def diamond_m3() -> FiniteLattice[str]:
    r"""Construct Birkhoff's 5-element diamond lattice $M_3$ (modular, non-distributive).

    Algebraic Signature:
        $\langle M_3, \vee, \wedge, 0, 1 \rangle$ (minimal modular non-distributive lattice)
    """
    return FiniteLattice.from_covers(
        ('0', 'a', 'b', 'c', '1'),
        (('0', 'a'), ('0', 'b'), ('0', 'c'), ('a', '1'), ('b', '1'), ('c', '1')),
    )


def pentagon_n5() -> FiniteLattice[str]:
    r"""Construct Birkhoff's 5-element pentagon lattice $N_5$ (non-modular, non-distributive).

    Algebraic Signature:
        $\langle N_5, \vee, \wedge, 0, 1 \rangle$ (minimal non-modular lattice)
    """
    return FiniteLattice.from_covers(
        ('0', 'a', 'b', 'c', '1'),
        (('0', 'a'), ('a', 'c'), ('c', '1'), ('0', 'b'), ('b', '1')),
    )


def partition_lattice(
    n: int,
    *,
    max_elements: int = 1000,
) -> FiniteLattice[tuple[frozenset[int], ...]]:
    r"""Construct the geometric set-partition lattice $\Pi_n$ ordered by block refinement.

    Algebraic Signature:
        $\langle \Pi_n, \vee, \wedge, \bot, \top \rangle$ (geometric lattice of cardinality $B_n$)

    Args:
        n: Size of the ground set $\{0, \dots, n - 1\}$ ($n \ge 1$).
        max_elements: Guardrail cap on Bell number $B_n$ (default `1000`, allowing $n \le 7$).

    Raises:
        ValueError: If $n < 1$ or $B_n > \text{max\_elements}$.
    """
    _validate_positive_int(n, 'n')
    _validate_positive_int(max_elements, 'max_elements')
    bell = _bell_number(n)
    if bell > max_elements:
        raise ValueError(
            f'partition_lattice({n}) has Bell number B_{n}={bell} > max_elements={max_elements}. '
            'Pass a larger max_elements to override.'
        )

    def _gen_parts(items: list[int]) -> list[list[list[int]]]:
        if not items:
            return [[]]
        first, rest = items[0], items[1:]
        out: list[list[list[int]]] = []
        for sub in _gen_parts(rest):
            out.append([[first], *sub])
            for idx in range(len(sub)):
                nxt = [list(b) for b in sub]
                nxt[idx] = [first, *nxt[idx]]
                out.append(nxt)
        return out

    # Canonical representation: tuple of frozenset blocks sorted by min(block)
    raw_parts = _gen_parts(list(range(n)))
    canonical_parts = tuple(
        sorted(
            (tuple(sorted((frozenset(b) for b in part), key=min)) for part in raw_parts),
            key=lambda p: (-len(p), tuple(sorted(min(b) for b in p))),
        )
    )

    # Encode each block as (bitmask, min_element) and map each element to its enclosing block mask
    block_reps = tuple(tuple((sum(1 << x for x in block), min(block)) for block in part) for part in canonical_parts)
    elem_to_block: list[tuple[int, ...]] = []
    for reps in block_reps:
        mapping = [0] * n
        for b_mask, _ in reps:
            rem = b_mask
            while rem:
                lsb = rem & -rem
                mapping[lsb.bit_length() - 1] = b_mask
                rem ^= lsb
        elem_to_block.append(tuple(mapping))

    k = len(canonical_parts)
    # canonical_parts is sorted by descending block count; strict refinement requires strictly fewer blocks
    lengths = tuple(len(p) for p in canonical_parts)
    first_shorter = [k] * k
    next_start = k
    for i in range(k - 1, -1, -1):
        if i + 1 < k and lengths[i + 1] < lengths[i]:
            next_start = i + 1
        first_shorter[i] = next_start

    up_list = [0] * k
    for i in range(k):
        bi_reps = block_reps[i]
        mask = 1 << i
        for j in range(first_shorter[i], k):
            e2b = elem_to_block[j]
            if all((bi & e2b[rep]) == bi for bi, rep in bi_reps):
                mask |= 1 << j
        up_list[i] = mask

    up_tuple = tuple(up_list)
    down_tuple = _compute_down_masks(up_tuple)
    return FiniteLattice.from_poset(FinitePoset._from_masks(canonical_parts, up_tuple, down_tuple))


def subgroup_lattice(
    group: FiniteGroup[G],
    *,
    max_elements: int = 1000,
) -> FiniteLattice[frozenset[G]]:
    r"""Construct the subgroup lattice $\operatorname{Sub}(G)$ of a `FiniteGroup[G]` ordered by inclusion.

    Algebraic Signature:
        $\langle \operatorname{Sub}(G), \langle H \cup K \rangle, H \cap K, \{e\}, G \rangle$

    Args:
        group: A concrete `FiniteGroup[G]`.
        max_elements: Guardrail cap on total subgroup count (default `1000`).

    Raises:
        TypeError: If `group` is not a `FiniteGroup`.
        ValueError: If $|\operatorname{Sub}(G)|$ exceeds `max_elements`.
    """
    if not isinstance(group, FiniteGroup):
        raise TypeError(f'Expected FiniteGroup, got {type(group).__name__}.')
    _validate_positive_int(max_elements, 'max_elements')

    elems = group.elements
    n_g = len(elems)
    g_index = {g: i for i, g in enumerate(elems)}
    mul_table = tuple(tuple(g_index[group.mul(elems[i], elems[j])] for j in range(n_g)) for i in range(n_g))
    id_idx = g_index[group.one]

    def close_subgroup(seed_mask: int) -> int:
        cur = seed_mask | (1 << id_idx)
        frontier = cur
        while frontier:
            new_bits = 0
            rem_a = frontier
            while rem_a:
                lsb_a = rem_a & -rem_a
                a = lsb_a.bit_length() - 1
                rem_a ^= lsb_a
                row_a = mul_table[a]
                rem_b = cur
                while rem_b:
                    lsb_b = rem_b & -rem_b
                    b = lsb_b.bit_length() - 1
                    rem_b ^= lsb_b
                    p1 = 1 << row_a[b]
                    p2 = 1 << mul_table[b][a]
                    new_bits |= (p1 | p2) & ~cur
            cur |= new_bits
            frontier = new_bits
        return cur

    # Precompute unique non-trivial cyclic subgroups <g> to accelerate BFS
    trivial_mask = 1 << id_idx
    unique_cyclic = tuple(dict.fromkeys(m for i in range(n_g) if (m := close_subgroup(1 << i)) != trivial_mask))
    seen: set[int] = {trivial_mask}
    queue: deque[int] = deque([trivial_mask])

    while queue:
        sub_mask = queue.popleft()
        for cyc_mask in unique_cyclic:
            if (sub_mask & cyc_mask) != cyc_mask:
                gen_mask = close_subgroup(sub_mask | cyc_mask)
                if gen_mask not in seen:
                    seen.add(gen_mask)
                    if len(seen) > max_elements:
                        raise ValueError(
                            f'Subgroup lattice exceeds max_elements={max_elements}. '
                            'Pass a larger max_elements to override.'
                        )
                    queue.append(gen_mask)

    ordered_masks = tuple(sorted(seen, key=lambda m: (m.bit_count(), m)))
    subgroups = tuple(frozenset(elems[i] for i in range(n_g) if (m >> i) & 1) for m in ordered_masks)
    up_tuple = _inclusion_up_masks(ordered_masks)
    down_tuple = _compute_down_masks(up_tuple)
    return FiniteLattice.from_poset(FinitePoset._from_masks(subgroups, up_tuple, down_tuple))


def subspace_lattice_fq(
    dim: int,
    prime: int,
    *,
    max_elements: int = 1000,
    max_vectors: int = 4096,
) -> FiniteLattice[frozenset[tuple[int, ...]]]:
    r"""Construct the modular geometric lattice of subspaces $\operatorname{Subspace}(\mathbb{F}_p^{d})$.

    Algebraic Signature:
        $\langle \mathcal{L}(\mathbb{F}_p^d), +, \cap, \{0\}, \mathbb{F}_p^d \rangle$

    Uses `algebrax.algebra.ModularField(prime)` for exact finite-field vector arithmetic.

    Args:
        dim: Vector space dimension $d \ge 0$.
        prime: Prime modulus $p$ validated by `ModularField(prime)`.
        max_elements: Guardrail cap on total subspace count (default `1000`).
        max_vectors: Guardrail cap on materialized vector count $p^d$ (default `4096`).

    Raises:
        ValueError: If `dim < 0`, `prime` is not prime, total subspace count exceeds `max_elements`,
            or vector count $p^d$ exceeds `max_vectors`.
    """
    _validate_nonnegative_int(dim, 'dim')
    _validate_positive_int(max_elements, 'max_elements')
    _validate_positive_int(max_vectors, 'max_vectors')
    field = ModularField(prime)

    expected = _gaussian_subspace_count(dim, prime)
    if expected > max_elements:
        raise ValueError(
            f'subspace_lattice_fq(dim={dim}, prime={prime}) has {expected} subspaces > '
            f'max_elements={max_elements}. Pass a larger max_elements to override.'
        )

    total_vecs = prime**dim
    if total_vecs > max_vectors:
        raise ValueError(
            f'subspace_lattice_fq(dim={dim}, prime={prime}) materializes {total_vecs} vectors > '
            f'max_vectors={max_vectors}. Pass a larger max_vectors to override.'
        )

    zero_vec = (0,) * dim
    if dim == 0:
        return FiniteLattice.from_covers((frozenset({zero_vec}),), ())

    def vec_add(u: tuple[int, ...], v: tuple[int, ...]) -> tuple[int, ...]:
        return tuple(field.add(a, b) for a, b in zip(u, v, strict=True))

    def vec_smul(c: int, u: tuple[int, ...]) -> tuple[int, ...]:
        return tuple(field.mul(c, a) for a in u)

    all_vecs: list[tuple[int, ...]] = [()]
    for _ in range(dim):
        all_vecs = [(*v, c) for v in all_vecs for c in range(prime)]
    vec_to_idx = {v: i for i, v in enumerate(all_vecs)}
    proj_reps = _projective_line_reps(all_vecs)

    def span_mask(
        base_vecs: Iterable[tuple[int, ...]], extra: tuple[int, ...]
    ) -> tuple[int, frozenset[tuple[int, ...]]]:
        cur: set[tuple[int, ...]] = set(base_vecs)
        scaled = [vec_smul(c, extra) for c in range(1, prime)]
        nxt = set(cur)
        for u in cur:
            for sv in scaled:
                nxt.add(vec_add(u, sv))
        mask = 0
        for v in nxt:
            mask |= 1 << vec_to_idx[v]
        return mask, frozenset(nxt)

    zero_sub = frozenset({zero_vec})
    zero_mask = 1 << vec_to_idx[zero_vec]
    all_sub = frozenset(all_vecs)
    all_mask = (1 << total_vecs) - 1
    mask_to_sub: dict[int, frozenset[tuple[int, ...]]] = {zero_mask: zero_sub, all_mask: all_sub}
    queue: deque[int] = deque([zero_mask]) if prime < total_vecs else deque()

    while queue:
        cur_mask = queue.popleft()
        cur_sub = mask_to_sub[cur_mask]
        for idx_v, vec in proj_reps:
            if not ((cur_mask >> idx_v) & 1):
                nxt_mask, nxt_sub = span_mask(cur_sub, vec)
                if nxt_mask not in mask_to_sub:
                    mask_to_sub[nxt_mask] = nxt_sub
                    # Hyperplanes (size p^(d-1)) only have full space as a proper superset
                    if len(nxt_sub) * prime < total_vecs:
                        queue.append(nxt_mask)

    ordered_masks = tuple(sorted(mask_to_sub, key=lambda m: (m.bit_count(), m)))
    subspaces = tuple(mask_to_sub[m] for m in ordered_masks)
    up_tuple = _inclusion_up_masks(ordered_masks)
    down_tuple = _compute_down_masks(up_tuple)
    return FiniteLattice.from_poset(FinitePoset._from_masks(subspaces, up_tuple, down_tuple))
