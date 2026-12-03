r"""
Path Algebras, Quiver Representations, Tits Quadratic Form, Gabriel's ADE Theorem & CellularSheaf Bridge.

Implements associative path algebras $KQ$ (`PathAlgebra`, `path_algebra`) over finite quivers
`algebrax.category.FiniteQuiver`, finite-dimensional sparse matrix representations
$M = (\{V_i\}, \{M_\alpha\})$ with right-module evaluation (`rep(elem)` / `rep.evaluate(elem)`),
direct sums and morphisms, the Euler-Tits quadratic form $q_Q(\mathbf{d})$, exact rational
congruence classification of representation type ('finite', 'tame', 'wild'), Gabriel's bijection
between finite-type indecomposables and positive roots $\Phi^+$ of simply-laced ADE Dynkin
diagrams ($A_n, D_n, E_6, E_7, E_8$), Weyl/BGP dimension reflections, and bidirectional
equivalence with `CellularSheaf`.

Algebraic Signatures:
    Path Algebra:       $\langle K, K Q, \cdot_s, \mathbf{0}, +, -, \mathbf{1}_{KQ}, \cdot \rangle$
    Euler Form:         $\langle \mathbf{u}, \mathbf{v} \rangle_Q =
                         \sum_{i \in V_Q} u_i v_i - \sum_{\alpha \in E_Q} u_{s(\alpha)} v_{t(\alpha)}$
    Tits Form:          $q_Q(\mathbf{d}) = \sum_{i \in V_Q} d_i^2
                         - \sum_{\alpha \in E_Q} d_{s(\alpha)} d_{t(\alpha)}
                         = \tfrac{1}{2} \mathbf{d}^T C_Q \mathbf{d}$
    Quiver Morphism:    $f_{t(\alpha)} \circ M_\alpha = N_\alpha \circ f_{s(\alpha)}
                         \quad \forall \alpha \in E_Q$
    Gabriel's Theorem:  $Q$ is finite representation type $\iff q_Q$ is positive definite
                         $\iff$ underlying graph is $\bigsqcup (A_n, D_n, E_6, E_7, E_8)$
"""

from __future__ import annotations

from collections import deque
from collections.abc import Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from math import gcd
from types import MappingProxyType
from typing import Any, Generic, Literal, TypeVar

from algebrax.algebra._monoid_algebra import QuotientMonoidAlgebra
from algebrax.algebra._semiring import Semiring
from algebrax.category.quiver import FiniteQuiver
from algebrax.converters import sparse_matrices_equal
from algebrax.lie.roots import RootSystem
from algebrax.matrix.core import dot
from algebrax.rep.group import _freeze_sparse_matrix, _unfreeze_sparse_matrix
from algebrax.semiring.arithmetic import StandardSemiring
from algebrax.topology.sheaf import CellularSheaf
from algebrax.typing import SparseMatrix, SparseVector

K = TypeVar('K')
V = TypeVar('V', bound=Hashable)
E = TypeVar('E', bound=Hashable)
T = TypeVar('T', bound=float | int | complex)

__all__ = [
    'PathAlgebra',
    'QuiverRepresentation',
    'bgp_reflect_dimension',
    'classify_dynkin_type',
    'classify_representation_type',
    'cycle_quiver',
    'direct_sum_quiver_rep',
    'dynkin_quiver',
    'euler_form',
    'from_cellular_sheaf',
    'gabriel_positive_roots',
    'interval_representation',
    'kronecker_quiver',
    'path_algebra',
    'simple_representation',
    'tits_quadratic_form',
    'to_cellular_sheaf',
]


def _identity_sparse(dim: int) -> dict[int, dict[int, float]]:
    return {i: {i: 1.0} for i in range(dim)}


def _is_identity_sparse(mat: Mapping[int, Mapping[int, Any]], dim: int, tol: float = 1e-12) -> bool:
    for r in mat:
        if r < 0 or r >= dim:
            return False
    return sparse_matrices_equal(mat, _identity_sparse(dim), tol=tol)


def _normalize_dim_vector(quiver: FiniteQuiver[V, Any], dim_vec: Mapping[V, int] | Sequence[int]) -> list[int]:
    if isinstance(dim_vec, Mapping):
        missing = [v for v in quiver.vertices if v not in dim_vec]
        if missing:
            raise ValueError(f'Missing dimension entries for vertices: {missing!r}.')
        return [int(dim_vec[v]) for v in quiver.vertices]
    if len(dim_vec) != len(quiver.vertices):
        raise ValueError(f'Dimension vector length {len(dim_vec)} does not match vertex count {len(quiver.vertices)}.')
    return [int(x) for x in dim_vec]


def _lcm(a: int, b: int) -> int:
    return abs(a * b) // gcd(a, b) if a and b else max(abs(a), abs(b))


def _column_to_primitive_int_vector(u_mat: list[list[Fraction]], col_idx: int) -> list[int]:
    """Scale rational column `col_idx` of `u_mat` to a primitive integer vector."""
    col = [row[col_idx] for row in u_mat]
    den = 1
    for x in col:
        den = _lcm(den, x.denominator)
    ints = [int(x * den) for x in col]
    g = 0
    for x in ints:
        g = gcd(g, abs(x))
    if g > 1:
        ints = [x // g for x in ints]
    for x in ints:
        if x != 0:
            if x < 0:
                ints = [-y for y in ints]
            break
    return ints


def _find_nonzero_off_diagonal(mat: list[list[Fraction]], start: int) -> tuple[int, int, Fraction] | None:
    n = len(mat)
    for i in range(start, n):
        for j in range(i + 1, n):
            if mat[i][j] != 0:
                return i, j, mat[i][j]
    return None


def _congruence_eliminate_pivot(
    mat: list[list[Fraction]],
    u_mat: list[list[Fraction]],
    k: int,
    pivot: int,
) -> None:
    """Swap pivot into index `k` and eliminate row/column `k` by exact congruence."""
    n = len(mat)
    if pivot != k:
        mat[k], mat[pivot] = mat[pivot], mat[k]
        for r in range(n):
            mat[r][k], mat[r][pivot] = mat[r][pivot], mat[r][k]
            u_mat[r][k], u_mat[r][pivot] = u_mat[r][pivot], u_mat[r][k]

    piv_val = mat[k][k]
    for j in range(k + 1, n):
        factor = mat[k][j] / piv_val
        if factor == 0:
            continue
        for r in range(k, n):
            mat[r][j] -= factor * mat[r][k]
        for c in range(k, n):
            mat[j][c] -= factor * mat[k][c]
        for r in range(n):
            u_mat[r][j] -= factor * u_mat[r][k]


def _analyze_symmetric_form(
    cartan: Sequence[Sequence[int]],
) -> tuple[Literal['positive_definite', 'positive_semidefinite', 'indefinite'], list[int] | None]:
    """Classify symmetric integer matrix C via exact rational congruence U^T C U = D.

    Returns `(definiteness, witness)` where `witness` is None if positive definite,
    or an exact non-zero integer vector d with d^T C d <= 0 otherwise.
    """
    n = len(cartan)
    if n == 0:
        return 'positive_definite', None

    mat = [[Fraction(cartan[i][j]) for j in range(n)] for i in range(n)]
    u_mat = [[Fraction(1 if i == j else 0) for j in range(n)] for i in range(n)]

    for k in range(n):
        neg_idx = next((i for i in range(k, n) if mat[i][i] < 0), -1)
        if neg_idx != -1:
            return 'indefinite', _column_to_primitive_int_vector(u_mat, neg_idx)

        pivot = next((i for i in range(k, n) if mat[i][i] > 0), -1)
        if pivot == -1:
            off = _find_nonzero_off_diagonal(mat, k)
            if off is not None:
                i, j, val = off
                sign = Fraction(-1) if val > 0 else Fraction(1)
                for r in range(n):
                    u_mat[r][i] = u_mat[r][i] + sign * u_mat[r][j]
                return 'indefinite', _column_to_primitive_int_vector(u_mat, i)
            return 'positive_semidefinite', _column_to_primitive_int_vector(u_mat, k)

        _congruence_eliminate_pivot(mat, u_mat, k, pivot)

    return 'positive_definite', None


def _path_target(quiver: FiniteQuiver[V, E], path_key: tuple[V, tuple[E, ...]]) -> V:
    start_v, edges = path_key
    if not edges:
        return start_v
    return quiver.target(edges[-1])


class PathAlgebra(QuotientMonoidAlgebra[tuple[V, tuple[E, ...]], T], Generic[V, E, T]):
    r"""Associative path algebra $K Q$ of a finite quiver $Q = (V_Q, E_Q, s, t)$.

    Algebraic Signature:
        $\langle K, K Q, \cdot_s, \mathbf{0}, +, -, \mathbf{1}_{KQ}, \cdot \rangle$

    Carrier:
        Unboxed sparse dictionaries `dict[tuple[V, tuple[E, ...]], T]` mapping canonical path keys
        `(start_vertex, (e_1, ..., e_k))` to scalar coefficients in $K$.

    Multiplication:
        For basis paths $p = (u_1, \gamma_1)$ and $q = (u_2, \gamma_2)$:
        $$p \cdot q = \begin{cases}
            (u_1, \gamma_1 \mathbin{\Vert} \gamma_2) & \text{if } \operatorname{target}(p) = u_2, \\
            0 & \text{otherwise.}
        \end{cases}$$
    Unit:
        $$\mathbf{1}_{KQ} = \sum_{v \in V_Q} e_v = \{(v, ()): 1_K \mid v \in V_Q\}.$$
    """

    def __init__(
        self,
        quiver: FiniteQuiver[V, E],
        coeff_semiring: Semiring[T] | None = None,
        max_path_length: int | None = None,
    ) -> None:
        if coeff_semiring is None:
            coeff_semiring = StandardSemiring(float)  # type: ignore[assignment]
        if max_path_length is not None and max_path_length < 0:
            raise ValueError(f'max_path_length must be >= 0, got {max_path_length}.')

        self.quiver = quiver
        self.max_path_length = max_path_length

        def _concat_key(
            left: tuple[V, tuple[E, ...]],
            right: tuple[V, tuple[E, ...]],
        ) -> Any:
            if _path_target(quiver, left) != right[0]:
                return None
            combined_edges = left[1] + right[1]
            if max_path_length is not None and len(combined_edges) > max_path_length:
                return None
            return left[0], combined_edges

        def _quotient_fn(raw_key: Any, raw_coeff: T) -> Iterable[tuple[tuple[V, tuple[E, ...]], T]]:
            if raw_key is None or raw_coeff == coeff_semiring.zero:
                return ()
            return ((raw_key, raw_coeff),)

        zero_key: tuple[V, tuple[E, ...]] = (quiver.vertices[0], ()) if quiver.vertices else (None, ())  # type: ignore[assignment]
        super().__init__(
            coeff_semiring=coeff_semiring,
            key_op=_concat_key,
            zero_key=zero_key,
            quotient_fn=_quotient_fn,
        )

    @property
    def one(self) -> SparseVector[tuple[V, tuple[E, ...]], T]:
        r"""Multiplicative identity $\mathbf{1}_{KQ} = \sum_{v \in V_Q} e_v$."""
        unit = self.coeff_semiring.one
        return {(v, ()): unit for v in self.quiver.vertices}

    def vertex_idempotent(self, vertex: V) -> SparseVector[tuple[V, tuple[E, ...]], T]:
        r"""Return the length-0 primitive orthogonal idempotent $e_v = \{(v, ()): 1_K\}$."""
        if vertex not in self.quiver.vertices:
            raise KeyError(f'Vertex {vertex!r} not in quiver.')
        return {(vertex, ()): self.coeff_semiring.one}

    def arrow(self, edge: E) -> SparseVector[tuple[V, tuple[E, ...]], T]:
        r"""Return the length-1 path element for directed arrow `edge`."""
        if edge not in self.quiver.source_map:
            raise KeyError(f'Edge {edge!r} not in quiver.')
        if self.max_path_length is not None and self.max_path_length < 1:
            return {}
        return {(self.quiver.source(edge), (edge,)): self.coeff_semiring.one}

    def path_element(
        self,
        edges: Sequence[E],
        start_vertex: V | None = None,
    ) -> SparseVector[tuple[V, tuple[E, ...]], T]:
        r"""Construct a basis path element from a valid sequence of composable arrows."""
        edge_tuple = tuple(edges)
        if not edge_tuple:
            if start_vertex is None:
                raise ValueError('start_vertex must be provided for an empty (length-0) path.')
            return self.vertex_idempotent(start_vertex)

        if self.max_path_length is not None and len(edge_tuple) > self.max_path_length:
            return {}

        first = edge_tuple[0]
        if first not in self.quiver.source_map:
            raise KeyError(f'Edge {first!r} not in quiver.')
        origin = self.quiver.source(first)
        if start_vertex is not None and start_vertex != origin:
            raise ValueError(f'start_vertex {start_vertex!r} does not match source {origin!r} of {first!r}.')

        cur_target = self.quiver.target(first)
        for nxt in edge_tuple[1:]:
            if nxt not in self.quiver.source_map:
                raise KeyError(f'Edge {nxt!r} not in quiver.')
            if self.quiver.source(nxt) != cur_target:
                raise ValueError(
                    f'Non-composable path: target {cur_target!r} != source {self.quiver.source(nxt)!r} of {nxt!r}.'
                )
            cur_target = self.quiver.target(nxt)

        return {(origin, edge_tuple): self.coeff_semiring.one}

    def basis(self, max_length: int | None = None) -> list[tuple[V, tuple[E, ...]]]:
        """Return all basis path keys up to `max_length` (defaulting to `self.max_path_length`)."""
        limit = self.max_path_length if max_length is None else max_length
        return self.quiver.all_paths(max_length=limit)


def path_algebra(
    quiver: FiniteQuiver[V, E],
    coeff_semiring: Semiring[T] | None = None,
    max_path_length: int | None = None,
) -> PathAlgebra[V, E, T]:
    r"""Construct the associative unital path algebra $K Q$ of `quiver`."""
    return PathAlgebra(quiver=quiver, coeff_semiring=coeff_semiring, max_path_length=max_path_length)


def _select_dot_semiring(
    left: Mapping[int, Mapping[int, Any]],
    right: Mapping[int, Mapping[int, Any]],
    coeff: Any,
) -> Semiring[Any] | None:
    """Select an exact `Fraction` or `int` semiring when composing exact sparse matrices."""
    has_fraction = isinstance(coeff, Fraction)
    all_int = isinstance(coeff, int) and not isinstance(coeff, bool)
    for mat in (left, right):
        for row in mat.values():
            for val in row.values():
                if isinstance(val, (float, complex)):
                    return None
                if isinstance(val, Fraction):
                    has_fraction = True
                    all_int = False
                elif not isinstance(val, int) or isinstance(val, bool):
                    all_int = False
    if has_fraction:
        return StandardSemiring(Fraction)
    if all_int:
        return StandardSemiring(int)
    return None


@dataclass(frozen=True)
class QuiverRepresentation(Generic[K, V, E]):
    r"""A finite-dimensional representation $M = (\{V_i\}, \{M_\alpha\})$ of a quiver $Q$ over field $K$.

    For each vertex $v \in V_Q$, assigns vector space $V_v = K^{d_v}$ of dimension `dimensions[v]`.
    For each arrow $\alpha: u \to v$, assigns sparse matrix `edge_maps[alpha]` of shape
    $d_v \times d_u$ representing the linear map $M_\alpha : V_u \to V_v$.

    Evaluating a `PathAlgebra` element via `rep(element)` or `rep.evaluate(element)` realizes
    the categorical equivalence $\mathbf{Rep}(Q) \simeq KQ\text{-}\mathbf{Mod}$ as a right-module
    endomorphism on $\bigoplus_{v \in V_Q} V_v$.
    """

    quiver: FiniteQuiver[V, E]
    dimensions: Mapping[V, int]
    edge_maps: Mapping[E, SparseMatrix[int, K]]

    def __post_init__(self) -> None:
        extra_verts = set(self.dimensions) - set(self.quiver.vertices)
        if extra_verts:
            extra_v_str = ', '.join(sorted(repr(v) for v in extra_verts))
            raise ValueError(f'Unknown vertex key(s) in dimensions not in quiver: {extra_v_str}.')

        extra_edges = set(self.edge_maps) - set(self.quiver.edges)
        if extra_edges:
            extra_e_str = ', '.join(sorted(repr(e) for e in extra_edges))
            raise ValueError(f'Unknown edge key(s) in edge_maps not in quiver: {extra_e_str}.')

        dims: dict[V, int] = {}
        for v in self.quiver.vertices:
            if v not in self.dimensions:
                raise ValueError(f'Missing dimension for vertex {v!r}.')
            d = int(self.dimensions[v])
            if d < 0:
                raise ValueError(f'Dimension at vertex {v!r} must be non-negative, got {d}.')
            dims[v] = d

        maps: dict[E, Mapping[int, Mapping[int, K]]] = {}
        for e in self.quiver.edges:
            u = self.quiver.source(e)
            v = self.quiver.target(e)
            du, dv = dims[u], dims[v]
            mat = self.edge_maps.get(e, {})
            cleaned: dict[int, dict[int, K]] = {}
            for r, row in mat.items():
                if r < 0 or r >= dv:
                    raise ValueError(f'Row index {r} out of bounds for edge {e!r} target dim {dv}.')
                clean_row: dict[int, K] = {}
                for c, val in row.items():
                    if c < 0 or c >= du:
                        raise ValueError(f'Col index {c} out of bounds for edge {e!r} source dim {du}.')
                    if isinstance(val, (float, complex)):
                        if abs(val) <= 1e-15:
                            continue
                    elif val == 0:
                        continue
                    clean_row[c] = val
                if clean_row:
                    cleaned[r] = clean_row
            maps[e] = _freeze_sparse_matrix(cleaned)

        object.__setattr__(self, 'dimensions', MappingProxyType(dims))
        object.__setattr__(self, 'edge_maps', MappingProxyType(maps))

    def __getstate__(self) -> dict[str, Any]:
        return {
            'quiver': self.quiver,
            'dimensions': dict(self.dimensions),
            'edge_maps': {e: _unfreeze_sparse_matrix(mat) for e, mat in self.edge_maps.items()},
        }

    def __setstate__(self, state: dict[str, Any]) -> None:
        object.__setattr__(self, 'quiver', state['quiver'])
        object.__setattr__(self, 'dimensions', state['dimensions'])
        object.__setattr__(self, 'edge_maps', state['edge_maps'])
        self.__post_init__()

    @property
    def dimension(self) -> int:
        """Return total representation dimension $\\sum_{v \\in V_Q} d_v$ (uniform across `algebrax.rep`)."""
        return sum(self.dimensions.values())

    @property
    def dimension_vector(self) -> tuple[int, ...]:
        """Return the dimension vector $(d_1, \\dots, d_n)$ aligned with `quiver.vertices`."""
        return tuple(self.dimensions[v] for v in self.quiver.vertices)

    @property
    def total_dimension(self) -> int:
        """Return total vector space dimension $\\sum_{v \\in V_Q} d_v$ (alias for `dimension`)."""
        return self.dimension

    def __call__(
        self,
        element: SparseVector[tuple[V, tuple[E, ...]], Any],
    ) -> SparseMatrix[int, Any]:
        r"""Evaluate a path algebra element as an endomorphism of $\bigoplus_{v \in V_Q} V_v$.

        Since multiplication in $KQ$ is left-to-right path concatenation ($p \cdot q$ follows $p$
        then $q$), a path $p = \alpha_1 \cdots \alpha_k$ from $u$ to $v$ acts as
        $M_{\alpha_k} \circ \cdots \circ M_{\alpha_1} : V_u \to V_v$ embedded into $\bigoplus_i V_i$,
        satisfying the right-module law $\Phi(p \cdot q) = \Phi(q)\,\Phi(p)$.
        """
        if not isinstance(element, Mapping):
            raise TypeError(
                'QuiverRepresentation.__call__ expects a PathAlgebra element mapping '
                f'(start_vertex, edges) -> coeff, got {type(element).__name__}.'
            )

        offsets: dict[V, int] = {}
        cursor = 0
        for v in self.quiver.vertices:
            offsets[v] = cursor
            cursor += self.dimensions[v]

        acc: dict[int, dict[int, Any]] = {}
        for path_key, coeff in element.items():
            if not isinstance(path_key, tuple) or len(path_key) != 2:
                raise TypeError(f'Path key must be a (start_vertex, edges) pair, got {path_key!r}.')
            start_v, edges = path_key
            if not isinstance(edges, tuple):
                raise TypeError(f'Path edges must be a tuple of arrows, got {type(edges).__name__}.')
            if start_v not in self.dimensions:
                raise ValueError(f'Path start vertex {start_v!r} is not in representation quiver.')

            cur_v = start_v
            for e in edges:
                if e not in self.quiver.source_map:
                    raise ValueError(f'Path arrow {e!r} is not in representation quiver.')
                if self.quiver.source(e) != cur_v:
                    raise ValueError(
                        f'Non-composable path: vertex {cur_v!r} != source {self.quiver.source(e)!r} of arrow {e!r}.'
                    )
                cur_v = self.quiver.target(e)
            end_v = cur_v

            if coeff == 0 or (isinstance(coeff, (float, complex)) and abs(coeff) <= 1e-15):
                continue
            d_start = self.dimensions[start_v]
            if d_start == 0 or self.dimensions[end_v] == 0:
                continue

            if not edges:
                mat: Mapping[int, Mapping[int, Any]] = {i: {i: 1} for i in range(d_start)}
            else:
                mat = self.edge_maps[edges[0]]
                for e in edges[1:]:
                    if not mat:
                        break
                    e_mat = self.edge_maps[e]
                    mat = dot(e_mat, mat, semiring=_select_dot_semiring(e_mat, mat, coeff))

            off_row = offsets[end_v]
            off_col = offsets[start_v]
            for r, row in mat.items():
                target_row = acc.setdefault(r + off_row, {})
                for c, val in row.items():
                    prod = coeff * val
                    col = c + off_col
                    new_val = target_row[col] + prod if col in target_row else prod
                    if isinstance(new_val, (float, complex)):
                        if abs(new_val) <= 1e-15:
                            target_row.pop(col, None)
                        else:
                            target_row[col] = new_val
                    elif new_val == 0:
                        target_row.pop(col, None)
                    else:
                        target_row[col] = new_val

        return {r: row for r, row in acc.items() if row}

    def evaluate(
        self,
        element: SparseVector[tuple[V, tuple[E, ...]], Any],
    ) -> SparseMatrix[int, Any]:
        r"""Evaluate a path algebra element $\Phi(x)$ on this quiver representation (alias for `self(element)`)."""
        return self(element)

    def direct_sum(self, other: QuiverRepresentation[K, V, E]) -> QuiverRepresentation[K, V, E]:
        """Return the block-diagonal direct sum representation $M \\oplus N$."""
        return direct_sum_quiver_rep(self, other)

    def to_cellular_sheaf(self) -> CellularSheaf[V]:
        """Convert this quiver representation into an equivalent 1D `CellularSheaf`."""
        return to_cellular_sheaf(self)


def direct_sum_quiver_rep(
    rep1: QuiverRepresentation[K, V, E],
    rep2: QuiverRepresentation[K, V, E],
) -> QuiverRepresentation[K, V, E]:
    r"""Construct the block-diagonal direct sum $M \oplus N$ of two representations of the same quiver."""
    if rep1.quiver != rep2.quiver:
        raise ValueError('Cannot form direct sum of representations over different quivers.')

    quiver = rep1.quiver
    dims = {v: rep1.dimensions[v] + rep2.dimensions[v] for v in quiver.vertices}
    maps: dict[E, SparseMatrix[int, K]] = {}
    for e in quiver.edges:
        u = quiver.source(e)
        v = quiver.target(e)
        off_u = rep1.dimensions[u]
        off_v = rep1.dimensions[v]
        combined: dict[int, dict[int, K]] = {}
        for r, row in rep1.edge_maps[e].items():
            combined[r] = dict(row)
        for r, row in rep2.edge_maps[e].items():
            combined[r + off_v] = {c + off_u: val for c, val in row.items()}
        maps[e] = combined

    return QuiverRepresentation(quiver=quiver, dimensions=dims, edge_maps=maps)


def simple_representation(quiver: FiniteQuiver[V, E], vertex: V) -> QuiverRepresentation[float, V, E]:
    r"""Construct the simple 1-dimensional representation $S(i)$ concentrated at `vertex` with zero arrow maps."""
    if vertex not in quiver.vertices:
        raise ValueError(f'Vertex {vertex!r} not in quiver.')
    dims = {v: (1 if v == vertex else 0) for v in quiver.vertices}
    maps: dict[E, SparseMatrix[int, float]] = {e: {} for e in quiver.edges}
    return QuiverRepresentation(quiver=quiver, dimensions=dims, edge_maps=maps)


def interval_representation(
    quiver: FiniteQuiver[V, E],
    support_vertices: Sequence[V],
) -> QuiverRepresentation[float, V, E]:
    r"""Construct the thin indecomposable indicator representation with $K^1$ on `support_vertices`
    and identity maps $[1]$ on every arrow whose endpoints both lie in `support_vertices`.
    """
    sup = set(support_vertices)
    missing = sup - set(quiver.vertices)
    if missing:
        raise ValueError(f'Support vertices not in quiver: {missing!r}.')
    dims = {v: (1 if v in sup else 0) for v in quiver.vertices}
    maps: dict[E, SparseMatrix[int, float]] = {}
    for e in quiver.edges:
        if quiver.source(e) in sup and quiver.target(e) in sup:
            maps[e] = {0: {0: 1.0}}
        else:
            maps[e] = {}
    return QuiverRepresentation(quiver=quiver, dimensions=dims, edge_maps=maps)


def euler_form(
    quiver: FiniteQuiver[V, E],
    dim_u: Mapping[V, int] | Sequence[int],
    dim_v: Mapping[V, int] | Sequence[int],
) -> int:
    r"""Evaluate the non-symmetric Euler bilinear form
    $\langle \mathbf{u}, \mathbf{v} \rangle_Q = \sum_i u_i v_i - \sum_{\alpha: i \to j} u_i v_j$.
    """
    u_vec = _normalize_dim_vector(quiver, dim_u)
    v_vec = _normalize_dim_vector(quiver, dim_v)
    idx = {v: i for i, v in enumerate(quiver.vertices)}
    vertex_term = sum(ui * vi for ui, vi in zip(u_vec, v_vec))
    edge_term = sum(u_vec[idx[quiver.source(e)]] * v_vec[idx[quiver.target(e)]] for e in quiver.edges)
    return vertex_term - edge_term


def tits_quadratic_form(
    quiver: FiniteQuiver[V, E],
    dim_vec: Mapping[V, int] | Sequence[int],
) -> int:
    r"""Evaluate the Euler-Tits quadratic form
    $q_Q(\mathbf{d}) = \sum_{i \in V_Q} d_i^2 - \sum_{\alpha \in E_Q} d_{s(\alpha)} d_{t(\alpha)}$.
    """
    return euler_form(quiver, dim_vec, dim_vec)


def bgp_reflect_dimension(
    quiver: FiniteQuiver[V, E],
    dim_vec: Mapping[V, int],
    vertex: V,
) -> dict[V, int]:
    r"""Apply the Bernstein-Gelfand-Ponomarev (Weyl) simple reflection $s_i$ to a dimension vector:
    $$(s_i \mathbf{d})_j = \begin{cases}
        \sum_{\text{adj } k \text{ to } i} d_k - d_i & \text{if } j = i, \\
        d_j & \text{if } j \neq i.
    \end{cases}$$
    Preserves the Tits quadratic form $q_Q(s_i \mathbf{d}) = q_Q(\mathbf{d})$ on loop-free quivers.
    """
    if vertex not in quiver.vertices:
        raise ValueError(f'Vertex {vertex!r} not in quiver.')
    for e in quiver.edges:
        if quiver.source(e) == vertex and quiver.target(e) == vertex:
            raise ValueError(f'Cannot apply BGP reflection at vertex {vertex!r} with a self-loop.')
    out = {v: int(dim_vec[v]) for v in quiver.vertices}
    neighbor_sum = 0
    for e in quiver.edges:
        if quiver.source(e) == vertex:
            neighbor_sum += out[quiver.target(e)]
        elif quiver.target(e) == vertex:
            neighbor_sum += out[quiver.source(e)]
    out[vertex] = neighbor_sum - out[vertex]
    return out


def _classify_connected_tree(
    n: int,
    adj: dict[int, list[int]],
) -> str:
    """Classify a simple connected tree into ADE Dynkin, extended Euclidean ~D/~E, or Wild."""
    degrees = [len(adj[i]) for i in range(n)]
    branch_nodes = [i for i, d in enumerate(degrees) if d >= 3]

    if not branch_nodes:
        return f'A{n}'

    if len(branch_nodes) == 1:
        center = branch_nodes[0]
        deg = degrees[center]
        arms: list[int] = []
        for nbr in adj[center]:
            arm_len = 1
            prev, cur = center, nbr
            while len(adj[cur]) == 2:
                nxt = adj[cur][0] if adj[cur][1] == prev else adj[cur][1]
                prev, cur = cur, nxt
                arm_len += 1
            arms.append(arm_len)
        arms.sort()
        if deg == 3:
            arm_tuple = (arms[0], arms[1], arms[2])
            if arm_tuple[0] == 1 and arm_tuple[1] == 1:
                return f'D{n}'
            exact_e = {
                (1, 2, 2): 'E6',
                (1, 2, 3): 'E7',
                (1, 2, 4): 'E8',
                (2, 2, 2): '~E6',
                (1, 3, 3): '~E7',
                (1, 2, 5): '~E8',
            }
            return exact_e.get(arm_tuple, 'Wild')
        if deg == 4 and arms == [1, 1, 1, 1]:
            return '~D4'
        return 'Wild'

    if len(branch_nodes) == 2 and all(degrees[b] == 3 for b in branch_nodes):
        # Extended ~D_n (n >= 5): two degree-3 hubs, each with two length-1 leaves
        b1, b2 = branch_nodes
        leaves_b1 = sum(1 for nbr in adj[b1] if degrees[nbr] == 1)
        leaves_b2 = sum(1 for nbr in adj[b2] if degrees[nbr] == 1)
        if leaves_b1 == 2 and leaves_b2 == 2:
            return f'~D{n - 1}'

    return 'Wild'


def _classify_connected_component(comp: FiniteQuiver[V, E]) -> tuple[Literal['finite', 'tame', 'wild'], str]:
    """Classify a single connected quiver component into (rep_type, dynkin_label)."""
    n = comp.num_vertices
    m = comp.num_edges
    idx = {v: i for i, v in enumerate(comp.vertices)}

    loops = sum(1 for e in comp.edges if comp.source(e) == comp.target(e))
    if loops > 0:
        if n == 1 and m == 1:
            return 'tame', '~A0'
        return 'wild', 'Wild'

    # Count undirected multiplicities between distinct vertices
    pair_counts: dict[tuple[int, int], int] = {}
    for e in comp.edges:
        u, v = idx[comp.source(e)], idx[comp.target(e)]
        pair = (u, v) if u < v else (v, u)
        pair_counts[pair] = pair_counts.get(pair, 0) + 1

    max_mult = max(pair_counts.values(), default=0)
    if max_mult > 1:
        if n == 2 and m == 2 and max_mult == 2:
            return 'tame', '~A1'
        return 'wild', 'Wild'

    # Simple connected undirected graph
    if m == n:
        # Cycle graph iff every vertex has degree 2
        deg = [0] * n
        for u, v in pair_counts:
            deg[u] += 1
            deg[v] += 1
        if all(d == 2 for d in deg):
            return 'tame', f'~A{n - 1}'
        return 'wild', 'Wild'

    if m > n:
        return 'wild', 'Wild'

    # Simple connected tree (m == n - 1)
    adj: dict[int, list[int]] = {i: [] for i in range(n)}
    for u, v in pair_counts:
        adj[u].append(v)
        adj[v].append(u)
    label = _classify_connected_tree(n, adj)
    if label == 'Wild':
        return 'wild', 'Wild'
    if label.startswith('~'):
        return 'tame', label
    return 'finite', label


def classify_dynkin_type(quiver: FiniteQuiver[V, E]) -> str:
    r"""Identify the Dynkin / Euclidean ADE label of a quiver (e.g. `'A3'`, `'D4'`, `'E6'`, `'~A1'`, `'Wild'`).

    Disconnected quivers return `' + '`-joined component labels (e.g. `'A2 + D4'`).
    """
    if quiver.num_vertices == 0:
        return 'Empty'
    labels = [_classify_connected_component(c)[1] for c in quiver.connected_components()]
    return ' + '.join(labels)


def classify_representation_type(quiver: FiniteQuiver[V, E]) -> Literal['finite', 'tame', 'wild']:
    r"""Classify quiver representation type via Gabriel's ADE & Donovan-Freislich-Nazarova theorems.

    Returns:
        - `'finite'`: Every connected component is simply-laced Dynkin ($A_n, D_n, E_6, E_7, E_8$)
          (equivalently, the Tits form $q_Q$ is positive definite).
        - `'tame'`: No wild component and at least one extended Euclidean component
          ($\widetilde{A}_n, \widetilde{D}_n, \widetilde{E}_6, \widetilde{E}_7, \widetilde{E}_8$)
          (equivalently, $q_Q$ is positive semidefinite and singular).
        - `'wild'`: Indefinite Tits form (contains wild subquiver).
    """
    if quiver.num_vertices == 0:
        return 'finite'
    rep_types = [_classify_connected_component(c)[0] for c in quiver.connected_components()]
    if 'wild' in rep_types:
        return 'wild'
    if 'tame' in rep_types:
        return 'tame'
    return 'finite'


def gabriel_positive_roots(quiver: FiniteQuiver[V, E]) -> list[dict[V, int]]:
    r"""Return all positive roots $\Phi^+$ (dimension vectors of indecomposables) of a finite-type ADE quiver.

    By Gabriel's Theorem (1972), isomorphism classes of indecomposable representations of an ADE
    quiver $Q$ are in exact 1-to-1 bijection with the positive roots $\Phi^+$ of the associated
    simply-laced root system (`RootSystem`), each satisfying $q_Q(\alpha) = 1$.
    """
    rep_type = classify_representation_type(quiver)
    if rep_type != 'finite':
        raise ValueError(
            f'Gabriel bijection applies only to finite-type ADE quivers; '
            f'got {rep_type!r} ({classify_dynkin_type(quiver)}).'
        )
    if quiver.num_vertices == 0:
        return []

    roots_as_dicts: list[dict[V, int]] = []
    for comp in quiver.connected_components():
        dynkin_label = _classify_connected_component(comp)[1]
        rs = RootSystem.from_cartan_matrix(comp.symmetric_cartan_matrix(), dynkin_type=dynkin_label)
        for root in rs.positive_roots:
            dim_dict: dict[V, int] = dict.fromkeys(quiver.vertices, 0)
            for v_comp, coeff in zip(comp.vertices, root):
                dim_dict[v_comp] = coeff
            roots_as_dicts.append(dim_dict)

    return roots_as_dicts


def dynkin_quiver(
    family: str,
    rank: int | None = None,
    orientation: Literal['linear', 'alternating'] = 'linear',
) -> FiniteQuiver[int, str]:
    r"""Build a canonical simply-laced ADE Dynkin quiver ($A_n, D_n, E_6, E_7, E_8$)
    matching the vertex ordering of `algebrax.lie.RootSystem`.

    Algebraic Signature:
        $Q_{\mathrm{ADE}} = \langle V_Q, E_Q, s, t \rangle$
    """
    fam = family.upper().strip()
    if fam not in ('A', 'D', 'E6', 'E7', 'E8'):
        raise ValueError(f'Gabriel ADE quivers must be simply-laced (A, D, E6, E7, E8); got {family!r}.')
    rs = RootSystem.from_dynkin(fam, rank)

    n = rs.rank
    c_mat = rs.cartan_matrix
    verts = tuple(range(n))

    # Build undirected edges from off-diagonal -1 entries of Cartan matrix
    undirected: list[tuple[int, int]] = []
    for i in range(n):
        for j in range(i + 1, n):
            if c_mat[i][j] == -1:
                undirected.append((i, j))

    # Compute bipartition for alternating (sink/source) orientation
    color: dict[int, int] = {}
    if orientation == 'alternating':
        adj: dict[int, list[int]] = {i: [] for i in verts}
        for u, v in undirected:
            adj[u].append(v)
            adj[v].append(u)
        queue = deque([0])
        color[0] = 0
        while queue:
            cur = queue.popleft()
            for nbr in adj[cur]:
                if nbr not in color:
                    color[nbr] = 1 - color[cur]
                    queue.append(nbr)

    edge_specs: list[tuple[str, int, int]] = []
    for idx_e, (u, v) in enumerate(undirected):
        if orientation == 'alternating' and color.get(u, 0) == 1:
            edge_specs.append((f'e{idx_e}', v, u))
        else:
            edge_specs.append((f'e{idx_e}', u, v))
    return FiniteQuiver.from_edges(verts, edge_specs)


def kronecker_quiver(num_arrows: int = 2) -> FiniteQuiver[int, str]:
    r"""Build the $m$-arrow Kronecker quiver $0 \rightrightarrows 1$.

    Algebraic Signature:
        $K_m = \langle \{0, 1\}, \{a_0, \dots, a_{m-1}\}, s, t \rangle$

    `m=1` is $A_2$ (finite), `m=2` is $\widetilde{A}_1$ (tame), and `m>=3` is wild.
    """
    if num_arrows < 1:
        raise ValueError(f'num_arrows must be >= 1, got {num_arrows}.')
    return FiniteQuiver.from_edges((0, 1), [(f'a{k}', 0, 1) for k in range(num_arrows)])


def cycle_quiver(n: int) -> FiniteQuiver[int, str]:
    r"""Build the oriented $n$-cycle quiver $\widetilde{A}_{n-1}$ ($n \ge 1$; $n=1$ is the Jordan self-loop quiver).

    Algebraic Signature:
        $\widetilde{A}_{n-1} = \langle \mathbb{Z}_n, \{e_0, \dots, e_{n-1}\}, s, t \rangle$
    """
    if n < 1:
        raise ValueError(f'cycle_quiver requires n >= 1, got {n}.')
    return FiniteQuiver.from_edges(tuple(range(n)), [(f'e{i}', i, (i + 1) % n) for i in range(n)])


def to_cellular_sheaf(rep: QuiverRepresentation[Any, V, E]) -> CellularSheaf[V]:
    r"""Convert a simple loop-free quiver representation into an equivalent 1D `CellularSheaf`.

    For each directed edge $\alpha: u \to v$, sets edge stalk $\mathcal{F}(e) = V_v$ with
    restriction maps $\rho_{u \trianglelefteq e} = M_\alpha$ and $\rho_{v \trianglelefteq e} = \mathbf{I}_{d_v}$.
    Global sections $x \in H^0(G; \mathcal{F}) = \ker \delta_{\mathcal{F}}$ then satisfy
    $x_v = M_\alpha x_u$ identically for every arrow $\alpha: u \to v$.
    """
    quiver = rep.quiver
    for v in quiver.vertices:
        if rep.dimensions[v] <= 0:
            raise ValueError(
                f'CellularSheaf requires positive stalk dimensions; vertex {v!r} has dim {rep.dimensions[v]}.'
            )

    seen_pairs: set[frozenset[V]] = set()
    sheaf: CellularSheaf[V] = CellularSheaf()
    for v in quiver.vertices:
        sheaf.add_vertex(v, rep.dimensions[v])

    for e in quiver.edges:
        u = quiver.source(e)
        v = quiver.target(e)
        if u == v:
            raise ValueError(f'CellularSheaf does not support self-loop edge {e!r} on vertex {u!r}.')
        pair = frozenset((u, v))
        if pair in seen_pairs:
            raise ValueError(
                f'CellularSheaf requires a simple graph without parallel/anti-parallel edges between {u!r} and {v!r}.'
            )
        seen_pairs.add(pair)
        dv = rep.dimensions[v]
        rho_u = {r: {c: float(val) for c, val in row.items()} for r, row in rep.edge_maps[e].items()}
        rho_v = _identity_sparse(dv)
        sheaf.add_edge(u, v, dim=dv, rho_u=rho_u, rho_v=rho_v)

    return sheaf


def from_cellular_sheaf(
    sheaf: CellularSheaf[V],
    mode: Literal['auto', 'direct', 'incidence'] = 'auto',
) -> QuiverRepresentation[float, Any, Any]:
    r"""Convert a 1D `CellularSheaf` into a `QuiverRepresentation`.

    Modes:
        - `'direct'`: Requires each canonical edge $e = (u, v)$ to have an identity restriction map
          on one endpoint ($d_e = d_v, \rho_v = I$ or $d_e = d_u, \rho_u = I$), recovering the
          exact vertex-to-vertex directed quiver representation inverse to `to_cellular_sheaf`.
        - `'incidence'`: Always succeeds for any `CellularSheaf`; builds the bipartite incidence
          quiver with vertices $V \cup E$ and directed arrows $(v \to e)$ carrying $\rho_{v \trianglelefteq e}$.
        - `'auto'`: Uses `'direct'` when every edge has an identity endpoint restriction, else `'incidence'`.
    """
    if mode in ('auto', 'direct'):
        can_direct = True
        direct_edges: list[tuple[tuple[V, V], V, V, SparseMatrix[int, float]]] = []
        for canon_e, d_e in sheaf.edge_stalks.items():
            u, v = canon_e
            rho_u = sheaf.restrictions.get((u, canon_e), {})
            rho_v = sheaf.restrictions.get((v, canon_e), {})
            if sheaf.vertex_stalks[v] == d_e and _is_identity_sparse(rho_v, d_e):
                direct_edges.append((canon_e, u, v, rho_u))
            elif sheaf.vertex_stalks[u] == d_e and _is_identity_sparse(rho_u, d_e):
                direct_edges.append((canon_e, v, u, rho_v))
            else:
                can_direct = False
                break

        if can_direct:
            verts = tuple(sheaf.vertex_stalks.keys())
            q = FiniteQuiver.from_edges(verts, [(e_id, s, t) for e_id, s, t, _ in direct_edges])
            maps = {e_id: mat for e_id, _, _, mat in direct_edges}
            return QuiverRepresentation(quiver=q, dimensions=dict(sheaf.vertex_stalks), edge_maps=maps)
        if mode == 'direct':
            raise ValueError(
                'Cannot convert CellularSheaf in direct mode: at least one edge lacks an identity restriction map. '
                "Use mode='incidence' for general cellular sheaves."
            )

    # Bipartite incidence quiver: vertices = [('v', v), ...] + [('e', edge), ...]
    v_nodes: list[tuple[str, Any]] = [('v', v) for v in sheaf.vertex_stalks]
    e_nodes: list[tuple[str, Any]] = [('e', e) for e in sheaf.edge_stalks]
    all_nodes = tuple(v_nodes + e_nodes)
    dims: dict[tuple[str, Any], int] = {('v', v): d for v, d in sheaf.vertex_stalks.items()}
    for e, d in sheaf.edge_stalks.items():
        dims[('e', e)] = d

    edge_specs: list[tuple[tuple[V, tuple[V, V]], tuple[str, Any], tuple[str, Any]]] = []
    maps_inc: dict[tuple[V, tuple[V, V]], SparseMatrix[int, float]] = {}
    for canon_e in sheaf.edge_stalks:
        u, v = canon_e
        for endpoint in (u, v):
            arrow_id = (endpoint, canon_e)
            edge_specs.append((arrow_id, ('v', endpoint), ('e', canon_e)))
            maps_inc[arrow_id] = sheaf.restrictions.get((endpoint, canon_e), {})

    q_inc = FiniteQuiver.from_edges(all_nodes, edge_specs)
    return QuiverRepresentation(quiver=q_inc, dimensions=dims, edge_maps=maps_inc)


def _compose_morphism_check(
    rep1: QuiverRepresentation[Any, V, E],
    rep2: QuiverRepresentation[Any, V, E],
    morphism_maps: Mapping[V, SparseMatrix[int, Any]],
    tol: float,
) -> bool:
    """Internal helper verifying f_{t(e)} @ M_e == N_e @ f_{s(e)} on all arrows."""
    for e in rep1.quiver.edges:
        u = rep1.quiver.source(e)
        v = rep1.quiver.target(e)
        lhs = dot(morphism_maps[v], rep1.edge_maps[e])
        rhs = dot(rep2.edge_maps[e], morphism_maps[u])
        if not sparse_matrices_equal(lhs, rhs, tol=tol):
            return False
    return True
