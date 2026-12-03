r"""
Finite matroids, Whitney-Rota geometric flat lattices, Rota Möbius characteristic
polynomials, and bivariate Tutte polynomials.

Algebraic Signatures:
    Finite Matroid:          $M = (E, r)$ with $0 \le r(A) \le |A|$, monotonicity, submodularity
    Whitney-Rota Duality:    $M \text{ (simple)} \longleftrightarrow \mathcal{L}(M) \text{ (geometric lattice)}$
    Matroid Duality:         $r_{M^*}(S) = |S| + r_M(E \setminus S) - r_M(E)$
    Characteristic Poly:     $\chi_M(t) = \sum_{F \in \mathcal{L}(M)} \mu(\bot, F)\, t^{r(M) - r(F)}$ (loopless)
    Tutte Polynomial:        $T_M(x, y) = \sum_{A \subseteq E} (x - 1)^{r(E) - r(A)} (y - 1)^{|A| - r(A)}$
"""

from __future__ import annotations

import html
import math
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping, Sequence
from fractions import Fraction
from typing import Any, Generic, TypeVar, overload

from algebrax.algebra._field import Field, ModularField
from algebrax.converters import canonical_sort_keys
from algebrax.lattice._finite import FiniteLattice
from algebrax.lattice._poset import FinitePoset, _compute_down_masks
from algebrax.matrix.eliminate import rank as sparse_matrix_rank
from algebrax.typing import SparseVector

E = TypeVar('E', bound=Hashable)
T = TypeVar('T', bound=Hashable)
R = TypeVar('R', bound=Hashable)
V = TypeVar('V')

_MAX_EXHAUSTIVE_VALIDATION_SIZE = 12
_DEFAULT_MAX_TUTTE_GROUND_SIZE = 18


def _validate_ground(ground: Sequence[E]) -> tuple[E, ...]:
    """Validate distinct hashable ground-set elements and return an immutable tuple."""
    elems = tuple(ground)
    seen: set[E] = set()
    for elem in elems:
        if elem in seen:
            raise ValueError(f'FiniteMatroid ground elements must be distinct; duplicate element {elem!r}.')
        seen.add(elem)
    return elems


def _validate_positive_int(name: str, value: int, *, minimum: int = 1) -> int:
    """Validate an integer bound parameter (rejecting booleans)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f'{name} must be an integer >= {minimum}, got {value!r}.')
    return value


def _check_rank_value(val: Any) -> int:
    """Validate that a rank callback returns a plain non-negative integer."""
    if isinstance(val, bool) or not isinstance(val, int):
        raise TypeError(f'Matroid rank function must return int, got {type(val).__name__}.')
    if val < 0:
        raise ValueError(f'Matroid rank must be non-negative, got {val}.')
    return val


def _is_nan_weight(weight: Any) -> bool:
    """Return True if a scalar edge weight is float/complex NaN."""
    if isinstance(weight, float):
        return math.isnan(weight)
    if isinstance(weight, complex):
        return math.isnan(weight.real) or math.isnan(weight.imag)
    return False


def _extract_undirected_edges(
    adjacency: Mapping[Hashable, Mapping[Hashable, Any]],
) -> tuple[tuple[Hashable, Hashable], ...]:
    """Extract canonical undirected edges (including self-loops) from a sparse adjacency mapping."""
    all_vertices: set[Hashable] = set(adjacency.keys())
    for u, row in adjacency.items():
        if not isinstance(row, Mapping):
            raise TypeError(f'Adjacency row for vertex {u!r} must be a Mapping, got {type(row).__name__}.')
        all_vertices.update(row.keys())
    ordered_vertices = canonical_sort_keys(all_vertices)
    v_index = {v: i for i, v in enumerate(ordered_vertices)}

    edges: list[tuple[Hashable, Hashable]] = []
    seen_pairs: set[tuple[int, int]] = set()
    for u in ordered_vertices:
        row = adjacency.get(u)
        if not row:
            continue
        iu = v_index[u]
        for v in canonical_sort_keys(row.keys()):
            weight = row[v]
            if _is_nan_weight(weight):
                raise ValueError(f'Adjacency weight for edge ({u!r}, {v!r}) cannot be NaN.')
            if weight == 0:
                continue
            iv = v_index[v]
            pair = (iu, iv) if iu <= iv else (iv, iu)
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                edges.append((ordered_vertices[pair[0]], ordered_vertices[pair[1]]))
    return tuple(edges)


def _validate_basis_masks(basis_masks: tuple[int, ...]) -> None:
    """Validate matroid basis axioms: non-empty, equicardinal, and basis exchange."""
    if not basis_masks:
        raise ValueError('Matroid basis collection must be non-empty.')
    expected_rank = basis_masks[0].bit_count()
    for bm in basis_masks[1:]:
        if bm.bit_count() != expected_rank:
            raise ValueError(
                f'All bases must have equal cardinality; found sizes {expected_rank} and {bm.bit_count()}.'
            )

    basis_set = set(basis_masks)
    for b1 in basis_masks:
        for b2 in basis_masks:
            if b1 == b2:
                continue
            only_b1 = b1 & ~b2
            only_b2 = b2 & ~b1
            rem_x = only_b1
            while rem_x:
                bx = rem_x & -rem_x
                rem_x ^= bx
                base_without_x = b1 ^ bx
                found = False
                rem_y = only_b2
                while rem_y:
                    by = rem_y & -rem_y
                    rem_y ^= by
                    if (base_without_x | by) in basis_set:
                        found = True
                        break
                if not found:
                    raise ValueError('Basis collection violates the matroid basis exchange axiom.')


def _validate_circuit_masks(circuit_masks: tuple[int, ...]) -> None:
    """Validate matroid circuit axioms: non-empty circuits, antichain, and circuit elimination."""
    for cm in circuit_masks:
        if cm == 0:
            raise ValueError('The empty set cannot be a matroid circuit.')

    k = len(circuit_masks)
    for i in range(k):
        ci = circuit_masks[i]
        for j in range(i + 1, k):
            cj = circuit_masks[j]
            if (ci & cj) == ci or (ci & cj) == cj:
                raise ValueError('Circuit collection violates incomparability: one circuit contains another.')

    for i in range(k):
        ci = circuit_masks[i]
        for j in range(i + 1, k):
            cj = circuit_masks[j]
            shared = ci & cj
            if not shared:
                continue
            union = ci | cj
            rem = shared
            while rem:
                eb = rem & -rem
                rem ^= eb
                target = union ^ eb
                if not any((ck & target) == ck for ck in circuit_masks):
                    raise ValueError('Circuit collection violates the matroid circuit elimination axiom.')


class FiniteMatroid(Generic[E]):
    r"""Immutable bitmask-backed finite matroid $M = (E, r)$ with Whitney-Rota cryptomorphisms.

    Algebraic Signature:
        $\langle E, r: 2^E \to \mathbb{Z}_{\ge 0} \rangle$ satisfying semicardinality, monotonicity,
        and submodularity $r(A \cup B) + r(A \cap B) \le r(A) + r(B)$

    Carrier:
        Finite sequence of distinct hashable ground elements `E` indexed into $\{0, \dots, |E|-1\}$
        with lazy per-bitmask rank caching.

    Operations:
        - `rank(subset)` / `is_independent(subset)`: Lazy bitmask rank and independence oracle.
        - `is_loop(e)` / `is_coloop(e)` / `is_simple()`: Structural element diagnostics.
        - `closure(subset)` / `is_flat(subset)`: Moore closure operator $\mathrm{cl}_M$ and flat predicate.
        - `bases()` / `circuits()` / `flats()` / `hyperplanes()`: Cryptomorphic family enumerators.
        - `flat_lattice()`: Geometric flat lattice $\mathcal{L}(M)$ (`FiniteLattice[frozenset[E]]`).
        - `dual()` / `delete(e)` / `contract(e)`: Matroid duality $M^*$ and minor operations $M \setminus e, M / e$.
        - `characteristic_polynomial()`: Rota Möbius characteristic polynomial $\chi_M(t)$ as unboxed `dict[int, int]`.
        - `tutte_polynomial()` / `evaluate_tutte(x, y)`: Memoized deletion-contraction Tutte polynomial $T_M(x, y)$.

    Properties:
        Exact, zero-dependency, lazy-cached combinatorial geometry structure.

    Applications:
        Graphic chromatic & flow polynomials, spanning-tree counting, finite-field linear independence,
        projective geometries (Fano / non-Fano), and tropical Bergman fans.
    """

    __slots__ = (
        '_all_mask',
        '_flat_lattice_cache',
        '_flat_masks_cache',
        '_ground',
        '_index',
        '_mask_rank_fn',
        '_n',
        '_rank_cache',
        '_rank_fn',
        '_tutte_cache',
    )

    def __init__(
        self,
        ground: Sequence[E],
        rank_fn: Callable[[frozenset[E]], int],
        *,
        validate: bool = True,
    ) -> None:
        r"""Construct a `FiniteMatroid` from a ground set and rank function $r: 2^E \to \mathbb{Z}_{\ge 0}$.

        Args:
            ground: Sequence of distinct hashable ground elements $E$.
            rank_fn: Callable returning the integer rank $r(A)$ of any `frozenset[E]` subset $A \subseteq E$.
            validate: When `True` (default), exhaustively validates the matroid rank axioms via the
                exact local submodularity characterization (requires $|E| \le 12$). Set `validate=False`
                for larger ground sets when `rank_fn` is known to be valid.

        Raises:
            TypeError: If `rank_fn` is not callable or returns a non-integer.
            ValueError: If `ground` has duplicates, if `validate=True` with $|E| > 12$, or if
                `rank_fn` violates any matroid rank axiom.
        """
        if not callable(rank_fn):
            raise TypeError(f'rank_fn must be callable, got {type(rank_fn).__name__}.')
        elems = _validate_ground(ground)
        self._init_internal(elems, rank_fn=rank_fn, mask_rank_fn=None)
        if validate:
            self._validate_rank_axioms()

    def _init_internal(
        self,
        elems: tuple[E, ...],
        *,
        rank_fn: Callable[[frozenset[E]], int] | None,
        mask_rank_fn: Callable[[int], int] | None,
    ) -> None:
        self._ground = elems
        self._index = {e: i for i, e in enumerate(elems)}
        self._n = len(elems)
        self._all_mask = (1 << self._n) - 1
        self._rank_fn = rank_fn
        self._mask_rank_fn = mask_rank_fn
        self._rank_cache: dict[int, int] = {}
        self._flat_masks_cache: tuple[int, ...] | None = None
        self._flat_lattice_cache: FiniteLattice[frozenset[E]] | None = None
        self._tutte_cache: dict[tuple[int, int], int] | None = None

    @classmethod
    def _from_mask_rank_fn(
        cls,
        ground: Sequence[E],
        mask_rank_fn: Callable[[int], int],
        *,
        validate: bool = False,
    ) -> FiniteMatroid[E]:
        """Internal fast-path constructor operating directly on packed integer bitmasks."""
        elems = _validate_ground(ground)
        obj = cls.__new__(cls)
        obj._init_internal(elems, rank_fn=None, mask_rank_fn=mask_rank_fn)
        if validate:
            obj._validate_rank_axioms()
        return obj

    def _validate_rank_axioms(self) -> None:
        """Verify matroid rank axioms via exact local semicardinality and submodularity."""
        n = self._n
        if n > _MAX_EXHAUSTIVE_VALIDATION_SIZE:
            raise ValueError(
                f'Exhaustive rank axiom validation requires |E| <= {_MAX_EXHAUSTIVE_VALIDATION_SIZE} '
                f'(got {n}); pass validate=False for large ground sets.'
            )
        if self._rank_mask(0) != 0:
            raise ValueError(f'Rank function violates r(emptyset) = 0 (got {self._rank_mask(0)}).')

        total = 1 << n
        for mask in range(total):
            rm = self._rank_mask(mask)
            if rm > mask.bit_count():
                raise ValueError(
                    f'Rank function violates r(A) <= |A| for subset {self._mask_to_frozenset(mask)!r}: '
                    f'r(A)={rm} > |A|={mask.bit_count()}.'
                )
        for mask in range(total):
            rm = self._rank_mask(mask)
            absent_bits: list[int] = [1 << i for i in range(n) if not ((mask >> i) & 1)]
            for bx in absent_bits:
                rx = self._rank_mask(mask | bx)
                if rx < rm or rx > rm + 1:
                    raise ValueError(
                        'Rank function violates unit-increase monotonicity '
                        f'r(A) <= r(A u {{e}}) <= r(A) + 1 (r(A)={rm}, r(A u {{e}})={rx}).'
                    )
            for idx_a, bx in enumerate(absent_bits):
                rx = self._rank_mask(mask | bx)
                for by in absent_bits[idx_a + 1 :]:
                    ry = self._rank_mask(mask | by)
                    rxy = self._rank_mask(mask | bx | by)
                    if rxy + rm > rx + ry:
                        raise ValueError(
                            'Rank function violates submodularity: '
                            f'r(A u {{x, y}}) + r(A) = {rxy + rm} > r(A u {{x}}) + r(A u {{y}}) = {rx + ry}.'
                        )

    @classmethod
    def from_bases(
        cls,
        ground: Sequence[E],
        bases: Iterable[Iterable[E]],
        *,
        validate: bool = True,
    ) -> FiniteMatroid[E]:
        r"""Construct a `FiniteMatroid` from its collection of bases $\mathcal{B}$ (validating exchange axioms).

        Args:
            ground: Sequence of distinct hashable ground elements $E$.
            bases: Non-empty iterable of equicardinal basis subsets satisfying the basis exchange axiom.
            validate: When `True` (default), validates equicardinality and the basis exchange axiom.
                Set `validate=False` for pre-validated large basis collections.

        Raises:
            ValueError: If `bases` is empty, contains unknown elements, or (when `validate=True`)
                has unequal sizes or violates the basis exchange axiom.
        """
        elems = _validate_ground(ground)
        index = {e: i for i, e in enumerate(elems)}
        seen_masks: dict[int, None] = {}
        for basis in bases:
            mask = 0
            for elem in basis:
                if elem not in index:
                    raise ValueError(f'Basis references unknown ground element {elem!r}.')
                mask |= 1 << index[elem]
            seen_masks[mask] = None

        basis_masks = tuple(seen_masks.keys())
        if not basis_masks:
            raise ValueError('Matroid basis collection must be non-empty.')
        if validate:
            _validate_basis_masks(basis_masks)

        def rank_from_bases(mask: int) -> int:
            return max((mask & bm).bit_count() for bm in basis_masks)

        return cls._from_mask_rank_fn(elems, rank_from_bases, validate=False)

    @classmethod
    def from_circuits(
        cls,
        ground: Sequence[E],
        circuits: Iterable[Iterable[E]],
        *,
        validate: bool = True,
    ) -> FiniteMatroid[E]:
        r"""Construct a `FiniteMatroid` from its collection of circuits $\mathcal{C}$ (validating C1-C3).

        Args:
            ground: Sequence of distinct hashable ground elements $E$.
            circuits: Iterable of minimal dependent subsets satisfying non-emptiness,
                incomparability, and the circuit elimination axiom.
            validate: When `True` (default), validates circuit non-emptiness, incomparability,
                and the circuit elimination axiom. Set `validate=False` for pre-validated circuit tables.

        Raises:
            ValueError: If any circuit references unknown elements, or (when `validate=True`)
                is empty, contains another circuit, or violates the circuit elimination axiom.
        """
        elems = _validate_ground(ground)
        index = {e: i for i, e in enumerate(elems)}
        seen_masks: dict[int, None] = {}
        for circuit in circuits:
            mask = 0
            for elem in circuit:
                if elem not in index:
                    raise ValueError(f'Circuit references unknown ground element {elem!r}.')
                mask |= 1 << index[elem]
            seen_masks[mask] = None

        circuit_masks = tuple(seen_masks.keys())
        if validate:
            _validate_circuit_masks(circuit_masks)

        def rank_from_circuits(mask: int) -> int:
            # By matroid greedy optimality, every maximal independent subset of A has cardinality r(A).
            indep = 0
            rem = mask
            while rem:
                bit = rem & -rem
                rem ^= bit
                cand = indep | bit
                if not any((cm & cand) == cm for cm in circuit_masks):
                    indep = cand
            return indep.bit_count()

        return cls._from_mask_rank_fn(elems, rank_from_circuits, validate=False)

    @property
    def ground(self) -> tuple[E, ...]:
        """Immutable tuple of ground-set elements $E$."""
        return self._ground

    def __len__(self) -> int:
        return self._n

    def __contains__(self, item: object) -> bool:
        try:
            return item in self._index
        except TypeError:
            return False

    def __iter__(self) -> Iterator[E]:
        return iter(self._ground)

    def __repr__(self) -> str:
        return f'FiniteMatroid(|E|={self._n}, rank={self.rank()})'

    def _require_index(self, element: E) -> int:
        idx = self._index.get(element)
        if idx is None:
            raise ValueError(f'Element {element!r} is not in the matroid ground set.')
        return idx

    def _subset_to_mask(self, subset: Iterable[E]) -> int:
        mask = 0
        req = self._require_index
        for elem in subset:
            mask |= 1 << req(elem)
        return mask

    def _mask_to_frozenset(self, mask: int) -> frozenset[E]:
        elems = self._ground
        out: list[E] = []
        rem = mask
        while rem:
            lsb = rem & -rem
            out.append(elems[lsb.bit_length() - 1])
            rem ^= lsb
        return frozenset(out)

    def _raw_rank_mask(self, mask: int) -> int:
        """Evaluate raw integer rank without enforcing non-negativity (used by verification oracles)."""
        cached = self._rank_cache.get(mask)
        if cached is not None:
            return cached
        if self._mask_rank_fn is not None:
            val: Any = self._mask_rank_fn(mask)
        else:
            assert self._rank_fn is not None
            val = self._rank_fn(self._mask_to_frozenset(mask))
        if isinstance(val, bool) or not isinstance(val, int):
            raise TypeError(f'Matroid rank function must return int, got {type(val).__name__}.')
        return val

    def _rank_mask(self, mask: int) -> int:
        cached = self._rank_cache.get(mask)
        if cached is not None:
            return cached
        if self._mask_rank_fn is not None:
            val = _check_rank_value(self._mask_rank_fn(mask))
        else:
            assert self._rank_fn is not None
            val = _check_rank_value(self._rank_fn(self._mask_to_frozenset(mask)))
        self._rank_cache[mask] = val
        return val

    def _closure_mask(self, mask: int) -> int:
        r = self._rank_mask(mask)
        closed = mask
        for i in range(self._n):
            bit = 1 << i
            if not (closed & bit) and self._rank_mask(mask | bit) == r:
                closed |= bit
        return closed

    def rank(self, subset: Iterable[E] | None = None) -> int:
        r"""Return the rank $r(A)$ of `subset`, or the full matroid rank $r(E)$ when `subset is None`."""
        if subset is None:
            return self._rank_mask(self._all_mask)
        return self._rank_mask(self._subset_to_mask(subset))

    def is_independent(self, subset: Iterable[E]) -> bool:
        r"""Return `True` iff `subset` is independent ($r(A) = |A|$)."""
        mask = self._subset_to_mask(subset)
        return self._rank_mask(mask) == mask.bit_count()

    def is_loop(self, element: E) -> bool:
        r"""Return `True` iff `element` is a loop ($r(\{e\}) = 0$)."""
        bit = 1 << self._require_index(element)
        return self._rank_mask(bit) == 0

    def is_coloop(self, element: E) -> bool:
        r"""Return `True` iff `element` is a coloop / isthmus ($r(E \setminus \{e\}) < r(E)$)."""
        bit = 1 << self._require_index(element)
        return self._rank_mask(self._all_mask ^ bit) < self._rank_mask(self._all_mask)

    def is_simple(self) -> bool:
        r"""Return `True` iff the matroid has no loops ($r(\{e\}) = 1$) and no parallel elements ($r(\{e, f\}) = 2$)."""
        n = self._n
        for i in range(n):
            bi = 1 << i
            if self._rank_mask(bi) != 1:
                return False
            for j in range(i + 1, n):
                if self._rank_mask(bi | (1 << j)) != 2:
                    return False
        return True

    def closure(self, subset: Iterable[E]) -> frozenset[E]:
        r"""Return the closure (span) $\mathrm{cl}(A) = \{ e \in E \mid r(A \cup \{e\}) = r(A) \}$."""
        return self._mask_to_frozenset(self._closure_mask(self._subset_to_mask(subset)))

    def is_flat(self, subset: Iterable[E]) -> bool:
        r"""Return `True` iff `subset` is closed under matroid closure ($\mathrm{cl}(A) = A$)."""
        mask = self._subset_to_mask(subset)
        return self._closure_mask(mask) == mask

    def bases(self, *, max_bases: int = 100_000) -> tuple[frozenset[E], ...]:
        r"""Return all bases (maximal independent subsets of size $r(M)$)."""
        _validate_positive_int('max_bases', max_bases)
        full_rank = self._rank_mask(self._all_mask)
        if full_rank == 0:
            return (frozenset(),)

        n = self._n
        all_mask = self._all_mask
        rank_mask = self._rank_mask
        found: list[int] = []

        def dfs(start: int, cur_mask: int, cur_rank: int) -> None:
            if cur_rank == full_rank:
                found.append(cur_mask)
                if len(found) > max_bases:
                    raise ValueError(
                        f'Matroid basis enumeration exceeds max_bases={max_bases}. Pass a larger max_bases to override.'
                    )
                return
            needed = full_rank - cur_rank
            if n - start < needed:
                return
            rem_mask = all_mask ^ ((1 << start) - 1)
            if rank_mask(cur_mask | rem_mask) < full_rank:
                return
            for i in range(start, n - needed + 1):
                nxt = cur_mask | (1 << i)
                if rank_mask(nxt) == cur_rank + 1:
                    dfs(i + 1, nxt, cur_rank + 1)

        dfs(0, 0, 0)
        return tuple(self._mask_to_frozenset(m) for m in found)

    def circuits(self, *, max_circuits: int = 100_000) -> tuple[frozenset[E], ...]:
        r"""Return all circuits (minimal dependent subsets of $E$)."""
        _validate_positive_int('max_circuits', max_circuits)
        n = self._n
        rank_mask = self._rank_mask
        found: list[int] = []

        def is_minimal_dependent(cand_mask: int, indep_mask: int, dep_rank: int) -> bool:
            rem = indep_mask
            while rem:
                bit = rem & -rem
                rem ^= bit
                if rank_mask(cand_mask ^ bit) != dep_rank:
                    return False
            return True

        def dfs(start: int, indep_mask: int, cur_rank: int) -> None:
            for i in range(start, n):
                cand = indep_mask | (1 << i)
                r_cand = rank_mask(cand)
                if r_cand == cur_rank:
                    if is_minimal_dependent(cand, indep_mask, cur_rank):
                        found.append(cand)
                        if len(found) > max_circuits:
                            raise ValueError(
                                f'Matroid circuit enumeration exceeds max_circuits={max_circuits}. '
                                'Pass a larger max_circuits to override.'
                            )
                else:
                    dfs(i + 1, cand, cur_rank + 1)

        dfs(0, 0, 0)
        found.sort(key=lambda m: (m.bit_count(), m))
        return tuple(self._mask_to_frozenset(m) for m in found)

    def _flat_masks(self, *, max_flats: int = 10_000) -> tuple[int, ...]:
        """Enumerate all flat bitmasks via Ganter's lectic NextClosure over the matroid closure operator."""
        _validate_positive_int('max_flats', max_flats)
        if self._flat_masks_cache is not None:
            if len(self._flat_masks_cache) > max_flats:
                raise ValueError(
                    f'Matroid flat enumeration exceeds max_flats={max_flats}. Pass a larger max_flats to override.'
                )
            return self._flat_masks_cache

        n = self._n
        cur = self._closure_mask(0)
        masks: list[int] = [cur]

        while True:
            nxt: int | None = None
            for i in range(n - 1, -1, -1):
                bit_i = 1 << i
                if not (cur & bit_i):
                    prefix = bit_i - 1
                    cand = self._closure_mask((cur & prefix) | bit_i)
                    if (cand & prefix) == (cur & prefix):
                        nxt = cand
                        break
            if nxt is None:
                break
            masks.append(nxt)
            if len(masks) > max_flats:
                raise ValueError(
                    f'Matroid flat enumeration exceeds max_flats={max_flats}. Pass a larger max_flats to override.'
                )
            cur = nxt

        masks.sort(key=lambda m: (self._rank_mask(m), m.bit_count(), m))
        result = tuple(masks)
        self._flat_masks_cache = result
        return result

    def flats(self, *, max_flats: int = 10_000) -> tuple[frozenset[E], ...]:
        r"""Return all flats (closed subsets $F = \mathrm{cl}(F)$) ordered by rank and cardinality."""
        return tuple(self._mask_to_frozenset(m) for m in self._flat_masks(max_flats=max_flats))

    def hyperplanes(self, *, max_flats: int = 10_000) -> tuple[frozenset[E], ...]:
        r"""Return all hyperplanes (maximal proper flats of rank $r(M) - 1$)."""
        _validate_positive_int('max_flats', max_flats)
        full_rank = self._rank_mask(self._all_mask)
        if full_rank == 0:
            return ()
        target = full_rank - 1
        return tuple(
            self._mask_to_frozenset(m) for m in self._flat_masks(max_flats=max_flats) if self._rank_mask(m) == target
        )

    def flat_lattice(self, *, max_flats: int = 10_000) -> FiniteLattice[frozenset[E]]:
        r"""Return the geometric lattice of flats $\mathcal{L}(M)$ ordered by subset inclusion."""
        _validate_positive_int('max_flats', max_flats)
        if self._flat_lattice_cache is not None:
            if len(self._flat_lattice_cache) > max_flats:
                raise ValueError(
                    f'Matroid flat enumeration exceeds max_flats={max_flats}. Pass a larger max_flats to override.'
                )
            return self._flat_lattice_cache
        ordered_masks = self._flat_masks(max_flats=max_flats)
        flat_sets = tuple(self._mask_to_frozenset(m) for m in ordered_masks)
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
        lat = FiniteLattice.from_poset(FinitePoset._from_masks(flat_sets, up_tuple, down_tuple))
        self._flat_lattice_cache = lat
        return lat

    def dual(self) -> FiniteMatroid[E]:
        r"""Return the dual matroid $M^*$ with rank $r_{M^*}(S) = |S| + r_M(E \setminus S) - r_M(E)$."""
        all_mask = self._all_mask
        full_rank = self._rank_mask(all_mask)
        parent_rank = self._rank_mask

        def dual_rank(mask: int) -> int:
            return mask.bit_count() + parent_rank(all_mask ^ mask) - full_rank

        return FiniteMatroid._from_mask_rank_fn(self._ground, dual_rank, validate=False)

    def _minor_bit_map(self, element: E) -> tuple[tuple[E, ...], tuple[int, ...], int]:
        """Compute ground tuple, parent bit mapping, and removed element bit for delete/contract."""
        idx = self._require_index(element)
        new_ground = self._ground[:idx] + self._ground[idx + 1 :]
        parent_bits = tuple(1 << i for i in range(self._n) if i != idx)
        return new_ground, parent_bits, 1 << idx

    def delete(self, element: E) -> FiniteMatroid[E]:
        r"""Return the deletion minor $M \setminus e$ on $E \setminus \{e\}$."""
        new_ground, parent_bits, _ = self._minor_bit_map(element)
        parent_rank = self._rank_mask

        def del_rank(mask: int) -> int:
            lifted = 0
            rem = mask
            while rem:
                lsb = rem & -rem
                lifted |= parent_bits[lsb.bit_length() - 1]
                rem ^= lsb
            return parent_rank(lifted)

        return FiniteMatroid._from_mask_rank_fn(new_ground, del_rank, validate=False)

    def contract(self, element: E) -> FiniteMatroid[E]:
        r"""Return the contraction minor $M / e$ with rank $r_{M / e}(A) = r_M(A \cup \{e\}) - r_M(\{e\})$."""
        new_ground, parent_bits, e_bit = self._minor_bit_map(element)
        parent_rank = self._rank_mask
        r_e = parent_rank(e_bit)

        def con_rank(mask: int) -> int:
            lifted = e_bit
            rem = mask
            while rem:
                lsb = rem & -rem
                lifted |= parent_bits[lsb.bit_length() - 1]
                rem ^= lsb
            return parent_rank(lifted) - r_e

        return FiniteMatroid._from_mask_rank_fn(new_ground, con_rank, validate=False)

    def characteristic_polynomial(self, *, max_flats: int = 10_000) -> dict[int, int]:
        r"""Compute the exact characteristic polynomial $\chi_M(t)$ via Rota Möbius inversion.

        Returns an unboxed sparse univariate polynomial `dict[int, int]` mapping degree $k \mapsto c_k$
        with zero terms omitted. If $M$ contains a loop, $\chi_M(t) \equiv 0$ (returned as `{}`).
        """
        if self._closure_mask(0) != 0:
            return {}
        lat = self.flat_lattice(max_flats=max_flats)
        mu_row = lat.mobius_matrix().get(lat.bot, {})
        full_rank = self._rank_mask(self._all_mask)
        poly: dict[int, int] = {}
        for flat, coeff in mu_row.items():
            if coeff != 0:
                deg = full_rank - self.rank(flat)
                poly[deg] = poly.get(deg, 0) + coeff
        return {deg: c for deg, c in sorted(poly.items(), reverse=True) if c != 0}

    def tutte_polynomial(
        self,
        *,
        allow_large: bool = False,
        max_ground_size: int = _DEFAULT_MAX_TUTTE_GROUND_SIZE,
    ) -> dict[tuple[int, int], int]:
        r"""Compute the bivariate Tutte polynomial $T_M(x, y)$ via memoized deletion-contraction.

        Returns an unboxed sparse bivariate polynomial `dict[tuple[int, int], int]` mapping
        exponents `(i, j)` to exact non-zero integer coefficients of $x^i y^j$.

        Args:
            allow_large: When `True`, bypasses the `max_ground_size` exponential-complexity guard.
            max_ground_size: Default ground-set cardinality guardrail (default `18`).

        Raises:
            ValueError: If $|E| > \text{max\_ground\_size}$ and `allow_large` is `False`.
        """
        _validate_positive_int('max_ground_size', max_ground_size, minimum=0)
        if not allow_large and self._n > max_ground_size:
            raise ValueError(
                f'tutte_polynomial() refused for |E|={self._n} > max_ground_size={max_ground_size}. '
                'Pass allow_large=True or increase max_ground_size to override.'
            )
        if self._tutte_cache is not None:
            return dict(self._tutte_cache)

        rank_mask = self._rank_mask
        memo: dict[tuple[int, int], dict[tuple[int, int], int]] = {}

        def solve(avail: int, contracted: int) -> dict[tuple[int, int], int]:
            if avail == 0:
                return {(0, 0): 1}
            key = (avail, contracted)
            cached = memo.get(key)
            if cached is not None:
                return cached

            r_c = rank_mask(contracted)
            r_all = rank_mask(avail | contracted)
            avail_count = avail.bit_count()
            if r_all == r_c:
                res = {(0, avail_count): 1}
                memo[key] = res
                return res
            if r_all - r_c == avail_count:
                res = {(avail_count, 0): 1}
                memo[key] = res
                return res

            loops = 0
            coloops = 0
            reduced = 0
            rem = avail
            while rem:
                bit = rem & -rem
                rem ^= bit
                if rank_mask(contracted | bit) == r_c:
                    loops += 1
                elif rank_mask((avail ^ bit) | contracted) < r_all:
                    coloops += 1
                else:
                    reduced |= bit

            if loops or coloops:
                sub = solve(reduced, contracted) if reduced else {(0, 0): 1}
                shifted = {(i + coloops, j + loops): c for (i, j), c in sub.items()}
                memo[key] = shifted
                return shifted

            e_bit = avail & -avail
            rest = avail ^ e_bit
            p_del = solve(rest, contracted)
            p_con = solve(rest, contracted | e_bit)
            merged = dict(p_del)
            for exp, coeff in p_con.items():
                new_val = merged.get(exp, 0) + coeff
                if new_val:
                    merged[exp] = new_val
                else:
                    merged.pop(exp, None)
            memo[key] = merged
            return merged

        raw = solve(self._all_mask, 0)
        ordered = {k: v for k, v in sorted(raw.items()) if v != 0}
        self._tutte_cache = ordered
        return dict(ordered)

    @overload
    def evaluate_tutte(
        self,
        x: int,
        y: int,
        *,
        allow_large: bool = ...,
        max_ground_size: int = ...,
    ) -> int: ...

    @overload
    def evaluate_tutte(
        self,
        x: Fraction,
        y: int | Fraction,
        *,
        allow_large: bool = ...,
        max_ground_size: int = ...,
    ) -> Fraction: ...

    @overload
    def evaluate_tutte(
        self,
        x: int | Fraction,
        y: Fraction,
        *,
        allow_large: bool = ...,
        max_ground_size: int = ...,
    ) -> Fraction: ...

    @overload
    def evaluate_tutte(
        self,
        x: int | Fraction,
        y: int | Fraction,
        *,
        allow_large: bool = ...,
        max_ground_size: int = ...,
    ) -> int | Fraction: ...

    def evaluate_tutte(
        self,
        x: int | Fraction,
        y: int | Fraction,
        *,
        allow_large: bool = False,
        max_ground_size: int = _DEFAULT_MAX_TUTTE_GROUND_SIZE,
    ) -> int | Fraction:
        r"""Evaluate $T_M(x, y)$ exactly over `int` or `Fraction`."""
        if isinstance(x, bool) or not isinstance(x, (int, Fraction)):
            raise TypeError(f'x must be int or Fraction, got {type(x).__name__}.')
        if isinstance(y, bool) or not isinstance(y, (int, Fraction)):
            raise TypeError(f'y must be int or Fraction, got {type(y).__name__}.')
        poly = self.tutte_polynomial(allow_large=allow_large, max_ground_size=max_ground_size)
        if isinstance(x, Fraction) or isinstance(y, Fraction):
            xf = Fraction(x)
            yf = Fraction(y)
            total_f = Fraction(0)
            for (i, j), coeff in poly.items():
                total_f += coeff * (xf**i) * (yf**j)
            return total_f
        total_i = 0
        for (i, j), coeff in poly.items():
            total_i += coeff * (x**i) * (y**j)
        return total_i

    def _repr_latex_(self) -> str:
        """Return LaTeX summary of the finite matroid for Jupyter rich display."""
        return f'$$M = (E, r), \\quad |E| = {self._n}, \\quad r(M) = {self.rank()}$$'

    def _repr_html_(self) -> str:
        """Return HTML-escaped summary card for Jupyter rich display."""
        full_rank = self.rank()
        simple_badge = 'Simple' if self._n <= 32 and self.is_simple() else None
        badges = [
            "<span style='display:inline-block;padding:1px 7px;margin:2px 4px 2px 0;"
            "border-radius:999px;font-size:11px;font-weight:600;background:#dcfce7;color:#166534;'>"
            'FiniteMatroid</span>'
        ]
        if simple_badge:
            badges.append(
                "<span style='display:inline-block;padding:1px 7px;margin:2px 4px 2px 0;"
                "border-radius:999px;font-size:11px;font-weight:600;background:#dbeafe;color:#1e40af;'>"
                'Simple</span>'
            )
        preview = ', '.join(html.escape(repr(e)) for e in self._ground[:12])
        if self._n > 12:
            preview += f', &hellip; (+{self._n - 12} more)'
        if not preview:
            preview = '<i>&empty;</i>'
        return (
            "<div style='border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px; "
            'font-family: system-ui, -apple-system, sans-serif; max-width: 560px; '
            "background-color: #f8fafc;'>"
            "<div style='font-size: 15px; font-weight: bold; color: #0f172a;'>FiniteMatroid</div>"
            f"<div style='margin-top:4px;'>{''.join(badges)}</div>"
            "<table style='width: 100%; border-collapse: collapse; font-family: monospace; "
            "font-size: 12px; margin-top: 6px;'>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>|E|:</td><td><b>{self._n}</b></td></tr>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Rank r(M):</td><td><b>{full_rank}</b></td></tr>"
            f"<tr><td style='color:#64748b;padding:2px 8px 2px 0;'>Ground E:</td><td>{preview}</td></tr>"
            '</table></div>'
        )


def uniform_matroid(r: int, n: int) -> FiniteMatroid[int]:
    r"""Construct the uniform matroid $U_{r, n}$ of rank $r$ on ground set $\{0, \dots, n - 1\}$.

    Every subset $A \subseteq \{0, \dots, n - 1\}$ has rank $r(A) = \min(|A|, r)$.

    Args:
        r: Rank ($0 \le r \le n$).
        n: Ground-set cardinality ($n \ge 0$).

    Raises:
        ValueError: If $r$ or $n$ is not an integer or does not satisfy $0 \le r \le n$.
    """
    _validate_positive_int('n', n, minimum=0)
    _validate_positive_int('r', r, minimum=0)
    if r > n:
        raise ValueError(f'Uniform matroid U_(r, n) requires 0 <= r <= n, got r={r}, n={n}.')
    return FiniteMatroid._from_mask_rank_fn(tuple(range(n)), lambda mask: min(mask.bit_count(), r), validate=False)


def graphic_matroid(
    edges: Sequence[tuple[Hashable, Hashable]] | Mapping[Hashable, Mapping[Hashable, Any]],
) -> FiniteMatroid[int]:
    r"""Construct the cycle (graphic) matroid $M(G)$ of an undirected multigraph or sparse adjacency matrix.

    Edges are indexed $0, \dots, |E| - 1$ as the matroid ground set. Supports parallel edges
    and self-loops when passed as a sequence of `(u, v)` endpoint pairs, or extracts canonical
    undirected edges from a sparse adjacency mapping `SparseMatrix`.

    Args:
        edges: Sequence of `(u, v)` edge endpoint pairs, or a sparse adjacency `Mapping[V, Mapping[V, Any]]`.

    Returns:
        `FiniteMatroid[int]` with rank $r(A) = |V| - c(V, A)$.
    """
    if isinstance(edges, Mapping):
        edge_list = _extract_undirected_edges(edges)
    else:
        raw_edges: list[tuple[Hashable, Hashable]] = []
        for edge in edges:
            if not isinstance(edge, tuple) or len(edge) != 2:
                raise ValueError(f'Each graph edge must be a 2-tuple (u, v), got {edge!r}.')
            raw_edges.append(edge)
        edge_list = tuple(raw_edges)

    v_map: dict[Hashable, int] = {}
    compact_edges: list[tuple[int, int]] = []
    for u, v in edge_list:
        iu = v_map.setdefault(u, len(v_map))
        iv = v_map.setdefault(v, len(v_map))
        compact_edges.append((iu, iv))

    n_verts = len(v_map)
    compact_tuple = tuple(compact_edges)

    def graphic_rank(mask: int) -> int:
        if mask == 0:
            return 0
        parent = list(range(n_verts))
        merges = 0
        rem = mask
        while rem:
            lsb = rem & -rem
            u, v = compact_tuple[lsb.bit_length() - 1]
            rem ^= lsb
            if u == v:
                continue
            while parent[u] != u:
                parent[u] = parent[parent[u]]
                u = parent[u]
            while parent[v] != v:
                parent[v] = parent[parent[v]]
                v = parent[v]
            if u != v:
                parent[u] = v
                merges += 1
        return merges

    return FiniteMatroid._from_mask_rank_fn(tuple(range(len(compact_tuple))), graphic_rank, validate=False)


def linear_matroid(
    columns: Sequence[SparseVector[R, V]],
    field: Field[V],
) -> FiniteMatroid[int]:
    r"""Construct the vector (linear) matroid represented by sparse columns over an exact `Field[V]`.

    Delegates exact rank computation directly to `algebrax.matrix.eliminate.rank` over any
    exact `Field[V]` (such as `ModularField`, `GaloisField`, or `StandardField(Fraction)`).
    Inexact floating-point fields (`float`, `complex`) are rejected because tolerance-pivoted
    elimination can violate matroid submodularity.

    Args:
        columns: Sequence of sparse column vectors `SparseVector[R, V]`, indexed $0, \dots, |E|-1$.
        field: Exact `Field[V]` typeclass governing scalar arithmetic.

    Returns:
        `FiniteMatroid[int]` where $r(A)$ is the column rank of $\{ v_i : i \in A \}$ over `field`.

    Raises:
        TypeError: If `field` does not satisfy the `Field` protocol or uses inexact `float`/`complex` scalars.
    """
    if not isinstance(field, Field):
        raise TypeError(f'Expected Field protocol instance, got {type(field).__name__}.')
    if isinstance(field.zero, (float, complex)) or isinstance(field.one, (float, complex)):
        raise TypeError(
            'linear_matroid requires an exact Field (e.g., ModularField, GaloisField, StandardField(Fraction)); '
            f'inexact floating-point fields ({type(field.zero).__name__}) can violate matroid submodularity.'
        )

    f_one = field.one
    f_mul = field.mul
    is_zero = field.is_zero

    cleaned_cols: list[dict[R, V]] = []
    for col in columns:
        cleaned: dict[R, V] = {}
        for rk, val in col.items():
            norm_val = f_mul(f_one, val)
            if not is_zero(norm_val):
                cleaned[rk] = norm_val
        cleaned_cols.append(cleaned)
    cols_tuple = tuple(cleaned_cols)

    def linear_rank(mask: int) -> int:
        if mask == 0:
            return 0
        # Row rank equals column rank over every field; passing selected columns as rows avoids transposing.
        submatrix: dict[int, dict[R, V]] = {}
        rem = mask
        while rem:
            lsb = rem & -rem
            idx = lsb.bit_length() - 1
            col_dict = cols_tuple[idx]
            if col_dict:
                submatrix[idx] = col_dict
            rem ^= lsb
        if not submatrix:
            return 0
        return sparse_matrix_rank(submatrix, field=field)

    return FiniteMatroid._from_mask_rank_fn(tuple(range(len(cols_tuple))), linear_rank, validate=False)


_FANO_COLUMNS: tuple[dict[int, int], ...] = (
    {0: 1},
    {1: 1},
    {2: 1},
    {0: 1, 1: 1},
    {0: 1, 2: 1},
    {1: 1, 2: 1},
    {0: 1, 1: 1, 2: 1},
)


def fano_matroid() -> FiniteMatroid[int]:
    r"""Return the rank-3 Fano matroid $F_7$ (representable strictly over characteristic 2).

    Constructed as the exact linear matroid of the 7 non-zero vectors of $\mathbb{F}_2^3$
    over `ModularField(2)`. Its flat lattice has 16 elements and is both geometric and modular,
    with 28 bases and characteristic polynomial $\chi_{F_7}(t) = (t - 1)(t - 2)(t - 4)$.
    """
    return linear_matroid(_FANO_COLUMNS, ModularField(2))


def non_fano_matroid() -> FiniteMatroid[int]:
    r"""Return the rank-3 non-Fano matroid $F_7^-$ (representable strictly over characteristic $\neq 2$).

    Constructed as the exact linear matroid of the same 7 binary $\{0, 1\}$-vectors over
    `ModularField(3)`, relaxing the single circuit-hyperplane $\{3, 4, 5\}$ ($\det = -2 \equiv 1 \pmod 3$).
    Its flat lattice has 18 elements and is geometric yet non-modular, with 29 bases and
    characteristic polynomial $\chi_{F_7^-}(t) = (t - 1)(t - 3)^2$.
    """
    return linear_matroid(_FANO_COLUMNS, ModularField(3))


def matroid_from_geometric_lattice(lattice: FiniteLattice[T]) -> FiniteMatroid[T]:
    r"""Recover the unique simple matroid on the atoms of a finite geometric lattice (Whitney-Rota inverse).

    For every subset $S$ of atoms of $L$, defines $r(S) = \mathrm{rank}_L\!\left(\bigvee S\right)$.

    Args:
        lattice: A finite geometric lattice (atomistic and upper semimodular).

    Returns:
        Simple `FiniteMatroid[T]` on `lattice.atoms()` whose flat lattice is canonically isomorphic to `lattice`.

    Raises:
        TypeError: If `lattice` is not a `FiniteLattice`.
        ValueError: If `lattice` is not geometric.
    """
    if not isinstance(lattice, FiniteLattice):
        raise TypeError(f'Expected FiniteLattice, got {type(lattice).__name__}.')
    if not lattice.is_geometric():
        raise ValueError('Lattice is not geometric (must be both atomistic and upper semimodular).')

    atoms = lattice.atoms()
    rank_map = lattice.ranks()
    assert rank_map is not None
    poset_index = lattice._poset._index
    atom_indices = tuple(poset_index[a] for a in atoms)
    elem_ranks = tuple(rank_map[e] for e in lattice._poset._elements)
    join_idx = lattice._join_idx
    bot_idx = lattice._bot_idx

    def lattice_rank(mask: int) -> int:
        acc = bot_idx
        rem = mask
        while rem:
            lsb = rem & -rem
            acc = join_idx[acc][atom_indices[lsb.bit_length() - 1]]
            rem ^= lsb
        return elem_ranks[acc]

    return FiniteMatroid._from_mask_rank_fn(atoms, lattice_rank, validate=False)
