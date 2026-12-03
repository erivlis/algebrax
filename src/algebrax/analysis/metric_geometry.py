"""
Metric curvature invariants, nonlinear Poincaré inequalities, and convex mean width.

Provides finite-metric Hadamard / Alexandrov CAT(0) four-point comparison, Mendel-Naor
nonlinear Poincaré variance-to-energy ratios over Markov graphs, convex support functions,
and exact Cauchy-Crofton planar mean width.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from itertools import combinations
from typing import Literal, TypeVar

from algebrax.typing import SparseMatrix

K = TypeVar('K')

__all__ = [
    'is_cat0_four_point',
    'nonlinear_poincare_ratio',
    'planar_mean_width',
    'support_function',
]


def _require_finite(val: float, label: str) -> float:
    """Convert numeric value to float and reject NaN/infinite inputs."""
    fval = float(val)
    if not math.isfinite(fval):
        raise ValueError(f'{label} must be finite, got {val!r}.')
    return fval


def _collect_metric_nodes(
    *matrices: SparseMatrix[K, float],
    nodes: Iterable[K] | None = None,
) -> list[K]:
    """Collect an ordered list of unique metric/graph nodes."""
    if nodes is not None:
        out: list[K] = []
        seen: set[K] = set()
        for node in nodes:
            if node not in seen:
                seen.add(node)
                out.append(node)
        return out

    inferred: list[K] = []
    seen_inferred: set[K] = set()
    for mat in matrices:
        for row_k, cols in mat.items():
            if row_k not in seen_inferred:
                seen_inferred.add(row_k)
                inferred.append(row_k)
            for col_k in cols:
                if col_k not in seen_inferred:
                    seen_inferred.add(col_k)
                    inferred.append(col_k)
    return inferred


def _lookup_symmetric_distance(
    distance_matrix: SparseMatrix[K, float],
    u: K,
    v: K,
    tol: float,
) -> float:
    """Resolve and validate finite, non-negative, symmetric pairwise distance d(u, v)."""
    row_u = distance_matrix.get(u)
    row_v = distance_matrix.get(v)
    has_uv = row_u is not None and v in row_u
    has_vu = row_v is not None and u in row_v

    if u == v:
        if row_u is not None and u in row_u:
            diag = _require_finite(row_u[u], f'Diagonal distance d({u!r}, {u!r})')
        else:
            diag = 0.0
        if abs(diag) > max(tol, 1e-12):
            raise ValueError(f'Diagonal distance d({u!r}, {u!r}) must be 0, got {diag}.')
        return 0.0

    if has_uv and has_vu:
        assert row_u is not None
        assert row_v is not None
        d_uv = _require_finite(row_u[v], f'Distance d({u!r}, {v!r})')
        d_vu = _require_finite(row_v[u], f'Distance d({v!r}, {u!r})')
        if abs(d_uv - d_vu) > max(tol, 1e-9):
            raise ValueError(f'Asymmetric distance entries d({u!r}, {v!r})={d_uv} vs d({v!r}, {u!r})={d_vu}.')
        dist = 0.5 * (d_uv + d_vu)
    elif has_uv:
        assert row_u is not None
        dist = _require_finite(row_u[v], f'Distance d({u!r}, {v!r})')
    elif has_vu:
        assert row_v is not None
        dist = _require_finite(row_v[u], f'Distance d({v!r}, {u!r})')
    else:
        dist = 0.0

    if dist < -max(tol, 1e-12):
        raise ValueError(f'Metric distances must be non-negative, got d({u!r}, {v!r})={dist}.')
    return max(0.0, dist)


def _squared_distance_table(
    distance_matrix: SparseMatrix[K, float],
    node_list: Sequence[K],
    tol: float,
) -> list[list[float]]:
    """Build dense n x n squared-distance lookup table for `node_list`."""
    n = len(node_list)
    d2 = [[0.0] * n for _ in range(n)]
    for i in range(n):
        _lookup_symmetric_distance(distance_matrix, node_list[i], node_list[i], tol)
        for j in range(i + 1, n):
            d_ij = _lookup_symmetric_distance(distance_matrix, node_list[i], node_list[j], tol)
            sq = d_ij * d_ij
            d2[i][j] = sq
            d2[j][i] = sq
    return d2


def is_cat0_four_point(
    distance_matrix: SparseMatrix[K, float],
    *,
    nodes: Iterable[K] | None = None,
    tol: float = 1e-9,
) -> tuple[bool, float]:
    r"""Audit Alexandrov's four-point $\mathrm{CAT}(0)$ non-positive curvature inequality.

    Algebraic Signature:
        $\forall a, b, c, d \in X:\quad d(a, c)^2 + d(b, d)^2 \le d(a, b)^2 + d(b, c)^2 + d(c, d)^2 + d(d, a)^2$

    Exploits $D_4$ dihedral symmetry across unordered 4-subsets (3 diagonal pairings each) and
    degenerate 3-point apex quadruples $(a, b, c, b)$ to evaluate the exact universal quantifier
    over all $|X|^4$ tuples with an 8x constant-factor reduction.

    Args:
        distance_matrix: Symmetric pairwise distance mapping `SparseMatrix[K, float]`.
        nodes: Optional explicit node sequence (inferred from `distance_matrix` keys if `None`).
        tol: Numerical tolerance for non-positivity of the maximum violation (default `1e-9`).

    Returns:
        Tuple `(is_cat0, max_violation)` where `max_violation >= 0.0` is the largest excess
        $d(a, c)^2 + d(b, d)^2 - \big(d(a, b)^2 + d(b, c)^2 + d(c, d)^2 + d(d, a)^2\big)$.
    """
    node_list = _collect_metric_nodes(distance_matrix, nodes=nodes)
    n = len(node_list)
    d2 = _squared_distance_table(distance_matrix, node_list, tol)
    if n <= 2:
        return True, 0.0

    max_violation = 0.0

    # Degenerate 3-point quadruples (a, b, c, b): d(a, c)^2 <= 2(d(a, b)^2 + d(b, c)^2)
    for i, j, k in combinations(range(n), 3):
        dij, dik, djk = d2[i][j], d2[i][k], d2[j][k]
        max_violation = max(
            max_violation,
            dik - 2.0 * (dij + djk),
            djk - 2.0 * (dij + dik),
            dij - 2.0 * (dik + djk),
        )

    # Distinct 4-point cyclic quadrilaterals (3 diagonal pairings mod D_4 symmetry)
    for i, j, k, m in combinations(range(n), 4):
        dij, dik, dim = d2[i][j], d2[i][k], d2[i][m]
        djk, djm, dkm = d2[j][k], d2[j][m], d2[k][m]
        max_violation = max(
            max_violation,
            (dik + djm) - (dij + djk + dkm + dim),
            (dij + dkm) - (dik + djk + djm + dim),
            (dim + djk) - (dij + djm + dkm + dik),
        )

    return max_violation <= tol, max_violation


def _resolve_stationary_weights(
    node_list: Sequence[K],
    degrees: Sequence[float],
    stationary: Mapping[K, float] | Literal['uniform', 'degree'],
    tol: float,
) -> list[float]:
    """Resolve and normalize a probability distribution over `node_list`."""
    n = len(node_list)
    if isinstance(stationary, str):
        if stationary == 'uniform':
            return [1.0 / float(n)] * n
        if stationary == 'degree':
            total_deg = sum(degrees)
            if total_deg <= tol:
                raise ValueError('Total graph degree must be positive to build degree-weighted stationary measure.')
            return [d / total_deg for d in degrees]
        raise ValueError(f"stationary must be 'uniform', 'degree', or a Mapping, got {stationary!r}.")
    if not isinstance(stationary, Mapping):
        raise TypeError(f"stationary must be 'uniform', 'degree', or a Mapping, got {type(stationary).__name__}.")

    raw_weights: list[float] = []
    for node in node_list:
        w = _require_finite(stationary.get(node, 0.0), f'Stationary weight for {node!r}')
        if w < -tol:
            raise ValueError(f'Stationary weight for {node!r} must be non-negative, got {w}.')
        raw_weights.append(max(0.0, w))
    total = sum(raw_weights)
    if total <= tol:
        raise ValueError('Stationary distribution must have strictly positive total mass.')
    return [w / total for w in raw_weights]


def nonlinear_poincare_ratio(
    adjacency: SparseMatrix[K, float],
    distance_matrix: SparseMatrix[K, float],
    *,
    nodes: Iterable[K] | None = None,
    stationary: Mapping[K, float] | Literal['uniform', 'degree'] = 'uniform',
    tol: float = 1e-12,
) -> tuple[float, float, float]:
    r"""Compute the Mendel-Naor nonlinear Poincaré variance-to-energy ratio on a weighted graph.

    Algebraic Signature:
        $\mathcal{R}_{G,\pi}(d) = \frac{\mathcal{V}_\pi(d)}{\mathcal{E}_{G,\pi}(d)}, \quad
        \mathcal{V}_\pi(d) = \sum_{u,v \in V} \pi_u \pi_v\, d(u, v)^2, \quad
        \mathcal{E}_{G,\pi}(d) = \sum_{u,v \in V} \pi_u G_{uv}\, d(u, v)^2$

    Each row of `adjacency` is normalized to a stochastic Markov transition kernel $G_{uv}$.
    By default `stationary='uniform'` uses $\pi_u = 1/|V|$ (exact for regular / vertex-transitive
    graphs such as Grassmannians and cycles); pass `stationary='degree'` for the reversible
    stationary measure $\pi_u = \deg(u) / \sum_w \deg(w)$ on irregular undirected graphs, or pass
    an explicit probability mapping.

    Args:
        adjacency: Non-negative graph adjacency weights `SparseMatrix[K, float]` without isolated nodes.
        distance_matrix: Symmetric pairwise metric `SparseMatrix[K, float]` on the vertex set.
        nodes: Optional explicit vertex set (inferred from `adjacency` and `distance_matrix` if `None`).
        stationary: Stationary measure `'uniform'`, `'degree'`, or explicit `Mapping[K, float]`.
        tol: Zero-detection threshold for degree, variance, and energy (default `1e-12`).

    Returns:
        Tuple `(ratio, variance, energy)`.
    """
    node_list = _collect_metric_nodes(adjacency, distance_matrix, nodes=nodes)
    n = len(node_list)
    if n == 0:
        raise ValueError('Cannot compute nonlinear Poincaré ratio on an empty vertex set.')

    node_idx = {node: idx for idx, node in enumerate(node_list)}
    d2 = _squared_distance_table(distance_matrix, node_list, tol)

    degrees: list[float] = []
    step_energies: list[float] = []
    for i, u in enumerate(node_list):
        row = adjacency.get(u, {})
        deg = 0.0
        weighted_step = 0.0
        for v, raw_w in row.items():
            if v not in node_idx:
                continue
            w = _require_finite(raw_w, f'Adjacency weight ({u!r}, {v!r})')
            if w < -tol:
                raise ValueError(f'Adjacency weight ({u!r}, {v!r}) must be non-negative, got {w}.')
            if w > 0.0:
                deg += w
                weighted_step += w * d2[i][node_idx[v]]
        if deg <= tol:
            raise ValueError(f'Vertex {u!r} has zero outgoing weight; Markov kernel is undefined.')
        degrees.append(deg)
        step_energies.append(weighted_step / deg)

    pi = _resolve_stationary_weights(node_list, degrees, stationary, tol)
    variance = sum(pi[i] * pi[j] * d2[i][j] for i in range(n) for j in range(n))
    energy = sum(pi[i] * step_energies[i] for i in range(n))

    if variance <= tol:
        ratio = 0.0
    elif energy <= tol:
        ratio = math.inf
    else:
        ratio = variance / energy
    return ratio, variance, energy


def support_function(
    points: Sequence[Sequence[float]],
    direction: Sequence[float],
) -> float:
    r"""Evaluate the convex support function $s_S(u) = \max_{x \in S} \langle u, x \rangle$.

    Args:
        points: Non-empty finite generating point set $S \subset \mathbb{R}^d$.
        direction: Direction vector $u \in \mathbb{R}^d$.

    Returns:
        Maximum inner product $\max_{x \in S} \sum_{k=1}^d u_k x_k$.
    """
    if not points:
        raise ValueError('Point set for support_function must be non-empty.')
    dim = len(direction)
    if dim == 0:
        raise ValueError('Direction vector for support_function must be non-empty.')
    dir_floats = [_require_finite(c, f'Direction coordinate [{k}]') for k, c in enumerate(direction)]
    best = -math.inf
    for idx, pt in enumerate(points):
        if len(pt) != dim:
            raise ValueError(f'Point dimension {len(pt)} does not match direction dimension {dim}.')
        dot_val = sum(_require_finite(pt[k], f'Point[{idx}][{k}]') * dir_floats[k] for k in range(dim))
        if dot_val > best:
            best = dot_val
    return best


def _cross_2d(
    origin: tuple[float, float],
    pt_a: tuple[float, float],
    pt_b: tuple[float, float],
) -> float:
    """2D oriented cross product (pt_a - origin) x (pt_b - origin)."""
    return (pt_a[0] - origin[0]) * (pt_b[1] - origin[1]) - (pt_a[1] - origin[1]) * (pt_b[0] - origin[0])


def planar_mean_width(points: Sequence[tuple[float, float]]) -> float:
    r"""Compute exact planar Cauchy-Crofton mean width $W(S) = \frac{1}{2}\operatorname{per}(\operatorname{conv}(S))$.

    Algebraic Signature:
        $W(S) = \frac{1}{4} \int_{0}^{2\pi} \big(s_S(\theta) + s_S(\theta + \pi)\big)\, d\theta
        = \frac{1}{2}\operatorname{per}\big(\operatorname{conv}(S)\big)$

    Uses Andrew's $O(n \log n)$ monotone-chain convex hull:
    - Single point: $W(\{p\}) = 0$.
    - Line segment $[p, q]$: $W(\{p, q\}) = \|q - p\|_2$.
    - Convex polygon: half of the Euclidean boundary perimeter; interior points contribute zero cost.

    Args:
        points: Non-empty sequence of finite planar coordinate pairs `(x, y)`.

    Returns:
        Exact planar mean width $W(S) \ge 0.0$.
    """
    if not points:
        raise ValueError('Point set for planar_mean_width must be non-empty.')
    pts: list[tuple[float, float]] = []
    for idx, pt in enumerate(points):
        if len(pt) != 2:
            raise ValueError(f'Planar points must have length 2, got {len(pt)}.')
        x = _require_finite(pt[0], f'Point[{idx}][0]')
        y = _require_finite(pt[1], f'Point[{idx}][1]')
        pts.append((x, y))

    unique_pts = sorted(set(pts))
    if len(unique_pts) <= 1:
        return 0.0

    lower: list[tuple[float, float]] = []
    for p in unique_pts:
        while len(lower) >= 2 and _cross_2d(lower[-2], lower[-1], p) <= 0.0:
            lower.pop()
        lower.append(p)

    upper: list[tuple[float, float]] = []
    for p in reversed(unique_pts):
        while len(upper) >= 2 and _cross_2d(upper[-2], upper[-1], p) <= 0.0:
            upper.pop()
        upper.append(p)

    hull = lower[:-1] + upper[:-1]
    if len(hull) <= 1:
        return 0.0
    if len(hull) == 2:
        return math.hypot(hull[1][0] - hull[0][0], hull[1][1] - hull[0][1])

    perimeter = sum(
        math.hypot(hull[(i + 1) % len(hull)][0] - hull[i][0], hull[(i + 1) % len(hull)][1] - hull[i][1])
        for i in range(len(hull))
    )
    return 0.5 * perimeter
