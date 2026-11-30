r"""
Tropical algebraic geometry: tropical polynomial semirings, hypersurfaces, Newton polytope
subdivisions, Noether zero-tension vertex balancing, and Dressian / tropical Grassmannian relations.

Reuses the unboxed sparse multivariate polynomial carrier `SparseMPoly[float] = dict[tuple[int, ...], float]`
over `TropicalSemiring` (min-plus) or `ArcticSemiring` (max-plus):
- `tropical_eval` and `active_monomials`: Tropical polynomial evaluation and active optimum locus.
- `TropicalPolynomialAlgebra`: Commutative idempotent semiring of multivariate tropical polynomials.
- `TropicalCellComplex` and `TropicalHypersurface`: Polyhedral corner locus $\mathcal{T}(f) \subseteq \mathbb{R}^n$,
  dual regular Newton polytope subdivision, exact integer lattice weights, Noether zero-tension
  balancing residuals, tropical curve genus, and bridges to `SimplicialComplex` and `CellularSheaf`.
- `tropical_plucker_relations`: Tropical Plücker polynomials cutting out the Dressian
  $\operatorname{Trop}(\operatorname{Gr}(k, n))$.
"""

from __future__ import annotations

import html
import itertools
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from algebrax.algebra import (
    CommSemiring,
    LawIdempotent,
    Monomial,
    Semiring,
    SparseMPoly,
    StandardField,
    monomial_add,
)
from algebrax.matrix.eliminate import nullspace, sparse_rref
from algebrax.semiring import ArcticSemiring, TropicalSemiring
from algebrax.topology.homology import SimplicialComplex
from algebrax.topology.sheaf import CellularSheaf
from algebrax.variety._mixins import GeometricVariety

_INF = float('inf')
_NEG_INF = float('-inf')
_Q_FIELD = StandardField(Fraction)


def _resolve_semiring(
    semiring: TropicalSemiring | ArcticSemiring | None,
) -> tuple[TropicalSemiring | ArcticSemiring, int]:
    """Validate and normalize the tropical semiring, returning `(instance, sign)`.

    `sign == +1` for `TropicalSemiring` (min-plus) and `sign == -1` for `ArcticSemiring` (max-plus).
    """
    if semiring is None:
        return TropicalSemiring(), 1
    if isinstance(semiring, TropicalSemiring):
        return semiring, 1
    if isinstance(semiring, ArcticSemiring):
        return semiring, -1
    raise TypeError(f'Expected TropicalSemiring or ArcticSemiring, got {type(semiring).__name__}.')


def _validate_monomial(mon: Monomial, n_vars: int) -> None:
    """Validate that `mon` is a tuple of `n_vars` non-negative integers."""
    if not isinstance(mon, tuple) or len(mon) != n_vars:
        raise ValueError(f'Monomial {mon!r} must be a tuple of length {n_vars}.')
    for exp in mon:
        if isinstance(exp, bool) or not isinstance(exp, int) or exp < 0:
            raise ValueError(f'Monomial {mon!r} exponents must be non-negative integers.')


def _clean_tropical_poly(
    poly: Mapping[Monomial, float],
    n_vars: int,
    semiring: TropicalSemiring | ArcticSemiring,
) -> SparseMPoly[float]:
    """Validate and prune a sparse tropical polynomial, dropping absorbing zero entries."""
    zero = semiring.zero
    forbidden_inf = _NEG_INF if zero == _INF else _INF
    cleaned: SparseMPoly[float] = {}
    for mon, raw_coeff in poly.items():
        _validate_monomial(mon, n_vars)
        coeff = float(raw_coeff)
        if math.isnan(coeff):
            raise ValueError(f'Tropical polynomial coefficient at {mon!r} cannot be NaN.')
        if coeff == forbidden_inf:
            raise ValueError(
                f'Tropical polynomial coefficient at {mon!r} cannot be {coeff} under {type(semiring).__name__}.'
            )
        if coeff == zero:
            continue
        cleaned[mon] = coeff
    return cleaned


def _eval_monomial_term(
    mon: Monomial,
    coeff: float,
    point: Sequence[float],
    semiring: TropicalSemiring | ArcticSemiring,
) -> float:
    """Evaluate a single tropical monomial `c_alpha (x) w^(x)alpha` safely without 0*inf NaNs."""
    term = coeff
    for exp, coord in zip(mon, point, strict=True):
        if exp != 0:
            term = semiring.mul(term, semiring.power(float(coord), exp))
    return term


def tropical_eval(
    poly: Mapping[Monomial, float],
    point: Sequence[float],
    semiring: TropicalSemiring | ArcticSemiring | None = None,
) -> float:
    r"""Evaluate tropical polynomial $\bigoplus_{\alpha} (c_\alpha \odot w^{\odot \alpha})$ at `point`.

    Under `TropicalSemiring` (default), computes $\min_{\alpha} (c_\alpha + \langle \alpha, w \rangle)$;
    under `ArcticSemiring`, computes $\max_{\alpha} (c_\alpha + \langle \alpha, w \rangle)$.

    Args:
        poly: Sparse multivariate polynomial mapping exponent tuples to real coefficients.
        point: Evaluation coordinates $w \in \mathbb{R}^n$.
        semiring: Optional `TropicalSemiring` (default) or `ArcticSemiring`.

    Returns:
        Evaluated tropical scalar value (or `semiring.zero` if `poly` is empty).

    Raises:
        TypeError: If `semiring` is not `TropicalSemiring` or `ArcticSemiring`.
        ValueError: If `point` contains `NaN`, or monomial arities do not match `len(point)`.
    """
    s_inst, _ = _resolve_semiring(semiring)
    n_vars = len(point)
    if n_vars == 0:
        raise ValueError('Evaluation point must have at least one coordinate.')
    coords = tuple(float(x) for x in point)
    if any(math.isnan(x) for x in coords):
        raise ValueError('Evaluation point coordinates cannot contain NaN.')

    cleaned = _clean_tropical_poly(poly, n_vars, s_inst)
    if not cleaned:
        return s_inst.zero

    acc = s_inst.zero
    for mon, coeff in cleaned.items():
        acc = s_inst.add(acc, _eval_monomial_term(mon, coeff, coords, s_inst))
    return acc


def active_monomials(
    poly: Mapping[Monomial, float],
    point: Sequence[float],
    *,
    tol: float = 1e-9,
    semiring: TropicalSemiring | ArcticSemiring | None = None,
) -> set[Monomial]:
    r"""Return all monomials $\alpha$ that attain the tropical optimum at `point`.

    Args:
        poly: Sparse multivariate polynomial mapping exponent tuples to real coefficients.
        point: Evaluation coordinates $w \in \mathbb{R}^n$.
        tol: Absolute tolerance for identifying tied optimal monomials (default `1e-9`).
        semiring: Optional `TropicalSemiring` (default) or `ArcticSemiring`.

    Returns:
        Set of active exponent tuples achieving the tropical optimum within `tol`.

    Raises:
        TypeError: If `semiring` is not `TropicalSemiring` or `ArcticSemiring`.
        ValueError: If `tol < 0`, `tol` is non-finite, `point` contains `NaN`, or arities mismatch.
    """
    if math.isnan(tol) or math.isinf(tol) or tol < 0.0:
        raise ValueError(f'Tolerance must be finite and non-negative, got {tol!r}.')
    s_inst, _ = _resolve_semiring(semiring)
    n_vars = len(point)
    if n_vars == 0:
        raise ValueError('Evaluation point must have at least one coordinate.')
    coords = tuple(float(x) for x in point)
    if any(math.isnan(x) for x in coords):
        raise ValueError('Evaluation point coordinates cannot contain NaN.')

    cleaned = _clean_tropical_poly(poly, n_vars, s_inst)
    if not cleaned:
        return set()

    vals: dict[Monomial, float] = {}
    opt = s_inst.zero
    for mon, coeff in cleaned.items():
        val = _eval_monomial_term(mon, coeff, coords, s_inst)
        vals[mon] = val
        opt = s_inst.add(opt, val)

    if math.isinf(opt):
        return {mon for mon, val in vals.items() if val == opt}
    return {mon for mon, val in vals.items() if abs(val - opt) <= tol}


# =============================================================================
# Pure-Python Linear Algebra & Exact Lattice Polyhedral Geometry Helpers
# =============================================================================


def _solve_square_system(
    rows: list[list[float]],
    rhs: list[float],
    n_vars: int,
    tol: float,
) -> tuple[float, ...] | None:
    """Solve an n x n linear system via `algebrax.matrix.eliminate.sparse_rref`.

    Returns the unique solution tuple if the system has full rank `n_vars`, else `None`.
    """
    aug: dict[int, dict[int, float]] = {}
    for r_idx in range(n_vars):
        row_dict: dict[int, float] = {}
        for c_idx in range(n_vars):
            val = rows[r_idx][c_idx]
            if abs(val) > tol:
                row_dict[c_idx] = val
        if abs(rhs[r_idx]) > tol:
            row_dict[n_vars] = rhs[r_idx]
        if row_dict:
            aug[r_idx] = row_dict

    rref_mat, pivot_cols = sparse_rref(aug, tol=tol)
    if len(pivot_cols) != n_vars or pivot_cols[-1] >= n_vars:
        return None

    sol = [0.0] * n_vars
    for r_idx, piv_c in enumerate(pivot_cols):
        sol[piv_c] = float(rref_mat[r_idx].get(n_vars, 0.0))
    return tuple(sol)


def _primitive_int_vector(vec: Sequence[Fraction | int]) -> tuple[int, ...]:
    """Scale a non-zero rational/integer vector to a primitive integer tuple (`gcd == 1`)."""
    fracs = [Fraction(v) for v in vec]
    denom_lcm = 1
    for f in fracs:
        denom_lcm = math.lcm(denom_lcm, f.denominator)
    ints = [int(f * denom_lcm) for f in fracs]
    g = math.gcd(*ints)
    if g == 0:
        raise ValueError('Cannot normalize zero vector to a primitive integer direction.')
    return tuple(v // g for v in ints)


def _cross_2d(o: Monomial, a: Monomial, b: Monomial) -> int:
    """Exact integer 2D cross product `(a - o) x (b - o)`."""
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _convex_hull_2d(points: Sequence[Monomial]) -> tuple[Monomial, ...]:
    """Return counter-clockwise extreme vertices of the 2D convex hull (Andrew's monotone chain)."""
    pts = sorted(set(points))
    if len(pts) <= 2:
        return tuple(pts)

    lower: list[Monomial] = []
    for p in pts:
        while len(lower) >= 2 and _cross_2d(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)

    upper: list[Monomial] = []
    for p in reversed(pts):
        while len(upper) >= 2 and _cross_2d(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)

    return tuple(lower[:-1] + upper[:-1])


def _point_strictly_inside_polygon_2d(pt: Monomial, hull: Sequence[Monomial]) -> bool:
    """Return True iff integer point `pt` lies strictly in the interior of CCW convex polygon `hull`."""
    m = len(hull)
    if m < 3:
        return False
    return all(_cross_2d(hull[i], hull[(i + 1) % m], pt) > 0 for i in range(m))


def _facets_2d(
    active_pts: frozenset[Monomial],
    sign: int,
) -> list[tuple[Monomial, tuple[int, ...], int]]:
    """Return `(face_anchor, outgoing_primitive_dir, lattice_weight)` for each dual 2D polygon edge."""
    hull = _convex_hull_2d(tuple(active_pts))
    m = len(hull)
    if m < 3:
        return []
    out: list[tuple[Monomial, tuple[int, ...], int]] = []
    for i in range(m):
        p0 = hull[i]
        p1 = hull[(i + 1) % m]
        dx = p1[0] - p0[0]
        dy = p1[1] - p0[1]
        weight = math.gcd(abs(dx), abs(dy))
        # Inward normal to CCW edge (dx, dy) is (-dy, dx); flip by `sign` for max-plus
        direction = (sign * (-dy) // weight, sign * dx // weight)
        out.append((p0, direction, weight))
    return out


def _exact_int_det_fraction(mat: list[list[Fraction]]) -> Fraction:
    """Compute exact determinant of a small square matrix over `Fraction` via Gaussian elimination."""
    n = len(mat)
    work = [list(row) for row in mat]
    det = Fraction(1)
    for col in range(n):
        piv = None
        for r in range(col, n):
            if work[r][col] != 0:
                piv = r
                break
        if piv is None:
            return Fraction(0)
        if piv != col:
            work[col], work[piv] = work[piv], work[col]
            det = -det
        piv_val = work[col][col]
        det *= piv_val
        for r in range(col + 1, n):
            factor = work[r][col] / piv_val
            if factor != 0:
                for c in range(col + 1, n):
                    work[r][c] -= factor * work[col][c]
    return det


def _facet_weight_3d(facet_pts: Sequence[Monomial], normal: tuple[int, ...]) -> int:
    """Compute exact normalized 2D lattice area (triangle count) of a convex 3D lattice facet."""
    drop = max(range(3), key=lambda i: abs(normal[i]))
    keep = [i for i in range(3) if i != drop]
    proj_map = {(p[keep[0]], p[keep[1]]): p for p in facet_pts}
    hull_2d = _convex_hull_2d(list(proj_map.keys()))
    ordered = [proj_map[q] for q in hull_2d]
    if len(ordered) < 3:
        return 1

    p0 = ordered[0]
    wx = wy = wz = 0
    for idx in range(1, len(ordered) - 1):
        a = ordered[idx]
        b = ordered[idx + 1]
        ax, ay, az = a[0] - p0[0], a[1] - p0[1], a[2] - p0[2]
        bx, by, bz = b[0] - p0[0], b[1] - p0[1], b[2] - p0[2]
        wx += ay * bz - az * by
        wy += az * bx - ax * bz
        wz += ax * by - ay * bx

    area_vec = (wx, wy, wz)
    return abs(area_vec[drop]) // abs(normal[drop])


def _normalized_volume_nd(pts: Sequence[Monomial], dim: int) -> int:
    """Compute exact normalized integer `dim`-volume (`dim! * Vol_dim(conv(pts))`) in Z^dim.

    Uses exact closed forms for `dim <= 2` and simplices (`len(pts) == dim + 1`), and exact
    recursive pyramid decomposition `sum_{G} h_G * Vol_Lambda(G)` for general convex lattice
    polytopes in `dim >= 3`.
    """
    unique = sorted(set(pts))
    if len(unique) < dim + 1:
        return 0
    if dim == 1:
        return unique[-1][0] - unique[0][0]
    if dim == 2:
        hull = _convex_hull_2d(unique)
        if len(hull) < 3:
            return 0
        p0 = hull[0]
        return sum(abs(_cross_2d(p0, hull[i], hull[i + 1])) for i in range(1, len(hull) - 1))
    if len(unique) == dim + 1:
        p0 = unique[0]
        mat = [[Fraction(p[c] - p0[c]) for c in range(dim)] for p in unique[1:]]
        return abs(int(_exact_int_det_fraction(mat)))

    # General convex lattice polytope in dim >= 3: partition into pyramids from p0 to opposite facets
    p0 = unique[0]
    seen_facets: set[frozenset[Monomial]] = set()
    total_vol = 0
    for subset in itertools.combinations(unique, dim):
        normal = _exact_hyperplane_normal(subset, dim)
        if normal is None:
            continue
        g0 = subset[0]
        dots = [sum((p[i] - g0[i]) * normal[i] for i in range(dim)) for p in unique]
        has_pos = any(d > 0 for d in dots)
        has_neg = any(d < 0 for d in dots)
        if has_pos and has_neg:
            continue
        if not has_pos and not has_neg:
            continue
        if has_neg:
            normal = tuple(-c for c in normal)
            dots = [-d for d in dots]

        facet_pts = tuple(p for p, d in zip(unique, dots, strict=True) if d == 0)
        facet_key = frozenset(facet_pts)
        if facet_key in seen_facets:
            continue
        seen_facets.add(facet_key)

        height = sum((p0[i] - g0[i]) * normal[i] for i in range(dim))
        if height > 0:
            total_vol += height * _facet_weight_nd(facet_pts, normal, dim)
    return total_vol


def _facet_weight_nd(facet_pts: Sequence[Monomial], normal: tuple[int, ...], n_vars: int) -> int:
    """Compute exact normalized `(n_vars - 1)`-dimensional lattice volume of a convex facet."""
    if n_vars == 3:
        return _facet_weight_3d(facet_pts, normal)

    drop = max(range(n_vars), key=lambda i: abs(normal[i]))
    keep = [i for i in range(n_vars) if i != drop]
    proj_pts = tuple(tuple(p[c] for c in keep) for p in facet_pts)
    proj_vol = _normalized_volume_nd(proj_pts, n_vars - 1)
    return max(proj_vol // abs(normal[drop]), 1)


def _exact_hyperplane_normal(pts: Sequence[Monomial], n_vars: int) -> tuple[int, ...] | None:
    """Return exact primitive integer normal to affine span of `pts` if codimension == 1, else None."""
    if len(pts) < n_vars:
        return None
    p0 = pts[0]
    mat: dict[int, dict[int, Fraction]] = {}
    for r_idx, p in enumerate(pts[1:]):
        row = {c: Fraction(p[c] - p0[c]) for c in range(n_vars) if p[c] != p0[c]}
        if row:
            mat[r_idx] = row
    ker = nullspace(mat, cols=range(n_vars), field=_Q_FIELD)
    if len(ker) != 1:
        return None
    vec = [ker[0].get(c, Fraction(0)) for c in range(n_vars)]
    return _primitive_int_vector(vec)


def _facets_nd(
    active_pts: frozenset[Monomial],
    n_vars: int,
    sign: int,
) -> list[tuple[Monomial, tuple[int, ...], int]]:
    """Return `(face_anchor, outgoing_primitive_dir, lattice_weight)` for facets of an nD convex cell."""
    pts = sorted(active_pts)
    if len(pts) < n_vars + 1:
        return []

    seen_facets: set[frozenset[Monomial]] = set()
    out: list[tuple[Monomial, tuple[int, ...], int]] = []
    for subset in itertools.combinations(pts, n_vars):
        normal = _exact_hyperplane_normal(subset, n_vars)
        if normal is None:
            continue
        p0 = subset[0]
        dots = [sum((p[i] - p0[i]) * normal[i] for i in range(n_vars)) for p in pts]
        has_pos = any(d > 0 for d in dots)
        has_neg = any(d < 0 for d in dots)
        if has_pos and has_neg:
            continue
        if not has_pos and not has_neg:
            continue

        # Orient `normal` inward so <p - p0, normal> >= 0 for all p in cell
        if has_neg:
            normal = tuple(-c for c in normal)
            dots = [-d for d in dots]

        facet_pts = tuple(p for p, d in zip(pts, dots, strict=True) if d == 0)
        facet_key = frozenset(facet_pts)
        if facet_key in seen_facets:
            continue
        seen_facets.add(facet_key)

        weight = _facet_weight_nd(facet_pts, normal, n_vars)
        direction = tuple(sign * c for c in normal)
        out.append((facet_pts[0], direction, weight))
    return out


def _extract_vertices(
    cleaned: SparseMPoly[float],
    n_vars: int,
    semiring: TropicalSemiring | ArcticSemiring,
    tol: float,
) -> tuple[list[tuple[float, ...]], list[frozenset[Monomial]]]:
    """Extract all tropical vertices where >= n_vars + 1 affinely independent monomials attain the optimum."""
    terms = sorted(cleaned.items())
    if len(terms) < n_vars + 1:
        return [], []

    vertices: list[tuple[float, ...]] = []
    vertex_monomials: list[frozenset[Monomial]] = []
    solve_tol = min(tol * 1e-3, 1e-12)

    for combo in itertools.combinations(terms, n_vars + 1):
        combo_mons = frozenset(m for m, _ in combo)
        if any(combo_mons.issubset(existing) for existing in vertex_monomials):
            continue

        a0, c0 = combo[0]
        rows = [[float(ak[j] - a0[j]) for j in range(n_vars)] for ak, _ in combo[1:]]
        rhs = [c0 - ck for _, ck in combo[1:]]
        sol = _solve_square_system(rows, rhs, n_vars, solve_tol)
        if sol is None:
            continue

        active = frozenset(active_monomials(cleaned, sol, tol=tol, semiring=semiring))
        if len(active) < n_vars + 1 or not combo_mons.issubset(active):
            continue

        # Deduplicate geometrically close vertices (guarding floating-point perturbations)
        if any(all(abs(sol[i] - vx[i]) <= tol * 10.0 for i in range(n_vars)) for vx in vertices):
            continue

        vertices.append(sol)
        vertex_monomials.append(active)

    return vertices, vertex_monomials


def _shoot_ray(
    v_coords: tuple[float, ...],
    face_anchor: Monomial,
    direction: tuple[int, ...],
    active_set: frozenset[Monomial],
    cleaned: SparseMPoly[float],
    sign: int,
    tol: float,
) -> float | None:
    """Return exact smallest `t > 0` where a non-active monomial overtakes `face_anchor` along `direction`."""
    n_vars = len(v_coords)
    anchor_val = cleaned[face_anchor] + sum(face_anchor[i] * v_coords[i] for i in range(n_vars))
    best_t: float | None = None

    for mon, coeff in cleaned.items():
        if mon in active_set:
            continue
        slope_diff = sign * sum((face_anchor[i] - mon[i]) * direction[i] for i in range(n_vars))
        if slope_diff <= tol:
            continue
        val_diff = sign * (coeff + sum(mon[i] * v_coords[i] for i in range(n_vars)) - anchor_val)
        if val_diff <= tol:
            continue
        t_hit = val_diff / slope_diff
        if best_t is None or t_hit < best_t:
            best_t = t_hit
    return best_t


def _find_vertex_index(
    point: tuple[float, ...],
    vertices: Sequence[tuple[float, ...]],
    tol: float,
) -> int | None:
    """Return index of vertex matching `point` within scale-aware tolerance, else `None`."""
    n_vars = len(point)
    scale = max(1.0, max(abs(c) for c in point))
    best_idx: int | None = None
    best_err = tol * 100.0 * scale
    for idx, vx in enumerate(vertices):
        err = max(abs(point[i] - vx[i]) for i in range(n_vars))
        if err <= best_err:
            best_err = err
            best_idx = idx
    return best_idx


def _build_skeleton(
    cleaned: SparseMPoly[float],
    n_vars: int,
    semiring: TropicalSemiring | ArcticSemiring,
    sign: int,
    tol: float,
) -> tuple[TropicalCellComplex, tuple[tuple[Monomial, ...], ...]]:
    """Compute the polyhedral skeleton and dual regular Newton subdivision."""
    vertices, vertex_monomials = _extract_vertices(cleaned, n_vars, semiring, tol)
    if not vertices:
        empty = TropicalCellComplex(vertices=(), vertex_monomials=(), bounded_edges=(), rays=())
        return empty, ()

    # Build dual Newton subdivision cells (CCW extreme vertices in 2D, sorted tuple otherwise)
    if n_vars == 2:
        subdivision = tuple(_convex_hull_2d(tuple(active)) for active in vertex_monomials)
    else:
        subdivision = tuple(tuple(sorted(active)) for active in vertex_monomials)

    if n_vars == 1:
        skel = TropicalCellComplex(
            vertices=tuple(vertices),
            vertex_monomials=tuple(vertex_monomials),
            bounded_edges=(),
            rays=(),
        )
        return skel, subdivision

    edge_weights: dict[tuple[int, int], int] = {}
    rays: list[tuple[int, tuple[int, ...], int]] = []

    for v_idx, (v_coords, active) in enumerate(zip(vertices, vertex_monomials, strict=True)):
        facets = _facets_2d(active, sign) if n_vars == 2 else _facets_nd(active, n_vars, sign)
        for anchor, direction, weight in facets:
            t_hit = _shoot_ray(v_coords, anchor, direction, active, cleaned, sign, tol)
            if t_hit is None:
                rays.append((v_idx, direction, weight))
                continue
            target_pt = tuple(v_coords[i] + t_hit * direction[i] for i in range(n_vars))
            other_idx = _find_vertex_index(target_pt, vertices, tol)
            if other_idx is None or other_idx == v_idx:
                rays.append((v_idx, direction, weight))
            else:
                edge_key = (min(v_idx, other_idx), max(v_idx, other_idx))
                edge_weights[edge_key] = weight

    bounded_edges = tuple((u, v, w) for (u, v), w in sorted(edge_weights.items()))
    skel = TropicalCellComplex(
        vertices=tuple(vertices),
        vertex_monomials=tuple(vertex_monomials),
        bounded_edges=bounded_edges,
        rays=tuple(rays),
    )
    return skel, subdivision


def _edge_primitive_direction(
    u_coords: tuple[float, ...],
    v_coords: tuple[float, ...],
    u_monomials: frozenset[Monomial],
    v_monomials: frozenset[Monomial],
    n_vars: int,
) -> tuple[int, ...]:
    """Compute exact primitive integer direction vector from vertex `u` to vertex `v`."""
    shared = sorted(u_monomials & v_monomials)
    normal = _exact_hyperplane_normal(shared, n_vars)
    if normal is None:
        raise ValueError(
            f'Bounded edge endpoints share insufficient monomials ({len(shared)}) to determine '
            f'a unique direction in R^{n_vars}.'
        )
    proj = sum((v_coords[i] - u_coords[i]) * normal[i] for i in range(n_vars))
    if proj < 0.0:
        return tuple(-c for c in normal)
    return normal


def newton_subdivision(
    poly: Mapping[Monomial, float],
    n_vars: int = 2,
    *,
    semiring: TropicalSemiring | ArcticSemiring | None = None,
    tol: float = 1e-9,
) -> tuple[tuple[Monomial, ...], ...]:
    r"""Compute the regular Newton polytope subdivision dual to a tropical hypersurface $\mathcal{T}(f)$.

    Each returned tuple lists the lattice points of one full-dimensional lower-hull cell
    (upper-hull cell under `ArcticSemiring`) of the lifted support $\{(\alpha, c_\alpha)\}$.
    In 2D, each cell's extreme vertices are ordered counter-clockwise.

    Args:
        poly: Sparse multivariate polynomial mapping exponent tuples to real coefficients.
        n_vars: Ambient dimension $n \ge 1$ (default `2`).
        semiring: Optional `TropicalSemiring` (default) or `ArcticSemiring`.
        tol: Numerical tolerance for active-monomial detection (default `1e-9`).

    Returns:
        Tuple of lattice-point tuples representing full-dimensional dual Newton cells.
    """
    trop = TropicalHypersurface(poly, n_vars=n_vars, semiring=semiring, tol=tol)
    return trop.newton_subdivision()


# =============================================================================
# TropicalPolynomialAlgebra (Commutative Idempotent Semiring over SparseMPoly)
# =============================================================================


class TropicalPolynomialAlgebra(
    Semiring[SparseMPoly[float]],
    CommSemiring[SparseMPoly[float]],
    LawIdempotent,
):
    r"""The commutative idempotent semiring of multivariate tropical polynomials $\mathbb{T}[x_1, \dots, x_n]$.

    Algebraic Signature:
        $\langle \mathbb{T}[x_1, \dots, x_n], \mathbf{0}, \oplus, \mathbf{1}, \odot \rangle$
        over $\mathbb{T} = (\mathbb{R} \cup \{+\infty\}, \min, +)$ or
        $\mathbb{A} = (\mathbb{R} \cup \{-\infty\}, \max, +)$

    Carrier:
        `SparseMPoly[float] = dict[tuple[int, ...], float]` (unboxed sparse dictionaries
        mapping exponent tuples $\alpha \in \mathbb{N}_0^n$ to real tropical coefficients;
        absent monomials implicitly carry `semiring.zero`).

    Operations:
        - `zero`: Empty polynomial `{}` (evaluates to $+\infty$ or $-\infty$).
        - `one`: Unit constant `{(0, ..., 0): 0.0}` (evaluates to `0.0`).
        - `add(a, b)`: Pointwise tropical extremum (`min` or `max`) over monomial coefficients.
        - `mul(a, b)`: Tropical polynomial convolution over $(\mathbb{N}_0^n, +)$.
        - `smul(r, p)`: Scalar tropical translation $r \odot p$.
        - `eval(p, point)` & `active_monomials(p, point)`: Evaluation and active optimum locus.

    Properties:
        Commutative, Associative, Idempotent ($f \oplus f = f$), Unital Semiring.

    Applications:
        Tropical algebraic geometry, ReLU neural network piecewise-linear regions,
        phylogenetic tree spaces, auction pricing, and Viro patchworking.
    """

    def __init__(
        self,
        n_vars: int = 2,
        *,
        semiring: TropicalSemiring | ArcticSemiring | None = None,
    ) -> None:
        if isinstance(n_vars, bool) or not isinstance(n_vars, int) or n_vars < 1:
            raise ValueError(f'n_vars must be a positive integer, got {n_vars!r}.')
        s_inst, _ = _resolve_semiring(semiring)
        self._n_vars: int = n_vars
        self._semiring: TropicalSemiring | ArcticSemiring = s_inst
        self._zero_key: Monomial = (0,) * n_vars

    @property
    def n_vars(self) -> int:
        """Number of polynomial indeterminates."""
        return self._n_vars

    @property
    def semiring(self) -> TropicalSemiring | ArcticSemiring:
        """Underlying tropical or Arctic coefficient semiring."""
        return self._semiring

    @property
    def zero_key(self) -> Monomial:
        """Constant monomial tuple `(0, ..., 0)`."""
        return self._zero_key

    @property
    def is_idempotent(self) -> Literal[True]:
        return True

    @property
    def zero(self) -> SparseMPoly[float]:
        return {}

    @property
    def one(self) -> SparseMPoly[float]:
        return {self._zero_key: 0.0}

    def is_zero(self, a: SparseMPoly[float]) -> bool:
        """Return True iff `a` has no finite (non-zero-element) monomials."""
        return len(self.clean(a)) == 0

    def clean(self, p: Mapping[Monomial, float]) -> SparseMPoly[float]:
        """Return a canonical sparse copy with absorbing zero entries pruned."""
        return _clean_tropical_poly(p, self._n_vars, self._semiring)

    def gen(self, var_index: int) -> SparseMPoly[float]:
        """Return the tropical coordinate monomial $x_i$ with unit coefficient `0.0`."""
        if isinstance(var_index, bool) or not isinstance(var_index, int) or not (0 <= var_index < self._n_vars):
            raise IndexError(f'Variable index {var_index!r} out of range for n_vars={self._n_vars}.')
        exps = [0] * self._n_vars
        exps[var_index] = 1
        return {tuple(exps): 0.0}

    def const(self, value: float) -> SparseMPoly[float]:
        """Return the constant tropical polynomial with coefficient `value`."""
        val = float(value)
        if math.isnan(val):
            raise ValueError('Tropical constant cannot be NaN.')
        if val == self._semiring.zero:
            return {}
        forbidden_inf = _NEG_INF if self._semiring.zero == _INF else _INF
        if val == forbidden_inf:
            raise ValueError(f'Tropical constant cannot be {val} under {type(self._semiring).__name__}.')
        return {self._zero_key: val}

    def add(self, a: SparseMPoly[float], b: SparseMPoly[float]) -> SparseMPoly[float]:
        r"""Pointwise tropical sum $a \oplus b$."""
        ca = self.clean(a)
        cb = self.clean(b)
        res = dict(ca)
        s_add = self._semiring.add
        zero = self._semiring.zero
        for mon, coeff in cb.items():
            updated = s_add(res.get(mon, zero), coeff)
            if updated == zero:
                res.pop(mon, None)
            else:
                res[mon] = updated
        return res

    def mul(self, a: SparseMPoly[float], b: SparseMPoly[float]) -> SparseMPoly[float]:
        r"""Tropical polynomial product $(a \odot b)(w) = a(w) + b(w)$."""
        ca = self.clean(a)
        cb = self.clean(b)
        if not ca or not cb:
            return {}
        res: SparseMPoly[float] = {}
        s_add = self._semiring.add
        s_mul = self._semiring.mul
        zero = self._semiring.zero
        forbidden_inf = _NEG_INF if zero == _INF else _INF
        for m1, c1 in ca.items():
            for m2, c2 in cb.items():
                nm = monomial_add(m1, m2)
                prod = s_mul(c1, c2)
                if prod == forbidden_inf:
                    raise OverflowError(
                        f'Tropical product at {nm!r} overflowed to forbidden {prod} '
                        f'under {type(self._semiring).__name__}.'
                    )
                if prod == zero:
                    continue
                res[nm] = s_add(res.get(nm, zero), prod)
        return res

    def smul(self, r: float, m: SparseMPoly[float]) -> SparseMPoly[float]:
        r"""Tropical scalar multiplication $r \odot m$ (shifts all finite coefficients by `r`)."""
        rv = float(r)
        if math.isnan(rv):
            raise ValueError('Tropical scalar cannot be NaN.')
        zero = self._semiring.zero
        if rv == zero:
            return {}
        forbidden_inf = _NEG_INF if zero == _INF else _INF
        if rv == forbidden_inf:
            raise ValueError(f'Tropical scalar cannot be {rv} under {type(self._semiring).__name__}.')
        cm = self.clean(m)
        s_mul = self._semiring.mul
        out: SparseMPoly[float] = {}
        for mon, coeff in cm.items():
            prod = s_mul(rv, coeff)
            if prod == forbidden_inf:
                raise OverflowError(
                    f'Tropical scalar product at {mon!r} overflowed to forbidden {prod} '
                    f'under {type(self._semiring).__name__}.'
                )
            if prod != zero:
                out[mon] = prod
        return out

    def nsum(self, a: SparseMPoly[float], n: int) -> SparseMPoly[float]:
        """Idempotent $n$-fold tropical sum (`{}` if `n == 0`, else cleaned `a`)."""
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise ValueError(f'TropicalPolynomialAlgebra.nsum requires a non-negative integer, got {n!r}.')
        if n == 0:
            return {}
        return self.clean(a)

    def eval(self, poly: Mapping[Monomial, float], point: Sequence[float]) -> float:
        """Evaluate tropical polynomial `poly` at `point`."""
        if len(point) != self._n_vars:
            raise ValueError(f'Evaluation point must have length {self._n_vars}, got {len(point)}.')
        return tropical_eval(poly, point, semiring=self._semiring)

    def active_monomials(
        self,
        poly: Mapping[Monomial, float],
        point: Sequence[float],
        *,
        tol: float = 1e-9,
    ) -> set[Monomial]:
        """Return monomials of `poly` attaining the tropical optimum at `point`."""
        if len(point) != self._n_vars:
            raise ValueError(f'Evaluation point must have length {self._n_vars}, got {len(point)}.')
        return active_monomials(poly, point, tol=tol, semiring=self._semiring)

    def hypersurface(self, poly: Mapping[Monomial, float], *, tol: float = 1e-9) -> TropicalHypersurface:
        r"""Construct the `TropicalHypersurface` $\mathcal{T}(f)$ defined by `poly`."""
        return TropicalHypersurface(poly, n_vars=self._n_vars, semiring=self._semiring, tol=tol)


# =============================================================================
# TropicalCellComplex & TropicalHypersurface
# =============================================================================


@dataclass(frozen=True)
class TropicalCellComplex:
    r"""Polyhedral skeleton of a tropical hypersurface $\mathcal{T}(f) \subseteq \mathbb{R}^n$.

    Attributes:
        vertices: Coordinates of tropical vertices where $\ge n + 1$ monomials tie.
        vertex_monomials: Active monomial sets (dual Newton cells) at each vertex.
        bounded_edges: Tuples `(u, v, weight)` (`u < v`) with positive integer lattice weight $m_e$.
        rays: Outgoing infinite rays `(vertex_idx, direction_tuple, weight)` with primitive integer directions.
    """

    vertices: tuple[tuple[float, ...], ...]
    vertex_monomials: tuple[frozenset[Monomial], ...]
    bounded_edges: tuple[tuple[int, int, int], ...]
    rays: tuple[tuple[int, tuple[int, ...], int], ...]


def _format_monomial_latex(mon: Monomial, coeff: float) -> str:
    """Format one tropical linear term `c_alpha + <alpha, x>` as a clean LaTeX string."""
    var_names = ('x', 'y', 'z')[: len(mon)] if len(mon) <= 3 else tuple(f'x_{{{i + 1}}}' for i in range(len(mon)))
    parts: list[str] = []
    if not math.isclose(coeff, 0.0, abs_tol=1e-12) or all(e == 0 for e in mon):
        coeff_str = str(round(coeff)) if math.isclose(coeff, round(coeff), abs_tol=1e-12) else f'{coeff:.4g}'
        parts.append(coeff_str)
    for exp, name in zip(mon, var_names, strict=True):
        if exp == 1:
            parts.append(name)
        elif exp > 1:
            parts.append(f'{exp}{name}')
    return ' + '.join(parts) if parts else '0'


class TropicalHypersurface(GeometricVariety[float]):
    r"""Tropical hypersurface $\mathcal{T}(f) = \{w \in \mathbb{R}^n \mid \text{optimum hit } \ge 2 \text{ times}\}$.

    Algebraic Signature:
        $\langle \mathbb{R}^n, \mathcal{T}(f), \operatorname{ambient\_dimension},
        \operatorname{contains\_point}, \operatorname{dimension} \rangle$

    Carrier:
        Piecewise-linear polyhedral corner locus $\mathcal{T}(f) \subseteq \mathbb{R}^n$
        defined by an unboxed `SparseMPoly[float]` over `TropicalSemiring` or `ArcticSemiring`.

    Operations:
        - `contains_point(point)`, `eval(point)`, `active_monomials(point)`: Locus membership and evaluation.
        - `dimension()`, `ambient_dimension`: Polyhedral dimension ($n - 1$ when support $\ge 2$, else $-1$).
        - `skeleton()`, `newton_subdivision()`: Polyhedral 1-skeleton and dual regular Newton polytope subdivision.
        - `balance_residuals()`: Exact integer Noether/Minkowski zero-tension residuals $\sum_{e \ni v} m_e u_e$.
        - `genus()`: Tropical curve genus (strictly interior active Newton vertices in 2D).
        - `to_simplicial_complex()`, `to_cellular_sheaf()`, `balancing_cochain()`: Direct bridges to
          `algebrax.topology`.

    Properties:
        Satisfies `GeometricVariety[float]` (`HasPointLocus[float]`, `HasDimension`),
        `RichDisplayable`, Legendre-Fenchel polyhedral duality, and Noether/Minkowski zero-tension
        balancing $\sum_{e \ni v} m_e u_e = \mathbf{0}$ at every 0-skeleton vertex. When the Newton
        polytope is lower-dimensional (affine rank $< n$, e.g., Dressian Plücker quadrics with a
        non-trivial lineality space), `skeleton()` returns an empty 0-skeleton while `eval`,
        `active_monomials`, and `contains_point` remain exact across $\mathbb{R}^n$.

    Applications:
        Tropical algebraic curves, phylogenetic tree spaces (Dressians), Bernstein-Kushnirenko
        root bounds, Viro patchworking, auction equilibrium boundaries, and ReLU neural decision regions.
    """

    def __init__(
        self,
        poly: Mapping[Monomial, float],
        n_vars: int = 2,
        *,
        semiring: TropicalSemiring | ArcticSemiring | None = None,
        tol: float = 1e-9,
    ) -> None:
        if isinstance(n_vars, bool) or not isinstance(n_vars, int) or n_vars < 1:
            raise ValueError(f'n_vars must be a positive integer, got {n_vars!r}.')
        if math.isnan(tol) or math.isinf(tol) or tol <= 0.0:
            raise ValueError(f'Tolerance must be finite and positive, got {tol!r}.')
        s_inst, sign = _resolve_semiring(semiring)
        self._poly: SparseMPoly[float] = _clean_tropical_poly(poly, n_vars, s_inst)
        self._n_vars: int = n_vars
        self._semiring: TropicalSemiring | ArcticSemiring = s_inst
        self._sign: int = sign
        self._tol: float = float(tol)
        self._skeleton_cache: TropicalCellComplex | None = None
        self._subdivision_cache: tuple[tuple[Monomial, ...], ...] | None = None

    @property
    def n_vars(self) -> int:
        """Number of tropical variables $n$ (read-only)."""
        return self._n_vars

    @property
    def semiring(self) -> TropicalSemiring | ArcticSemiring:
        """Underlying tropical semiring (`TropicalSemiring` or `ArcticSemiring`, read-only)."""
        return self._semiring

    @property
    def tol(self) -> float:
        """Numerical tie-detection tolerance (read-only)."""
        return self._tol

    @property
    def poly(self) -> SparseMPoly[float]:
        """Defensive copy of the cleaned sparse defining tropical polynomial."""
        return dict(self._poly)

    @property
    def ambient_dimension(self) -> int:
        r"""Ambient Euclidean/tropical space dimension $n$ of $\mathbb{R}^n$."""
        return self._n_vars

    def dimension(self) -> int:
        r"""Return polyhedral dimension of the tropical hypersurface ($n - 1$ if $\ge 2$ monomials, else $-1$)."""
        return self._n_vars - 1 if len(self._poly) >= 2 else -1

    def eval(self, point: Sequence[float]) -> float:
        """Evaluate the defining tropical polynomial at `point`."""
        if len(point) != self._n_vars:
            raise ValueError(f'Evaluation point must have length {self._n_vars}, got {len(point)}.')
        return tropical_eval(self._poly, point, semiring=self._semiring)

    def active_monomials(self, point: Sequence[float]) -> set[Monomial]:
        """Return all monomials attaining the tropical optimum at `point`."""
        if len(point) != self._n_vars:
            raise ValueError(f'Evaluation point must have length {self._n_vars}, got {len(point)}.')
        return active_monomials(self._poly, point, tol=self._tol, semiring=self._semiring)

    def contains_point(self, point: Sequence[float]) -> bool:
        r"""Return True iff `point` lies in $\mathcal{T}(f) \subseteq \mathbb{R}^n$ ($\ge 2$ active monomials).

        Non-finite (`inf`/`-inf`) coordinates lie outside $\mathbb{R}^n$ and return `False`;
        `NaN` coordinates and wrong-length points raise `ValueError`.
        """
        if len(point) != self._n_vars:
            raise ValueError(f'Evaluation point must have length {self._n_vars}, got {len(point)}.')
        for coord in point:
            if math.isnan(coord):
                raise ValueError('Tropical hypersurface coordinates must not be NaN.')
            if math.isinf(coord):
                return False
        return len(self.active_monomials(point)) >= 2

    def _ensure_skeleton(self) -> tuple[TropicalCellComplex, tuple[tuple[Monomial, ...], ...]]:
        if self._skeleton_cache is None or self._subdivision_cache is None:
            skel, subdiv = _build_skeleton(self._poly, self._n_vars, self._semiring, self._sign, self._tol)
            self._skeleton_cache = skel
            self._subdivision_cache = subdiv
        return self._skeleton_cache, self._subdivision_cache

    def skeleton(self) -> TropicalCellComplex:
        r"""Compute the polyhedral 1-skeleton (vertices, bounded edges, infinite rays, and integer weights).

        Vertices correspond to full-dimensional $n$-cells of the dual regular Newton subdivision,
        and edges/rays correspond to $(n - 1)$-dimensional Newton facets weighted by their exact
        normalized $(n - 1)$-dimensional lattice volume. Returns an empty complex when the Newton
        polytope has affine rank $< n$ (vertex-free lineality locus).
        """
        skel, _ = self._ensure_skeleton()
        return skel

    def newton_subdivision(self) -> tuple[tuple[Monomial, ...], ...]:
        r"""Return the full-dimensional $n$-cells of the dual regular Newton polytope subdivision."""
        _, subdiv = self._ensure_skeleton()
        return subdiv

    def genus(self) -> int:
        r"""Compute the tropical curve genus (number of strictly interior active lattice points in 2D).

        For 2D tropical curves, equals the number of extreme vertices of the active regular
        Newton subdivision lying strictly inside $\operatorname{Newt}(f)$, which by planar
        Euler-Poincaré duality matches $b_1(\mathcal{T}_{\text{bounded}}(f))$.
        Returns `0` for non-2D hypersurfaces or empty/degenerate skeletons.
        """
        if self._n_vars != 2:
            return 0
        _, subdiv = self._ensure_skeleton()
        if not subdiv:
            return 0
        active_vertices = {pt for cell in subdiv for pt in cell}
        outer_hull = _convex_hull_2d(tuple(active_vertices))
        return sum(1 for pt in active_vertices if _point_strictly_inside_polygon_2d(pt, outer_hull))

    def balance_residuals(self) -> list[tuple[int, ...]]:
        r"""Compute exact integer zero-tension residuals $\sum_{e \ni v} m_e u_e \in \mathbb{Z}^n$ at every vertex.

        For 2D tropical curves ($n = 2$), this is Noether edge balancing at each curve vertex.
        For higher-dimensional hypersurfaces ($n \ge 3$), each incident 1-skeleton edge/ray is dual
        to an $(n - 1)$-dimensional Newton facet $F$ of the dual $n$-cell $\Delta_v$ with weight
        $m_F = \operatorname{Vol}_{\Lambda}(F)$, verifying Minkowski's facet-normal balancing
        identity $\sum_{F \trianglelefteq \Delta_v} \operatorname{Vol}_{\Lambda}(F)\, n_F = \mathbf{0}$.
        """
        skel = self.skeleton()
        n_verts = len(skel.vertices)
        if n_verts == 0:
            return []
        totals: list[list[int]] = [[0] * self._n_vars for _ in range(n_verts)]

        for u_idx, v_idx, weight in skel.bounded_edges:
            dir_uv = _edge_primitive_direction(
                skel.vertices[u_idx],
                skel.vertices[v_idx],
                skel.vertex_monomials[u_idx],
                skel.vertex_monomials[v_idx],
                self._n_vars,
            )
            for axis in range(self._n_vars):
                delta = weight * dir_uv[axis]
                totals[u_idx][axis] += delta
                totals[v_idx][axis] -= delta

        for v_idx, direction, weight in skel.rays:
            for axis in range(self._n_vars):
                totals[v_idx][axis] += weight * direction[axis]

        return [tuple(row) for row in totals]

    def balancing_cochain(self, *, include_rays: bool = True) -> dict[tuple[tuple[int, int], int], float]:
        r"""Build the exact integer-weighted balancing 1-cochain $w_e = m_e u_e$ for `to_cellular_sheaf()`.

        Returned keys match `sheaf.coboundary_matrix()` row coordinates `((u, v), axis)` with
        $u < v$, so that for `sheaf = self.to_cellular_sheaf(include_rays=True)`:
        `div = mat_vec(transpose(sheaf.coboundary_matrix()), w)` vanishes at every interior
        tropical vertex coordinate `(v_idx, axis)` ($0 \le v_{\text{idx}} < |V|$).

        Args:
            include_rays: If True, include weighted outgoing ray edges `(v_idx, n_verts + offset)`
                matching `to_cellular_sheaf(include_rays=True)` (default `True`).

        Returns:
            Sparse 1-cochain mapping `((u, v), axis)` to `float(m_e * u_{e, axis})`.
        """
        skel = self.skeleton()
        n_verts = len(skel.vertices)
        cochain: dict[tuple[tuple[int, int], int], float] = {}

        for u_idx, v_idx, weight in skel.bounded_edges:
            dir_uv = _edge_primitive_direction(
                skel.vertices[u_idx],
                skel.vertices[v_idx],
                skel.vertex_monomials[u_idx],
                skel.vertex_monomials[v_idx],
                self._n_vars,
            )
            for axis in range(self._n_vars):
                val = float(weight * dir_uv[axis])
                if val != 0.0:
                    cochain[((u_idx, v_idx), axis)] = val

        if include_rays:
            for offset, (v_idx, direction, weight) in enumerate(skel.rays):
                ray_vertex = n_verts + offset
                for axis in range(self._n_vars):
                    val = float(weight * direction[axis])
                    if val != 0.0:
                        cochain[((v_idx, ray_vertex), axis)] = val

        return cochain

    def to_simplicial_complex(self) -> SimplicialComplex:
        r"""Convert the bounded polyhedral 1-skeleton of $\mathcal{T}(f)$ into a `SimplicialComplex`.

        Enables direct topological invariant calculation via
        `hypersurface.to_simplicial_complex().betti_numbers()`, where
        $b_1(\mathcal{T}_{\text{bounded}}(f)) == \operatorname{genus}(f)$ for 2D tropical curves.
        """
        skel = self.skeleton()
        simplices: list[tuple[int, ...]] = [(idx,) for idx in range(len(skel.vertices))]
        simplices.extend((u, v) for u, v, _ in skel.bounded_edges)
        return SimplicialComplex(simplices)

    def to_cellular_sheaf(self, *, include_rays: bool = False) -> CellularSheaf[int]:
        r"""Construct the constant $\mathbb{R}^n$ `CellularSheaf` over the tropical 1-skeleton.

        Every vertex carries an ambient $\mathbb{R}^n$ stalk and every edge carries an
        $\mathbb{R}^n$ stalk with identity restriction maps $\rho = I_n$. When `include_rays=True`,
        each outgoing ray attaches to a virtual boundary vertex indexed sequentially after the
        tropical vertices so the `balancing_cochain(include_rays=True)` 1-cochain $w_e = m_e u_e$
        satisfies $\delta^T w = \mathbf{0}$ at every interior tropical vertex.

        Args:
            include_rays: If True, append one boundary vertex per infinite ray (default `False`).

        Returns:
            `CellularSheaf[int]` with `n_vars`-dimensional stalks over the tropical skeleton.
        """
        skel = self.skeleton()
        n_verts = len(skel.vertices)
        identity_map = {i: {i: 1.0} for i in range(self._n_vars)}
        sheaf: CellularSheaf[int] = CellularSheaf()

        for v_idx in range(n_verts):
            sheaf.add_vertex(v_idx, dim=self._n_vars)
        for u_idx, v_idx, _ in skel.bounded_edges:
            sheaf.add_edge(u_idx, v_idx, dim=self._n_vars, rho_u=identity_map, rho_v=identity_map)

        if include_rays:
            for offset, (v_idx, _, _) in enumerate(skel.rays):
                ray_vertex = n_verts + offset
                sheaf.add_vertex(ray_vertex, dim=self._n_vars)
                sheaf.add_edge(v_idx, ray_vertex, dim=self._n_vars, rho_u=identity_map, rho_v=identity_map)

        return sheaf

    def _repr_latex_(self) -> str:
        """Return LaTeX representation of the defining tropical polynomial for Jupyter."""
        op = r'\max' if self._sign < 0 else r'\min'
        if not self._poly:
            inf_sym = r'-\infty' if self._sign < 0 else r'+\infty'
            return f'$$\\mathcal{{T}}(f), \\quad f(x) = {inf_sym}$$'
        terms = [_format_monomial_latex(mon, self._poly[mon]) for mon in sorted(self._poly)]
        body = ',\\; '.join(terms)
        return (
            f'$$\\mathcal{{T}}(f) \\subseteq \\mathbb{{R}}^{{{self._n_vars}}}, '
            f'\\quad f = {op}\\!\\left({body}\\right)$$'
        )

    def _repr_html_(self) -> str:
        """Return HTML-escaped summary card for Jupyter rich display."""
        mode = 'Arctic (max-plus)' if self._sign < 0 else 'Tropical (min-plus)'
        can_compute = (
            self._skeleton_cache is not None
            or len(self._poly) < self._n_vars + 1
            or math.comb(len(self._poly), self._n_vars + 1) <= 5000
        )
        if can_compute:
            skel = self.skeleton()
            verts_str = str(len(skel.vertices))
            edges_str = str(len(skel.bounded_edges))
            rays_str = str(len(skel.rays))
            genus_str = str(self.genus())
        else:
            verts_str = 'Deferred (call .skeleton())'
            edges_str = 'Deferred'
            rays_str = 'Deferred'
            genus_str = 'Deferred'
        rows = [
            ('Semiring', mode),
            ('Ambient Dimension', str(self.ambient_dimension)),
            ('Polyhedral Dimension', str(self.dimension())),
            ('Monomials', str(len(self._poly))),
            ('Vertices', verts_str),
            ('Bounded Edges', edges_str),
            ('Infinite Rays', rays_str),
            ('Curve Genus', genus_str),
        ]
        body = ''.join(
            f"<tr><th style='text-align:left;padding:3px 8px;'>{html.escape(k)}</th>"
            f"<td style='padding:3px 8px;'>{html.escape(v)}</td></tr>"
            for k, v in rows
        )
        title = html.escape(f'TropicalHypersurface in R^{self._n_vars}')
        return (
            "<div style='font-family:monospace;border:1px solid #ccc;padding:8px;display:inline-block;'>"
            f"<div style='font-weight:bold;margin-bottom:4px;'>{title}</div>"
            f"<table style='border-collapse:collapse;'>{body}</table></div>"
        )


# =============================================================================
# Dressian / Tropical Grassmannian Plucker Relations
# =============================================================================


def tropical_plucker_relations(
    k_subspace: int = 2,
    n_ambient: int = 4,
) -> list[SparseMPoly[float]]:
    r"""Return the tropical Plücker polynomials for the Dressian $\operatorname{Trop}(\operatorname{Gr}(k, n))$.

    Ambient coordinates correspond to the $\binom{n}{k}$ sorted $k$-subsets of $\{0, \dots, n - 1\}$
    in lexicographic order. Each classical Grassmann-Plücker quadratic identity is tropicalized by
    replacing every non-cancelling monomial's coefficient with the tropical multiplicative unit `0.0`.

    For $(k, n) = (2, 4)$, returns the single 3-term tropical quadric
    $\min(p_{01} + p_{23},\; p_{02} + p_{13},\; p_{03} + p_{12})$ encoding the four-point tree
    metric condition in phylogenetics.

    Args:
        k_subspace: Subspace dimension $k$ ($1 \le k < n$, default `2`).
        n_ambient: Ambient vector-space dimension $n$ (default `4`).

    Returns:
        List of deduplicated sparse tropical Plücker polynomials in $\binom{n}{k}$ variables.

    Raises:
        ValueError: If `not (1 <= k_subspace < n_ambient)`.
    """
    if (
        isinstance(k_subspace, bool)
        or isinstance(n_ambient, bool)
        or not isinstance(k_subspace, int)
        or not isinstance(n_ambient, int)
        or not (1 <= k_subspace < n_ambient)
    ):
        raise ValueError(f'Grassmannian Gr(k, n) requires integers 1 <= k < n, got k={k_subspace!r}, n={n_ambient!r}.')

    subsets = list(itertools.combinations(range(n_ambient), k_subspace))
    sub_idx = {s: idx for idx, s in enumerate(subsets)}
    n_coords = len(subsets)

    relations: list[SparseMPoly[float]] = []
    seen_supports: set[frozenset[Monomial]] = set()

    for left_i in itertools.combinations(range(n_ambient), k_subspace - 1):
        left_set = set(left_i)
        for right_j in itertools.combinations(range(n_ambient), k_subspace + 1):
            # Accumulate exact integer coefficients so identically cancelling terms vanish
            classical_terms: dict[Monomial, int] = {}
            for r, elem in enumerate(right_j):
                if elem in left_set:
                    continue
                inversions = sum(1 for x in left_i if x > elem)
                sign_coeff = -1 if (r + inversions) % 2 else 1

                merged = tuple(sorted((*left_i, elem)))
                reduced_j = (*right_j[:r], *right_j[r + 1 :])
                idx_a = sub_idx[merged]
                idx_b = sub_idx[reduced_j]

                exps = [0] * n_coords
                exps[idx_a] += 1
                exps[idx_b] += 1
                mon = tuple(exps)
                classical_terms[mon] = classical_terms.get(mon, 0) + sign_coeff
                if classical_terms[mon] == 0:
                    del classical_terms[mon]

            if len(classical_terms) >= 2:
                support = frozenset(classical_terms.keys())
                if support not in seen_supports:
                    seen_supports.add(support)
                    relations.append(dict.fromkeys(sorted(support), 0.0))

    return relations


__all__ = [
    'TropicalCellComplex',
    'TropicalHypersurface',
    'TropicalPolynomialAlgebra',
    'active_monomials',
    'newton_subdivision',
    'tropical_eval',
    'tropical_plucker_relations',
]
