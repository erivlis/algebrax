"""
Multipartite tensor semiring operations and bipartition cut-flattening ranks.

Provides Strassen's asymptotic-spectrum tensor semiring constructions over a fixed finite party set
J = {0, ..., arity - 1}:
- Shared-label diagonal tensors (`diagonal_tensor`)
- Party-wise direct sums (`party_direct_sum`)
- Party-wise Kronecker products (`party_kronecker`)
- Bipartition cut flattenings and exact/numerical cut ranks (`flattening_matrix`, `flattening_rank`)
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any, TypeVar

from algebrax.algebra import Field
from algebrax.converters import make_zero_predicate
from algebrax.matrix.eliminate import rank as _matrix_rank
from algebrax.semiring import Semiring, StandardSemiring
from algebrax.tensor.core import _resolve_semiring
from algebrax.trie import AlgebraicTrie

V = TypeVar('V')

__all__ = [
    'diagonal_tensor',
    'flattening_matrix',
    'flattening_rank',
    'party_direct_sum',
    'party_kronecker',
]


def _extract_flat_items(tensor: Any) -> list[tuple[tuple[Any, ...], Any]]:
    """Extract (tuple_key, value) pairs from an AlgebraicTrie or flat tuple-keyed Mapping."""
    if isinstance(tensor, (AlgebraicTrie, Mapping)):
        out: list[tuple[tuple[Any, ...], Any]] = []
        for key, val in tensor.items():
            if not isinstance(key, tuple):
                raise TypeError(f'Multipartite tensor keys must be tuples, got {type(key).__name__}.')
            out.append((key, val))
        return out
    raise TypeError(f'Expected AlgebraicTrie or Mapping, got {type(tensor).__name__}.')


def _resolve_arity(arity: int | None, *item_lists: Sequence[tuple[tuple[Any, ...], Any]]) -> int:
    """Resolve and validate uniform party arity across one or more multipartite tensors."""
    resolved = arity
    if resolved is None:
        for items in item_lists:
            if items:
                resolved = len(items[0][0])
                break
        if resolved is None:
            raise ValueError('Cannot infer party arity from empty tensor(s); pass arity=... explicitly.')
    if resolved < 1:
        raise ValueError(f'Multipartite tensor arity must be >= 1, got {resolved}.')
    for items in item_lists:
        for key, _ in items:
            if len(key) != resolved:
                raise ValueError(f'Expected {resolved}-party tuple key, got key {key!r} of length {len(key)}.')
    return resolved


def _validate_axes(axes: Iterable[int], arity: int | None) -> tuple[int, ...]:
    """Validate an ordered sequence of distinct non-negative party indices (and < arity when known)."""
    axis_tuple = tuple(axes)
    seen: set[int] = set()
    for ax in axis_tuple:
        if ax < 0 or (arity is not None and ax >= arity):
            bound = f'0..{arity - 1}' if arity is not None else '>= 0'
            raise ValueError(f'Party axis {ax} out of range for tensor ({bound}).')
        if ax in seen:
            raise ValueError(f'Duplicate party axis {ax} in {axis_tuple}.')
        seen.add(ax)
    return axis_tuple


def diagonal_tensor(
    arity: int,
    dimension: int,
    active_axes: Iterable[int] | None = None,
    *,
    semiring: Semiring[V] | type[Semiring[V]] | str | None = None,
) -> AlgebraicTrie[Any, Any]:
    r"""Construct the shared-label diagonal tensor $\Delta_S(q)$ over `arity` parties.

    Algebraic Signature:
        $\Delta_S(q) = \sum_{s=0}^{q-1} (\bigotimes_{p \in S} e_s^{(p)}) \otimes (\bigotimes_{p \notin S} e_0^{(p)})$

    Args:
        arity: Total number of tensor parties $|J| \ge 1$.
        dimension: Shared label alphabet size $q \ge 0$.
        active_axes: Subset $S \subseteq \{0, \dots, \text{arity} - 1\}$ sharing the label.
            Defaults to all parties (`range(arity)`), yielding the $q$-term unit/GHZ tensor $\langle q \rangle_J$.
        semiring: Optional semiring instance, class, or alias. Defaults to `StandardSemiring(int)`
            so universal integer units coerce cleanly across `float`, `Fraction`, and `ModularField(p)`.

    Returns:
        An `AlgebraicTrie` representing $\Delta_S(q)$.
    """
    if arity < 1:
        raise ValueError(f'Multipartite tensor arity must be >= 1, got {arity}.')
    if dimension < 0:
        raise ValueError(f'Shared-label dimension must be >= 0, got {dimension}.')
    active_set = set(range(arity)) if active_axes is None else set(_validate_axes(active_axes, arity))
    sr: Semiring[Any] = StandardSemiring(int) if semiring is None else _resolve_semiring(semiring)
    trie: AlgebraicTrie[Any, Any] = AlgebraicTrie(semiring=sr)
    for label in range(dimension):
        key = tuple(label if axis in active_set else 0 for axis in range(arity))
        trie.add(key, sr.one)
    return trie


def party_direct_sum(
    tensor_a: Any,
    tensor_b: Any,
    *,
    arity: int | None = None,
    active_axes: Iterable[int] | None = None,
    semiring: Semiring[V] | type[Semiring[V]] | str | None = None,
) -> AlgebraicTrie[Any, Any]:
    r"""Compute Strassen's party-wise direct sum $A \oplus_S B$ via disjoint tagged party coordinates.

    Algebraic Signature:
        $(A \oplus_S B) \in \bigotimes_{p \in S} (V_p \oplus W_p) \otimes \bigotimes_{p \notin S} U_p$

    Active party coordinates in $S$ are tagged as `(0, key[p])` for `tensor_a` and `(1, key[p])` for
    `tensor_b`, while inactive party coordinates ($p \notin S$) remain untagged so tensors sharing a
    1-dimensional trivial slot add cleanly without inflating inactive dimensions.

    Args:
        tensor_a: First `arity`-party `AlgebraicTrie` or tuple-keyed `Mapping`.
        tensor_b: Second `arity`-party `AlgebraicTrie` or tuple-keyed `Mapping`.
        arity: Explicit party count $|J|$ (inferred from non-empty operands when `None`).
        active_axes: Parties receiving disjoint direct-sum blocks (defaults to all parties `0..arity-1`).
        semiring: Optional semiring override; otherwise inherited from input `AlgebraicTrie` operands.

    Returns:
        An `AlgebraicTrie` representing $A \oplus_S B$.
    """
    items_a = _extract_flat_items(tensor_a)
    items_b = _extract_flat_items(tensor_b)
    resolved_arity = _resolve_arity(arity, items_a, items_b)
    active_set = set(range(resolved_arity)) if active_axes is None else set(_validate_axes(active_axes, resolved_arity))
    sr = _resolve_semiring(semiring, tensor_a, tensor_b)
    is_zero = make_zero_predicate(sr)
    canonicalize = semiring is not None or isinstance(tensor_a, AlgebraicTrie) or isinstance(tensor_b, AlgebraicTrie)
    trie: AlgebraicTrie[Any, Any] = AlgebraicTrie(semiring=sr)

    for tag, items in ((0, items_a), (1, items_b)):
        for key, val in items:
            cval = sr.add(sr.zero, val) if canonicalize else val
            if not is_zero(cval):
                tagged_key = tuple((tag, key[p]) if p in active_set else key[p] for p in range(resolved_arity))
                trie.add(tagged_key, cval)
    return trie


def party_kronecker(
    tensor_a: Any,
    tensor_b: Any,
    *,
    arity: int | None = None,
    semiring: Semiring[V] | type[Semiring[V]] | str | None = None,
) -> AlgebraicTrie[Any, Any]:
    r"""Compute Strassen's party-wise Kronecker product $A \otimes_J B$.

    Algebraic Signature:
        $(A \otimes_J B)_{(i_0, j_0), \dots, (i_{k-1}, j_{k-1})} = A_{i_0,\dots,i_{k-1}} \cdot B_{j_0,\dots,j_{k-1}}$

    Args:
        tensor_a: First `arity`-party `AlgebraicTrie` or tuple-keyed `Mapping`.
        tensor_b: Second `arity`-party `AlgebraicTrie` or tuple-keyed `Mapping`.
        arity: Explicit party count $|J|$ (inferred from non-empty operands when `None`).
        semiring: Optional semiring override; otherwise inherited from input `AlgebraicTrie` operands.

    Returns:
        An `AlgebraicTrie` representing $A \otimes_J B$.
    """
    items_a = _extract_flat_items(tensor_a)
    items_b = _extract_flat_items(tensor_b)
    resolved_arity = _resolve_arity(arity, items_a, items_b)
    sr = _resolve_semiring(semiring, tensor_a, tensor_b)
    is_zero = make_zero_predicate(sr)
    trie: AlgebraicTrie[Any, Any] = AlgebraicTrie(semiring=sr)

    for ka, va in items_a:
        if is_zero(va):
            continue
        for kb, vb in items_b:
            if is_zero(vb):
                continue
            prod = sr.mul(va, vb)
            if not is_zero(prod):
                paired_key = tuple((ka[p], kb[p]) for p in range(resolved_arity))
                trie.add(paired_key, prod)
    return trie


def flattening_matrix(
    tensor: Any,
    row_axes: Iterable[int],
    *,
    arity: int | None = None,
    semiring: Semiring[V] | type[Semiring[V]] | str | None = None,
) -> dict[tuple[Any, ...], dict[tuple[Any, ...], Any]]:
    r"""Reshape an `arity`-party tensor across bipartition `row_axes` vs. complementary `col_axes`.

    Algebraic Signature:
        $\mathrm{flat}_{A|B} : \bigotimes_{p \in J} V_p \to \mathrm{Hom}(\bigotimes_B V_p^*, \bigotimes_A V_p)$

    Args:
        tensor: Multipartite `AlgebraicTrie` or tuple-keyed `Mapping`.
        row_axes: Subset $A \subseteq \{0, \dots, \text{arity} - 1\}$ assigned to matrix rows.
            Complementary parties $B = J \setminus A$ (in ascending order) form matrix columns.
        arity: Explicit party count $|J|$ (inferred when `tensor` is non-empty; allowed to be `None`
            for an empty tensor after validating `row_axes`, returning `{}`).
        semiring: Optional semiring used for canonical carrier coercion and zero pruning.

    Returns:
        Rectangular sparse matrix `dict[row_tuple, dict[col_tuple, value]]` with zero entries pruned.
    """
    items = _extract_flat_items(tensor)
    if not items and arity is None:
        _validate_axes(row_axes, None)
        return {}
    resolved_arity = _resolve_arity(arity, items)
    row_tuple = _validate_axes(row_axes, resolved_arity)
    row_set = set(row_tuple)
    col_tuple = tuple(p for p in range(resolved_arity) if p not in row_set)
    sr = _resolve_semiring(semiring, tensor)
    is_zero = make_zero_predicate(sr)
    canonicalize = semiring is not None or isinstance(tensor, AlgebraicTrie)

    mat: dict[tuple[Any, ...], dict[tuple[Any, ...], Any]] = {}
    for key, val in items:
        cval = sr.add(sr.zero, val) if canonicalize else val
        if is_zero(cval):
            continue
        rk = tuple(key[p] for p in row_tuple)
        ck = tuple(key[p] for p in col_tuple)
        mat.setdefault(rk, {})[ck] = cval
    return mat


def flattening_rank(
    tensor: Any,
    row_axes: Iterable[int],
    *,
    arity: int | None = None,
    field: Field[Any] | None = None,
    tol: float = 1e-9,
) -> int:
    r"""Compute the matrix rank of a bipartition cut flattening over any `Field[V]`.

    Algebraic Signature:
        $F_{A|B}^{\mathbb{F}}(T) = \operatorname{rank}_{\mathbb{F}}\!\big(\operatorname{flat}_{A|B}(T)\big)$

    Over any field $\mathbb{F}$ and nontrivial bipartition $\emptyset \subsetneq A \subsetneq J$,
    $F_{A|B}^{\mathbb{F}}$ is a Strassen spectral-point homomorphism:
    $F(X \oplus_J Y) = F(X) + F(Y)$, $F(X \otimes_J Y) = F(X) F(Y)$, and $F(\Delta_J(q)) = q$.

    Args:
        tensor: Multipartite `AlgebraicTrie` or tuple-keyed `Mapping`.
        row_axes: Party indices forming matrix rows (complement forms matrix columns).
        arity: Explicit party count $|J|$ (inferred when `tensor` is non-empty).
        field: Optional `Field[V]` (`StandardField(Fraction)`, `ModularField(p)`, `StandardField(float)`).
            Defaults to numerical float/complex partial pivoting when `None`.
        tol: Zero-detection threshold for numerical floating-point rank (default `1e-9`).

    Returns:
        Non-negative integer rank across the cut `row_axes | complement`.
    """
    mat = flattening_matrix(tensor, row_axes, arity=arity, semiring=field)
    if not mat:
        return 0
    return _matrix_rank(mat, field=field, tol=tol)
