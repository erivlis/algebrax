# %%
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "algebrax",
# ]
# [tool.uv.sources]
# algebrax = { path = ".." }
# ///

# %% [markdown]
# # Euclidean Geometry in the Asymptotic Spectrum of Tensors
#
# ## Theoretical Foundations
# 1. **Strassen's Multipartite Tensor Semiring**: On a finite party set $J$ ($|J| \ge 2$), tensors form a
#    commutative semiring under party-wise direct sum $X \oplus_J Y$ (`party_direct_sum`) and party-wise
#    Kronecker product $X \otimes_J Y$ (`party_kronecker`). Matrix rank across any nontrivial cut $A \sqcup B = J$
#    (`flattening_rank`) is an exact spectral point over every field (`StandardField(Fraction)`, `ModularField(2)`),
#    whereas naive geometric means of cut ranks fail direct-sum additivity ($\sqrt{3 \cdot 3} = 3 > 2\sqrt{2}$).
# 2. **Shared-Label Diagonal Tensors vs. Wire Triangles**: Placing a shared $q$-valued index $\Delta_S(q)$
#    (`diagonal_tensor`) on a triangle of perimeter $P$ yields cut ranks $(2, 2, 2)$ and Euclidean price $\frac{1}{2}P$,
#    whereas three independent edge wires $E_{01}(2) \otimes_J E_{12}(2) \otimes_J E_{20}(2)$ (the $2 \times 2$ matrix
#    multiplication tensor) yield cut ranks $(4, 4, 4)$ and price $P$.
# 3. **Exterior CAR & Integral Shifted Crossing Factorization**: Left Grassmann wedge (`exterior_wedge`) and signed
#    interior contraction (`interior_contraction`) satisfy $D_j L_i + L_i D_j = \delta_{ij} I$ over $\mathbb{Z}$ and
#    every `Ring[V]`. Normal-ordered divided-derivative free fermions factor two independent wires
#    $E_{X_+X_-}(d_X) E_{Y_+Y_-}(d_Y) = T_+ + T_-$ over $\mathbb{Z}$ with strictly compressed crossing ranks over both
#    $\mathbb{Q}$ and $\mathbb{F}_2$.
# 4. **Hadamard $\mathrm{CAT}(0)$ Curvature, Nonlinear Poincaré Ratios & Mean Width**: Spectral wire metrics satisfy
#    Alexandrov's four-point $\mathrm{CAT}(0)$ inequality (`is_cat0_four_point`), enforce strict Grassmannian curvature
#    gaps (`nonlinear_poincare_ratio`) on $\operatorname{Gr}(2, \mathbb{F}_2^4)$, and price planar shared labels by half
#    the convex-hull perimeter $W(S) = \frac{1}{2}\operatorname{per}(\operatorname{conv}(S))$ (`planar_mean_width`).

# %%
from __future__ import annotations

import math
from fractions import Fraction
from itertools import combinations, product

from algebrax.algebra import ModularField, StandardField
from algebrax.analysis import (
    is_cat0_four_point,
    nonlinear_poincare_ratio,
    planar_mean_width,
    support_function,
)
from algebrax.clifford import CliffordAlgebra, exterior_wedge, interior_contraction
from algebrax.semiring import StandardSemiring
from algebrax.tensor import (
    diagonal_tensor,
    flattening_rank,
    party_direct_sum,
    party_kronecker,
)
from algebrax.verification import (
    verify_exterior_car_laws,
    verify_flattening_spectral_point_laws,
)


# %%
def demo_multipartite_semiring_and_square_obstruction() -> None:
    """Verify cut-rank spectral homomorphisms, square geometric-mean failure, and triangle tensors."""
    q_field = StandardField(Fraction)
    f2_field = ModularField(2)
    int_sr = StandardSemiring(int)

    u_wire = diagonal_tensor(4, 2, (0, 1), semiring=int_sr)
    v_wire = diagonal_tensor(4, 2, (0, 3), semiring=int_sr)
    direct_sum = party_direct_sum(u_wire, v_wire, arity=4)
    kronecker = party_kronecker(u_wire, v_wire, arity=4)

    vert_cut, horiz_cut = (0, 3), (0, 1)
    assert all(verify_flattening_spectral_point_laws(u_wire, v_wire, vert_cut, arity=4, field=q_field).values())
    assert all(verify_flattening_spectral_point_laws(u_wire, v_wire, horiz_cut, arity=4, field=f2_field).values())

    geom_mean_laws = verify_flattening_spectral_point_laws(
        u_wire,
        v_wire,
        arity=4,
        field=q_field,
        functional=lambda t: math.sqrt(
            flattening_rank(t, vert_cut, arity=4, field=q_field) * flattening_rank(t, horiz_cut, arity=4, field=q_field)
        ),
    )
    assert not geom_mean_laws['direct_sum_additivity']

    ru = (
        flattening_rank(u_wire, vert_cut, arity=4, field=q_field),
        flattening_rank(u_wire, horiz_cut, arity=4, field=q_field),
    )
    rv = (
        flattening_rank(v_wire, vert_cut, arity=4, field=q_field),
        flattening_rank(v_wire, horiz_cut, arity=4, field=q_field),
    )
    r_sum_q = (
        flattening_rank(direct_sum, vert_cut, arity=4, field=q_field),
        flattening_rank(direct_sum, horiz_cut, arity=4, field=q_field),
    )
    r_prod_f2 = (
        flattening_rank(kronecker, vert_cut, arity=4, field=f2_field),
        flattening_rank(kronecker, horiz_cut, arity=4, field=f2_field),
    )
    geom_sum = math.sqrt(r_sum_q[0] * r_sum_q[1])
    geom_parts = math.sqrt(ru[0] * ru[1]) + math.sqrt(rv[0] * rv[1])
    assert r_sum_q == (3, 3)
    assert r_prod_f2 == (2, 2)
    assert geom_sum > geom_parts

    ghz_tri = diagonal_tensor(3, 2, (0, 1, 2), semiring=int_sr)
    mm_tri = party_kronecker(
        party_kronecker(
            diagonal_tensor(3, 2, (0, 1), semiring=int_sr),
            diagonal_tensor(3, 2, (1, 2), semiring=int_sr),
            arity=3,
        ),
        diagonal_tensor(3, 2, (2, 0), semiring=int_sr),
        arity=3,
    )
    ghz_ranks = [flattening_rank(ghz_tri, (c,), arity=3, field=q_field) for c in range(3)]
    mm_ranks = [flattening_rank(mm_tri, (c,), arity=3, field=q_field) for c in range(3)]
    assert ghz_ranks == [2, 2, 2]
    assert mm_ranks == [4, 4, 4]

    print('=== 1. Multipartite Tensor Semiring & Cut-Rank Spectral Points ===')
    print(f'  Horizontal wire U cut ranks: {ru} | Vertical wire V cut ranks: {rv}')
    print(f'  Direct sum U (+) V cut ranks over Q: {r_sum_q} | Kronecker U (x) V over F_2: {r_prod_f2}')
    print(f'  Square geometric-mean obstruction: sqrt(3*3) = {geom_sum:.4f} > 2*sqrt(2) = {geom_parts:.4f}')
    print(f'  Triangle shared bit Delta_{{0,1,2}}(2) cut ranks: {ghz_ranks} vs 3-wire MatMul<2,2,2>: {mm_ranks}')


# %%
def _generalized_binom(b: int, j: int) -> int:
    """Compute integer generalized binomial (b choose j) for any b in Z, j >= 0."""
    if j <= 0:
        return 1 if j == 0 else 0
    num = 1
    for k in range(j):
        num *= b - k
    return num // math.factorial(j)


def _normal_ordered_mode_action(
    i_set: tuple[int, ...],
    power: int,
    state: tuple[int, ...],
    max_mode: int = 8,
) -> dict[tuple[int, ...], int]:
    """Evaluate [z^power] :prod_{i in I} psi_i(z): |state> over Z via exterior_wedge and interior_contraction."""
    options: list[list[tuple[str, int, int, int]]] = []
    for idx in i_set:
        fac: list[tuple[str, int, int, int]] = [
            ('c', r, r - idx, _generalized_binom(r, idx))
            for r in range(idx, max_mode + 1)
            if _generalized_binom(r, idx) != 0
        ]
        fac.extend(
            ('a', r, -r - 1 - idx, _generalized_binom(-r - 1, idx))
            for r in state
            if _generalized_binom(-r - 1, idx) != 0
        )
        options.append(fac)

    acc: dict[tuple[int, ...], int] = {}
    for combo in product(*options):
        if sum(x[2] for x in combo) != power:
            continue
        mv = _apply_combo_to_state(combo, state)
        for nxt_state, weight in mv.items():
            acc[nxt_state] = acc.get(nxt_state, 0) + weight
    return {k: v for k, v in acc.items() if v != 0}


def _apply_combo_to_state(
    combo: tuple[tuple[str, int, int, int], ...],
    state: tuple[int, ...],
) -> dict[tuple[int, ...], int]:
    """Normal-order a creation/deletion word and apply it via interior_contraction and exterior_wedge."""
    inv = 0
    a_seen = 0
    creations: list[int] = []
    deletions: list[int] = []
    coeff = 1
    for kind, mode, _, val in combo:
        coeff *= val
        if kind == 'c':
            inv += a_seen
            creations.append(mode)
        else:
            a_seen += 1
            deletions.append(mode)
    if coeff == 0 or len(set(creations)) != len(creations) or len(set(deletions)) != len(deletions):
        return {}
    sign = -1 if (inv % 2 == 1) else 1
    mv: dict[tuple[int, ...], int] = {state: coeff * sign}
    for mode in reversed(deletions):
        mv = interior_contraction(mode, mv)
        if not mv:
            return {}
    for mode in reversed(creations):
        mv = exterior_wedge(mode, mv)
        if not mv:
            return {}
    return mv


def _invert_unimodular(mat: list[list[int]]) -> list[list[int]]:
    """Invert an exact unimodular integer matrix via Gauss-Jordan over Fraction."""
    n = len(mat)
    aug = [[Fraction(mat[r][c]) for c in range(n)] + [Fraction(1 if r == c else 0) for c in range(n)] for r in range(n)]
    for col in range(n):
        piv = next(r for r in range(col, n) if aug[r][col] != 0)
        aug[col], aug[piv] = aug[piv], aug[col]
        pv = aug[col][col]
        aug[col] = [x / pv for x in aug[col]]
        for r in range(n):
            if r != col and aug[r][col] != 0:
                fac = aug[r][col]
                aug[r] = [aug[r][c] - fac * aug[col][c] for c in range(2 * n)]
    return [[int(aug[r][c]) for c in range(n, 2 * n)] for r in range(n)]


def _build_pairing_matrix(x_states: list[tuple[int, ...]]) -> list[list[int]]:
    """Build C_{IJ} unimodular binomial-minor matrix on 1-body and 2-body blocks."""
    mat: list[list[int]] = []
    for i_st in x_states:
        row: list[int] = []
        for j_st in x_states:
            if len(i_st) != len(j_st):
                row.append(0)
            elif len(i_st) == 1:
                i0, j0 = i_st[0], j_st[0]
                row.append(((-1) ** i0) * math.comb(i0 + j0, i0))
            else:
                i0, i1 = i_st
                j0, j1 = j_st
                det = math.comb(i0 + j0, i0) * math.comb(i1 + j1, i1) - math.comb(i0 + j1, i0) * math.comb(i1 + j0, i1)
                sign = -1 if ((1 + i0 + i1) % 2 == 1) else 1
                row.append(sign * det)
        mat.append(row)
    return mat


def _build_shifted_crossing_summands(
    x_states: list[tuple[int, ...]],
    y_states: list[tuple[int, ...]],
    c_inv: list[list[int]],
    shift_s: int,
) -> tuple[dict[tuple[int, ...], int], dict[tuple[int, ...], int]]:
    """Construct integer crossing tensors T_+ and T_- via normal-ordered fermion blocks."""
    raw_plus: dict[tuple[int, ...], int] = {}
    raw_minus: dict[tuple[int, ...], int] = {}
    for idx_i, i_st in enumerate(x_states):
        for idx_j, j_st in enumerate(x_states):
            if len(i_st) != len(j_st):
                continue
            vp, vm = _block_crossing_entries(i_st, j_st, y_states, shift_s)
            for (ia, ib), val in vp.items():
                raw_plus[(idx_i, idx_j, ia, ib)] = val
            for (ia, ib), val in vm.items():
                raw_minus[(idx_i, idx_j, ia, ib)] = val

    return _apply_left_matrix_axis0(raw_plus, c_inv), _apply_left_matrix_axis0(raw_minus, c_inv)


def _block_crossing_entries(
    i_st: tuple[int, ...],
    j_st: tuple[int, ...],
    y_states: list[tuple[int, ...]],
    shift_s: int,
) -> tuple[dict[tuple[int, int], int], dict[tuple[int, int], int]]:
    """Evaluate all (alpha, beta) entries for a fixed equal-cardinality pair (I, J)."""
    m = len(i_st)
    l_deg = (sum(2 * x + 1 for x in i_st) + sum(2 * x + 1 for x in j_st)) // 2 - 1
    rev_sign = -((-1) ** (m * m))
    vp: dict[tuple[int, int], int] = {}
    vm: dict[tuple[int, int], int] = {}
    for ia, alpha in enumerate(y_states):
        for ib, beta in enumerate(y_states):
            sp, sm = 0, 0
            for a_pow in range(l_deg + 1):
                mult = ((-1) ** a_pow) * math.comb(l_deg, a_pow)
                pz, pw = -shift_s - 1 - l_deg + a_pow, shift_s - a_pow
                for gamma, c_gb in _normal_ordered_mode_action(j_st, pw, beta).items():
                    sp += mult * _normal_ordered_mode_action(i_st, pz, gamma).get(alpha, 0) * c_gb
                for gamma, c_gb in _normal_ordered_mode_action(i_st, pz, beta).items():
                    sm += rev_sign * mult * _normal_ordered_mode_action(j_st, pw, gamma).get(alpha, 0) * c_gb
            if sp != 0:
                vp[(ia, ib)] = sp
            if sm != 0:
                vm[(ia, ib)] = sm
    return vp, vm


def _apply_left_matrix_axis0(
    raw: dict[tuple[int, ...], int],
    mat: list[list[int]],
) -> dict[tuple[int, ...], int]:
    """Apply an integer matrix to axis 0 of a 4-party sparse integer dictionary."""
    out: dict[tuple[int, ...], int] = {}
    n = len(mat)
    for (i0, j0, a0, b0), val in raw.items():
        for new_i in range(n):
            w = mat[new_i][i0] * val
            if w != 0:
                key = (new_i, j0, a0, b0)
                out[key] = out.get(key, 0) + w
    return {k: v for k, v in out.items() if v != 0}


def demo_exterior_car_and_shifted_crossing() -> None:
    """Verify CAR over Z / F_2 / Cl(0, 0, 4) and Theorem 4.1's integral shifted crossing identity."""
    grassmann = CliffordAlgebra(0, 0, 4)
    assert grassmann.exterior_wedge(1, {(2,): 1.0}) == {(1, 2): 1.0}
    assert grassmann.interior_contraction(2, {(1, 2): 1.0}) == {(1,): -1.0}

    blades_z = [{comb: 1} for r in range(5) for comb in combinations(range(1, 5), r)]
    assert all(verify_exterior_car_laws([1, 2, 3, 4], blades_z).values())
    assert all(verify_exterior_car_laws([1, 2, 3, 4], blades_z, ring=ModularField(2)).values())

    # Theorem 4.1 finite-energy shifted crossing: 2H = 5 (d_X = 4), 2E = 3 (d_Y = 3), shift s = +1
    x_states: list[tuple[int, ...]] = [(0,), (1,), (2,), (0, 1)]
    y_states: list[tuple[int, ...]] = [(), (0,), (1,)]
    c_inv = _invert_unimodular(_build_pairing_matrix(x_states))
    t_plus, t_minus = _build_shifted_crossing_summands(x_states, y_states, c_inv, shift_s=1)

    for ix in range(4):
        for jx in range(4):
            for ay in range(3):
                for by in range(3):
                    key = (ix, jx, ay, by)
                    expected = 1 if (ix == jx and ay == by) else 0
                    assert t_plus.get(key, 0) + t_minus.get(key, 0) == expected

    q_field, f2_field = StandardField(Fraction), ModularField(2)
    r_plus_q = flattening_rank(t_plus, (0, 2), arity=4, field=q_field)
    r_minus_q = flattening_rank(t_minus, (0, 3), arity=4, field=q_field)
    r_plus_f2 = flattening_rank(t_plus, (0, 2), arity=4, field=f2_field)
    r_minus_f2 = flattening_rank(t_minus, (0, 3), arity=4, field=f2_field)
    assert r_plus_q < 12
    assert r_minus_q < 12

    print('\n=== 2. Exterior CAR & Theorem 4.1 Integral Shifted Crossing ===')
    print(f'  Verified D_j L_i + L_i D_j = delta_{{ij}} I across all {len(blades_z)} blades over Z and F_2')
    print('  Two-wire target E_X(4) (x) E_Y(3): unsplit crossing rank = 12')
    print(f'  Shifted (s=+1) crossing ranks over Q : rank(T_+) = {r_plus_q}, rank(T_-) = {r_minus_q}')
    print(f'  Shifted (s=+1) crossing ranks over F_2: rank(T_+) = {r_plus_f2}, rank(T_-) = {r_minus_f2}')


# %%
def demo_cat0_grassmannian_and_mean_width() -> None:
    """Audit CAT(0) four-point curvature, Grassmannian Gr(2, F_2^4) ratios, and planar mean width."""
    sq_pts = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    euclid_dist = {
        i: {j: math.hypot(sq_pts[i][0] - sq_pts[j][0], sq_pts[i][1] - sq_pts[j][1]) for j in range(4)} for i in range(4)
    }
    hamming_2cut = {
        i: {j: 0.5 * (abs(sq_pts[i][0] - sq_pts[j][0]) + abs(sq_pts[i][1] - sq_pts[j][1])) for j in range(4)}
        for i in range(4)
    }
    ok_euclid, viol_euclid = is_cat0_four_point(euclid_dist)
    ok_hamm, viol_hamm = is_cat0_four_point(hamming_2cut)
    assert ok_euclid
    assert not ok_hamm

    # Grassmannian Gr(2, F_2^4) (35 subspaces): Markov step energy vs. complementary subspace distances
    subspaces = sorted(
        {frozenset((0, u, v, u ^ v)) for u, v in combinations(range(1, 16), 2) if (u ^ v) != 0},
        key=lambda s: tuple(sorted(s)),
    )
    ind_vecs = [tuple(1.0 if vec in s else 0.0 for vec in range(1, 16)) for s in subspaces]
    adj_gr: dict[int, dict[int, float]] = {i: {} for i in range(len(subspaces))}
    comp_gr: dict[int, dict[int, float]] = {i: {} for i in range(len(subspaces))}
    dist_euclid_gr: dict[int, dict[int, float]] = {i: {} for i in range(len(subspaces))}
    dist_linf_gr: dict[int, dict[int, float]] = {i: {} for i in range(len(subspaces))}

    for i, u in enumerate(subspaces):
        for j, v in enumerate(subspaces):
            if i == j:
                continue
            d_e = math.sqrt(sum((a - b) ** 2 for a, b in zip(ind_vecs[i], ind_vecs[j], strict=True)))
            inter = len(u & v)
            d_g = 1.0 if inter == 2 else 2.0
            dist_euclid_gr[i][j] = d_e
            dist_linf_gr[i][j] = d_g
            if inter == 2:
                adj_gr[i][j] = 1.0
            elif inter == 1:
                comp_gr[i][j] = 1.0

    ratio_e, _, b1_euclid = nonlinear_poincare_ratio(adj_gr, dist_euclid_gr)
    _, _, b2_euclid = nonlinear_poincare_ratio(comp_gr, dist_euclid_gr)
    ratio_g, _, b1_linf = nonlinear_poincare_ratio(adj_gr, dist_linf_gr)
    _, _, b2_linf = nonlinear_poincare_ratio(comp_gr, dist_linf_gr)
    assert b2_euclid / b1_euclid < 2.0
    assert b2_linf / b1_linf > 2.0

    # Planar mean width W(S) = 1/2 * per(conv(S)) and support-function duality
    tri = [(0.0, 0.0), (3.0, 0.0), (0.0, 4.0)]
    w_tri = planar_mean_width(tri)
    w_tri_copy = planar_mean_width([*tri, (1.0, 1.0)])
    assert math.isclose(w_tri, 6.0)
    assert math.isclose(w_tri_copy, 6.0)
    assert math.isclose(support_function(tri, (1.0, 0.0)), 3.0)

    print('\n=== 3. Hadamard CAT(0) Curvature, Gr(2, F_2^4) Gap & Planar Mean Width ===')
    print(f'  Euclidean square CAT(0): {ok_euclid} (max violation {viol_euclid:.2e})')
    print(f'  Averaged 2-cut square CAT(0): {ok_hamm} (max violation +{viol_hamm:.2f} > 0)')
    print(
        f'  Gr(2, F_2^4) (35 subspaces): Euclidean B_2/B_1 = {b2_euclid / b1_euclid:.3f} < 2.0 '
        f'(Poincaré R={ratio_e:.3f}) vs l_infty B_2/B_1 = {b2_linf / b1_linf:.3f} > 2.0 (R={ratio_g:.3f})'
    )
    print(f'  3-4-5 Triangle mean width W(T) = {w_tri:.2f} | With interior copy (1,1): {w_tri_copy:.2f}')


def run_demo() -> None:
    """Run all asymptotic tensor geometry demonstrations."""
    demo_multipartite_semiring_and_square_obstruction()
    demo_exterior_car_and_shifted_crossing()
    demo_cat0_grassmannian_and_mean_width()


# %%
if __name__ == '__main__':
    run_demo()
